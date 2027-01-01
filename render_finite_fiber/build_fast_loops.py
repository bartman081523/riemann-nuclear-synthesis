#!/usr/bin/env python3
"""
build_fast_loops.py — Create seamless loops of the fast 8 s / 12 s explainer clips.

Outputs in render_finite_fiber/loops/:
  * fast_act1_loop_1080p30.mp4                  (8 s x3, 1080p30 HEVC Main10)
  * fast_act2_loop_1080p30.mp4                  (8 s x3, 1080p30 HEVC Main10)
  * fast_act2_waves_extended_loop_1080p30.mp4   (full 8 s + 10x wave ending 6.25-8.0 s)
  * fast_act3_loop_4k60.mp4 .. act6             (12 s x3, 4K60 HEVC Main10)

Each loop crossfades the tail of every repetition into the head of the next
(xfade + acrossfade), so the result loops visually and audibly without cuts.
All input clips are the previously verified fast renders; only editorial looping
and re-encoding are applied.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "loops"
XFADE = 0.4


def run(cmd, **kw):
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    try:
        return subprocess.run(cmd, check=True, **kw)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(f"CMD FAILED: {' '.join(map(str, cmd))}\n")
        if exc.stderr:
            sys.stderr.write(exc.stderr.decode(errors="replace") + "\n")
        raise


def probe_dur(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", str(path)]).stdout.decode().strip()
    return float(out)


def validate_stream_durations(path: Path, expected: float, fps: int) -> None:
    raw = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
               "-of", "json", str(path)]).stdout
    streams = {s["codec_type"]: float(s["duration"]) for s in json.loads(raw)["streams"]
               if s["codec_type"] in ("audio", "video") and s.get("duration") not in (None, "N/A")}
    if set(streams) != {"video", "audio"} or any(abs(d - expected) > max(2/fps, .05) for d in streams.values()):
        raise RuntimeError(f"loop stream duration mismatch: {streams!r}, expected {expected:.3f}")


def enc_args(res: str) -> list[str]:
    encoder = os.environ.get("FINITE_FIBER_ENCODER", "hevc_nvenc")
    if encoder == "libx265":
        return ["-c:v", "libx265", "-preset", "fast", "-crf", "20",
                "-pix_fmt", "yuv420p10le", "-profile:v", "main10",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    if encoder != "hevc_nvenc":
        raise ValueError(f"unsupported encoder {encoder}")
    if res in ("1080", "qa"):
        return [
            "-c:v", "hevc_nvenc", "-preset", "p5", "-tune", "hq",
            "-rc", "vbr", "-b:v", "6M", "-maxrate", "12M", "-bufsize", "14M",
            "-pix_fmt", "yuv420p10le", "-profile:v", "main10",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        ]
    return [
        "-c:v", "hevc_nvenc", "-preset", "p5", "-tune", "hq",
        "-rc", "vbr", "-b:v", "18M", "-maxrate", "30M", "-bufsize", "36M",
        "-pix_fmt", "yuv420p10le", "-profile:v", "main10",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
    ]


def _aligned_audio_mix(fc, durations, xfade):
    """Mix sample-offset crossfades instead of chaining acrossfade timestamps.

    Chained acrossfade can truncate audio on FFmpeg 7.1 even while video
    and container durations appear correct. Sample offsets match video edits.
    """
    offset = 0.0
    labels = []
    for i, duration in enumerate(durations):
        effects = ["asetpts=N/SR/TB"]
        if i:
            effects.append(f"afade=t=in:st=0:d={xfade:.6f}:curve=tri")
        if i + 1 < len(durations):
            effects.append(f"afade=t=out:st={duration-xfade:.6f}:d={xfade:.6f}:curve=tri")
        effects.append(f"adelay={round(offset * 48000)}S:all=1")
        label = f"[am{i}]"
        fc.append(f"[a{i}]" + ",".join(effects) + label)
        labels.append(label)
        offset += duration - xfade
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:duration=longest:normalize=0[amix]")
    return "[amix]"


def build_loop(clip: Path, audio: Path, out: Path, reps: int, xfade: float,
               start: float = 0.0, end: float | None = None, res: str = "1080"):
    """Loop [start,end] of clip `reps` times with xfade/acrossfade between copies."""
    w, h, fps = {"qa": (640, 360, 30), "1080": (1920, 1080, 30),
                 "4k": (3840, 2160, 60)}[res]
    clip_dur = probe_dur(clip)
    segdur = (end if end is not None else clip_dur) - start
    if reps < 1 or xfade <= 0 or start < 0 or segdur <= xfade or start + segdur > clip_dur + 0.001:
        raise ValueError("invalid loop interval, repetition count or crossfade")
    inputs = []
    for _ in range(reps):
        inputs += ["-i", str(clip), "-i", str(audio)]
    fc = []
    for i in range(reps):
        vi, ai = 2 * i, 2 * i + 1
        rng_v = f"trim=start={start}:end={end},setpts=PTS-STARTPTS" if end else f"trim=start={start},setpts=PTS-STARTPTS"
        rng_a = f"atrim=start={start}:end={end},asetpts=PTS-STARTPTS" if end else f"atrim=start={start},asetpts=PTS-STARTPTS"
        fc.append(f"[{vi}:v]{rng_v},fps={fps},scale={w}:{h}:flags=lanczos,"
                  f"format=yuv420p10le,settb=AVTB[v{i}]")
        fc.append(f"[{ai}:a]{rng_a},aresample=48000,apad=whole_dur={segdur:.6f},atrim=duration={segdur:.6f}[a{i}]")

    vprev, aprev = "[v0]", "[a0]"
    for k in range(1, reps):
        off = k * (segdur - xfade)
        fc.append(f"{vprev}[v{k}]xfade=transition=fade:duration={xfade}:offset={off:.4f}[vx{k}]")
        vprev = f"[vx{k}]"
    aprev = _aligned_audio_mix(fc, [segdur] * reps, xfade)
    total = reps * segdur - (reps - 1) * xfade
    fc.append(f"{vprev}fade=t=in:st=0:d=0.12,fade=t=out:st={total - 0.12:.3f}:d=0.12[vf]")
    fc.append(f"{aprev}atrim=duration={total:.3f},afade=t=in:st=0:d=0.05,afade=t=out:st={total - 0.05:.3f}:d=0.05[af]")

    out.parent.mkdir(parents=True, exist_ok=True)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(fc),
        "-map", "[vf]", "-map", "[af]",
        *enc_args(res),
        "-r", str(fps),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{total:.3f}", "-movflags", "+faststart", str(out),
    ])
    validate_stream_durations(out, total, fps)
    got = probe_dur(out)
    print(f"  {out.name}: {got:.2f}s (target {total:.2f}s), {out.stat().st_size / 1e6:.1f} MB")
    return {"file": str(out), "duration_s": got, "target_s": round(total, 3),
            "reps": reps, "xfade": xfade, "start": start, "end": end, "res": res}


def build_extended_waves(clip: Path, audio: Path, out: Path, wave_start: float = 6.25,
                         wave_end: float = 8.0, wave_reps: int = 10, xfade: float = 0.35):
    """Full fast Act 2 once, then its wave ending repeated `wave_reps` times."""
    full_d = probe_dur(clip)
    wave_d = wave_end - wave_start
    if wave_reps < 1 or xfade <= 0 or wave_start < 0 or wave_d <= xfade or wave_end > full_d + 0.001:
        raise ValueError("invalid wave interval, repetition count or crossfade")
    count = 1 + wave_reps
    inputs = []
    for _ in range(count):
        inputs += ["-i", str(clip), "-i", str(audio)]
    fc = []
    # branch 0: full clip
    fc.append(f"[0:v]trim=start=0:end={full_d:.3f},setpts=PTS-STARTPTS,fps=30,"
              f"scale=1920:1080:flags=lanczos,format=yuv420p10le,"
              f"settb=AVTB[v0]")
    fc.append(f"[1:a]atrim=start=0:end={full_d:.3f},asetpts=PTS-STARTPTS,aresample=48000,"
              f"apad=whole_dur={full_d:.6f},atrim=duration={full_d:.6f}[a0]")
    vprev, aprev = "[v0]", "[a0]"
    cum = full_d
    for k in range(1, wave_reps + 1):
        vi, ai = 2 * k, 2 * k + 1
        fc.append(f"[{vi}:v]trim=start={wave_start:.3f}:end={wave_end:.3f},setpts=PTS-STARTPTS,fps=30,"
                  f"scale=1920:1080:flags=lanczos,format=yuv420p10le,"
                  f"settb=AVTB[v{k}]")
        fc.append(f"[{ai}:a]atrim=start={wave_start:.3f}:end={wave_end:.3f},asetpts=PTS-STARTPTS,"
                  f"aresample=48000,apad=whole_dur={wave_d:.6f},atrim=duration={wave_d:.6f}[a{k}]")
        off = cum - xfade
        fc.append(f"{vprev}[v{k}]xfade=transition=fade:duration={xfade}:offset={off:.4f}[vx{k}]")
        vprev = f"[vx{k}]"
        cum = off + wave_d
    aprev = _aligned_audio_mix(fc, [full_d] + [wave_d] * wave_reps, xfade)
    total = cum
    fc.append(f"{vprev}fade=t=in:st=0:d=0.12,fade=t=out:st={total - 0.15:.3f}:d=0.15[vf]")
    fc.append(f"{aprev}atrim=duration={total:.3f},afade=t=in:st=0:d=0.05,afade=t=out:st={total - 0.05:.3f}:d=0.05[af]")
    out.parent.mkdir(parents=True, exist_ok=True)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(fc),
        "-map", "[vf]", "-map", "[af]",
        *enc_args("1080"),
        "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{total:.3f}", "-movflags", "+faststart", str(out),
    ])
    validate_stream_durations(out, total, 30)
    got = probe_dur(out)
    print(f"  {out.name}: {got:.2f}s (target {total:.2f}s), {out.stat().st_size / 1e6:.1f} MB")
    return {"file": str(out), "duration_s": got, "target_s": round(total, 3),
            "full_clip": full_d, "wave_start": wave_start, "wave_end": wave_end,
            "wave_reps": wave_reps, "xfade": xfade, "res": "1080"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"loops": []}

    print("Loop Act 1 (fast, 1080p30 x3):")
    manifest["loops"].append(build_loop(
        BASE / "finite_fiber_act1_1080p30_final.mp4",
        BASE / "finite_fiber_act1_1080p30.wav",
        OUT / "fast_act1_loop_1080p30.mp4", reps=3, xfade=XFADE, res="1080"))
    print("Loop Act 2 (fast, 1080p30 x3):")
    manifest["loops"].append(build_loop(
        BASE / "finite_fiber_act2_1080p30_final.mp4",
        BASE / "finite_fiber_act2_1080p30.wav",
        OUT / "fast_act2_loop_1080p30.mp4", reps=3, xfade=XFADE, res="1080"))
    print("Loop Act 2 extended wave ending (fast, 1080p30):")
    manifest["loops"].append(build_extended_waves(
        BASE / "finite_fiber_act2_1080p30_final.mp4",
        BASE / "finite_fiber_act2_1080p30.wav",
        OUT / "fast_act2_waves_extended_loop_1080p30.mp4",
        wave_start=6.25, wave_end=8.0, wave_reps=10, xfade=0.35))

    for n in (3, 4, 5, 6):
        print(f"Loop Act {n} (fast, 4K60 x3):")
        manifest["loops"].append(build_loop(
            BASE / f"finite_fiber_act{n}_4k60_final.mp4",
            BASE / f"finite_fiber_act{n}_2160p60.wav",
            OUT / f"fast_act{n}_loop_4k60.mp4", reps=3, xfade=0.5, res="4k"))

    (OUT / "loops_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("\nDONE:", len(manifest["loops"]), "loop files in", OUT)


if __name__ == "__main__":
    main()
