#!/usr/bin/env python3
"""Marks up a screenshot as evidence and saves a small JPG. macOS only (draws with AppKit through draw.swift).

  python3 tools/claude/evidence/annotate.py in.png out.jpg --status pass --caption "Settings opens centred" \
      --box 100,80,400,300,"Settings panel" --arrow 900,700,520,390 --hide 10,10,200,40

Coordinates are pixels of the input image from its top left. Marks are numbered in the order given.
--hide paints a solid block over names, emails or keys: nothing underneath can be recovered.
"""
import argparse
import json
import pathlib
import subprocess
import sys


class Mark(argparse.Action):
    """Keeps boxes and arrows in one list, so the numbers follow the command line order."""

    def __call__(self, parser, namespace, value, option_string=None):
        parts = value.split(",", 4)
        try:
            numbers = [float(p) for p in parts[:4]]
        except ValueError:
            numbers = []
        if len(numbers) != 4:
            parser.error(f"{option_string} needs four numbers, got: {value}")
        kind = option_string.lstrip("-")
        if kind != "arrow" and (numbers[2] <= 0 or numbers[3] <= 0):
            parser.error(f"{option_string} needs a width and height above 0")
        label = parts[4].strip() if len(parts) == 5 else ""
        namespace.marks = (namespace.marks or []) + [{"kind": kind, "at": numbers, "label": label}]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--caption", default="", help="what the picture proves, one line")
    parser.add_argument("--status", choices=["pass", "fail", "judge"], help="judge = for the owner to judge")
    parser.add_argument("--box", action=Mark, dest="marks", metavar="X,Y,W,H[,LABEL]")
    parser.add_argument("--arrow", action=Mark, dest="marks", metavar="X1,Y1,X2,Y2[,LABEL]", help="points at X2,Y2")
    parser.add_argument("--hide", action=Mark, dest="marks", metavar="X,Y,W,H")
    parser.add_argument("--max-width", type=int, default=1280)
    args = parser.parse_args()

    if not args.source.is_file():
        parser.error(f"no such picture: {args.source}")
    if args.output.suffix.lower() not in (".jpg", ".jpeg"):
        parser.error("the output must be a .jpg")
    if args.output.resolve() == args.source.resolve():
        parser.error("the output would overwrite the original")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    spec = {
        "source": str(args.source.resolve()), "output": str(args.output.resolve()),
        "caption": args.caption, "status": args.status or "",
        "marks": args.marks or [], "maxWidth": args.max_width,
    }
    draw = pathlib.Path(__file__).with_name("draw.swift")
    sys.exit(subprocess.run(["swift", str(draw)], input=json.dumps(spec), text=True).returncode)


if __name__ == "__main__":
    main()
