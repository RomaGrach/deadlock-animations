"""Choose a dependency-scoped batch run directory and estimate PNG scratch space."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="JSON: dependencies (paths relative to spec), optional versions")
    parser.add_argument("root", type=Path, help="existing scratch directory on render volume")
    parser.add_argument("--png", type=Path, nargs="+", help="representative native PNGs at target profile")
    parser.add_argument("--frames", type=int, help="peak simultaneously retained native frames")
    parser.add_argument("--reserve-mib", type=int, default=0, help="other intermediates and headroom")
    args = parser.parse_args()
    if not args.root.is_dir() or args.reserve_mib < 0 or bool(args.png) != (args.frames is not None):
        parser.error("Expected existing root, nonnegative reserve, and --png together with --frames.")
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    deps = spec["dependencies"]
    if not isinstance(deps, list) or not deps or not all(isinstance(p, str) and p for p in deps):
        parser.error("Supply paths to actual external render dependencies.")
    hashes = {name: digest(args.spec.parent / name) for name in sorted(set(deps))}
    identity = json.dumps([hashes, spec.get("versions", {})], sort_keys=True).encode()
    report = {"run_dir": str(args.root / hashlib.sha256(identity).hexdigest()[:24]),
              "dependency_count": len(hashes)}
    if args.png:
        if args.frames < 1:
            parser.error("Expected positive frame count.")
        sizes = []
        for path in args.png:
            with path.open("rb") as stream:
                if stream.read(8) != bytes.fromhex("89504e470d0a1a0a"):
                    parser.error(f"Expected PNG sample: {path}")
            sizes.append(path.stat().st_size)
        required = max(sizes) * args.frames + args.reserve_mib * 1048576
        free = shutil.disk_usage(args.root).free
        report.update(sample_estimate_bytes=required, free_bytes=free, fits_estimate=free >= required)
    print(json.dumps(report, ensure_ascii=False))
    return 2 if report.get("fits_estimate") is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
