"""Inspect planned camera framing against saved S2FM bone and world points (CPU only)."""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path



def project(local, fov, width, height):
    depth, left, up = local
    if depth <= 0:
        return None
    half_width = depth * math.tan(math.radians(fov / 2))
    half_height = half_width * height / width
    return [-left / half_width, up / half_height]


def audit(text, spec, sk, dm):
    width, height = spec["size"]
    margin = spec.get("margin_fraction", 0.05)
    times, fovs = spec["raw_times"], spec["horizontal_fov"]
    if type(fovs) in (int, float):
        fovs = [fovs] * len(times)
    if (type(width) is not int or type(height) is not int or min(width, height) < 1
            or not 0 <= margin < 0.5 or not 1 <= len(times) <= 500
            or len(fovs) != len(times) or any(not 0 < fov < 180 for fov in fovs)
            or any(not math.isfinite(t) or abs(t) > 86400 for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("Invalid projection, FOV or raw times")
    targets = spec["targets"]
    if not 1 <= len(targets) <= 40:
        raise ValueError("Expected 1..40 framed targets")
    rigs = {}
    for model in dict.fromkeys([spec["rig"], *(x["model"] for x in targets if "model" in x)]):
        rigs[model] = sk.SkeletonScene(text, model)
    camera = dm.attr(dm.one(text, "DmeCamera", spec["camera"])[2], "id")
    scene = rigs[spec["rig"]]
    target_ids = [camera]
    for item in targets:
        if "model" in item:
            target_ids.append(rigs[item["model"]].resolve_bone(item["bone"]))
        elif len(item["point"]) != 3 or any(not math.isfinite(x) for x in item["point"]):
            raise ValueError("Expected a finite XYZ world point")
    scene.validate_compatible_timeframes(target_ids)
    safe = 1 - 2 * margin
    camera_samples = []
    for t, fov in zip(times, fovs):
        p, q = scene.sample_dag_world(camera, t)
        camera_samples.append((t, fov, p, sk.qinv(q)))
    stats = []
    for item in targets:
        stat = {"target": item.get("label", item.get("bone", item.get("point"))),
                "behind": 0, "outside": 0, "inside_margin_band": 0, "first_by_reason": {}}
        for t, fov, camera_position, inverse in camera_samples:
            p = rigs[item["model"]].sample_world(item["bone"], t)[0] if "model" in item else item["point"]
            local = sk.qrotate(inverse, sk.vsub(p, camera_position))
            xy = project(local, fov, width, height)
            extent = max(map(abs, xy)) if xy is not None else None
            if extent is None:
                reason = "behind"
            elif extent > 1:
                reason = "outside"
            elif extent > safe:
                reason = "inside_margin_band"
            else:
                continue
            stat[reason] += 1
            stat["first_by_reason"].setdefault(reason, {"raw_time": t, "xy": xy, "depth": local[0]})
        stats.append(stat)
    return {"camera_id": camera, "samples_per_target": len(times), "size": [width, height],
            "fov": "explicit horizontal FOV supplied by caller",
            "scope": "saved transforms; point framing only", "targets": stats}


def read_dmx(path, converter):
    with path.open("rb") as source:
        header = source.read(128)
    if b"dmx encoding keyvalues2" in header:
        return path.read_text(encoding="utf-8-sig")
    if b"dmx encoding binary" not in header:
        raise ValueError("Expected a Source 2 text or binary DMX")
    if converter is None:
        raise ValueError("Pass --converter for a binary DMX")
    with tempfile.TemporaryDirectory(prefix="sfm_cam_") as temp:
        staged = Path(temp) / "source.dmx"
        out = Path(temp) / "scene.dmx"
        shutil.copyfile(path, staged)
        subprocess.run([str(converter), "-i", str(staged), "-o", str(out), "-oe", "keyvalues2"],
                       timeout=60, capture_output=True, check=True)
        return out.read_text(encoding="utf-8-sig")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dmx", type=Path, help="text or binary DMX")
    parser.add_argument("spec", type=Path, help="camera, rig, size, raw_times, horizontal_fov, targets")
    parser.add_argument("--bridge", type=Path, required=True)
    parser.add_argument("--converter", type=Path, help="Valve dmxconvert.exe for a binary session")
    args = parser.parse_args()
    sys.path.insert(0, str(args.bridge))
    import skeleton_pose as sk
    import scene_authoring as dm
    text = read_dmx(args.dmx, args.converter)
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    print(json.dumps(audit(text, spec, sk, dm), ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
