#!/bin/bash
# Mux the recorded raw video with narration-full.wav into the final demo mp4.
# The cut is found by align_cut.py (first lit frame in the raw minus
# 2.25s), so the video starts exactly 2s before scene 1 fades in —
# a fixed -ss cut misaligns because the record offset varies per run.
# Total length = TOTAL + LEAD (the -t MUST be an output option after
# both inputs — as an input option it was silently ignored, leaving a
# 16s black tail in v3).
# Output: demo/airdrop-verdict-demo.mp4 (1280x720, faststart, <16 MB).
set -eu
DEMO_DIR="$(cd "$(dirname "$0")" && pwd)"
TOTAL=$(python3 -c "import json;print(json.load(open('$DEMO_DIR/timeline.json'))['total'])")
LEAD=$(python3 -c "import json;print(json.load(open('$DEMO_DIR/timeline.json'))['lead'])")
DUR=$(python3 -c "print(int($TOTAL + $LEAD))")
CUT=$(python3 "$DEMO_DIR/align_cut.py" /tmp/demo-raw.mp4)
echo "cut=${CUT}s dur=${DUR}s"
ffmpeg -y -v error -ss "$CUT" -i /tmp/demo-raw.mp4 -i "$DEMO_DIR/narration-full.wav" \
  -t "$DUR" \
  -map 0:v -map 1:a -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p \
  -c:a aac -b:a 128k -movflags +faststart "$DEMO_DIR/airdrop-verdict-demo.mp4"
echo "final:"; ffprobe -v error -show_entries format=duration,size \
  -show_entries stream=codec_type,codec_name,width,height \
  -of default=noprint_wrappers=1 "$DEMO_DIR/airdrop-verdict-demo.mp4"
python3 -c "
data = open('$DEMO_DIR/airdrop-verdict-demo.mp4','rb').read(200000)
moov = data.find(b'moov'); mdat = data.find(b'mdat')
print('moov at', moov, 'mdat at', mdat, '-> faststart OK' if 0 < moov < mdat else '-> NOT faststart')
"
