#!/usr/bin/env python3
"""Bundle review package scripts/overlays into a single Markdown archive
and create compact JPEG contact sheets for Gemini web attachment limits."""
from pathlib import Path
from PIL import Image

ROOT = Path("/run/media/julian/ML4/riemann/render_finite_fiber/gemini_review_20261225")
OUT = ROOT / "bundle"
OUT.mkdir(parents=True, exist_ok=True)

# 1) Combined Markdown archive of all scripts, overlays, subtitles, README
script_files = [
    ("REVIEW_PACKAGE_README.md", "README & user feedback & constraints"),
    ("render_finite_fiber_proto.py", "Master audio-visual engine (6 acts)"),
    ("synth_finite_fiber_audio.py", "Procedural stereo audio synth"),
    ("build_master_overlays.py", "ASS HUD overlays, bridge banners, SRT generator"),
    ("manim_safe.py", "Manim safe-area layout helpers"),
    ("manim_acts1_2.py", "Manim CE scenes Act 1 (Multiplicity) + Act 2 (Adelic Bridge)"),
    ("manim_acts3_6.py", "Manim CE scenes Acts 3-6"),
    ("build_manim_explainer.py", "Builds narrated Manim explainer mp4"),
    ("build_fast_loops.py", "Builds fast loops incl. extended Act-2 wave ending"),
    ("hud_act1.ass", "ASS HUD Act 1"),
    ("hud_act2.ass", "ASS HUD Act 2"),
    ("hud_act3.ass", "ASS HUD Act 3"),
    ("hud_act4.ass", "ASS HUD Act 4"),
    ("hud_act5.ass", "ASS HUD Act 5"),
    ("hud_act6.ass", "ASS HUD Act 6"),
    ("overlays_acts1_2_en.srt", "SRT captions Acts 1-2"),
    ("overlays_acts3_6_verified_en.srt", "SRT captions Acts 3-6 (verified)"),
    ("the_finite_fiber_9m30s_master_en.srt", "SRT full master v2"),
]

parts = [
    "# The Finite Fiber — Scripts, Overlays, Subtitles & README Archive\n",
    "*(Bundled for Gemini critical review because web attachment limits ~10 files per prompt.)*\n",
]
for name, desc in script_files:
    p = ROOT / name
    text = p.read_text(encoding="utf-8", errors="replace")
    ext = p.suffix.lstrip(".")
    lang = {"py": "python", "ass": "ass", "srt": "srt", "md": "markdown"}.get(ext, "")
    parts.append(f"\n---\n\n## {name} — {desc}\n\n```{lang}\n{text}\n```\n")
md_path = OUT / "all_scripts_overlays_and_srt.md"
md_path.write_text("".join(parts), encoding="utf-8")
print("wrote", md_path, md_path.stat().st_size)

# 2) Combine 01-06 (1920x1080 each) into two 2x3 contact sheets, downsized
def make_sheet(files, cols, rows, out_path, tile_w):
    tile_h = int(tile_w * 1080 / 1920)
    sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), (10, 10, 14))
    for i, fname in enumerate(files):
        im = Image.open(ROOT / fname).convert("RGB").resize((tile_w, tile_h), Image.LANCZOS)
        x = (i % cols) * tile_w
        y = (i // cols) * tile_h
        sheet.paste(im, (x, y))
    sheet.save(out_path, quality=85, optimize=True)
    return sheet.size, out_path.stat().st_size

# 2x3 = 3 columns x 2 rows -> 6 tiles at 1280x720 each => 3840x1440
s_a = make_sheet([
    "01_manim_act1_multiplicity.png",
    "02_manim_act2_adelic_bridge.png",
    "03_manim_act3_rank2_collapse.png",
], cols=3, rows=1, out_path=OUT / "SHEET_A_manim_acts1-3.jpg", tile_w=1280)
s_b = make_sheet([
    "04_manim_act4_quantum_walk.png",
    "05_manim_act5_deligne_wigner_gue.png",
    "06_manim_act6_nonmarkovian.png",
], cols=3, rows=1, out_path=OUT / "SHEET_B_manim_acts4-6.jpg", tile_w=1280)
print("SHEET_A", s_a)
print("SHEET_B", s_b)

# 3) Downscale 07/08/09 into JPEGs (< ~1.5 MB each)
for src, dst, w in [
    ("07_explainer_key_moments.png", "07_explainer_key_moments.jpg", 1920),
    ("08_master_v2_acts1-3.png", "08_master_v2_acts1-3.jpg", 1920),
    ("09_master_v2_acts4-6.png", "09_master_v2_acts4-6.jpg", 1920),
]:
    im = Image.open(ROOT / src).convert("RGB")
    h = int(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    out = OUT / dst
    im.save(out, quality=85, optimize=True)
    print("wrote", out, out.stat().st_size, im.size)
