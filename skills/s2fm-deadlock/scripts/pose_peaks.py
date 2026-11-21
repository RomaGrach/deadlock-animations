"""Rank frame-to-frame bone motion in a short raw-time interval of a text DMX."""
import argparse
import json
import math
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dmx", type=Path)
    parser.add_argument("model")
    parser.add_argument("bones", nargs="+")
    parser.add_argument("--raw-start", required=True, type=float)
    parser.add_argument("--fps", required=True, type=float)
    parser.add_argument("--frames", required=True, type=int)
    parser.add_argument("--bridge", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.raw_start) or not 0 < args.fps <= 240 or not 2 <= args.frames <= 10000:
        parser.error("Invalid sample interval.")
    sys.path.insert(0, str(args.bridge))
    from skeleton_pose import SkeletonScene, qnorm
    rig = SkeletonScene(args.dmx.read_text(encoding="utf-8-sig"), args.model)
    for bone in args.bones:
        previous = None
        samples = []
        for index in range(args.frames):
            t = args.raw_start + index / args.fps
            position, _ = rig.sample_world(bone, t)
            orientation = qnorm(rig.sample_local(bone, t)[1])
            if previous:
                p, q = previous
                dot = min(1, abs(sum(x*y for x,y in zip(q, orientation))))
                samples.append({"raw_time": round(t, 6), "world_travel": round(math.dist(p, position), 5),
                                "local_degrees": round(math.degrees(2*math.acos(dot)), 5)})
            previous = position, orientation
        print(json.dumps({"bone": bone, "peak_world_step": max(samples, key=lambda s:s["world_travel"]),
                          "peak_local_turn": max(samples, key=lambda s:s["local_degrees"])}))


if __name__ == "__main__":
    main()
