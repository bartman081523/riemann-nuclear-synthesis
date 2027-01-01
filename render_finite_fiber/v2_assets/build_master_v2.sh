#!/usr/bin/env bash
# Build the 9:30 4K60 10-bit master v2 from the six v2 act renders.
# 570.000 s exact: 6 acts, symmetric 0.4 s crossfades centred at 95/180/260/355/465 s.
set -euo pipefail
cd /run/media/julian/ML4/riemann/render_finite_fiber

ACTS=(v2_acts/finite_fiber_v2_act1_4k60_10bit.mp4
      v2_acts/finite_fiber_v2_act2_4k60_10bit.mp4
      v2_acts/finite_fiber_v2_act3_4k60_10bit.mp4
      v2_acts/finite_fiber_v2_act4_4k60_10bit.mp4
      v2_acts/finite_fiber_v2_act5_4k60_10bit.mp4
      v2_acts/finite_fiber_v2_act6_4k60_10bit.mp4)
AUDIO=v2_assets/the_finite_fiber_master_audio_570s_v2.wav
OUT=the_finite_fiber_9m30s_4k60_10bit_master_v2.mp4

for f in "${ACTS[@]}" "$AUDIO"; do
  [ -f "$f" ] || { echo "MISSING $f" >&2; exit 1; }
done

D=0.4
FC="[0:v]tpad=stop_mode=clone:stop_duration=${D},setpts=PTS-STARTPTS[v0]"
FC+=";[1:v]tpad=stop_mode=clone:stop_duration=${D},setpts=PTS-STARTPTS[v1]"
FC+=";[2:v]tpad=stop_mode=clone:stop_duration=${D},setpts=PTS-STARTPTS[v2]"
FC+=";[3:v]tpad=stop_mode=clone:stop_duration=${D},setpts=PTS-STARTPTS[v3]"
FC+=";[4:v]tpad=stop_mode=clone:stop_duration=${D},setpts=PTS-STARTPTS[v4]"
FC+=";[5:v]tpad=stop_mode=clone:stop_duration=${D},setpts=PTS-STARTPTS[v5]"

FC+=";[v0][v1]xfade=transition=fade:duration=${D}:offset=94.8[x1]"
FC+=";[x1][v2]xfade=transition=fade:duration=${D}:offset=179.8[x2]"
FC+=";[x2][v3]xfade=transition=fade:duration=${D}:offset=259.8[x3]"
FC+=";[x3][v4]xfade=transition=fade:duration=${D}:offset=354.8[x4]"
FC+=";[x4][v5]xfade=transition=fade:duration=${D}:offset=464.8[vout]"

ffmpeg -y -hide_banner -loglevel warning \
  -i "${ACTS[0]}" -i "${ACTS[1]}" -i "${ACTS[2]}" -i "${ACTS[3]}" -i "${ACTS[4]}" -i "${ACTS[5]}" \
  -i "$AUDIO" \
  -filter_complex "$FC" \
  -map "[vout]" -map 6:a:0 \
  -c:v hevc_nvenc -preset p2 -tune hq -rc vbr -b:v 10M -maxrate 20M -bufsize 22M \
  -pix_fmt p010le -profile:v main10 -r 60 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 384k -ar 48000 -ac 2 \
  -t 570.000 -movflags +faststart "$OUT"

echo "DONE $OUT"
ffprobe -v error -show_entries format=duration,size:stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,nb_frames,bit_rate,color_primaries,color_transfer,color_space,sample_rate,channels -of compact "$OUT"
