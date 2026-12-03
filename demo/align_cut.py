#!/usr/bin/env python3
"""Find the cut point for the raw demo recording so the final video
starts exactly 2s before scene 1 fades in.

Why: record.sh launches Chromium, sleeps 2s, then starts ffmpeg. The
page's CSS clock starts when the page loads, which races the fixed
sleep — the offset varies ~0-3s between runs, so a fixed -ss cut
misaligns the video vs the narration. Instead, detect the first lit
frame in the raw (the dark page bg #0b0e14 has ~0 lit pixels; scene 1
has ~430) and cut 2.25s before it (0.25s fade-in ramp + 2s lead-in).

Usage: python3 align_cut.py /tmp/demo-raw.mp4  -> prints cut seconds.
"""
import subprocess, sys, os, glob, shutil
from PIL import Image

RAW = sys.argv[1] if len(sys.argv) > 1 else "/tmp/demo-raw.mp4"
TMP = "/tmp/align_thumbs"
shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(TMP, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", RAW,
                "-vf", "fps=2,scale=64:36", f"{TMP}/t%04d.jpg"], check=True)
first = None
for f in sorted(glob.glob(f"{TMP}/t*.jpg")):
    n = int(os.path.basename(f)[1:5])
    im = Image.open(f).convert("L")
    px = list(im.getdata())
    lit = sum(1 for p in px if p > 40)
    if lit > 150:
        first = (n - 1) * 0.5
        break
if first is None:
    print("0.0")  # fallback: no cut
    sys.exit(0)
cut = max(0.0, first - 2.25)
print(f"{cut:.2f}")
