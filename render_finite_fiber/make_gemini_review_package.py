#!/usr/bin/env python3
"""Create review screenshots (contact sheets) and short clips for Gemini review."""
from __future__ import annotations
import subprocess
from pathlib import Path

BASE = Path("/run/media/julian/ML4/riemann/render_finite_fiber")
OUT = BASE / "gemini_review_20261225"
OUT.mkdir(parents=True, exist_ok=True)
TMP = OUT / "_tmp"
TMP.mkdir(exist_ok=True)

MASTER = BASE / "the_finite_fiber_9m30s_4k60_10bit_master_v2.mp4"
EXPLAINER = BASE / "explainer/the_finite_fiber_manim_explainer_en.mp4"
MANIM = BASE / "manim_renders"
LOOPS = BASE / "loops"


def run(cmd, **kw):
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    return subprocess.run(cmd, check=True, **kw)


def grab(src: Path, t: float, out: Path, w: int = 960):
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}",
         "-i", str(src), "-frames:v", "1", "-vf", f"scale={w}:-1", str(out)])


def sheet(images: list[Path], out: Path, cols: int = 3, cell_w: int = 0):
    # Use ffmpeg hstack/vstack; images must have same size
    n = len(images)
    rows = (n + cols - 1) // cols
    # pad list to rows*cols
    imgs = list(images) + [images[-1]] * (rows * cols - n)
    inputs = []
    for im in imgs:
        inputs += ["-i", str(im)]
    fc = []
    # each row hstack cols
    for r in range(rows):
        idxs = [r * cols + c for c in range(cols)]
        fc.append("".join(f"[{i}:v]" for i in idxs) + f"hstack={cols}[r{r}]")
    fc.append("".join(f"[r{r}]" for r in range(rows)) + f"vstack={rows}[out]")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
         "-filter_complex", ";".join(fc), "-map", "[out]", str(out)])


# --- 1. Screenshots of the 6 Manim scenes (2x2 per act) ---
manim_files = [
    ("01_manim_act1_multiplicity", "Act1MultiplicityBarrier.mp4", [1.5, 5.5, 10.0, 18.5]),
    ("02_manim_act2_adelic_bridge", "Act2AdelicBridge.mp4", [2.0, 8.0, 14.0, 21.5]),
    ("03_manim_act3_rank2_collapse", "Act3Rank2Collapse.mp4", [1.5, 5.0, 9.0, 13.5]),
    ("04_manim_act4_quantum_walk", "Act4QuantumWalkAndGalois.mp4", [2.0, 7.0, 12.0, 15.0]),
    ("05_manim_act5_deligne_wigner_gue", "Act5DeligneWignerGUE.mp4", [1.0, 4.5, 8.0, 10.0]),
    ("06_manim_act6_nonmarkovian", "Act6NonMarkovianHorizon.mp4", [1.0, 4.5, 8.0, 10.0]),
]
for name, fname, times in manim_files:
    imgs = []
    for i, t in enumerate(times):
        p = TMP / f"{name}_{i}.png"
        grab(MANIM / fname, t, p, w=960)
        imgs.append(p)
    sheet(imgs, OUT / f"{name}.png", cols=2)
    print("sheet", name)

# --- 2. Screenshots of the explainer video (key moments) ---
expl_times = [12, 46.5, 85, 125, 175, 205, 235, 253, 255]
imgs = []
for i, t in enumerate(expl_times):
    p = TMP / f"expl_{i}.png"
    grab(EXPLAINER, t, p, w=960)
    imgs.append(p)
sheet(imgs, OUT / "07_explainer_key_moments.png", cols=3)
print("sheet explainer")

# --- 3. Screenshots of Master v2: key moments per act + transitions ---
master_times = [3, 30, 65, 92, 96, 110, 125, 150, 179, 184, 220, 258, 265, 310, 352,
                360, 400, 440, 462, 470, 500, 540, 566]
imgs = []
for i, t in enumerate(master_times):
    p = TMP / f"m_{i}.png"
    grab(MASTER, t, p, w=960)
    imgs.append(p)
sheet(imgs[:12], OUT / "08_master_v2_acts1-3.png", cols=3)
sheet(imgs[12:], OUT / "09_master_v2_acts4-6.png", cols=3)
print("sheet master")

# --- 4. Short clips (1080p30 H.264) for motion/transition review ---
def clip(src: Path, start: float, dur: float, out: Path, fast_4k: bool = True):
    vf = "scale=1920:1080:flags=lanczos,fps=30,format=yuv420p"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{start:.2f}",
           "-t", f"{dur:.2f}", "-i", str(src), "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    run(cmd)
    print("clip", out.name)

# Master v2 clips
clip(MASTER, 88.0, 14.0, OUT / "clip_master_act1to2_transition_88-102s.mp4")   # 1:28-1:42
clip(MASTER, 108.0, 20.0, OUT / "clip_master_act2_adelic_bridge_108-128s.mp4") # 1:48-2:08
clip(MASTER, 125.0, 18.0, OUT / "clip_master_act2_waves_125-143s.mp4")         # 2:05-2:23
clip(MASTER, 253.0, 14.0, OUT / "clip_master_act2to3_transition_253-267s.mp4") # 4:13-4:27
clip(MASTER, 258.0, 18.0, OUT / "clip_master_act3_rank2_collapse_258-276s.mp4")# 4:18-4:36
clip(MASTER, 458.0, 14.0, OUT / "clip_master_act5to6_transition_458-472s.mp4") # 7:38-7:52

# Explainer clips (with narration/subtitles) from v3 explainer
clip(EXPLAINER, 0.0, 25.0, OUT / "clip_explainer_act1_0-25s.mp4")
clip(EXPLAINER, 43.0, 20.0, OUT / "clip_explainer_act1to2_bridge_43-63s.mp4")
clip(EXPLAINER, 85.0, 22.0, OUT / "clip_explainer_act2_85-107s.mp4")

# Short loop preview (fast Act 2 waves extended)
clip(LOOPS / "fast_act2_waves_extended_loop_1080p30.mp4", 4.0, 16.0,
     OUT / "clip_loop_act2_waves_extended_4-20s.mp4")

# --- 5. README for Gemini ---
readme = OUT / "REVIEW_PACKAGE_README.md"
readme.write_text("""# Review Package: The Finite Fiber — current audio-visual master v2 + Manim explainer

**What this package is:** All scripts, overlays, subtitles, and visual evidence from the
latest build of the 9:30 project ("The Finite Fiber") for a critical error/didactics review.

## Files in this package

### Scripts (current versions)
- `render_finite_fiber_proto.py` — main audio-visual engine (6 acts, camera keys, geometry, overlays burn-in)
- `synth_finite_fiber_audio.py` — procedural 48 kHz stereo sonification per act
- `build_master_overlays.py` — generates ASS HUD overlays, bridge banners, and SRT subtitles
- `manim_safe.py` — safe-area helpers for Manim scenes (frame-safe placement)
- `manim_acts1_2.py` — Manim CE scenes for Act 1 (Multiplicity Barrier) and Act 2 (Adelic Continuous Bridge)
- `manim_acts3_6.py` — Manim CE scenes for Acts 3–6 (Rank-2 Collapse, Quantum Walk, Deligne/Wigner/GUE, Non-Markovian Horizon)
- `build_manim_explainer.py` — builds the narrated English Manim explainer from the 6 Manim clips
- `build_fast_loops.py` — builds fast loops (incl. extended Act-2 wave ending loop)
- `hud_act1.ass` … `hud_act6.ass` — burned-in HUD overlay files (ASS)
- `overlays_acts1_2_en.srt`, `overlays_acts3_6_verified_en.srt`, `the_finite_fiber_9m30s_master_en.srt` — subtitles/captions

### Screenshots (contact sheets, 3 columns unless noted)
- `01_manim_act1_multiplicity.png` … `06_manim_act6_nonmarkovian.png` — 4 key frames per Manim act (2x2)
- `07_explainer_key_moments.png` — 9 key moments of the narrated Manim explainer (including bridge cards)
- `08_master_v2_acts1-3.png`, `09_master_v2_acts4-6.png` — 23 key frames of the 9:30 4K60 master v2

### Short clips (1080p30 H.264 for quick review)
- `clip_master_act1to2_transition_88-102s.mp4` — Act 1→2 crossfade + bridge banner
- `clip_master_act2_adelic_bridge_108-128s.mp4` — Act 2 bridge/Gauss phases segment
- `clip_master_act2_waves_125-143s.mp4` — Act 2 L² wave rings (faster 2-beat loop)
- `clip_master_act2to3_transition_253-267s.mp4` — Act 2→3 transition
- `clip_master_act3_rank2_collapse_258-276s.mp4` — Act 3 Rank-2 collapse
- `clip_master_act5to6_transition_458-472s.mp4` — Act 5→6 transition
- `clip_explainer_act1_0-25s.mp4` — Manim explainer Act 1 (narration + bottom subtitle band)
- `clip_explainer_act1to2_bridge_43-63s.mp4` — Manim explainer Act 1→2 bridge card
- `clip_explainer_act2_85-107s.mp4` — Manim explainer Act 2
- `clip_loop_act2_waves_extended_4-20s.mp4` — fast Act-2 loop with extended wave ending

## Current known user feedback (to fix)
1. Videos still hard to understand — explanation/didactic clarity too weak.
2. Text/font is too small in many places.
3. Text overlaps in several places (HUD/formulas/subtitles/titles).
4. Goal: bring explainer and audio-visual experience together — explain first with Manim animation/diagrams,
   then continue with the voice narrating over the whole video, continuously explaining what the viewer sees,
   maximally didactic while matching what is heard/seen in the audio-visual experience.
5. Keep the earlier visual language Gemini proposed: the "kringel" (corkscrew/curling vectors),
   the extending axis, and the wave pattern — the wave pattern as 2D→3D transition that appears to have 4D-like
   structures inside.

## Environment constraints
- Offline machine; GPU RTX 2060 (rendering via hevc_nvenc currently), no cloud TTS (Google TTS returns 401;
  espeak-ng en-gb-x-rp is used for narration). Manim CE 0.21 renders 1920x1080@60.
- Do NOT invent unverified EXP numbers; verified values are in the scripts/SRTs.
""", encoding="utf-8")
print("readme written")
