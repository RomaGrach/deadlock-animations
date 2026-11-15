"""Preflight or bounded replay capture with the configured Dolly release."""
import argparse
from dataclasses import asdict, replace
import ctypes
from ctypes import wintypes
import hashlib
import json
import logging
from pathlib import Path
import re
import subprocess
import sys
import time


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


def desktop_call(helper, args):
    result = subprocess.run([str(helper), *args], capture_output=True, text=True,
                            creationflags=subprocess.CREATE_NO_WINDOW, timeout=30)
    if 'Exception' in result.stderr or 'E_ACCESSDENIED' in result.stderr:
        raise RuntimeError(result.stderr)
    return result.stdout


def current_desktop(text):
    match = re.search(r'Current desktop:.*\(desktop number (\d+)\)', text)
    if not match:
        raise RuntimeError('Cannot verify current desktop: ' + text)
    return int(match.group(1))


def place_owned_window(pid, helper, desktop_index, original_desktop, evidence, width=2560, height=1440):
    user = ctypes.WinDLL('user32', use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        windows = []

        @callback_type
        def visit(hwnd, _):
            owner = wintypes.DWORD()
            user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                title, rect = ctypes.create_unicode_buffer(512), wintypes.RECT()
                user.GetWindowTextW(hwnd, title, len(title))
                user.GetWindowRect(hwnd, ctypes.byref(rect))
                if title.value == 'Deadlock' and rect.right-rect.left > 300 and rect.bottom-rect.top > 200:
                    windows.append(int(hwnd))
            return True

        user.EnumWindows(visit, 0)
        if len(windows) == 1:
            hwnd = windows[0]
            user.ShowWindow(hwnd, 7)  # Keep minimized while the shell registers its view.
            verification = desktop_call(helper, [f'/GetDesktop:{desktop_index}',
                f'/MoveWindowHandle:{hwnd}', f'/GetDesktopFromWindowHandle:{hwnd}', '/GetCurrentDesktop'])
            if f'Window is on desktop number {desktop_index} ' not in verification:
                # Retry only this PID/window while it remains minimized.
                time.sleep(0.2)
                continue
            if current_desktop(verification) != original_desktop:
                raise RuntimeError('Current desktop changed during launch; stopping owned process')
            user.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE, after placement only.
            owner = wintypes.DWORD()
            user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value != pid:
                raise RuntimeError('Owned window changed before restoring geometry')
            rect = wintypes.RECT(0, 0, width, height)
            user.AdjustWindowRectEx(ctypes.byref(rect), user.GetWindowLongW(hwnd, -16), False,
                                    user.GetWindowLongW(hwnd, -20))
            user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                          ctypes.c_int, ctypes.c_int, wintypes.UINT]
            if not user.SetWindowPos(hwnd, None, 40, 40, rect.right-rect.left, rect.bottom-rect.top, 0x10|0x04|0x40):
                raise ctypes.WinError(ctypes.get_last_error())
            placement = desktop_call(helper, [f'/GetDesktopFromWindowHandle:{hwnd}', '/GetCurrentDesktop'])
            if f'Window is on desktop number {desktop_index} ' not in placement or current_desktop(placement) != original_desktop:
                raise RuntimeError('Owned window desktop changed during geometry restore')
            client = wintypes.RECT()
            user.GetClientRect(hwnd, ctypes.byref(client))
            save(evidence, {'pid': pid, 'hwnd': hwnd, 'desktop': desktop_index+1, 'verification': placement,
                            'client_size': [client.right, client.bottom]})
            return
        time.sleep(.01)
    raise RuntimeError('Owned Deadlock window not found within startup bound')


def capture(c, modules, job, shot, output, game):
    label, rate = shot['label'], job['tick_rate']
    start, end = shot['start_tick'], shot['end_tick']
    c.seek_replay_tick(start)
    c.follow_replay_player(shot.get('player', job['player']))
    c.start_game_follow(modules['FollowSettings'](distance=210, shoulder=10, height=15))
    c.set_replay_hud(True)
    key = c.capture(0)
    project = modules['Project'](name=label, start_tick=start, tick_rate=rate,
        keyframes=[replace(key, time=0), replace(key, time=(end-start)/rate)])
    project.save(output/'renders'/(label+'.dolly.json'))
    dest = output/'renders'/(label+'.mp4')
    options = modules['VideoOptions'](path=dest, fps=60, bitrate=40_000_000, codec='h264_nvenc',
        ffmpeg_path=modules['bundled_ffmpeg_path'](), fixed_step=True, speed=1.0,
        bundle_audio=True, camera_track=True, quality=18, preset=5)
    exporter = modules['VideoExport'](c)
    audio = modules['ClipAudioCapture'](dest.with_suffix('')/dest.name,
        game_audio=True, reconstructed=False, bridge=c._native_bridge(), game=game,
        game_pid=c.game_pid(), controller=c, movie_fps=60, fixed_step=True,
        speed=1.0, start_engine_seconds=start/rate)

    def prepare():
        c._apply_replay_hud()
        if job.get('hide_replay_controls', False):
            c._request('citadel_hide_replay_hud 1')
            c._verify_game_ui_values({'citadel_hud_visible': 1, 'citadel_hide_replay_hud': 1, 'hud_free_cursor': 0})
        audio.start_movie()

    try:
        audio.start()
        exporter.start(options, project=project, pov=True, before_record=prepare)
        deadline = time.monotonic()+30
        while exporter.status().get('state') == 'starting' and time.monotonic() < deadline:
            time.sleep(.1)
        if exporter.status().get('state') != 'recording':
            raise RuntimeError(str(exporter.status()))
        c.play_pov(project, speed=1.0)
        deadline = time.monotonic()+max(240, (end-start)/rate*6)
        while c.status().get('playing') and time.monotonic() < deadline:
            time.sleep(.25)
        if c.status().get('playing'):
            raise RuntimeError('Shot timed out')
        status = exporter.stop(timeout=60)
        save(output/'work'/(label+'_status.json'), status)
        if status.get('state') != 'completed' or not status.get('audit', {}).get('ok') or status.get('frames_dropped', 0):
            raise RuntimeError('Capture/audit did not pass: ' + str(status))
        audio.finish(status)
        print('SHOT_READY', label, str(exporter.output_path), flush=True)
    except BaseException:
        try:
            exporter.stop(timeout=30)
        finally:
            audio.cancel()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--job', type=Path, required=True)
    parser.add_argument('--record', action='store_true', help='Launch own replay process and record; otherwise preflight only')
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding='utf-8-sig'))
    job = json.loads(args.job.read_text(encoding='utf-8-sig'))
    game, demo, output = Path(config['game']), Path(job['demo']), Path(job['output'])
    if not demo.is_file() or not game.is_file() or not output.is_absolute():
        raise ValueError('Existing game/demo and absolute output directory required')
    if not isinstance(job['desktop'], int) or job['desktop'] < 1 or not 0 < job['tick_rate'] <= 256:
        raise ValueError('Invalid desktop or tick rate')
    labels = [shot['label'] for shot in job['shots']]
    if not labels or len(labels) != len(set(labels)):
        raise ValueError('Need nonempty unique shot labels')
    for shot in job['shots']:
        if not re.fullmatch(r'[A-Za-z0-9_-]+', shot['label']) or not 0 <= shot['start_tick'] < shot['end_tick']:
            raise ValueError('Invalid shot label/ticks')
        if (output/'renders'/shot['label']).exists() or (output/'renders'/(shot['label']+'.dolly.json')).exists() or (output/'renders'/(shot['label']+'.mp4')).exists():
            raise FileExistsError('Use a new output/label: ' + shot['label'])
    for folder in ('work', 'renders', 'delivery'):
        (output/folder).mkdir(parents=True, exist_ok=True)
    if config.get('python_deps'):
        sys.path.insert(0, config['python_deps'])
    sys.path.insert(0, config['source'])
    import dolly.runtime as runtime
    bundle = Path(config['bundle'])
    runtime.resource_root = lambda source_root=None: bundle/'_internal'
    runtime.application_root = lambda source_root=None: bundle
    from dolly import launcher, compatibility
    from dolly.controller import Controller, PreloadUnavailableError, StartupAcknowledgementRequired
    from dolly.demo_packets import replay_header
    from dolly.path import Project
    from dolly.video_export import VideoOptions, VideoExport, bundled_ffmpeg_path
    from dolly.follow_camera import FollowSettings
    from dolly.clip_audio import ClipAudioCapture
    modules = dict(Project=Project, VideoOptions=VideoOptions, VideoExport=VideoExport,
                   bundled_ffmpeg_path=bundled_ffmpeg_path, FollowSettings=FollowSettings, ClipAudioCapture=ClipAudioCapture)
    logging.basicConfig(filename=str(output/'work/controller.log'), level=logging.INFO, encoding='utf-8')
    paths = launcher.validate_game(game)
    report = {'game': str(game), 'demo': str(demo), 'header': replay_header(demo),
        'compatibility': asdict(compatibility.scan_game_modules(paths.game_dir, pins=launcher.game_pins())),
        'native_dll': str(launcher._verified_native(paths)), 'unlocker': str(launcher._verified_unlocker())}
    save(output/'work/preflight.json', report)
    print(json.dumps({'compatibility': report['compatibility']['state'],
                      'evidence': str(output/'work/preflight.json')}, ensure_ascii=False), flush=True)
    if not args.record:
        return
    helper = Path(config['virtual_desktop'])
    listing = desktop_call(helper, ['/List', '/GetCurrentDesktop'])
    desktop_index = job['desktop']-1
    original_desktop = current_desktop(listing)
    count = re.search(r'Count of desktops:\s*(\d+)', listing)
    if not count or desktop_index >= int(count.group(1)):
        raise RuntimeError('Requested desktop not verified in helper listing: ' + listing)
    original_gameinfo = hashlib.sha256(paths.gameinfo.read_bytes()).hexdigest()
    c = Controller(log_callback=lambda text: print(str(text), flush=True))
    popen = subprocess.Popen
    width, height = job.get('resolution', [2560, 1440])
    if (width, height) not in {(1920, 1080), (2560, 1440)}:
        raise ValueError('Capture resolution must be 1920x1080 or 2560x1440')

    def spawn(cmd, *pos, **kw):
        owned = isinstance(cmd, (list, tuple)) and Path(cmd[0]).resolve() == game.resolve()
        if owned:
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 7  # Minimized, without activation, until placed.
            kw['startupinfo'] = startup
        process = popen(cmd, *pos, **kw)
        if owned:
            try:
                place_owned_window(process.pid, helper, desktop_index, original_desktop,
                                   output/'work/window_placement.json', width, height)
            except BaseException:
                process.terminate()  # Only this exact subprocess, before it was returned to Dolly.
                process.wait(timeout=20)
                raise
        return process

    try:
        subprocess.Popen = spawn
        try:
            try:
                c.start_editing(str(game), str(demo), native=True, launch_options=f'-windowed -w {width} -h {height}')
            except StartupAcknowledgementRequired:
                raise
            except PreloadUnavailableError:
                # The same release documents manual replay loading after stalled preload.
                # Normal replay identity, ownership, native build and camera checks remain active.
                print('DOCUMENTED_MANUAL_REPLAY_LOAD_AFTER_PRELOAD_STALL', flush=True)
                c._request('engine_no_focus_sleep 0', allow_error=True)
                bridge=c._native_bridge()
                c._finish_replay_startup(bridge, int(bridge.status()['frame_count']), None)
        finally:
            subprocess.Popen = popen
        c._native_bridge().configure_editor(owner='panel')
        c._request('engine_no_focus_sleep 0', allow_error=True)
        for shot in job['shots']:
            capture(c, modules, job, shot, output, game)
    finally:
        subprocess.Popen = popen
        try:
            session = c._session
            c.stop()
            if session and session.process.poll() is None:
                try:
                    c._request('quit', allow_error=True)
                except Exception:
                    pass  # The process can close before sending a netcon response.
                session.process.wait(timeout=20)
        finally:
            c.close()
            restored = hashlib.sha256(paths.gameinfo.read_bytes()).hexdigest() == original_gameinfo
            save(output/'work/cleanup.json', {'gameinfo_restored': restored, 'original_sha256': original_gameinfo})
            if not restored:
                raise RuntimeError('Original gameinfo restoration not verified; preserve Dolly recovery data')


if __name__ == '__main__':
    main()
