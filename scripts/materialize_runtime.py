"""Relocate reviewed source templates into a NEW runtime tree; no SDK changes."""
import argparse
import ast
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import os

ROOT = Path(__file__).resolve().parents[1]


def path_value(config, key, ascii_only=False):
    value = config[key]
    if not isinstance(value, str) or not value or (ascii_only and not value.isascii()):
        raise ValueError(f'{key}: an absolute path is required (ASCII for native bridge paths)')
    if any(char in value for char in "\"'\n\r\0") or '@' in value:
        raise ValueError(f'{key}: quotes/control characters/@ are not supported')
    value = value.replace('\\', '/').rstrip('/')
    if not PureWindowsPath(value).is_absolute() and not Path(value).is_absolute():
        raise ValueError(f'{key}: absolute path required')
    return value


def render_tree(config):
    runtime = path_value(config, 'runtime_root', True)
    project = path_value(config, 'project_root', True)
    sdk = path_value(config, 'sdk_root', True)
    if len({runtime.casefold(), project.casefold(), sdk.casefold()}) != 3:
        raise ValueError('runtime, project and SDK must be different directories')
    ffmpeg = path_value(config, 'ffmpeg')
    ffprobe = path_value(config, 'ffprobe')
    if PureWindowsPath(ffmpeg).parent != PureWindowsPath(ffprobe).parent:
        raise ValueError('This bridge requires ffprobe next to ffmpeg')
    game = PureWindowsPath(path_value(config, 'game'))
    if len(game.parents) < 4:
        raise ValueError('Expected game/bin/win64/deadlock.exe')
    tokens = {
        'RUNTIME': runtime, 'BRIDGE': runtime + '/s2fm-file-mcp',
        'DESK': path_value(config, 'resource_desk'),
        'GUARD': runtime + '/guard', 'PROJECT': project, 'SDK': sdk,
        'PY312': path_value(config, 'python312_home'),
        'PY38': path_value(config, 'python38_home', True), 'FFMPEG': ffmpeg,
        'GAME_VPK': (game.parents[2] / 'citadel/pak01_dir.vpk').as_posix(),
    }
    snapshot = json.loads((ROOT / 'runtime-src/SNAPSHOT.json').read_text(encoding='utf-8'))
    outputs = {}
    for record in snapshot['files']:
        relative = record['file']
        parts = Path(relative).parts
        if Path(relative).is_absolute() or '..' in parts:
            raise ValueError('Template destination escapes runtime')
        raw = (ROOT / 'runtime-src' / (relative + '.in')).read_bytes()
        if hashlib.sha256(raw).hexdigest() != record['template_sha256']:
            raise ValueError(f'Template digest changed: {relative}')
        text = raw.decode('utf-8')
        for key, value in tokens.items():
            text = text.replace('@' + key + '@', value)
        if re.search(r'@[A-Z0-9_]+@', text):
            raise ValueError(f'Unresolved template tokens in {relative}')
        if relative.endswith('.py'):
            ast.parse(text, filename=relative)
        outputs[relative] = text
    return outputs


def materialize(config, dry_run=False):
    outputs = render_tree(config)  # validate every source before creating anything
    target = Path(config['runtime_root'])
    if os.name != 'nt' and PureWindowsPath(str(target)).is_absolute():
        raise ValueError('Materialize Windows paths on Windows; use render_tree for offline checks')
    if target.exists() or target.is_symlink():
        raise FileExistsError(f'Refusing existing runtime: {target}')
    if not dry_run:
        target.mkdir(parents=True, exist_ok=False)
        for relative, text in outputs.items():
            out = target / relative
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding='utf-8', newline='\n')
        manifest = {'source_package': 'deadlock-animations 0.1.0',
                    'files': {name: hashlib.sha256(text.encode()).hexdigest()
                              for name, text in outputs.items()},
                    'sdk_modified': False, 'apps_started': False}
        (target / 'materialization.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return len(outputs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding='utf-8-sig'))
        count = materialize(config, args.dry_run)
    except (OSError, ValueError, KeyError, SyntaxError) as error:
        parser.exit(1, str(error) + '\n')
    print(f'{count} source files ' + ('validated; no writes.' if args.dry_run else 'materialized. SDK unchanged; no app started.'))


if __name__ == '__main__':
    main()
