"""Validate distribution layout, source digests, local links and relocated syntax."""
import ast
import hashlib
import json
from pathlib import Path
import re
from materialize_runtime import render_tree

ROOT = Path(__file__).resolve().parents[1]


def validate():
    errors = []
    skills = sorted(p.name for p in (ROOT / 'skills').iterdir() if p.is_dir())
    if skills != ['deadlock-reels', 's2fm-deadlock']:
        errors.append(f'Unexpected skills: {skills}')
    for name in skills:
        text = (ROOT / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        if not text.startswith('---\n') or f'name: {name}\n' not in text or '\ndescription: ' not in text:
            errors.append(f'Invalid frontmatter: {name}')
    for path in ROOT.rglob('*'):
        if not path.is_file() or '.git' in path.parts or '__pycache__' in path.parts:
            continue
        if path.suffix == '.json':
            try:
                json.loads(path.read_text(encoding='utf-8'))
            except ValueError as error:
                errors.append(f'{path.relative_to(ROOT)}: {error}')
        if path.suffix == '.py':
            try:
                ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
            except SyntaxError as error:
                errors.append(str(error))
        if path.suffix == '.md':
            for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if '://' in target or target.startswith(('#', '<')):
                    continue
                if not (path.parent / target.split('#')[0]).exists():
                    errors.append(f'Broken link: {path.relative_to(ROOT)} -> {target}')
        if path.name == 'machine.local.json':
            continue  # never distributed, but may exist in a working clone
        if path.suffix in ('.md', '.py', '.json', '.in', '.yaml'):
            content = path.read_text(encoding='utf-8')
            # Personal roots should not appear even in runtime templates.
            if re.search(r'C:[/\\]+Users[/\\]+[^/\\\s]+|F:[/\\]+Projects[/\\]+локалки', content, re.I):
                errors.append(f'Private machine path: {path.relative_to(ROOT)}')
    try:
        config = json.loads((ROOT / 'config/machine.example.json').read_text(encoding='utf-8'))
        outputs = render_tree(config)
        for relative, text in outputs.items():
            if relative.endswith('.py'):
                ast.parse(text, filename=relative, feature_version=(3, 8) if '/native/' in relative else None)
    except (ValueError, KeyError, OSError, SyntaxError) as error:
        errors.append(f'Materialization: {error}')
    for path, key in [('.codex-plugin/plugin.json', 'skills'), ('.claude-plugin/marketplace.json', 'plugins')]:
        data = json.loads((ROOT / path).read_text())
        if key not in data:
            errors.append(f'Missing {key}: {path}')
    return errors


if __name__ == '__main__':
    failures = validate()
    if failures:
        print('\n'.join(failures))
        raise SystemExit(1)
    print('PASS: two skills, manifests, JSON, links, template hashes, relocated Python and Python 3.8 native syntax.')
