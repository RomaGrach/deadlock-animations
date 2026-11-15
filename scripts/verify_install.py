"""Read installation checks; optionally fetch MCP schemas, never start the engine."""
import argparse
import json
from pathlib import Path
import subprocess
from doctor import inspect


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--mode',choices=['s2fm','replay','momask','all'],default='all')
    parser.add_argument('--catalogue',action='store_true')
    args=parser.parse_args()
    config=json.loads((args.root/'machine.local.json').read_text(encoding='utf-8-sig'))
    report=inspect(config,args.mode)
    if args.catalogue:
        bridge=Path(config['runtime_root'])/'s2fm-file-mcp'
        subprocess.run([str(bridge/'.venv/Scripts/python.exe'),'-X','utf8',str(bridge/'call.py'),
            '--output',str(args.root/'mcp-catalog.json'),'--timeout','60'],check=True,timeout=90)
        report['catalogue']='mcp-catalog.json; schemas only, no engine/GPU'
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if report['ok'] else 1


if __name__=='__main__':raise SystemExit(main())
