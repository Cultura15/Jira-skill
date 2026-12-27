#!/usr/bin/env python3
"""Puts matching before_*.png and after_*.png screenshots side by side. Needs Pillow; works on Windows and macOS.

  python tools/claude/evidence/compare.py docs/optimization/bench --before "14,904 triangles" --after "3,631 triangles"

Writes compare_<view>.jpg next to the screenshots and prints how much each view changed.
"""
import argparse
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFont

WIDTH = 960
BAR = 56


def panel(path, label):
    shot = Image.open(path).convert("RGB")
    shot = shot.resize((WIDTH, round(shot.height * WIDTH / shot.width)), Image.LANCZOS)
    out = Image.new("RGB", (WIDTH, shot.height + BAR), (24, 20, 48))
    out.paste(shot, (0, BAR))
    ImageDraw.Draw(out).text((18, 12), label, font=ImageFont.load_default(26), fill="white")
    return out


def changed(before, after):
    a, b = (Image.open(p).convert("RGB") for p in (before, after))
    counts = ImageChops.difference(a, b).convert("L").histogram()
    return 100 * sum(counts[25:]) / sum(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=pathlib.Path)
    parser.add_argument("--before", default="", help="text after 'Before'")
    parser.add_argument("--after", default="", help="text after 'After'")
    args = parser.parse_args()

    for before in sorted(args.folder.glob("*before*.png")):
        after = before.with_name(before.name.replace("before", "after"))
        if not after.exists():
            print(f"skipped {before.name}: no {after.name}")
            continue
        left = panel(before, f"Before  {args.before}")
        right = panel(after, f"After  {args.after}")
        sheet = Image.new("RGB", (WIDTH * 2 + 8, left.height), "white")
        sheet.paste(left, (0, 0))
        sheet.paste(right, (WIDTH + 8, 0))
        view = before.stem.replace("before", "").strip("_")
        sheet.save(args.folder / f"compare_{view}.jpg", quality=88)
        print(f"{view}: {changed(before, after):.1f}% of pixels visibly different")


if __name__ == "__main__":
    main()
