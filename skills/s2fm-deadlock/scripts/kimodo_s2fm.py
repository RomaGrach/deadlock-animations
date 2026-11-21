"""Prepare NVIDIA Kimodo ground-plane constraints and normalize SOMA BVH for S2FM."""
import argparse
import json
import math
from pathlib import Path

IDENTITY = [0.0, 0.0, 0.0, 1.0]


def vector(value, size, label):
    if (not isinstance(value, list) or len(value) != size
            or any(type(x) not in (float, int) or not math.isfinite(x) for x in value)):
        raise ValueError(f"Expected {size} finite numbers for {label}")
    return value


def route_constraints(route):
    """Source XY -> facing-relative Kimodo XZ. Start at canonical origin."""
    forward = vector(route["forward_xy"], 2, "forward_xy")
    length = math.hypot(*forward)
    if length <= 1e-8:
        raise ValueError("forward_xy must be nonzero")
    fx, fy = [x / length for x in forward]
    scale = vector([route["meters_per_unit"]], 1, "meters_per_unit")[0]
    if scale <= 0:
        raise ValueError("meters_per_unit must be positive")
    frame_count = route["frame_count"]
    if type(frame_count) is not int or not 2 <= frame_count <= 300:
        raise ValueError("Expected 2..300 frames for one SOMA prompt at 30 Hz")
    marks = route["waypoints"]
    frames = [mark["frame"] for mark in marks]
    if (len(frames) < 2 or any(type(frame) is not int for frame in frames) or frames[0] != 0
            or frames[-1] >= frame_count or any(a >= b for a, b in zip(frames, frames[1:]))):
        raise ValueError("Waypoints must start at 0 and increase within the clip")
    xy = [vector(mark["xy"], 2, "waypoint xy") for mark in marks]
    sx, sy = xy[0]
    xz = []
    for x, y in xy:
        dx, dy = (x - sx) * scale, (y - sy) * scale
        xz.append([dx * -fy + dy * fx, dx * fx + dy * fy])
    return [{"type": "root2d", "frame_indices": frames, "smooth_root_2d": xz}]


def measure_route(route, motion_npz):
    import numpy as np

    constraint = route_constraints(route)[0]
    with np.load(motion_npz, allow_pickle=False) as packet:
        root = packet["smooth_root_pos"]
    if (root.shape != (route["frame_count"], 3) or root.dtype.kind not in "fi"
            or not np.isfinite(root).all()):
        raise ValueError("Expected finite Kimodo smooth_root_pos [frame_count, 3]")
    rows = []
    for i, expected in zip(constraint["frame_indices"], constraint["smooth_root_2d"]):
        actual = [float(root[i, 0]), float(root[i, 2])]
        rows.append({"frame": i, "target_xz_m": expected, "output_xz_m": actual,
                     "error_m": math.dist(expected, actual)})
    return {"samples": rows, "max_error_m": max(x["error_m"] for x in rows)}


def normalize_soma(path, read_bvh):
    raw = read_bvh(path)
    joints = raw["bones"]
    if ([b["name"] for b in joints[:2]] != ["Root", "Hips"] or len(joints) != 78
            or joints[1]["parent"] != "Root" or any(joints[0]["position"])):
        raise ValueError("Expected Kimodo SOMA77 BVH with the Root wrapper")
    translated = [b["name"] for b in joints if any(c.endswith("position") for c in b["channels"])]
    if translated != ["Root", "Hips"] or set(joints[1]["channels"][:3]) != {
        "Xposition", "Yposition", "Zposition"
    }:
        raise ValueError("Unexpected SOMA position channels")
    if len(joints) * raw["frame_count"] > 300_000:
        raise ValueError("Motion exceeds the S2FM importer's sample limit")

    def meters(pos):
        return [value * 0.01 for value in pos]

    bones = [{"name": b["name"], "parent": b["parent"], "position": meters(b["position"]),
              "quaternion": IDENTITY} for b in joints]
    frames = []
    dt = raw["frame_time"]
    for i, row in enumerate(raw["frames"]):
        pos, rot = raw["parse_frame"](row)
        if math.hypot(*pos[0]) > 1e-6 or abs(rot[0][3]) < 1 - 1e-9:
            raise ValueError("Kimodo SOMA export must keep the Root wrapper at identity")
        # NVIDIA writes absolute local Hips translation. The generic reader adds OFFSET.
        pos[1] = [a - b for a, b in zip(pos[1], joints[1]["position"])]
        frames.append({"time": i * dt, "positions": [meters(p) for p in pos], "rotations": rot})
    return {"coordinate_system": "three_y_up", "forward_axis": "+Z", "units_per_meter": 1,
            "fps": 1 / dt, "bones": bones, "frames": frames,
            "source": {"format": "Kimodo SOMA77 standard T-pose BVH", "file": path.name,
                       "sha256": raw["sha256"], "first_motion_frame": 0}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("route", "check-route", "soma-bvh"):
        command = commands.add_parser(name)
        command.add_argument("input", type=Path)
        command.add_argument("output", type=Path)
        if name == "check-route":
            command.add_argument("--motion-npz", required=True, type=Path)
        if name == "soma-bvh":
            command.add_argument("--standard-tpose", action="store_true", required=True,
                                 help="confirm the BVH was exported with the named standard T-pose")
    args = parser.parse_args()
    if args.command == "route":
        data = route_constraints(json.loads(args.input.read_text(encoding="utf-8-sig")))
    elif args.command == "check-route":
        data = measure_route(json.loads(args.input.read_text(encoding="utf-8-sig")), args.motion_npz)
    else:
        from bvh_motion import read_bvh
        data = normalize_soma(args.input, read_bvh)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(data, output, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    main()
