#!/usr/bin/env bash
set -euo pipefail

# Render Act 6 (4K 60 fps 10-bit HEVC) and synthesise audio, then mux to MP4.
python3 render_finite_fiber_proto.py --act 6 --4k --nvenc \
  --json-fez pt_qpu_nonmarkovian_089_raw_fez.json \
  --json-kingston pt_qpu_nonmarkovian_089_raw_kingston.json

python3 synth_finite_fiber_audio.py --act 6 --4k \
  --json-fez pt_qpu_nonmarkovian_089_raw_fez.json \
  --json-kingston pt_qpu_nonmarkovian_089_raw_kingston.json

ffmpeg -y \
  -i finite_fiber_act6_3840p60.mp4 \
  -i finite_fiber_act6_2160p60.wav \
  -c:v copy -c:a aac -b:a 384k -shortest -movflags +faststart \
  finite_fiber_act6_4k60_final.mp4
