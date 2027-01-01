# Review Package: The Finite Fiber — current audio-visual master v2 + Manim explainer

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
