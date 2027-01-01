#!/usr/bin/env python3
"""Extract 3 keyframes per short clip (15%, 50%, 85%) and build two labeled
storyboard contact sheets for Gemini image review (since native video
attachment yields a text-only refusal)."""
import subprocess, tempfile, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/run/media/julian/ML4/riemann/render_finite_fiber/gemini_review_20261225")
OUT = ROOT / "bundle"
OUT.mkdir(parents=True, exist_ok=True)

clips = [
    ("clip_master_act1to2_transition_88-102s.mp4", "01 Master v2 Akt1→2 transition (88–102s)"),
    ("clip_master_act2_adelic_bridge_108-128s.mp4", "02 Master v2 Akt2 Adelic Bridge (108–128s)"),
    ("clip_master_act2_waves_125-143s.mp4", "03 Master v2 Akt2 L² waves (125–143s)"),
    ("clip_master_act2to3_transition_253-267s.mp4", "04 Master v2 Akt2→3 transition (253–267s)"),
    ("clip_master_act3_rank2_collapse_258-276s.mp4", "05 Master v2 Akt3 Rank-2 collapse (258–276s)"),
    ("clip_master_act5to6_transition_458-472s.mp4", "06 Master v2 Akt5→6 transition (458–472s)"),
    ("clip_explainer_act1_0-25s.mp4", "07 Explainer v3 Akt1 (0–25s)"),
    ("clip_explainer_act1to2_bridge_43-63s.mp4", "08 Explainer v3 Akt1→2 bridge (43–63s)"),
    ("clip_explainer_act2_85-107s.mp4", "09 Explainer v3 Akt2 (85–107s)"),
    ("clip_loop_act2_waves_extended_4-20s.mp4", "10 Fast loop Akt2 waves extended (4–20s)"),
]

def probe_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())

tmp = Path(tempfile.mkdtemp(prefix="storyboards_"))
try:
    tiles = []  # list of (label, tile_path)
    for idx, (fname, label) in enumerate(clips):
        src = ROOT / fname
        dur = probe_duration(src)
        for j, frac in enumerate((0.15, 0.50, 0.85)):
            t = max(0.0, min(dur - 0.05, dur * frac))
            tile = tmp / f"c{idx:02d}_f{j}.png"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1",
                 "-vf", "scale=640:360:flags=lanczos", str(tile)],
                capture_output=True, text=True, check=True,
            )
            tiles.append((f"{label} @ {t:.1f}s", tile))

    # Two sheets: 5 clips x 3 frames each = 15 tiles per sheet
    tile_w, tile_h, label_h = 640, 360, 34
    pad = 8
    for sheet_i, subset in enumerate((tiles[:15], tiles[15:])):
        rows = 5
        cols = 3
        sheet_w = cols * tile_w + (cols + 1) * pad
        sheet_h = rows * (tile_h + label_h) + (rows + 1) * pad
        sheet = Image.new("RGB", (sheet_w, sheet_h), (12, 14, 20))
        draw = ImageDraw.Draw(sheet)
        try:
            font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 20)
        except Exception:
            font = ImageFont.load_default()
        for k, (label, tile_path) in enumerate(subset):
            r = k // cols
            c = k % cols
            x = pad + c * (tile_w + pad)
            y = pad + r * (tile_h + label_h + pad)
            im = Image.open(tile_path).convert("RGB")
            sheet.paste(im, (x, y))
            draw.text((x + 6, y + tile_h + 6), label, fill=(230, 236, 245), font=font)
        out_path = OUT / f"STORYBOARDS_clips_{sheet_i + 1}_of_2.jpg"
        sheet.save(out_path, quality=86, optimize=True)
        print("wrote", out_path, out_path.stat().st_size, sheet.size)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
