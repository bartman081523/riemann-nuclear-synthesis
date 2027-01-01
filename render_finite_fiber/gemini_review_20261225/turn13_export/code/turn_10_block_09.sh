# Akt 1 (95 s) in 1080p30-Preview oder mit --4k --nvenc in 3840x2160p60:
python3 render_finite_fiber_proto.py --act 1 --full --4k --nvenc
python3 synth_finite_fiber_audio.py --act 1 --full --4k

ffmpeg -y \
  -i finite_fiber_act1_3840p60.mp4 \
  -i finite_fiber_act1_full.wav \
  -c:v copy -c:a aac -b:a 384k -shortest -movflags +faststart \
  finite_fiber_act1_4k60_final.mp4

# Akt 2 (85 s):
python3 render_finite_fiber_proto.py --act 2 --full --4k --nvenc
python3 synth_finite_fiber_audio.py --act 2 --full --4k

ffmpeg -y \
  -i finite_fiber_act2_3840p60.mp4 \
  -i finite_fiber_act2_full.wav \
  -c:v copy -c:a aac -b:a 384k -shortest -movflags +faststart \
  finite_fiber_act2_4k60_final.mp4
