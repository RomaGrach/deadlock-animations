"""Install the two skill folders; never start an app or overwrite a skill."""
import argparse
from pathlib import Path
import shutil

SKILLS = ('s2fm-deadlock', 'deadlock-reels')
ROOT = Path(__file__).resolve().parents[1]


def install(agent, scope, project=None, destination=None, dry_run=False):
    if agent not in ('codex', 'claude') or scope not in ('user', 'project'):
        raise ValueError('Unsupported agent or scope')
    if destination:
        target = Path(destination).resolve()
    else:
        if scope == 'project' and project is None:
            raise ValueError('--project is required for project scope')
        base = Path.home() if scope == 'user' else Path(project).resolve()
        target = base / ('.agents' if agent == 'codex' else '.claude') / 'skills'
    sources = [ROOT / 'skills' / name for name in SKILLS]
    for source in sources:
        if not (source / 'SKILL.md').is_file():
            raise FileNotFoundError(source)
    for name in SKILLS:
        if (target / name).exists() or (target / name).is_symlink():
            raise FileExistsError(f'Existing skill left unchanged: {target / name}')
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)
        for source in sources:
            shutil.copytree(source, target / source.name)
    return [str(target / name) for name in SKILLS]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', choices=['codex', 'claude'], required=True)
    parser.add_argument('--scope', choices=['project', 'user'], default='project')
    parser.add_argument('--project')
    parser.add_argument('--destination')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        result = install(args.agent, args.scope, args.project, args.destination, args.dry_run)
    except (OSError, ValueError) as error:
        parser.exit(1, str(error) + '\n')
    print(('Would install:\n' if args.dry_run else 'Installed:\n') + '\n'.join(result))


if __name__ == '__main__':
    main()
