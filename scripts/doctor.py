"""Read-only dependency inspection. Does not start configured executables or GPU."""
import argparse
import json
import os
from pathlib import Path
import sys


def inspect(config, mode, require_windows=True):
    results = []

    def check(label, condition, detail):
        results.append({'check': label, 'ok': bool(condition), 'detail': str(detail)})

    def exists(path, directory=False):
        try:
            return bool(path) and (Path(path).is_dir() if directory else Path(path).is_file())
        except OSError:
            return False

    def file(label, path):
        check(label, exists(path), path or 'not configured or inaccessible')

    def folder(label, path):
        check(label, exists(path, True), path or 'not configured or inaccessible')

    if require_windows:
        check('platform', os.name == 'nt', 'Windows x64 required for capture/native worker')
    check('python', sys.version_info >= (3, 12), sys.version.split()[0] + '; configured environments checked separately')
    file('ffmpeg', config.get('ffmpeg'))
    file('ffprobe', config.get('ffprobe'))
    if mode in ('replay', 'all'):
        for key in ('game', 'virtual_desktop'):
            file(key, config.get(key))
        source = Path(config.get('source', '__missing__'))
        bundle = Path(config.get('bundle', '__missing__'))
        check('dolly source', exists(source / 'dolly', True), source)
        file('native index', bundle / '_internal/native/bin/win64/DollyReplayIndex.exe')
        folder('bundle resources', bundle / '_internal')
        folder('python deps', config.get('python_deps'))
        tags = [config.get(x) for x in ('dolly_tag', 'source_tag', 'bundle_tag')]
        check('declared Dolly tags', all(tags) and len(set(tags)) == 1, str(tags) + '; declarations only, verify upstream hashes')
        check('recorder adapter', tags[0] == 'v0.7.22-beta', 'record.py private API target v0.7.22-beta; changed tags need adapter qualification')
    if mode in ('s2fm', 'all'):
        runtime = Path(config.get('runtime_root', '__missing__'))
        sdk = Path(config.get('sdk_root', '__missing__'))
        project = Path(config.get('project_root', '__missing__'))
        bridge = runtime / 's2fm-file-mcp'
        for label, path in {
            'bridge server': bridge / 'server.py',
            'bridge client': bridge / 'call.py',
            'MCP environment': bridge / '.venv/Scripts/python.exe',
            'SDK executable': sdk / 'game/bin/win64/deadlock.exe',
            'DMX converter': sdk / 'game/bin/win64/dmxconvert.exe',
            'native DLL': sdk / 'game/bin/win64/tools/s2fm_mcp.dll',
            'engine tools': sdk / 'game/bin/enginetools.txt',
            'SDK engine tools': sdk / 'game/bin/sdkenginetools.txt',
            'offline probe': sdk / '_guard_tools/csdk_net_probe.exe',
            'VRF': bridge / 'tools/vrf20/Source2Viewer-CLI.exe',
            'Python 3.12': Path(config.get('python312_home', '__missing__')) / 'pythonw.exe',
            'Python 3.8 DLL': Path(config.get('python38_home', '__missing__')) / 'python38.dll',
            'resource desk': Path(config.get('resource_desk', '__missing__')) / 'desk.py',
        }.items():
            file(label, path)
        folder('embedded Qt runtime', bridge / 'runtime38/PySide2')
        folder('addon', sdk / 'game/citadel_addons/deadlock_sfm_check')
        folder('project', project)
        try:
            template = exists(project, True) and any(project.glob('*.dmx'))
        except OSError:
            template = False
        check('DMX template', template, 'A real compatible template under project_root; semantics require DMX round trip')
    if mode in ('momask', 'all'):
        model = Path(config.get('runtime_root', '__missing__')) / 'motion-generation/momask-local'
        file('MoMask wrapper', model / 'generate.py')
        file('MoMask environment', model / '.venv/Scripts/python.exe')
        file('MoMask install manifest', model / 'installation_manifest.json')
        folder('MoMask repo', model / 'repo')
        file('CLIP weights', model / 'weights/clip/ViT-B-32.pt')
        folder('MoMask checkpoints', model / 'repo/checkpoints/t2m')
    return {'ok': all(r['ok'] for r in results), 'mode': mode, 'checks': results,
            'gpu_started': False, 'runtime_compatibility_tested': False,
            'note': 'File checks only. Run the real preflight and a short native render/capture next.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--mode', choices=['replay', 's2fm', 'momask', 'all'], required=True)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding='utf-8-sig'))
        result = inspect(config, args.mode)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, str(error) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
