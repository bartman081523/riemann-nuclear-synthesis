#!/usr/bin/env python3
"""
build_master_overlays.py — Generate per-act English HUD/ASS overlays and SRT files
for the 9:30 "The Finite Fiber" 4K60 10-bit master.

Turn-11 overlay spec:
  - Never drawn in the HDR/bloom pass; composited via libass after ACES tonemapping.
  - Safe-title margins: 5 % left (192 px), 6 % bottom (130 px) at 3840x2160.
  - Tabular monospace digits (JetBrains Mono) for live counters.
  - Subtle 1 px guide line (#E8EEF5 at 30 %) as micro-legend for the two chip colors.
  - Verified EXP data values only; all on-screen text in English.
"""

import math
import os
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths and timeline
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

ACT_WINDOWS = {
    1: (0.0, 95.0),
    2: (95.0, 180.0),
    3: (180.0, 260.0),
    4: (260.0, 355.0),
    5: (355.0, 465.0),
    6: (465.0, 570.0),
}
ACT_NAMES = {
    1: "01 Multiplicity Barrier",
    2: "02 Adelic Bridge",
    3: "03 Rank-2 Collapse",
    4: "04 Walk & Galois",
    5: "05 Deligne · Wigner · GUE",
    6: "06 Physical Frontier",
}
TOTAL_MASTER_S = 570.0

# ---------------------------------------------------------------------------
# Verified constants (from raw JSONs / ledgers)
# ---------------------------------------------------------------------------
EXP089_FEZ = {
    "label": "ibm_fez",
    "galois_inv_base": 0.82400, "galois_ortho_base": 0.22125,
    "galois_inv_mit": 0.78400,  "galois_ortho_mit": 0.29750,
    "sep_base": 0.60275, "sep_mit": 0.48650,
    "base_exact5": 0.16946, "mit_exact5": 0.19262,
    "markov_exact5": 0.43079,
    "z_base": 2.30, "z_mit": 6.33,
    "raw_base": 0.17075, "raw_mit": 0.19200,
}
EXP089_KINGSTON = {
    "label": "ibm_kingston",
    "galois_inv_base": 0.86975, "galois_ortho_base": 0.15950,
    "galois_inv_mit": 0.85075,  "galois_ortho_mit": 0.24275,
    "sep_base": 0.71025, "sep_mit": 0.60800,
    "base_exact5": 0.20976, "mit_exact5": 0.26383,
    "markov_exact5": 0.52477,
    "z_base": 9.32, "z_mit": 18.74,
    "raw_base": 0.20850, "raw_mit": 0.25975,
}

EXP073_Q = 13
EXP071_METRICS = {
    "n_zeros": 52,
    "mean_spacing": 0.999965,
    "min_spacing": 0.38599,
    "frac_s_le_0_2": 0.0,
    "min_k_early_tau": 0.0111659,
    "prime_zero_corr": 1.4909647,
    "qpu_ref": 0.9808,
}

# ---------------------------------------------------------------------------
# Colors (ASS is &HAABBGGRR)
# ---------------------------------------------------------------------------
C_SOFT_WHITE = "&HF5EEE8&"   # #E8EEF5
C_GOLD = "&H5CC7FF&"         # #FFC75C
C_CYAN = "&HF2B82E&"         # #2EB8F2
C_VIOLET = "&HEB3861&"       # #6138EB
C_AMBER = "&H243DF2&"        # #F23D24
C_MUTED = "&HC8B49C&"        # #9CB4C8
C_OUTLINE = "&H080503&"      # #030508


# ---------------------------------------------------------------------------
# Small math / formatting helpers (synced to render_finite_fiber_proto.py)
# ---------------------------------------------------------------------------
def smootherstep(edge0: float, edge1: float, x: float) -> float:
    u = max(0.0, min(1.0, (x - edge0) / max(1e-9, edge1 - edge0)))
    return u * u * u * (u * (6.0 * u - 15.0) + 10.0)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = max(0.0, min(1.0, (x - edge0) / max(1e-9, edge1 - edge0)))
    return u * u * (3.0 - 2.0 * u)


def fmt_mmss(sec: float) -> str:
    s = int(max(0, min(570, round(sec))))
    return f"{s // 60:02d}:{s % 60:02d}"


def ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    cs = int(round(sec * 100))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def clean_text(s: str) -> str:
    # JetBrains Mono lacks U+207B (superscript minus); use 10^-15 instead.
    return s.replace("10⁻¹⁵", "10^-15").replace("⁻", "^-")


def wrap_caption(text: str, max_chars: int = 84) -> list[str]:
    lines_in = [ln.strip() for ln in text.splitlines() if ln.strip()]
    out: list[str] = []
    punct = ("; ", ". ", ", ")
    bars = ((" · ", 3), (" | ", 3))
    for ln in lines_in:
        if len(ln) <= max_chars:
            out.append(ln)
            continue
        rem = ln
        while len(rem) > max_chars:
            # Candidate breaks: prefer punctuation/bar separators in the last 30 % of the line.
            lo = max(1, int(max_chars * 0.68))
            hi = max_chars
            best_pos = -1
            best_type = "space"
            for sep in punct:
                idx = rem.rfind(sep, lo, hi + 1)
                if idx > best_pos:
                    best_pos = idx
                    best_type = "punct"
            for sep, _ in bars:
                idx = rem.rfind(sep, lo, hi + 1)
                if idx > best_pos:
                    best_pos = idx
                    best_type = "bar"
            if best_pos < 0:
                # Fall back to rightmost space in the whole window, else hard cut.
                idx = rem.rfind(" ", 0, hi + 1)
                if idx > best_pos:
                    best_pos = idx
                    best_type = "space"
            if best_pos < 0:
                out.append(rem[:hi].strip())
                rem = rem[hi:].strip()
            elif best_type == "punct":
                out.append(rem[:best_pos + 1].strip())
                rem = rem[best_pos + 2:].strip()
            elif best_type == "bar":
                out.append(rem[:best_pos].strip())
                rem = rem[best_pos + 3:].strip()
            else:
                out.append(rem[:best_pos].strip())
                rem = rem[best_pos + 1:].strip()
        if rem:
            out.append(rem)
    return out


def subtitle_fontsize(max_line_len: int, n_lines: int = 2) -> int:
    if n_lines >= 4:
        return 46
    if max_line_len <= 68:
        return 72
    if max_line_len <= 84:
        return 64
    if max_line_len <= 104:
        return 56
    return 50


# ---------------------------------------------------------------------------
# SRT parser
# ---------------------------------------------------------------------------
def parse_srt(path: Path) -> list[tuple[float, float, str]]:
    raw = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    blocks = re.split(r"\n\s*\n", raw.strip())
    entries = []
    t_re = re.compile(
        r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
    )
    for blk in blocks:
        lines = [ln for ln in blk.splitlines() if ln.strip() != ""]
        if len(lines) < 3:
            raise ValueError(f"{path}: incomplete SRT cue")
        m = t_re.search(lines[1])
        if not m:
            raise ValueError(f"{path}: malformed SRT timestamp: {lines[1]!r}")
        g = [int(x) for x in m.groups()]
        t0 = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        t1 = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        text = "\n".join(lines[2:])
        if t1 <= t0:
            raise ValueError(f"{path}: nonpositive cue interval: {lines[1]!r}")
        entries.append((t0, t1, clean_text(text)))
    return entries


def format_srt(entries: list[tuple[float, float, str]]) -> str:
    def ts(t: float) -> str:
        ms = int(round(t * 1000))
        h = ms // 3600000
        ms %= 3600000
        m = ms // 60000
        ms %= 60000
        s = ms // 1000
        c = ms % 1000
        return f"{h:02d}:{m:02d}:{s:02d},{c:03d}"

    out = []
    for i, (t0, t1, text) in enumerate(entries, 1):
        out.append(f"{i}\n{ts(t0)} --> {ts(t1)}\n{text}\n")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# ASS header / styles
# ---------------------------------------------------------------------------
def ass_header() -> str:
    return f"""[Script Info]
Title: The Finite Fiber — 9:30 Master (English HUD)
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HUD,JetBrains Mono,68,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,3,0,7,192,192,120,1
Style: Counter,JetBrains Mono,54,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,3,0,7,192,192,120,1
Style: Legend,JetBrains Mono,44,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,120,1
Style: Sub,JetBrains Mono,72,&H00F5EEE8,&H000000FF,&H00080503,&H96000000,0,0,0,0,100,100,0,0,3,10,0,2,192,192,90,1
Style: TC,JetBrains Mono,48,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,9,192,192,120,1
Style: Bridge,JetBrains Mono,64,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,14,0,8,192,192,120,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ev(t0: float, t1: float, style: str, text: str, layer: int = 0) -> str:
    if t1 <= t0:
        return ""
    return f"Dialogue: {layer},{ass_time(t0)},{ass_time(t1)},{style},,0,0,0,,{text}"


def hud_event(t0: float, t1: float, text: str, x: int, y: int, style: str = "HUD",
              size: int | None = None, color: str | None = None, an: int = 7,
              fade: tuple[int, int] = (0, 0), layer: int = 1) -> str:
    tags = [f"\\an{an}", f"\\pos({x},{y})"]
    if fade != (0, 0):
        tags.append(f"\\fad({fade[0]},{fade[1]})")
    if size is not None:
        tags.append(f"\\fs{size}")
    if color is not None:
        tags.append(f"\\1c{color}")
    return ev(t0, t1, style, "{" + "".join(tags) + "}" + text, layer=layer)


def guide_line_event(t0: float, t1: float, y: int = 1900, width: int = 560, thick: int = 2) -> str:
    # Subtle 1-px guide line in #E8EEF5 at 30 % opacity (alpha B3).
    return ev(
        t0, t1, "HUD",
        f"{{\\an7\\pos(192,{y})\\p1\\1c{C_SOFT_WHITE}\\1a&B3&}}"
        f"m 0 0 l {width} 0 l {width} {thick} l 0 {thick}{{\\p0}}",
        layer=0,
    )


def chip_legend_events(t0: float, t1: float) -> list[str]:
    """Two chip color swatches + labels (ibm_fez gold, ibm_kingston cyan) above the guide line."""
    out = []
    y = 1826
    # Gold swatch (ibm_fez)
    out.append(ev(
        t0, t1, "HUD",
        f"{{\\an7\\pos(192,{y + 8})\\p1\\1c{C_GOLD}\\1a&00&}}m 0 0 l 28 0 l 28 28 l 0 28{{\\p0}}",
        layer=1,
    ))
    out.append(hud_event(t0, t1, "ibm_fez", 236, y, style="Legend", size=44, color=C_GOLD))
    # Cyan swatch (ibm_kingston)
    x2 = 530
    out.append(ev(
        t0, t1, "HUD",
        f"{{\\an7\\pos({x2},{y + 8})\\p1\\1c{C_CYAN}\\1a&00&}}m 0 0 l 28 0 l 28 28 l 0 28{{\\p0}}",
        layer=1,
    ))
    out.append(hud_event(t0, t1, "ibm_kingston", x2 + 44, y, style="Legend", size=44, color=C_CYAN))
    return [x for x in out if x]


def timecode_events(act: int) -> list[str]:
    """Live master timecode mm:ss / 09:30 updating every second (hard cuts, no fades)."""
    start, end = ACT_WINDOWS[act]
    events = []
    dur_int = int(round(end - start))
    for k in range(dur_int):
        t0 = float(k)
        t1 = float(k + 1)
        master_sec = start + t0
        # Show 09:30 during the final half second at master end.
        disp = 570 if master_sec >= 569.5 else int(round(master_sec))
        txt = f"{disp // 60:02d}:{disp % 60:02d} / 09:30"
        events.append(hud_event(t0, t1, txt, 3648, 130, style="TC", size=48, color=C_MUTED,
                                an=9, fade=(0, 0), layer=3))
    return events


# ---------------------------------------------------------------------------
# Per-act HUD beats + live counters
# ---------------------------------------------------------------------------
def build_act_beats(act: int) -> list[str]:
    dur = ACT_WINDOWS[act][1] - ACT_WINDOWS[act][0]
    out: list[str] = []

    # Persistent guide line across the act
    out.append(guide_line_event(0.0, dur))

    if act == 1:
        # Beat 1: Prolog (0-22 s)
        out.append(hud_event(0.0, 22.0, "PROLOG · The Finite Fiber", 192, 130, size=68))
        out.append(hud_event(0.0, 22.0, "Re(s) = 1/2 · Zeta23: >2/3 simple · >5/6 distinct", 192, 240,
                             size=54, color=C_CYAN))
        out.append(hud_event(0.5, 22.0, f"critical line · {7} zero nodes sampled", 192, 1730,
                             style="Counter", size=54, color=C_SOFT_WHITE))
        # Beat 2: Multiplicity Barrier (22-55 s)
        out.append(hud_event(22.0, 55.0, "01 · The Multiplicity Barrier", 192, 130, size=68))
        out.append(hud_event(22.0, 55.0, "F_q[T] (smooth)  |  Z (discrete lattice, no linear derivation)",
                             192, 240, size=48, color=C_CYAN))
        out.append(hud_event(22.0, 55.0, "Stepanov 1969 · d^k/dx^k smooth vs. discrete lattice", 192, 1730,
                             style="Counter", size=54, color=C_SOFT_WHITE))
        # Beat 3: Lean-4 corpus (55-95 s)
        out.append(hud_event(55.0, 95.0, "01 · Machine-Checked Proof (Lean 4)", 192, 130, size=68))
        out.append(hud_event(55.0, 95.0, "Every algebraic step verified down to core logic", 192, 240,
                             size=54, color=C_CYAN))
        out.append(hud_event(55.0, 73.0, "Early c=2 probe: 122 counterexamples to the draft identity", 192, 1730,
                             style="Counter", size=50, color=C_AMBER))
        out.append(hud_event(73.0, 95.0, "Rebuilt proof: 4,876 theorems · 0 'sorry' gaps · 0 custom axioms",
                             192, 1730, style="Counter", size=48, color=C_GOLD))

    elif act == 2:
        # v2 pacing: brisk Bridge (0–15.3 s), Gauss (15.3–32.7 s), L^2 wave loops (32.7–85 s)
        out.append(hud_event(0.0, 15.3, "02 · Adelic Continuous Bridge", 192, 130, size=68))
        out.append(hud_event(0.0, 15.3, "AddCircle 1 sampled on Z/qZ (q = 5, 7, 11, 13)", 192, 240,
                             size=54, color=C_CYAN))
        q_steps = [(0.0, dur * 0.045, 5), (dur * 0.045, dur * 0.082, 7),
                   (dur * 0.082, dur * 0.118, 11), (dur * 0.118, 15.3, 13)]
        for a, b, qv in q_steps:
            out.append(hud_event(a, b, f"q = {qv} · sampled torsion points · discrete Fourier F_q",
                                 192, 1730, style="Counter", size=54, color=C_SOFT_WHITE))
        # Beat 2: Quadratic Gauss phases (15.3–32.7 s local)
        out.append(hud_event(15.3, 32.7, "02 · Quadratic Gauss Phases", 192, 130, size=68))
        out.append(hud_event(15.3, 32.7, "D_1 · F_13 in Z[ζ_13] · normalized Gauss-sum helices", 192, 240,
                             size=54, color=C_GOLD))
        out.append(hud_event(15.3, 32.7, "q = 13 · |G_k(13)| = 1 · 3D Fresnel helices in Mp_2(F_13)", 192, 1730,
                             style="Counter", size=54, color=C_SOFT_WHITE))
        # Beat 3: Finite Torus vs. L^2 wave loops (32.7–85 s local, 4 cycles of ~12.3 s)
        out.append(hud_event(32.7, 85.0, "02 · Finite Torus vs. L²", 192, 130, size=68))
        out.append(hud_event(32.7, 85.0, "finite_prime_torus_does_not_saturate_L2", 192, 240,
                             size=54, color=C_CYAN))
        loop_len = dur * 0.145
        loop_starts = [32.7 + k * loop_len for k in range(5)]
        for k in range(5):
            a = loop_starts[k]
            b = loop_starts[k + 1] if k + 1 < len(loop_starts) else 85.0
            if a >= 84.0:
                continue
            label = "wave loop (fast pulse)" if k == 4 else f"wave loop {k + 1}/4 (2-beat pulse)"
            out.append(hud_event(a, min(b, 85.0), f"L² modes k = 7..20 · {label}",
                                 192, 1730, style="Counter", size=54, color=C_SOFT_WHITE))

    elif act == 3:
        # Beat 1: Master Operator (0-20 s)
        out.append(hud_event(0.0, 20.0, "03 · The Master Operator", 192, 130, size=68))
        out.append(hud_event(0.0, 20.0, "W_q = Π_G · D_1 · F_q  (q = 13, EXP 073)", 192, 240,
                             size=56, color=C_CYAN))
        out.append(hud_event(0.0, 20.0, "U = D_1 · F_q unitary → σ_i = 1.000000 for all 13 modes", 192, 1730,
                             style="Counter", size=54, color=C_SOFT_WHITE))
        # Beat 2: Rank-2 Collapse (20-55 s) — live sigma_rest = 1 - alpha
        out.append(hud_event(20.0, 55.0, "03 · The Rank-2 Collapse", 192, 130, size=68))
        out.append(hud_event(20.0, 55.0, "q = 5 → 7 → 11 → 13 · σ = [1, 1, 0, …, 0] · rest < 10^-15",
                             192, 240, size=54, color=C_GOLD))
        # live counter events at 1s around collapse
        for k in range(20, 55):
            tl = float(k)
            t = tl / 80.0
            alpha = smootherstep(0.20, 0.72, t)
            rest = max(0.0, 1.0 - alpha)
            if rest < 1e-6:
                txt = "σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · rank 2"
            else:
                txt = f"σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = {rest:.6f}"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=54, color=C_SOFT_WHITE))
        # Beat 3: Finite Scope (55-80 s)
        out.append(hud_event(55.0, 80.0, "03 · Finite Scope", 192, 130, size=68))
        out.append(hud_event(55.0, 80.0, "W_q W_q† = Π_G · finite scope only (C^q)", 192, 240,
                             size=56, color=C_CYAN))
        for k in range(55, 80):
            tl = float(k)
            t = tl / 80.0
            alpha = smootherstep(0.20, 0.72, t)
            rest = max(0.0, 1.0 - alpha)
            if rest < 1e-6:
                txt = "σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings"
            else:
                txt = f"σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = {rest:.6f}"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=54, color=C_SOFT_WHITE))

    elif act == 4:
        # Beat 1: q=5 Quantum Random Walk (0-35 s)
        out.append(hud_event(0.0, 35.0, "04 · Quantum Random Walk", 192, 130, size=68))
        out.append(hud_event(0.0, 35.0, "5×5 walk grid · depth L = 2 · peak 42.7% vs. 25% uniform noise",
                             192, 240, size=52, color=C_CYAN))
        out.append(hud_event(0.0, 35.0, "statevector resonance L = 2 · pillars are schematic", 192, 1730,
                             style="Counter", size=54, color=C_SOFT_WHITE))
        # Beat 2: ibm_fez hardware (35-60 s)
        out.append(hud_event(35.0, 60.0, "04 · ibm_fez Hardware", 192, 130, size=68))
        out.append(hud_event(35.0, 60.0, "depth-2 peak: 98.1% · phase error 0.07–0.38%",
                             192, 240, size=52, color=C_GOLD))
        out.append(hud_event(35.0, 60.0, "IBM depth-2 statistic · animation remains schematic", 192, 1730,
                             style="Counter", size=48, color=C_SOFT_WHITE))
        # Beat 3: Dual-QPU Galois Separation q=31 (60-95 s) — live sep interpolation
        out.append(hud_event(60.0, 95.0, "04 · Dual-Chip Galois Separation", 192, 130, size=68))
        out.append(hud_event(60.0, 95.0, "q = 31 · Left ring: ibm_fez  |  Right ring: ibm_kingston",
                             192, 240, size=50, color=C_CYAN))
        # Clear pillar-color legend (gold = k=0 invariant, violet = k=2 orthogonal)
        out.append(ev(60.0, 95.0, "HUD",
                      f"{{\\an7\\pos(192,1834)\\p1\\1c{C_GOLD}\\1a&00&}}m 0 0 l 28 0 l 28 28 l 0 28{{\\p0}}",
                      layer=1))
        out.append(hud_event(60.0, 95.0, "k=0 invariant (gold)", 236, 1826, style="Legend", size=44, color=C_GOLD))
        out.append(ev(60.0, 95.0, "HUD",
                      f"{{\\an7\\pos(780,1834)\\p1\\1c{C_VIOLET}\\1a&00&}}m 0 0 l 28 0 l 28 28 l 0 28{{\\p0}}",
                      layer=1))
        out.append(hud_event(60.0, 95.0, "k=2 orthogonal (violet)", 824, 1826, style="Legend", size=44, color=C_VIOLET))
        for k in range(60, 95):
            tl = float(k)
            t = tl / 95.0
            mit_blend = min(1.0, max(0.0, (t - 0.62) / 0.25))
            mit_s = mit_blend * mit_blend * (3.0 - 2.0 * mit_blend)
            f_sep = (1.0 - mit_s) * EXP089_FEZ["sep_base"] + mit_s * EXP089_FEZ["sep_mit"]
            k_sep = (1.0 - mit_s) * EXP089_KINGSTON["sep_base"] + mit_s * EXP089_KINGSTON["sep_mit"]
            txt = f"sector gap (inv − ortho):  ibm_fez {f_sep:.2f}  |  ibm_kingston {k_sep:.2f}"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=50, color=C_SOFT_WHITE))

    elif act == 5:
        # Beat 1: Artin-Schreier / Deligne (0-35 s)
        out.append(hud_event(0.0, 35.0, "05 · Artin–Schreier", 192, 130, size=68))
        out.append(hud_event(0.0, 35.0, "|S(x³ + ax)| ≤ 2√q · Deligne bound (EXP 064)", 192, 240,
                             size=56, color=C_CYAN))
        for k in range(0, 35):
            tl = float(k)
            t = tl / 110.0
            progress = min(1.0, t * 1.35)
            n_paths = max(1, int(progress * 53))
            txt = f"q = 53 · step {n_paths:02d}/53 · completed endpoint a=43: ratio 0.94 (bound 1)"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=48, color=C_SOFT_WHITE))
        # Beat 2: Wigner Semicircle (35-70 s)
        out.append(hud_event(35.0, 70.0, "05 · Wigner Semicircle", 192, 130, size=68))
        out.append(hud_event(35.0, 70.0, "q ≤ 1009 · semicircle moments: 1/4 · 1/8 · 5/64",
                             192, 240, size=54, color=C_GOLD))
        out.append(hud_event(35.0, 70.0, "cubic jump at q ≡ 1 (mod 3) · semicircle match (max D_KS = 0.05)",
                             192, 1730, style="Counter", size=46, color=C_SOFT_WHITE))
        # Beat 3: GUE Level Spacing + stretched Deligne cylinder (70-110 s)
        out.append(hud_event(70.0, 110.0, "05 · GUE Level Spacing", 192, 130, size=68))
        out.append(hud_event(70.0, 110.0, "52 unfolded zeros · observed fraction s < 0.2: 0.00 · C = 1.49",
                             192, 240, size=54, color=C_CYAN))
        out.append(hud_event(68.0, 110.0,
                             "3rd axis: parameter a ∈ [0, 52]; paths illustrative of completed sums",
                             192, 332, style="Legend", size=40, color=C_GOLD, fade=(450, 0)))
        out.append(hud_event(70.0, 110.0,
                             "52 zeros · mean spacing 1.00 · min spacing 0.39 · form-factor dip 0.01",
                             192, 1730, style="Counter", size=48, color=C_SOFT_WHITE))

    elif act == 6:
        # Clear bar-color legend + row & audio mapping (replaces misleading chip swatches)
        def act6_legend_events(t0: float, t1: float) -> list[str]:
            ev_list = []
            y = 1826
            # Gold: 5 target peaks
            ev_list.append(ev(t0, t1, "HUD",
                              f"{{\\an7\\pos(192,{y + 8})\\p1\\1c{C_GOLD}\\1a&00&}}m 0 0 l 24 0 l 24 24 l 0 24{{\\p0}}",
                              layer=1))
            ev_list.append(hud_event(t0, t1, "5 target peaks", 228, y, style="Legend", size=40, color=C_GOLD))
            # Red/Amber: 27 noise bins
            ev_list.append(ev(t0, t1, "HUD",
                              f"{{\\an7\\pos(640,{y + 8})\\p1\\1c{C_AMBER}\\1a&00&}}m 0 0 l 24 0 l 24 24 l 0 24{{\\p0}}",
                              layer=1))
            ev_list.append(hud_event(t0, t1, "27 noise bins", 676, y, style="Legend", size=40, color=C_AMBER))
            # Cyan: Markovian prediction
            ev_list.append(ev(t0, t1, "HUD",
                              f"{{\\an7\\pos(1060,{y + 8})\\p1\\1c{C_CYAN}\\1a&00&}}m 0 0 l 24 0 l 24 24 l 0 24{{\\p0}}",
                              layer=1))
            ev_list.append(hud_event(t0, t1, "Markov model (illustrative shape)", 1096, y, style="Legend", size=40, color=C_CYAN))
            return [x for x in ev_list if x]

        # Beat 1: Physical Frontier N=31 (0-35 s)
        out.append(hud_event(0.0, 35.0, "06 · Physical Frontier (N = 31)", 192, 130, size=68))
        out.append(hud_event(0.0, 35.0, "Front row: ibm_fez (left audio)  |  Back row: ibm_kingston (right audio)",
                             192, 240, size=48, color=C_CYAN))
        out.append(hud_event(0.0, 85.0, "Sonification of QPE counts · bars raw; exact-five summaries corrected",
                             192, 326, style="Legend", size=40, color=C_GOLD))
        out.extend(act6_legend_events(0.0, 85.0))
        for k in range(0, 35):
            tl = float(k)
            t = tl / 105.0
            mit_raw = min(1.0, max(0.0, (t - 0.35) / 0.40))
            mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)
            f_v = (1.0 - mit_s) * EXP089_FEZ["base_exact5"] + mit_s * EXP089_FEZ["mit_exact5"]
            k_v = (1.0 - mit_s) * EXP089_KINGSTON["base_exact5"] + mit_s * EXP089_KINGSTON["mit_exact5"]
            txt = (f"5-peak signal:  fez {f_v:.2f}  |  kingston {k_v:.2f}  ·  "
                   f"Markov 0.43 / 0.52  ·  uniform exact-five 5/32")
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=46, color=C_SOFT_WHITE))
        # Beat 2: XY4 + Pauli Twirling + RO (35-70 s)
        out.append(hud_event(35.0, 70.0, "06 · Error Mitigation & Measured Counts", 192, 130, size=68))
        out.append(hud_event(35.0, 70.0, "Front: ibm_fez (z = 6.3)  |  Back: ibm_kingston (z = 18.7)",
                             192, 240, size=50, color=C_GOLD))
        for k in range(35, 70):
            tl = float(k)
            t = tl / 105.0
            mit_raw = min(1.0, max(0.0, (t - 0.35) / 0.40))
            mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)
            f_v = (1.0 - mit_s) * EXP089_FEZ["base_exact5"] + mit_s * EXP089_FEZ["mit_exact5"]
            k_v = (1.0 - mit_s) * EXP089_KINGSTON["base_exact5"] + mit_s * EXP089_KINGSTON["mit_exact5"]
            txt = f"5-peak signal:  fez {f_v:.2f}  |  kingston {k_v:.2f}  ·  signal clears random noise"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=46, color=C_SOFT_WHITE))
        # Beat 3: The Open Horizon (70-105 s)
        out.append(hud_event(70.0, 105.0, "The Open Horizon", 192, 130, size=68))
        out.append(hud_event(70.0, 105.0, "The Finite Fiber · 2026", 192, 240,
                             size=54, color=C_CYAN))
        for k in range(70, 85):
            tl = float(k)
            t = tl / 105.0
            mit_s = smoothstep(0.35, 0.75, t)
            f_v = (1.0 - mit_s) * EXP089_FEZ["base_exact5"] + mit_s * EXP089_FEZ["mit_exact5"]
            k_v = (1.0 - mit_s) * EXP089_KINGSTON["base_exact5"] + mit_s * EXP089_KINGSTON["mit_exact5"]
            txt = f"corrected exact-five: fez {f_v:.2f} | kingston {k_v:.2f} · gap to Markov model stays open"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=46, color=C_SOFT_WHITE))
        # Clean archival credits at the very end
        out.append(hud_event(85.0, 105.0,
                             "Hardware: IBM Quantum ibm_fez & ibm_kingston (10 physical qubits, N = 31, depth ~943)",
                             192, 1650, style="Counter", size=44, color=C_SOFT_WHITE))
        out.append(hud_event(85.0, 105.0,
                             "EXP 060–089 · Lean 4 machine-checked finite-field core",
                             192, 1735, style="Counter", size=44, color=C_MUTED))
    return [x for x in out if x]


def bridge_events(act: int) -> list[str]:
    """On-screen transition banners spanning the crossfaded act boundaries."""
    captions = {
        1: "Breaking the barrier: from multiplicity to phase",
        2: "Projecting onto two degrees of freedom",
        3: "Two directions become a walk",
        4: "From discrete symmetry to random spectra",
        5: "Beyond the spectrum: memory at the horizon",
    }
    dur = ACT_WINDOWS[act][1] - ACT_WINDOWS[act][0]
    out: list[str] = []
    if act in captions:
        # End of this act (fade in during the last 2.2 s)
        txt = captions[act]
        out.append(ev(dur - 2.2, dur, "Bridge",
                      f"{{\\an8\\pos(1920,340)\\fad(500,0)}}" + txt, layer=4))
    if act > 1 and (act - 1) in captions:
        # Start of this act (continue the same banner, fade out over first 2.2 s)
        txt = captions[act - 1]
        out.append(ev(0.0, 2.2, "Bridge",
                      f"{{\\an8\\pos(1920,340)\\fad(0,600)}}" + txt, layer=4))
    return out


def build_act_ass(act: int, all_entries: list[tuple[float, float, str]]) -> str:
    start, end = ACT_WINDOWS[act]
    dur = end - start
    lines = [ass_header()]

    # HUD events (beats + guide line + timecode + transition bridges)
    for ev_line in build_act_beats(act):
        if ev_line:
            lines.append(ev_line)
    for ev_line in bridge_events(act):
        if ev_line:
            lines.append(ev_line)
    for ev_line in timecode_events(act):
        if ev_line:
            lines.append(ev_line)

    # Subtitle captions for this act (clip to window, local times)
    for t0, t1, text in all_entries:
        a = max(t0, start)
        b = min(t1, end)
        if b - a < 0.25:
            continue
        local0 = a - start
        local1 = b - start
        wrapped = wrap_caption(text, max_chars=84)
        if not wrapped:
            continue
        max_len = max(len(x) for x in wrapped)
        fsize = subtitle_fontsize(max_len, n_lines=len(wrapped))
        # libass treats unescaped braces as override tags; normalize math braces explicitly.
        def _uss(s: str) -> str:
            return s.replace("{", "[").replace("}", "]")
        ass_text = "\\N".join(_uss(line) for line in wrapped)
        lines.append(ev(
            local0, local1, "Sub",
            f"{{\\an2\\pos(1920,2030)\\fs{fsize}}}" + ass_text,
            layer=2,
        ))

    return "\n".join(lines) + "\n"


def main():
    srt12 = parse_srt(BASE_DIR / "overlays_acts1_2_en.srt")
    srt36 = parse_srt(BASE_DIR / "overlays_acts3_6_verified_en.srt")
    # srt36 times are relative to 03:00 (180 s master)
    srt36_master = [(t0 + 180.0, t1 + 180.0, txt) for (t0, t1, txt) in srt36]
    all_entries = sorted(srt12 + srt36_master, key=lambda e: e[0])

    # Normalisation is output-only: never rewrite the editorial source SRTs.
    master_srt_text = []
    for i, (t0, t1, txt) in enumerate(all_entries, 1):
        # Master SRT: wrap long lines similarly for players
        lines = wrap_caption(txt, max_chars=92)
        def ts(t: float) -> str:
            ms = int(round(t * 1000))
            h = ms // 3600000; ms %= 3600000
            m = ms // 60000; ms %= 60000
            s = ms // 1000; c = ms % 1000
            return f"{h:02d}:{m:02d}:{s:02d},{c:03d}"
        master_srt_text.append(f"{i}\n{ts(t0)} --> {ts(t1)}\n" + "\n".join(lines) + "\n")
    (BASE_DIR / "the_finite_fiber_9m30s_master_en.srt").write_text(
        "\n".join(master_srt_text), encoding="utf-8"
    )

    # Per-act ASS files
    for act in range(1, 7):
        content = build_act_ass(act, all_entries)
        out_path = BASE_DIR / f"hud_act{act}.ass"
        out_path.write_text(content, encoding="utf-8")
        n_events = sum(1 for ln in content.splitlines() if ln.startswith("Dialogue:"))
        print(f"Wrote {out_path.name}: {n_events} events, {len(content)} bytes")
        # Also write HUD-only variant (no Sub/Bridge/Timecode) for unified lesson compositing
        hud_lines = [ass_header()]
        for ev_line in build_act_beats(act):
            if ev_line:
                hud_lines.append(ev_line)
        for ev_line in timecode_events(act):
            if ev_line:
                hud_lines.append(ev_line)
        hud_only_dir = BASE_DIR / "unified" / "hud_only"
        hud_only_dir.mkdir(parents=True, exist_ok=True)
        (hud_only_dir / f"hud_only_act{act}.ass").write_text("\n".join(hud_lines) + "\n", encoding="utf-8")

    # Also write per-act standalone SRTs (English, act-local)
    for act in range(1, 7):
        start, end = ACT_WINDOWS[act]
        act_entries = []
        for t0, t1, txt in all_entries:
            a, b = max(t0, start), min(t1, end)
            if b - a < 0.25:
                continue
            act_entries.append((a - start, b - start, "\n".join(wrap_caption(txt, max_chars=92))))
        p = BASE_DIR / f"subtitles_act{act}_en.srt"
        p.write_text(format_srt(act_entries), encoding="utf-8")
        print(f"Wrote {p.name}: {len(act_entries)} cues")


if __name__ == "__main__":
    main()
