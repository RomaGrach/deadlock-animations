"""Offline shortlist, portrait preview and configurable FFmpeg montage."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess

LAYOUT = (
    '[0:v]split=3[m][p][i];'
    '[m]crop=664:1180:948:160,scale=1080:1920,setsar=1[game];'
    '[p]crop=1700:210:430:0,scale=1080:134,setsar=1[players];'
    '[i]crop=500:174:20:1186,scale=1080:376,setsar=1[items];'
    '[game][players]overlay=0:0[t];[t][items]overlay=0:1544,'
    "curves=all='0/0 0.45/0.48 1/1',setsar=1,format=yuv420p[v]"
)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def run(ffmpeg, args, timeout=1200):
    flags = (subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name == 'nt' else 0
    result = subprocess.run(
        [str(ffmpeg), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
         '-threads', '4', '-filter_complex_threads', '2', *map(str, args)],
        capture_output=True, text=True, creationflags=flags, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr[-8000:])
    return result


def rank(index, player, rate):
    if index.get('abi') != 1 or rate <= 0:
        raise ValueError('Expected index ABI 1 and a positive verified tick rate')
    roster = [p for p in index['players'] if p['id'] == player]
    if len(roster) != 1:
        raise ValueError('Select one player id from the actual replay roster')
    kills = sorted((k for k in index['kills'] if k['killer'] == player), key=lambda k: k['tick'])
    windows = []
    for event in kills:
        cluster = [k for k in kills if event['tick'] <= k['tick'] <= event['tick'] + 20 * rate]
        windows.append({'start_tick': max(0, event['tick'] - 5 * rate),
                        'end_tick': min(index['total_ticks'], cluster[-1]['tick'] + 3 * rate),
                        'kills': len(cluster), 'events': cluster})
    windows.sort(key=lambda w: (-w['kills'], w['end_tick'] - w['start_tick']))
    return {'player': roster[0], 'tick_rate': rate, 'kills': len(kills),
            'deaths': sum(k['victim'] == player for k in index['kills']),
            'candidates': windows}


def validate_plan(plan, music=True):
    video_encoder(plan)
    if not Path(plan['ffmpeg']).is_file() or not plan['segments']:
        raise ValueError('FFmpeg and at least one segment are required')
    transition = float(plan.get('transition', .18))
    if not math.isfinite(transition) or transition <= 0:
        raise ValueError('Transition must be positive')
    for entry in plan['segments']:
        start, duration = float(entry['start']), float(entry['duration'])
        if not Path(entry['file']).is_file() or not math.isfinite(start + duration) or start < 0 or duration <= 2 * transition:
            raise ValueError('Invalid source, trim or duration: ' + str(entry))
    if music and not Path(plan['music']).is_file():
        raise ValueError('A complete local licensed music file is required')
    if 'transitions' in plan and len(plan['transitions']) != len(plan['segments']) - 1:
        raise ValueError('One transition name per cut is required')
    return sum(float(e['duration']) for e in plan['segments']) - transition * (len(plan['segments']) - 1)


def video_encoder(plan, final=False):
    codec = plan.get('video_encoder', 'h264_nvenc')
    if codec == 'libx264':
        return ['-c:v', 'libx264', '-preset', 'medium' if final else 'fast', '-crf', '18']
    if codec == 'h264_nvenc':
        if final:
            return ['-c:v', codec, '-preset', 'p6', '-rc', 'vbr', '-cq', '20',
                    '-b:v', '14M', '-maxrate', '18M', '-bufsize', '36M']
        return ['-c:v', codec, '-preset', 'p5', '-cq', '18', '-b:v', '18M']
    raise ValueError('video_encoder must be h264_nvenc or libx264')


def preview(plan, output):
    validate_plan(plan, music=False)
    entry = plan['segments'][0]
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    run(plan['ffmpeg'], ['-ss', entry['start'], '-i', entry['file'],
        '-filter_complex', plan.get('layout', LAYOUT), '-map', '[v]', '-frames:v', '1', output], timeout=120)


def verify(ffmpeg, video):
    # Metadata is retained as evidence for the agent to inspect, not fabricated from desired settings.
    meta = subprocess.run([str(ffmpeg), '-hide_banner', '-i', str(video)],
                          capture_output=True, text=True, timeout=30,
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    run(ffmpeg, ['-i', video, '-f', 'null', '-'], timeout=600)
    digest = hashlib.sha256()
    with Path(video).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return {'video': str(Path(video).resolve()), 'full_decode_passed': True,
            'sha256': digest.hexdigest(), 'bytes': Path(video).stat().st_size,
            'actual_metadata': meta.stderr,
            'visual_and_audio_review': 'Required separately; not established by decode'}


def assemble(plan):
    duration = validate_plan(plan)
    ff, work, output = plan['ffmpeg'], Path(plan['work']), Path(plan['output'])
    if output.exists():
        raise FileExistsError(output)
    work.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    prepared = []
    for number, entry in enumerate(plan['segments']):
        dest = work / f'vertical_segment_{number + 1:02}.mp4'
        if dest.exists():
            raise FileExistsError('Use a new edit work folder: ' + str(dest))
        run(ff, ['-ss', entry['start'], '-t', entry['duration'], '-i', entry['file'],
            '-filter_complex', plan.get('layout', LAYOUT), '-map', '[v]', '-map', '0:a:0',
            '-r', '60', *video_encoder(plan),
            '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-ac', '2', '-ar', '48000',
            '-b:a', '256k', '-movflags', '+faststart', dest])
        prepared.append(dest)
    transition, filters, offsets = float(plan.get('transition', .18)), [], []
    for n in range(len(prepared)):
        filters += [f'[{n}:v]settb=AVTB,setpts=PTS-STARTPTS,fps=60,setsar=1[v{n}]',
                    f'[{n}:a]asetpts=PTS-STARTPTS,aresample=48000[a{n}]']
    last_v, last_a = 'v0', 'a0'
    elapsed = float(plan['segments'][0]['duration'])
    transitions = plan.get('transitions', ['fade'] * (len(prepared) - 1))
    if len(transitions) != len(prepared) - 1:
        raise ValueError('One transition name per cut is required')
    for n in range(1, len(prepared)):
        offset = round(elapsed - transition, 6)
        offsets.append(offset)
        filters += [f'[{last_v}][v{n}]xfade=transition={transitions[n-1]}:duration={transition}:offset={offset}[x{n}]',
                    f'[{last_a}][a{n}]acrossfade=d={transition}:c1=tri:c2=tri[y{n}]']
        last_v, last_a = f'x{n}', f'y{n}'
        elapsed += float(plan['segments'][n]['duration']) - transition
    music_start = float(plan.get('music_start', 0))
    filters += [f'[{last_v}]setsar=1,format=yuv420p[finalvideo]',
        f'[{last_a}]volume={float(plan.get("game_volume", .6))}[gameaudio]',
        f'[{len(prepared)}:a]atrim=start={music_start}:end={music_start+duration},asetpts=PTS-STARTPTS,'
        f'volume={float(plan.get("music_volume", .62))},afade=t=in:st=0:d=0.12,'
        f'afade=t=out:st={max(0,duration-.5)}:d=0.5[music]',
        '[gameaudio][music]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=false,'
        f'volume={float(plan.get("gain_db", -2.8))}dB,afade=t=out:st={max(0,duration-.22)}:d=0.22[finalaudio]']
    args = []
    for file in prepared:
        args += ['-i', file]
    args += ['-i', plan['music'], '-filter_complex', ';'.join(filters),
        '-map', '[finalvideo]', '-map', '[finalaudio]', '-t', duration,
        *video_encoder(plan, final=True), '-profile:v', 'high',
        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-ac', '2',
        '-movflags', '+faststart', output]
    run(ff, args)
    report = verify(ff, output)
    report.update({'planned_duration': duration, 'transition_offsets': offsets, 'plan': plan})
    write_new(output.with_suffix('.qa.json'), report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('rank')
    p.add_argument('--index', required=True)
    p.add_argument('--player', type=int, required=True)
    p.add_argument('--tick-rate', type=int, required=True)
    p.add_argument('--out', required=True)
    for name in ('preview', 'assemble'):
        p = sub.add_parser(name)
        p.add_argument('--plan', required=True)
        if name == 'preview':
            p.add_argument('--out', required=True)
    p = sub.add_parser('verify')
    p.add_argument('--ffmpeg', required=True)
    p.add_argument('--video', required=True)
    args = parser.parse_args()
    if args.command == 'rank':
        result = rank(read(args.index), args.player, args.tick_rate)
        write_new(args.out, result)
        print(json.dumps({'player': result['player'], 'kills': result['kills'], 'deaths': result['deaths']}, ensure_ascii=False))
    elif args.command == 'preview':
        preview(read(args.plan), args.out)
    elif args.command == 'assemble':
        assemble(read(args.plan))
    else:
        print(json.dumps(verify(args.ffmpeg, args.video), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
