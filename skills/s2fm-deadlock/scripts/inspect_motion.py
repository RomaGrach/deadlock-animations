"""Extract an annotated strip of source frames for visual motion review."""
import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start-frame", type=int, required=True)
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--crop", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    if args.start_frame < 0 or args.step < 1 or not 1 <= args.count <= 32:
        parser.error("Use start-frame >= 0, step >= 1 and count between 1 and 32.")
    if args.output.suffix.lower() != ".png" or args.output.exists():
        parser.error("Choose a new PNG output path.")
    first = args.start_frame
    select = f"select='gte(n,{first})*not(mod(n-{first},{args.step}))'"
    cols = min(args.count, 4)
    sheet = Image.new("RGB", (cols * 360, ((args.count + cols - 1) // cols) * 294))
    labels = ImageDraw.Draw(sheet)
    with tempfile.TemporaryDirectory() as temp:
        frames = Path(temp)
        subprocess.run([args.ffmpeg, "-v", "error", "-nostdin", "-i", str(args.video),
                        "-map", "0:v:0", "-vf", select, "-fps_mode", "vfr",
                        "-frames:v", str(args.count), str(frames / "%03d.png")], check=True)
        images = sorted(frames.glob("*.png"))
        if len(images) != args.count:
            parser.error(f"Requested {args.count} frames but the video supplied {len(images)}.")
        for index, frame in enumerate(images):
            with Image.open(frame) as source:
                view = source.convert("RGB")
            if args.crop:
                x, y, w, h = args.crop
                if min(x, y) < 0 or min(w, h) < 1 or x+w > view.width or y+h > view.height:
                    parser.error(f"Crop falls outside {view.width}x{view.height}.")
                view = view.crop((x, y, x+w, y+h))
            tile = ImageOps.contain(view, (360, 268))
            left, top = index % cols * 360, index // cols * 294
            sheet.paste(tile, (left + (360-tile.width)//2, top))
            labels.text((left+6, top+273), f"frame {first + index*args.step}", fill="white")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as result:
        sheet.save(result, "PNG")


if __name__ == "__main__":
    main()
