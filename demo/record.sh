#!/bin/bash
# Record demo.html (1280x720) via Xvfb + Chromium kiosk + ffmpeg x11grab.
# Run from the demo dir. Output: /tmp/demo-raw.mp4 (~130s, covers load +
# 2s lead + ~120s animation + margin). v2 timeline TOTAL ~120s.
set -u
DEMO_DIR="$(cd "$(dirname "$0")" && pwd)"
pkill -f "Xvfb :99" 2>/dev/null; sleep 1
Xvfb :99 -screen 0 1280x720x24 > /tmp/xvfb-demo.log 2>&1 &
sleep 2
DISPLAY=:99 ~/.local/bin/chromium --no-sandbox --disable-gpu --disable-dev-shm-usage \
  --no-first-run --window-size=1280,720 --kiosk "file://${DEMO_DIR}/demo.html" \
  > /tmp/chromium-demo.log 2>&1 &
sleep 2
ffmpeg -y -v error -f x11grab -draw_mouse 0 -video_size 1280x720 -framerate 30 \
  -i :99.0 -t 130 /tmp/demo-raw.mp4
echo "recorded:"; ffprobe -v error -show_entries format=duration,size \
  -of default=noprint_wrappers=1 /tmp/demo-raw.mp4
pkill -f "Xvfb :99" 2>/dev/null; pkill -f "demo.html" 2>/dev/null
