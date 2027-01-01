  # Framebuffer (RGBA8 oder RGB48LE für 10-Bit) direkt an ffmpeg pipen:
  ffmpeg -y \
    -f rawvideo -pix_fmt rgb48le -s 3840x2160 -r 60 -i pipe:0 \
    -i soundtrack_48k_32f.wav \
    -c:v libx265 -preset slow -crf 15 -pix_fmt yuv420p10le \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
    -c:a aac -b:a 384k -movflags +faststart \
    the_finite_fiber_4k60_master.mp4
