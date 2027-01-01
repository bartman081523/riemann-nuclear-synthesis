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


def enc_args(res: str) -> list[str]:
    if res == "1080":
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


def build_loop(clip: Path, audio: Path, out: Path, reps: int, xfade: float,
               start: float = 0.0, end: float | None = None, res: str = "1080"):
    """Loop [start,end] of clip `reps` times with xfade/acrossfade between copies."""
    w, h, fps = (1920, 1080, 30) if res == "1080" else (3840, 2160, 60)
    clip_dur = probe_dur(clip)
    segdur = (end if end is not None else clip_dur) - start
    inputs = []
    for _ in range(reps):
        inputs += ["-i", str(clip), "-i", str(audio)]
    fc = []
    for i in range(reps):
        vi, ai = 2 * i, 2 * i + 1
        rng_v = f"trim=start={start}:end={end},setpts=PTS-STARTPTS" if end else f"trim=start={start},setpts=PTS-STARTPTS"
        rng_a = f"atrim=start={start}:end={end},asetpts=PTS-STARTPTS" if end else f"atrim=start={start},asetpts=PTS-STARTPTS"
        fc.append(f"[{vi}:v]{rng_v},fps={fps},scale={w}:{h}:flags=lanczos,"
                  f"format=yuv420p10le,tpad=stop_mode=clone:stop_duration={xfade:.3f}[v{i}]")
        fc.append(f"[{ai}:a]{rng_a},aresample=48000,apad=pad_dur={xfade:.3f}[a{i}]")

    vprev, aprev = "[v0]", "[a0]"
    for k in range(1, reps):
        off = k * (segdur - xfade)
        fc.append(f"{vprev}[v{k}]xfade=transition=fade:duration={xfade}:offset={off:.4f}[vx{k}]")
        fc.append(f"{aprev}[a{k}]acrossfade=d={xfade}:c1=tri:c2=tri[ax{k}]")
        vprev, aprev = f"[vx{k}]", f"[ax{k}]"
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
    got = probe_dur(out)
    print(f"  {out.name}: {got:.2f}s (target {total:.2f}s), {out.stat().st_size / 1e6:.1f} MB")
    return {"file": str(out), "duration_s": got, "target_s": round(total, 3),
            "reps": reps, "xfade": xfade, "start": start, "end": end, "res": res}


def build_extended_waves(clip: Path, audio: Path, out: Path, wave_start: float = 6.25,
                         wave_end: float = 8.0, wave_reps: int = 10, xfade: float = 0.35):
    """Full fast Act 2 once, then its wave ending repeated `wave_reps` times."""
    full_d = probe_dur(clip)
    wave_d = wave_end - wave_start
    count = 1 + wave_reps
    inputs = []
    for _ in range(count):
        inputs += ["-i", str(clip), "-i", str(audio)]
    fc = []
    # branch 0: full clip
    fc.append(f"[0:v]trim=start=0:end={full_d:.3f},setpts=PTS-STARTPTS,fps=30,"
              f"scale=1920:1080:flags=lanczos,format=yuv420p10le,"
              f"tpad=stop_mode=clone:stop_duration={xfade:.3f}[v0]")
    fc.append(f"[1:a]atrim=start=0:end={full_d:.3f},asetpts=PTS-STARTPTS,aresample=48000,"
              f"apad=pad_dur={xfade:.3f}[a0]")
    vprev, aprev = "[v0]", "[a0]"
    cum = full_d
    for k in range(1, wave_reps + 1):
        vi, ai = 2 * k, 2 * k + 1
        fc.append(f"[{vi}:v]trim=start={wave_start:.3f}:end={wave_end:.3f},setpts=PTS-STARTPTS,fps=30,"
                  f"scale=1920:1080:flags=lanczos,format=yuv420p10le,"
                  f"tpad=stop_mode=clone:stop_duration={xfade:.3f}[v{k}]")
        fc.append(f"[{ai}:a]atrim=start={wave_start:.3f}:end={wave_end:.3f},asetpts=PTS-STARTPTS,"
                  f"aresample=48000,apad=pad_dur={xfade:.3f}[a{k}]")
        off = cum - xfade
        fc.append(f"{vprev}[v{k}]xfade=transition=fade:duration={xfade}:offset={off:.4f}[vx{k}]")
        fc.append(f"{aprev}[a{k}]acrossfade=d={xfade}:c1=tri:c2=tri[ax{k}]")
        vprev, aprev = f"[vx{k}]", f"[ax{k}]"
        cum = off + wave_d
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
