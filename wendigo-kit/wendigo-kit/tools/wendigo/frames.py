#!/usr/bin/env python3
"""
Inspection helper for tuning animations (much faster than rendering full GIFs).

  python tools/wendigo/frames.py SWIPE_RIGHT --yaw -60 --frames 8 --out sheet.png
  python tools/wendigo/frames.py SCREAM --times 0,0.3,0.7,1.2,2.0 --yaw 20 --out scream.png
  python tools/wendigo/frames.py BITE --feet          # prints heel/toe height + position per frame (sliding / sinking)
  python tools/wendigo/frames.py RUN --with RUN_POSE  # layers a static pose under a cycle

ANIM is a key of gen.ANIMS (IDLE, WALK, RUN_POSE, RUN, BITE, SWIPE_RIGHT, SWIPE_LEFT, SCREAM).
"""
import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gen", HERE / "gen.py")
gen = importlib.util.module_from_spec(spec)
_argv = sys.argv
sys.argv = [str(HERE / "gen.py")]
spec.loader.exec_module(gen)
sys.argv = _argv

from zrender import part_matrices  # noqa: E402  (path set up by gen.py)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("anim")
    ap.add_argument("--with", dest="under", help="static pose animation layered under it (e.g. RUN_POSE)")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--times", help="comma-separated seconds (overrides --frames)")
    ap.add_argument("--yaw", type=float, default=30)
    ap.add_argument("--pitch", type=float, default=6)
    ap.add_argument("--out", default="frames.png")
    ap.add_argument("--feet", action="store_true", help="print foot contact instead of rendering")
    args = ap.parse_args()

    a = gen.ANIMS[args.anim]
    times = [float(t) for t in args.times.split(",")] if args.times else \
        [a.length * i / args.frames for i in range(args.frames)]

    def layers(t):
        lay = [(a, 1.0, t)]
        if args.under:
            lay.insert(0, (gen.ANIMS[args.under], 1.0, 0.0))
        return lay

    if args.feet:
        for t in times:
            pose = gen.pose_at(layers(t))
            pose = {k: {c: tuple(np.array(v) / (gen.K if c == "pos" else 1)) for c, v in d.items()} for k, d in pose.items()}
            m = part_matrices(gen.M.parts, pose)
            row = []
            for f in ("right_foot", "left_foot"):
                M, tr = m[f]
                heel = M @ np.array(gen.HEEL_LOCAL) + tr
                toe = M @ np.array(gen.TOE_LOCAL) + tr
                row.append(f"{f[0]} heel y{heel[1]:5.1f} z{heel[2]:5.1f} | toe y{toe[1]:5.1f} z{toe[2]:5.1f}")
            print(f"{t:.2f}  " + "   ".join(row) + "   (ground y=24, +y is down)")
        return

    sp, uv, tex, glow, _ = gen.build()
    w, h = 420, 480
    frames = [gen.zrender.render(sp, uv, tex, yaw=args.yaw, pitch=args.pitch, pose=gen.pose_at(layers(t)), glow=glow,
                                 scale=2.6, size=(w, h), center=(0.55, 0.93), ss=1) for t in times]
    cols = min(4, len(frames))
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows))
    for i, f in enumerate(frames):
        sheet.paste(f, ((i % cols) * w, (i // cols) * h))
    sheet.save(args.out)
    print(f"{args.out}: t = {', '.join(f'{t:.2f}' for t in times)}")


if __name__ == "__main__":
    main()
