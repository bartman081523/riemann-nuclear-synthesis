#!/usr/bin/env python3
"""
build_investigation_map.py — Renders zoom-out / edge-travel / zoom-in Investigation Map
transition videos connecting all 6 acts of 'The Finite Fiber' (1920x1080@30, #020306).

Outputs in unified/map_clips/:
  map_intro.mp4    (4.5 s) : full 6-node map -> zoom into Act 01
  map_1to2.mp4     (6.0 s) : zoom out from 01 -> travel edge 01->02 -> zoom into 02
  map_2to3.mp4     (6.0 s) : zoom out from 02 -> travel edge 02->03 -> zoom into 03
  map_3to4.mp4     (6.0 s) : zoom out from 03 -> travel edge 03->04 -> zoom into 04
  map_4to5.mp4     (6.0 s) : zoom out from 04 -> travel edge 04->05 (pulse 02..05) -> zoom into 05
  map_5to6.mp4     (6.0 s) : zoom out from 05 -> travel edge 05->06 (pulse 04..06) -> zoom into 06
  map_outro.mp4    (5.0 s) : zoom out from 06 -> full illuminated map (all 6 linked)
  map_manifest.json

Visual design matches the film palette: #020306 background, #5CE0D8 cyan,
#FFC75C gold active node, #6138EB violet cross-links, crisp DejaVu/JetBrains Mono text.
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = Path(__file__).resolve().parent
OUT_DIR = BASE / "unified" / "map_clips"
W, H, FPS = 1920, 1080, 30
# Leave the bottom 150 px band clear for English subtitles
MAP_CX, MAP_CY = 960.0, 455.0

BG = (2, 3, 6)
CYAN = (92, 224, 216)
GOLD = (255, 199, 92)
VIOLET = (130, 102, 245)
SOFT_WHITE = (242, 246, 251)
MUTED = (138, 162, 184)
GRID = (20, 34, 48)

# 6-node connected layout in normalized map coordinates (centered around 0,0)
# Designed as a graceful serpentine / fiber-arc spanning [-690, +690] x [-190, +190]
NODES = [
    {"n": 1, "code": "01", "title": "Multiplicity\nBarrier", "tag": "F_q[T] vs Z · Lean 4",
     "pos": (-640.0, -110.0), "kind": "THEORY"},
    {"n": 2, "code": "02", "title": "Adelic\nBridge", "tag": "AddCircle 1 · Gauss helices",
     "pos": (-220.0, 130.0), "kind": "GEOMETRY"},
    {"n": 3, "code": "03", "title": "Rank-2\nCollapse", "tag": "W_q = Π_G D_1 F_q",
     "pos": (190.0, -135.0), "kind": "OPERATOR"},
    {"n": 4, "code": "04", "title": "Walk &\nGalois", "tag": "q=5, 31 · IBM QPUs",
     "pos": (610.0, 105.0), "kind": "QUANTUM"},
    {"n": 5, "code": "05", "title": "Deligne ·\nWigner · GUE", "tag": "|S|≤2√q · 52 zeros",
     "pos": (195.0, 215.0), "kind": "SPECTRUM"},
    {"n": 6, "code": "06", "title": "Non-Markovian\nHorizon", "tag": "N=31 · 337 CZ · QPE",
     "pos": (-295.0, -185.0), "kind": "HARDWARE"},
]

#Wait: make left-to-right flow super intuitive (2 rows of 3, reading clearly!)
NODES = [
    {"n": 1, "code": "01", "title": "Multiplicity Barrier", "tag": "F_q[T] vs Z · 0 sorry",
     "pos": (-620.0, -145.0), "kind": "THEORY"},
    {"n": 2, "code": "02", "title": "Adelic Bridge", "tag": "Gauss helices · L² waves",
     "pos": (0.0, -195.0), "kind": "GEOMETRY"},
    {"n": 3, "code": "03", "title": "Rank-2 Collapse", "tag": "W_q = Π_G D_1 F_q (q=13)",
     "pos": (620.0, -145.0), "kind": "OPERATOR"},
    {"n": 4, "code": "04", "title": "Walk & Galois", "tag": "q=5 walk · q=31 QPU rings",
     "pos": (620.0, 145.0), "kind": "QUANTUM"},
    {"n": 5, "code": "05", "title": "Deligne · Wigner · GUE", "tag": "|S|≤2√q · 52 zeros · spiral",
     "pos": (0.0, 195.0), "kind": "SPECTRUM"},
    {"n": 6, "code": "06", "title": "Open Horizon", "tag": "N=31 · 337 CZ · QPE",
     "pos": (-620.0, 145.0), "kind": "HARDWARE"},
]

PRIMARY_EDGES = [
    (1, 2, "smooth derivatives → phase sampling"),
    (2, 3, "Gauss phases → operator W_q"),
    (3, 4, "rank-2 invariant → quantum walk"),
    (4, 5, "orbit symmetry → exponential sums"),
    (5, 6, "spectral statistics → N = 31 hardware"),
]

# Secondary dashed cross-links revealing deeper structural ties
CROSS_LINKS = [
    (1, 3, "Lean-4 verified finite algebra", (1, 3)),
    (2, 5, "3D spiral unfolding along 3rd axis", (2, 5)),
    (4, 6, "same IBM chips: fez & kingston", (4, 6)),
]


def _font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    cands = []
    if mono:
        cands += [
            "/usr/share/fonts/TTF/JetBrainsMono-Bold.ttf" if bold else "/usr/share/fonts/TTF/JetBrainsMono-Regular.ttf",
            "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        ]
    cands += [
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/noto/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/noto/NotoSans-Regular.ttf",
    ]
    for p in cands:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


FONT_TITLE = _font(32, bold=True)
FONT_CODE = _font(28, bold=True, mono=True)
FONT_NODE = _font(22, bold=True)
FONT_TAG = _font(16, mono=True)
FONT_KIND = _font(13, bold=True, mono=True)
FONT_EDGE = _font(18, mono=True)
FONT_HEAD = _font(24, bold=True, mono=True)
FONT_REL = _font(30, bold=True)
FONT_SUB = _font(20, mono=True)


def ease_in_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (6.0 * u - 15.0) + 10.0)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def lerp_col(c0, c1, u: float):
    u = max(0.0, min(1.0, u))
    return tuple(int(round(lerp(c0[i], c1[i], u))) for i in range(3))


def world_to_screen(wx: float, wy: float, cam_x: float, cam_y: float, zoom: float):
    return MAP_CX + (wx - cam_x) * zoom, MAP_CY + (wy - cam_y) * zoom


def quad_bezier(p0, pc, p1, n: int = 48):
    ts = np.linspace(0.0, 1.0, n)
    pts = []
    for t in ts:
        mt = 1.0 - t
        pts.append((mt * mt * p0[0] + 2 * mt * t * pc[0] + t * t * p1[0],
                    mt * mt * p0[1] + 2 * mt * t * pc[1] + t * t * p1[1]))
    return pts


def draw_dashed_polyline(draw: ImageDraw.ImageDraw, pts, color, width: int = 2, dash_every: int = 2):
    for i in range(0, len(pts) - 1, dash_every * 2):
        j = min(len(pts) - 1, i + dash_every)
        draw.line([pts[i], pts[j]], fill=color, width=width)


def render_map_frame(
    t: float,
    cam_x: float,
    cam_y: float,
    zoom: float,
    active_node: int | None,
    from_node: int | None,
    to_node: int | None,
    edge_prog: float,
    completed_upto: int,
    pulse_cross: tuple[int, int] | None,
    header_text: str,
    rel_text: str,
    rel_sub: str,
    banner_alpha: float,
) -> np.ndarray:
    img = Image.new("RGB", (W, H), BG)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(img)

    # Subtle radial coordinate grid in map space (moves with pan/zoom for tactile depth!)
    step = 155.0
    gx_min = int(math.floor((cam_x - (W / zoom) * 0.65) / step)) - 1
    gx_max = int(math.ceil((cam_x + (W / zoom) * 0.65) / step)) + 1
    gy_min = int(math.floor((cam_y - (H / zoom) * 0.65) / step)) - 1
    gy_max = int(math.ceil((cam_y + (H / zoom) * 0.65) / step)) + 1
    for gx in range(gx_min, gx_max + 1):
        sx, _ = world_to_screen(gx * step, 0.0, cam_x, cam_y, zoom)
        if 0 <= sx <= W:
            d.line([(sx, 0), (sx, 930)], fill=GRID, width=1)
    for gy in range(gy_min, gy_max + 1):
        _, sy = world_to_screen(0.0, gy * step, cam_x, cam_y, zoom)
        if 0 <= sy <= 930:
            d.line([(0, sy), (W, sy)], fill=GRID, width=1)

    # Subtle central map ring
    cx0, cy0 = world_to_screen(0.0, 0.0, cam_x, cam_y, zoom)
    rr_x, rr_y = 665.0 * zoom, 225.0 * zoom
    if rr_x > 20 and rr_y > 20:
        d.ellipse([cx0 - rr_x, cy0 - rr_y, cx0 + rr_x, cy0 + rr_y], outline=(18, 42, 54), width=2)

    node_by_n = {nd["n"]: nd for nd in NODES}

    # --- Secondary dashed cross-links ---
    for a, b, cl_label, pair in CROSS_LINKS:
        pa = node_by_n[a]["pos"]
        pb = node_by_n[b]["pos"]
        sa = world_to_screen(pa[0], pa[1], cam_x, cam_y, zoom)
        sb = world_to_screen(pb[0], pb[1], cam_x, cam_y, zoom)
        mx, my = (sa[0] + sb[0]) * 0.5, (sa[1] + sb[1]) * 0.5
        if (a, b) == (1, 3):
            ctrl = (mx, my - 115 * zoom)
        elif (a, b) == (4, 6):
            ctrl = (mx, my + 115 * zoom)
        else:
            ctrl = (mx + 185 * zoom, my)
        pts = quad_bezier(sa, ctrl, sb, n=46)
        is_hot = (pulse_cross == pair)
        col = (148, 126, 255) if is_hot else (44, 52, 82)
        draw_dashed_polyline(d, pts, col, width=3 if is_hot else 2, dash_every=2)
        if is_hot:
            dg.line(pts, fill=(130, 102, 245, 95), width=9)
            # Label cross-link near curve midpoint
            lx, ly = pts[len(pts) // 2]
            if 60 < lx < W - 60 and 80 < ly < 840:
                bbox = d.textbbox((0, 0), cl_label, font=FONT_TAG)
                tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                d.rounded_rectangle([lx - tw / 2 - 10, ly - th / 2 - 5,
                                     lx + tw / 2 + 10, ly + th / 2 + 5],
                                    radius=6, fill=(10, 12, 22), outline=VIOLET, width=1)
                d.text((lx - tw / 2, ly - th / 2 - 1), cl_label, font=FONT_TAG, fill=(210, 198, 255))

    # --- Primary chain edges ---
    for a, b, label in PRIMARY_EDGES:
        pa = node_by_n[a]["pos"]
        pb = node_by_n[b]["pos"]
        sa = world_to_screen(pa[0], pa[1], cam_x, cam_y, zoom)
        sb = world_to_screen(pb[0], pb[1], cam_x, cam_y, zoom)
        done = (a < completed_upto and b <= completed_upto)
        travelling = (from_node == a and to_node == b)
        base_col = (56, 138, 140) if done else (36, 54, 70)
        d.line([sa, sb], fill=base_col, width=max(2, int(round(4 * min(1.3, zoom)))))

        if travelling and edge_prog > 0.0:
            ex = lerp(sa[0], sb[0], edge_prog)
            ey = lerp(sa[1], sb[1], edge_prog)
            dg.line([sa, (ex, ey)], fill=(255, 199, 92, 135), width=max(8, int(round(16 * min(1.3, zoom)))))
            d.line([sa, (ex, ey)], fill=GOLD, width=max(3, int(round(6 * min(1.3, zoom)))))
            # Travelling spark pulse
            sr = max(6.0, 11.0 * min(1.5, zoom))
            dg.ellipse([ex - sr * 2.2, ey - sr * 2.2, ex + sr * 2.2, ey + sr * 2.2],
                       fill=(255, 220, 130, 175))
            d.ellipse([ex - sr * 0.7, ey - sr * 0.7, ex + sr * 0.7, ey + sr * 0.7],
                       fill=(255, 246, 210))

        # Small directional chevron at midpoint
        mx, my = (sa[0] + sb[0]) * 0.5, (sa[1] + sb[1]) * 0.5
        ang = math.atan2(sb[1] - sa[1], sb[0] - sa[0])
        ch_len = 11.0 * max(0.75, min(1.25, zoom))
        tip = (mx + math.cos(ang) * ch_len * 0.6, my + math.sin(ang) * ch_len * 0.6)
        l_pt = (mx + math.cos(ang + 2.5) * ch_len, my + math.sin(ang + 2.5) * ch_len)
        r_pt = (mx + math.cos(ang - 2.5) * ch_len, my + math.sin(ang - 2.5) * ch_len)
        ch_col = GOLD if (travelling and edge_prog > 0.45) else (CYAN if done else (72, 98, 118))
        d.polygon([tip, l_pt, r_pt], fill=ch_col)

        # Edge micro-label when zoomed reasonably wide
        if zoom < 1.38 and 100 < mx < W - 100 and 120 < my < 800:
            if travelling or done or completed_upto >= 6:
                offset_y = -24 if a < 3 else (24 if a in (4, 5) else 0)
                offset_x = -190 if a == 3 else 0
                if a == 3:
                    offset_y = 22
                ec = GOLD if travelling else (126, 178, 186)
                bbox = d.textbbox((0, 0), label, font=FONT_TAG)
                tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                tx, ty = mx + offset_x - tw / 2, my + offset_y - th / 2
                d.rounded_rectangle([tx - 7, ty - 3, tx + tw + 7, ty + th + 4],
                                    radius=5, fill=(4, 7, 12), outline=(36, 58, 72), width=1)
                d.text((tx, ty - 1), label, font=FONT_TAG, fill=ec)

    # --- Nodes ---
    for nd in NODES:
        nn = nd["n"]
        sx, sy = world_to_screen(nd["pos"][0], nd["pos"][1], cam_x, cam_y, zoom)
        if sx < -260 or sx > W + 260 or sy < -220 or sy > H + 120:
            continue
        is_active = (active_node == nn)
        is_from = (from_node == nn and edge_prog < 0.5)
        is_to = (to_node == nn and edge_prog >= 0.65)
        is_done = (nn <= completed_upto) and not is_active and not is_to

        rad = 52.0 * max(0.75, min(1.85, zoom))
        pulse = 0.5 + 0.5 * math.sin(t * 5.2 + nn)

        if is_active or is_to:
            ring_col = GOLD
            fill_col = (24, 19, 10)
            dg.ellipse([sx - rad * (1.42 + 0.14 * pulse), sy - rad * (1.42 + 0.14 * pulse),
                        sx + rad * (1.42 + 0.14 * pulse), sy + rad * (1.42 + 0.14 * pulse)],
                       fill=(255, 199, 92, 82))
            dg.ellipse([sx - rad * 1.15, sy - rad * 1.15, sx + rad * 1.15, sy + rad * 1.15],
                       outline=(255, 210, 110, 150), width=4)
        elif is_from or is_done:
            ring_col = CYAN
            fill_col = (8, 22, 26)
            dg.ellipse([sx - rad * 1.18, sy - rad * 1.18, sx + rad * 1.18, sy + rad * 1.18],
                       fill=(92, 224, 216, 42))
        else:
            ring_col = (58, 78, 96)
            fill_col = (8, 12, 18)

        d.ellipse([sx - rad, sy - rad, sx + rad, sy + rad],
                  fill=fill_col, outline=ring_col, width=max(2, int(round(4 * min(1.4, zoom)))))
        if is_active or is_to:
            r_in = rad * 0.80
            d.ellipse([sx - r_in, sy - r_in, sx + r_in, sy + r_in],
                      outline=(170, 132, 62), width=2)

        # Node code number
        c_font = _font(max(20, int(round(28 * min(1.6, zoom)))), bold=True, mono=True)
        cb = d.textbbox((0, 0), nd["code"], font=c_font)
        d.text((sx - (cb[2] - cb[0]) / 2, sy - (cb[3] - cb[1]) / 2 - 4),
               nd["code"], font=c_font, fill=ring_col if (is_active or is_to) else SOFT_WHITE)

        # Kind badge above node
        kb = d.textbbox((0, 0), nd["kind"], font=FONT_KIND)
        kw, kh = kb[2] - kb[0], kb[3] - kb[1]
        ky = sy - rad - kh - 16
        if ky > 70:
            d.text((sx - kw / 2, ky), nd["kind"], font=FONT_KIND,
                   fill=GOLD if (is_active or is_to) else (CYAN if is_done else MUTED))

        # Title + data tag below node (with subtle dark backing pill so edges never slice through text)
        ty = sy + rad + 12
        tb = d.textbbox((0, 0), nd["title"], font=FONT_NODE)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        if ty < 870:
            gb = d.textbbox((0, 0), nd["tag"], font=FONT_TAG)
            gw, gh = gb[2] - gb[0], gb[3] - gb[1]
            pw = max(tw, gw) + 16
            ph = 28 + gh + 10 if ty + 30 < 890 else th + 10
            d.rounded_rectangle([sx - pw / 2, ty - 4, sx + pw / 2, ty + ph],
                                radius=6, fill=(2, 4, 8))
            d.text((sx - tw / 2, ty), nd["title"], font=FONT_NODE,
                   fill=SOFT_WHITE if (is_active or is_to or is_done) else (150, 166, 182))
            if ty + 30 < 890:
                d.text((sx - gw / 2, ty + 28), nd["tag"], font=FONT_TAG,
                       fill=(220, 200, 150) if (is_active or is_to) else MUTED)

    # Composite glow cleanly
    glow = glow.filter(ImageFilter.GaussianBlur(radius=14))
    out = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    do = ImageDraw.Draw(out)

    # Top bar: subtle header & separator above 150 px subtitle band
    do.rectangle([0, 930, W, H], fill=BG)
    do.line([(0, 930), (W, 930)], fill=(29, 58, 66), width=2)
    do.text((64, 34), header_text, font=FONT_HEAD, fill=CYAN)
    do.line([(64, 70), (540, 70)], fill=(46, 98, 108), width=2)

    # Relation banner (lower upper frame, cleanly above subtitle band y=930)
    if banner_alpha > 0.02 and rel_text:
        bx0, by0, bx1, by1 = 220, 772, 1700, 902
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dv = ImageDraw.Draw(ov)
        a_bg = int(round(220 * banner_alpha))
        a_ln = int(round(235 * banner_alpha))
        a_tx = int(round(255 * banner_alpha))
        dv.rounded_rectangle([bx0, by0, bx1, by1], radius=12,
                             fill=(4, 8, 14, a_bg), outline=(92, 224, 216, a_ln), width=2)
        rb = dv.textbbox((0, 0), rel_text, font=FONT_REL)
        rw = rb[2] - rb[0]
        dv.text(((bx0 + bx1 - rw) / 2, by0 + 22), rel_text, font=FONT_REL,
                fill=(255, 208, 112, a_tx))
        sb = dv.textbbox((0, 0), rel_sub, font=FONT_SUB)
        sw = sb[2] - sb[0]
        dv.text(((bx0 + bx1 - sw) / 2, by0 + 72), rel_sub, font=FONT_SUB,
                fill=(210, 232, 240, int(round(240 * banner_alpha))))
        out = Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")

    # Quick edge fade
    return np.asarray(out, dtype=np.uint8)


def encode_clip(out_path: Path, n_frames: int, frame_fn):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "faster", "-crf", "17", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n_frames):
        t = f / FPS
        u = f / max(1, n_frames - 1)
        arr = frame_fn(t, u)
        # Subtle fade in/out (0.28 s)
        dur = n_frames / FPS
        fade = 1.0
        if t < 0.28:
            fade = t / 0.28
        elif t > dur - 0.28:
            fade = max(0.0, (dur - t) / 0.28)
        if fade < 0.999:
            arr = (arr.astype(np.float32) * fade).astype(np.uint8)
        proc.stdin.write(arr.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}) for {out_path}")
    print(f"Rendered {out_path.name}: {n_frames/FPS:.2f}s ({out_path.stat().st_size/1e6:.2f} MB)")


def main():
    node_by_n = {nd["n"]: nd for nd in NODES}
    manifest = {"clips": {}}

    # 1. Opening intro: overview -> zoom into Act 01 (4.5 s)
    p_intro = OUT_DIR / "map_intro.mp4"
    dur_intro = 4.5
    p1 = node_by_n[1]["pos"]
    def fn_intro(t, u):
        if u < 0.45:
            cx, cy, z = 0.0, 0.0, 1.02
            ba = ease_in_out(u / 0.18)
        else:
            s = ease_in_out((u - 0.45) / 0.55)
            cx, cy, z = lerp(0.0, p1[0], s), lerp(0.0, p1[1], s), lerp(1.02, 2.05, s)
            ba = max(0.0, 1.0 - max(0.0, (u - 0.72) / 0.22))
        return render_map_frame(
            t, cx, cy, z, active_node=1, from_node=None, to_node=None,
            edge_prog=0.0, completed_upto=0, pulse_cross=None,
            header_text="INVESTIGATION MAP  ·  SIX CONNECTED LAYERS",
            rel_text="From Finite Fields to Quantum Hardware",
            rel_sub="Entering Part 01 · The Multiplicity Barrier",
            banner_alpha=ba,
        )
    encode_clip(p_intro, int(round(dur_intro * FPS)), fn_intro)
    manifest["clips"]["intro"] = {"path": str(p_intro), "duration_s": dur_intro}

    # 2. Transitions 1->2, 2->3, 3->4, 4->5, 5->6 (6.0 s each)
    transitions = [
        (1, 2, "01 → 02 · Smooth Derivatives Become Phase Sampling",
         "Finite differentiation sets up the Fourier circle & 3D Gauss helices", None),
        (2, 3, "02 → 03 · Gauss Phases Form the Operator W_q",
         "Combining D_1 · F_q with Galois averaging collapses rank to 2", (1, 3)),
        (3, 4, "03 → 04 · Two Invariant Directions Drive a Walk",
         "The rank-2 subspace turns into a q=5 walk and q=31 QPU orbits", None),
        (4, 5, "04 → 05 · Symmetry Opens Into Exponential Sums",
         "Echoes Part 02: a 3rd axis unfolds planar sums into a tall 3D stack", (2, 5)),
        (5, 6, "05 → 06 · Statistics Meet the IBM Quantum Frontier",
         "Same chips as Part 04 (fez & kingston): N=31, 337 CZ vs Markov", (4, 6)),
    ]
    dur_tr = 6.0
    for a, b, rel_title, rel_sub, pulse in transitions:
        pa, pb = node_by_n[a]["pos"], node_by_n[b]["pos"]
        out_p = OUT_DIR / f"map_{a}to{b}.mp4"
        def make_fn(a, b, pa, pb, rel_title, rel_sub, pulse):
            def fn(t, u):
                # 0..0.30 zoom out from a, 0.30..0.72 travel edge, 0.72..1.0 zoom into b
                if u < 0.28:
                    s = ease_in_out(u / 0.28)
                    cx, cy, z = lerp(pa[0], 0.0, s), lerp(pa[1], 0.0, s), lerp(2.00, 1.00, s)
                    ep = 0.0
                    act = a
                    ba = 0.0
                elif u < 0.72:
                    s = ease_in_out((u - 0.28) / 0.44)
                    cx, cy, z = 0.0, 0.0, 1.00
                    ep = s
                    act = None
                    ba = ease_in_out(min(1.0, (u - 0.28) / 0.10))
                else:
                    s = ease_in_out((u - 0.72) / 0.28)
                    cx, cy, z = lerp(0.0, pb[0], s), lerp(0.0, pb[1], s), lerp(1.00, 2.05, s)
                    ep = 1.0
                    act = b
                    ba = max(0.0, 1.0 - max(0.0, (u - 0.80) / 0.18))
                return render_map_frame(
                    t, cx, cy, z, active_node=act, from_node=a, to_node=b,
                    edge_prog=ep, completed_upto=a, pulse_cross=pulse if 0.25 < u < 0.82 else None,
                    header_text=f"INVESTIGATION MAP  ·  LINK 0{a} → 0{b}",
                    rel_text=rel_title,
                    rel_sub=rel_sub,
                    banner_alpha=ba,
                )
            return fn
        encode_clip(out_p, int(round(dur_tr * FPS)), make_fn(a, b, pa, pb, rel_title, rel_sub, pulse))
        manifest["clips"][f"{a}to{b}"] = {"path": str(out_p), "duration_s": dur_tr}

    # 3. Closing outro: zoom out from Act 06 -> full map (5.0 s)
    p_outro = OUT_DIR / "map_outro.mp4"
    dur_outro = 5.0
    p6 = node_by_n[6]["pos"]
    def fn_outro(t, u):
        if u < 0.45:
            s = ease_in_out(u / 0.45)
            cx, cy, z = lerp(p6[0], 0.0, s), lerp(p6[1], 0.0, s), lerp(2.00, 0.98, s)
            ba = ease_in_out(max(0.0, (u - 0.20) / 0.25))
        else:
            cx, cy, z = 0.0, 0.0, 0.98
            ba = 1.0
        return render_map_frame(
            t, cx, cy, z, active_node=None, from_node=None, to_node=None,
            edge_prog=0.0, completed_upto=6, pulse_cross=(2, 5) if u > 0.48 else None,
            header_text="INVESTIGATION MAP  ·  COMPLETE OVERVIEW",
            rel_text="The Finite Fiber — Six Linked Findings",
            rel_sub="Finite structure verified · Global Riemann & non-Markovian gap stay open",
            banner_alpha=ba,
        )
    encode_clip(p_outro, int(round(dur_outro * FPS)), fn_outro)
    manifest["clips"]["outro"] = {"path": str(p_outro), "duration_s": dur_outro}

    (OUT_DIR / "map_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Wrote", OUT_DIR / "map_manifest.json")


if __name__ == "__main__":
    main()
