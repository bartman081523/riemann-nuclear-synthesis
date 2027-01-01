# The Finite Fiber — Scripts, Overlays, Subtitles & README Archive
*(Bundled for Gemini critical review because web attachment limits ~10 files per prompt.)*

---

## REVIEW_PACKAGE_README.md — README & user feedback & constraints

```markdown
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

```

---

## render_finite_fiber_proto.py — Master audio-visual engine (6 acts)

```python
#!/usr/bin/env python3
"""
The Finite Fiber — 4K 10-bit HDR ModernGL/GLSL Renderer (Acts 1-6)

Turn-11 production pipeline:
  - 4-stage Dual-Kawase bloom chain (1/2 -> 1/4 -> 1/8 -> 1/16)
  - True 10-bit output path (rgbf16le -> hevc_nvenc/p010le or libx265/yuv420p10le)
  - Depth of field + exponential depth fog in the filament shaders
  - 1.35 px minimum filament width against sub-pixel aliasing
  - Act 3 helices on n_curve = 256 with Catmull-Rom interpolation
  - Subtle reference plane (y = -0.8, HDR energy 0.04-0.07) under Acts 4 & 6
  - Semantic HDR luminance budget (grid < 0.12, theory 0.6-0.9,
    fluctuations 0.3-0.8, core invariants 2.4-3.8)
  - Radial vignette (1.0 - 0.22 * |uv_c|^2, clamped to [0.72, 1.0])
  - Hermite/smoothstep camera splines with 3-4 s breathing holds, FOV breathing
    (42 deg -> 36 deg) and the Act 3->4 / Act 5->6 match cuts
  - Text, formulas and live counters are never drawn in this HDR pass; they are
    composited afterwards as alpha overlays (Manim -t / libass / ffmpeg overlay).

Usage:
  python3 render_finite_fiber_proto.py --act 3 --4k --nvenc --full \
      --out finite_fiber_act3_4k60_10bit.mp4
  python3 render_finite_fiber_proto.py --act 6 --preview --dump-frame 0.5
"""

import argparse
import json
import math
import os
import subprocess
import numpy as np
import moderngl

# ============================================================================
# 1. VERIFIED EXP-089 FALLBACK DATA & FLEXIBLE JSON LOADER
# ============================================================================

QPE31_PEAK_BINS = [0, 6, 13, 19, 26]

# EXP-089 ledger values (RO-normalised analysis values and exact-5 masses)
EXP089_DEFAULTS = {
    "fez": {
        "galois_inv_base": 0.82400, "galois_ortho_base": 0.22125,
        "galois_inv_mit": 0.78400,  "galois_ortho_mit": 0.29750,
        "markov_exact5": 0.43079,
        "base_exact5": 0.16946,     # Baseline + RO (z = 2.30)
        "mit_exact5": 0.19262,      # XY4 + Twirl + RO (z = 6.33)
    },
    "kingston": {
        "galois_inv_base": 0.86975, "galois_ortho_base": 0.15950,
        "galois_inv_mit": 0.85075,  "galois_ortho_mit": 0.24275,
        "markov_exact5": 0.52477,
        "base_exact5": 0.20976,     # Baseline + RO (z = 9.32)
        "mit_exact5": 0.26383,      # XY4 + Twirl + RO (z = 18.74)
    },
}


def _counts_to_32bins(counts_dict: dict) -> np.ndarray:
    """Convert Qiskit counts (bit strings or integer keys) to a normalised 32-bin array."""
    arr = np.zeros(32, dtype=np.float64)
    total = 0.0
    for k, v in counts_dict.items():
        if isinstance(k, str):
            k_clean = k.strip().split()[-1]
            idx = int(k_clean, 2) if set(k_clean) <= {"0", "1"} else int(k_clean)
        else:
            idx = int(k)
        if 0 <= idx < 32:
            arr[idx] += float(v)
            total += float(v)
    return arr / total if total > 0 else arr


def _synthetic_32bins_from_exact5(exact5_mass: float, seed: int) -> np.ndarray:
    """Deterministic 32-bin fallback distribution with exact-5 mass."""
    rng = np.random.default_rng(seed)
    bins = np.zeros(32, dtype=np.float64)
    peak_weights = np.array([1.05, 0.98, 1.02, 0.96, 0.99], dtype=np.float64)
    peak_weights /= peak_weights.sum()
    for b, w in zip(QPE31_PEAK_BINS, peak_weights):
        bins[b] = exact5_mass * w

    rem = max(0.0, 1.0 - exact5_mass)
    non_peaks = [i for i in range(32) if i not in QPE31_PEAK_BINS]
    noise = rng.uniform(0.7, 1.3, size=len(non_peaks))
    noise /= noise.sum()
    for i, w in zip(non_peaks, noise):
        bins[i] = rem * w
    return bins


def load_qpu_backend_data(json_path: str | None, backend_key: str) -> dict:
    """Load real EXP-089 raw data if present; otherwise fall back to documented ledger values."""
    d = dict(EXP089_DEFAULTS[backend_key])
    seed_base = 101 if backend_key == "fez" else 202
    d["bins_base"] = _synthetic_32bins_from_exact5(d["base_exact5"], seed_base)
    d["bins_mit"] = _synthetic_32bins_from_exact5(d["mit_exact5"], seed_base + 1)
    d["bins_markov"] = _synthetic_32bins_from_exact5(d["markov_exact5"], seed_base + 2)
    d["source"] = "embedded EXP-089 ledger"

    if not json_path or not os.path.isfile(json_path):
        return d

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        for src_key, dst_key in [
            ("baseline_arm0_counts", "bins_base"),
            ("mitigated_arm0_counts", "bins_mit"),
            ("arm0_baseline", "bins_base"),
            ("arm0_mitigated", "bins_mit"),
        ]:
            if src_key in raw and isinstance(raw[src_key], dict):
                d[dst_key] = _counts_to_32bins(raw[src_key])
                d["source"] = os.path.basename(json_path)

        if "baseline" in raw and isinstance(raw["baseline"], dict):
            b_arm = raw["baseline"].get("arm0", raw["baseline"])
            if isinstance(b_arm, dict) and "counts" in b_arm:
                d["bins_base"] = _counts_to_32bins(b_arm["counts"])
                d["source"] = os.path.basename(json_path)
        if "mitigated" in raw and isinstance(raw["mitigated"], dict):
            m_arm = raw["mitigated"].get("arm0", raw["mitigated"])
            if isinstance(m_arm, dict) and "counts" in m_arm:
                d["bins_mit"] = _counts_to_32bins(m_arm["counts"])
                d["source"] = os.path.basename(json_path)

        for k in ("galois_inv_base", "galois_ortho_base", "galois_inv_mit", "galois_ortho_mit"):
            if k in raw:
                d[k] = float(raw[k])

        # EXP-089 raw schema: raw_counts_baseline / raw_counts_xy4_twirl
        rb = raw.get("raw_counts_baseline")
        rm = raw.get("raw_counts_xy4_twirl")
        if isinstance(rb, dict) and isinstance(rb.get("arm0_n31_qpe_opt"), dict):
            d["bins_base"] = _counts_to_32bins(rb["arm0_n31_qpe_opt"])
            d["source"] = os.path.basename(json_path)
        if isinstance(rm, dict) and isinstance(rm.get("arm0_n31_qpe_opt"), dict):
            d["bins_mit"] = _counts_to_32bins(rm["arm0_n31_qpe_opt"])
            d["source"] = os.path.basename(json_path)

        # Exact-5 masses from raw counts (4000 shots per arm)
        if isinstance(rb, dict) and isinstance(rb.get("arm0_n31_qpe_opt"), dict):
            d["raw_base_exact5"] = float(sum(d["bins_base"][b] for b in QPE31_PEAK_BINS))
        if isinstance(rm, dict) and isinstance(rm.get("arm0_n31_qpe_opt"), dict):
            d["raw_mit_exact5"] = float(sum(d["bins_mit"][b] for b in QPE31_PEAK_BINS))

        def _p0_arm(block, arm):
            counts = block.get(arm) if isinstance(block, dict) else None
            if not isinstance(counts, dict):
                return None
            total = sum(float(v) for v in counts.values())
            return float(counts.get("0", 0)) / total if total > 0 else None

        for block, suffix in ((rb, "base"), (rm, "mit")):
            inv = _p0_arm(block, "arm2_q31_galois_inv")
            ort = _p0_arm(block, "arm3_q31_galois_ortho_k2")
            if inv is not None:
                d[f"galois_inv_{suffix}"] = inv
            if ort is not None:
                d[f"galois_ortho_{suffix}"] = ort
    except Exception as exc:
        print(f"[Warning] Could not fully parse {json_path} ({exc}) -> fallback active.")

    return d


# ============================================================================
# 2. GEOMETRY GENERATORS FOR ACTS 1-6
# ============================================================================

def _add_seg(segments: list, p0, p1, color, energy: float, width: float):
    segments.append(np.array([
        p0[0], p0[1], p0[2],
        p1[0], p1[1], p1[2],
        color[0], color[1], color[2],
        energy, width
    ], dtype=np.float32))


def build_weil_operators(q: int):
    idx = np.arange(q, dtype=np.int64)
    zeta = np.exp(2j * np.pi / q)
    F_q = (zeta ** np.outer(idx, idx)) / np.sqrt(q)
    D_1 = np.diag(zeta ** ((idx * idx) % q))

    Pi_G = np.zeros((q, q), dtype=np.complex128)
    for a in range(1, q):
        M_a = np.zeros((q, q), dtype=np.complex128)
        for x in range(q):
            M_a[(a * x) % q, x] = 1.0
        Pi_G += M_a
    Pi_G /= (q - 1)

    U = D_1 @ F_q
    return U, Pi_G @ U


# ----------------------------------------------------------------------------
# 2B. ACTS 1 & 2 — DETERMINISTIC VECTOR HELPERS & GEOMETRY GENERATORS
# ----------------------------------------------------------------------------

ACT_FULL_DURATIONS = {
    1: 95.0,   # 00:00 - 01:35 (Prolog + Multiplicity Barrier + 122 counterexamples)
    2: 85.0,   # 01:35 - 03:00 (Adelic Bridge + D_1*F_q helices + L^2 pullback)
    3: 80.0,   # 03:00 - 04:20
    4: 95.0,   # 04:20 - 05:55
    5: 110.0,  # 05:55 - 07:45
    6: 105.0,  # 07:45 - 09:30
}

_ACT1_GRAPH_CACHE = None


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = max(0.0, min(1.0, (x - edge0) / max(1e-9, edge1 - edge0)))
    return u * u * (3.0 - 2.0 * u)


def _smootherstep(edge0: float, edge1: float, x: float) -> float:
    u = max(0.0, min(1.0, (x - edge0) / max(1e-9, edge1 - edge0)))
    return u * u * u * (u * (6.0 * u - 15.0) + 10.0)


def _pack_segs(p0, p1, color, energy, width) -> np.ndarray:
    """Vectorised packing into the exact 11-float HDR instance format."""
    p0 = np.asarray(p0, dtype=np.float32).reshape(-1, 3)
    p1 = np.asarray(p1, dtype=np.float32).reshape(-1, 3)
    n = len(p0)
    if n == 0:
        return np.zeros((0, 11), dtype=np.float32)

    c = np.asarray(color, dtype=np.float32)
    c_arr = np.broadcast_to(c.reshape(1, 3), (n, 3)) if c.ndim == 1 else c.reshape(n, 3)

    e = np.asarray(energy, dtype=np.float32)
    e_arr = np.full((n, 1), float(e), dtype=np.float32) if e.ndim == 0 else e.reshape(n, 1)

    w = np.asarray(width, dtype=np.float32)
    w_arr = np.full((n, 1), float(w), dtype=np.float32) if w.ndim == 0 else w.reshape(n, 1)

    return np.concatenate([p0, p1, c_arr, e_arr, w_arr], axis=1).astype(np.float32)


def _rotate_y(pts: np.ndarray, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    r_mat = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float32)
    return (pts @ r_mat.T).astype(np.float32)


def _circle_segs(
    radius: float,
    n_seg: int,
    plane: str,
    color,
    energy: float,
    width: float,
    z_offset: float = 0.0,
) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * np.pi, n_seg + 1, dtype=np.float32)
    ca, sa = radius * np.cos(ang), radius * np.sin(ang)
    zeros = np.full_like(ca, z_offset)
    if plane == "xy":
        pts = np.column_stack([ca, sa, zeros])
    elif plane == "xz":
        pts = np.column_stack([ca, zeros, sa])
    else:  # "yz"
        pts = np.column_stack([zeros, ca, sa])
    return _pack_segs(pts[:-1], pts[1:], color, energy, width)


def _node_cross_segs(centers: np.ndarray, half_size: float, color, energy, width) -> np.ndarray:
    """Tiny 2-axis star crosses as glowing node points without a separate point shader."""
    dx = np.array([half_size, 0.0, 0.0], dtype=np.float32)
    dy = np.array([0.0, half_size, 0.0], dtype=np.float32)
    s_h = _pack_segs(centers - dx, centers + dx, color, energy, width)
    s_v = _pack_segs(centers - dy, centers + dy, color, energy, width)
    return np.vstack([s_h, s_v])


def _ref_plane_segs(x0, x1, z0, z1, n_x, n_z, y, color, energy, width) -> np.ndarray:
    """Subtle reference-plane grid (HDR energy 0.04-0.07) at height y."""
    xs = np.linspace(x0, x1, n_x, dtype=np.float32)
    zs = np.linspace(z0, z1, n_z, dtype=np.float32)
    p0_z = np.column_stack([xs, np.full(n_x, y, dtype=np.float32), np.full(n_x, z0, dtype=np.float32)])
    p1_z = np.column_stack([xs, np.full(n_x, y, dtype=np.float32), np.full(n_x, z1, dtype=np.float32)])
    p0_x = np.column_stack([np.full(n_z, x0, dtype=np.float32), np.full(n_z, y, dtype=np.float32), zs])
    p1_x = np.column_stack([np.full(n_z, x1, dtype=np.float32), np.full(n_z, y, dtype=np.float32), zs])
    return np.vstack([
        _pack_segs(p0_z, p1_z, color, energy, width),
        _pack_segs(p0_x, p1_x, color, energy, width),
    ])


def _dashed_line_x(x0, x1, y, z, n_dash, color, energy, width) -> np.ndarray:
    edges = np.linspace(x0, x1, 2 * n_dash + 1, dtype=np.float32)
    p0 = np.column_stack([edges[0:-1:2], np.full(n_dash, y, dtype=np.float32), np.full(n_dash, z, dtype=np.float32)])
    p1 = np.column_stack([edges[1::2], np.full(n_dash, y, dtype=np.float32), np.full(n_dash, z, dtype=np.float32)])
    return _pack_segs(p0, p1, color, energy, width)


def _catmull_rom_open(ctrl: np.ndarray, n_out: int) -> np.ndarray:
    """Uniform open Catmull-Rom interpolation through ctrl (n, 3) -> (n_out, 3)."""
    ctrl = np.asarray(ctrl, dtype=np.float64)
    n = len(ctrl)
    ext = np.vstack([ctrl[:1], ctrl, ctrl[-1:]])
    s = np.linspace(0.0, n - 1, n_out, dtype=np.float64)
    seg = np.minimum(np.floor(s).astype(int), n - 2)
    u = (s - seg)[:, None]
    p0 = ext[seg]
    p1 = ext[seg + 1]
    p2 = ext[seg + 2]
    p3 = ext[seg + 3]
    u2, u3 = u * u, u * u * u
    out = 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )
    return out.astype(np.float32)


def _get_act1_graph() -> dict:
    """Deterministic 340-node Lean-4 graph + 122 counterexample vectors."""
    global _ACT1_GRAPH_CACHE
    if _ACT1_GRAPH_CACHE is not None:
        return _ACT1_GRAPH_CACHE

    rng = np.random.default_rng(86)
    n_nodes = 340
    idx = np.arange(n_nodes, dtype=np.float64)
    golden = math.pi * (3.0 - math.sqrt(5.0))

    y = 1.0 - 2.0 * (idx + 0.5) / n_nodes
    r_lat = np.sqrt(np.maximum(0.0, 1.0 - y * y))
    th = golden * idx
    radii = 1.50 + 0.32 * rng.uniform(0.0, 1.0, size=n_nodes)
    nodes = np.column_stack([
        radii * r_lat * np.cos(th),
        radii * y,
        radii * r_lat * np.sin(th),
    ]).astype(np.float32)

    u_list, v_list = [], []
    for i in range(n_nodes):
        u_list.extend([i, i, i])
        v_list.extend([
            (i + 1) % n_nodes,
            (i + 17) % n_nodes,
            int(rng.integers(0, n_nodes)),
        ])
    edge_u = np.array(u_list, dtype=np.int32)
    edge_v = np.array(v_list, dtype=np.int32)

    hub_targets = np.linspace(0, n_nodes - 1, 16, dtype=np.int32)

    ce_dirs = rng.normal(size=(122, 3)).astype(np.float32)
    ce_dirs /= (np.linalg.norm(ce_dirs, axis=1, keepdims=True) + 1e-9)
    ce_lengths = rng.uniform(1.15, 1.98, size=122).astype(np.float32)

    _ACT1_GRAPH_CACHE = {
        "nodes": nodes,
        "edge_u": edge_u,
        "edge_v": edge_v,
        "hub_targets": hub_targets,
        "ce_dirs": ce_dirs,
        "ce_lengths": ce_lengths,
    }
    return _ACT1_GRAPH_CACHE


def build_act1_geometry(t: float) -> np.ndarray:
    """
    Prolog & Act 1 (00:00-01:35):
      - t in [0.000, 0.232): Prolog 'The Finite Fiber' — critical line Re(s) = 1/2 + zero nodes
      - t in [0.232, 0.579): Chapter 01 'The Multiplicity Barrier' — F_q[T] smooth vs. Z fractured
      - t in [0.579, 1.000]: 340 Lean-4 nodes, 122 counterexamples -> filter -> 0 sorry
    """
    chunks = []

    w_prolog = 1.0 - _smoothstep(0.205, 0.248, t)
    w_barrier = _smoothstep(0.215, 0.260, t) * (1.0 - _smoothstep(0.550, 0.598, t))
    w_graph = _smoothstep(0.555, 0.610, t)

    # --- Phase A: Prolog (critical line & Zeta23 anchor) ---
    if w_prolog > 0.01:
        xs = np.linspace(-2.9, 2.9, 65, dtype=np.float32)
        pts_line = np.column_stack([xs, np.zeros_like(xs), np.zeros_like(xs)])
        chunks.append(_pack_segs(pts_line[:-1], pts_line[1:], (0.18, 0.72, 0.95), 0.85 * w_prolog, 0.014))

        for y_off, e_mul in [(0.42, 0.10), (-0.42, 0.10), (0.78, 0.08), (-0.78, 0.08)]:
            p_env = np.column_stack([xs, np.full_like(xs, y_off), np.zeros_like(xs)])
            chunks.append(_pack_segs(p_env[:-1], p_env[1:], (0.28, 0.58, 0.85), e_mul * w_prolog, 0.005))

        zero_x = np.array([-2.15, -1.48, -0.82, -0.18, 0.42, 1.15, 1.92], dtype=np.float32)
        for i, zx in enumerate(zero_x):
            pulse = 0.65 + 0.35 * math.sin(t * 28.0 - i * 0.95)
            center = np.array([[zx, 0.0, 0.0]], dtype=np.float32)
            chunks.append(_node_cross_segs(center, 0.055 + 0.025 * pulse, (1.00, 0.78, 0.36), 2.6 * pulse * w_prolog, 0.014))
            ring = _circle_segs(0.11 + 0.04 * pulse, 28, "xy", (1.00, 0.78, 0.36), 0.55 * pulse * w_prolog, 0.005)
            ring[:, [0, 3]] += zx
            chunks.append(ring)

    # --- Phase B: Split scene 'The Multiplicity Barrier' (F_q[T] vs. Z) ---
    if w_barrier > 0.01:
        u_deriv = _smoothstep(0.26, 0.53, t)

        chunks.append(_pack_segs([[0.0, -1.45, 0.0]], [[0.0, 1.45, 0.0]], (0.40, 0.52, 0.68), 0.10 * w_barrier, 0.005))

        u_l = np.linspace(-1.35, 1.35, 96, dtype=np.float32)
        x_l = -1.65 + 0.88 * u_l
        p0_val = 0.52 * (u_l**4 - 1.6 * u_l**2 + 0.64) - 0.15
        p1_val = 0.28 * (4.0 * u_l**3 - 3.2 * u_l) - 0.15
        p2_val = 0.08 * (12.0 * u_l**2 - 3.2) - 0.15

        blend1 = _smoothstep(0.05, 0.52, u_deriv)
        blend2 = _smoothstep(0.50, 0.96, u_deriv)
        curves_left = [
            (p0_val, -0.22, (0.18, 0.72, 0.95), (1.05 - 0.35 * blend1) * w_barrier, 0.013),
            ((1.0 - blend1) * p0_val + blend1 * p1_val, 0.0, (0.10, 0.85, 0.78), (0.40 + 1.05 * blend1) * w_barrier, 0.012),
            ((1.0 - blend2) * p1_val + blend2 * p2_val, 0.22, (1.00, 0.78, 0.36), (0.20 + 1.45 * blend2) * w_barrier, 0.013),
        ]
        for y_vals, z_off, col, en, wd in curves_left:
            pts = np.column_stack([x_l, y_vals, np.full_like(x_l, z_off)])
            chunks.append(_pack_segs(pts[:-1], pts[1:], col, en, wd))

        for ur in (-math.sqrt(0.8), math.sqrt(0.8)):
            xr = -1.65 + 0.88 * ur
            chunks.append(_pack_segs([[xr, -0.65, 0.0]], [[xr, 0.55, 0.0]], (1.00, 0.78, 0.36), 0.35 * w_barrier, 0.004))

        z_int = np.arange(-5, 6, dtype=np.float32)
        x_r = 1.65 + 0.215 * z_int
        y_ticks_0 = np.column_stack([x_r, np.full_like(x_r, -0.55), np.zeros_like(x_r)])
        y_ticks_1 = np.column_stack([x_r, np.full_like(x_r, -0.45), np.zeros_like(x_r)])
        chunks.append(_pack_segs(y_ticks_1, y_ticks_0, (0.35, 0.48, 0.65), 0.10 * w_barrier, 0.007))

        y_z = 0.52 * ((z_int / 3.7) ** 4 - 1.6 * (z_int / 3.7) ** 2 + 0.64) - 0.15
        rng_sh = np.random.default_rng(1969)
        for i in range(len(z_int)):
            pt = np.array([[x_r[i], y_z[i], 0.0]], dtype=np.float32)
            chunks.append(_node_cross_segs(pt, 0.036, (0.95, 0.24, 0.14), 1.55 * w_barrier, 0.011))
            if i < len(z_int) - 1:
                dx_sh = float(rng_sh.uniform(-0.08, 0.08)) * u_deriv
                dy_sh = float(rng_sh.uniform(0.14, 0.48)) * (1.0 if i % 2 == 0 else -1.0) * u_deriv
                dz_sh = float(rng_sh.uniform(-0.35, 0.35)) * u_deriv
                a_pt = [x_r[i] + dx_sh * 0.4, y_z[i] + dy_sh * 0.65, dz_sh]
                b_pt = [x_r[i + 1] - dx_sh * 0.4, y_z[i + 1] - dy_sh * 0.45, -dz_sh]
                col_r = (0.95, 0.24 + 0.22 * (1.0 - u_deriv), 0.14 + 0.32 * (1.0 - u_deriv))
                chunks.append(_pack_segs([a_pt], [b_pt], col_r, (0.85 + 0.55 * u_deriv) * w_barrier, 0.009))

    # --- Phase C: 340 Lean-4 nodes & 122 counterexamples -> 0 sorry ---
    if w_graph > 0.01:
        g = _get_act1_graph()
        rot_angle = (t - 0.55) * 1.15
        nodes = _rotate_y(g["nodes"], rot_angle)
        ce_dirs = _rotate_y(g["ce_dirs"], rot_angle * 0.6)

        burst = _smoothstep(0.61, 0.74, t)
        filter_wave = _smoothstep(0.76, 0.89, t)
        verified = _smoothstep(0.81, 0.92, t)

        edge_col = (0.18 + 0.66 * verified, 0.72 + 0.20 * verified, 0.95 + 0.05 * verified)
        chunks.append(_pack_segs(nodes[g["edge_u"]], nodes[g["edge_v"]], edge_col, (0.11 + 0.10 * verified) * w_graph, 0.0045))

        node_col = (0.35 + 0.60 * verified, 0.80 + 0.15 * verified, 0.98)
        chunks.append(_node_cross_segs(nodes, 0.024, node_col, (0.75 + 0.50 * verified) * w_graph, 0.008))

        amber_phase = burst * (1.0 - filter_wave)
        hub_col = (
            0.95 * (1.0 - verified) + 1.00 * verified,
            0.24 * amber_phase + 0.78 * (1.0 - amber_phase) + 0.12 * verified,
            0.14 * amber_phase + 0.36 * (1.0 - amber_phase) + 0.42 * verified,
        )
        hub_targets = nodes[g["hub_targets"]]
        chunks.append(_pack_segs(np.zeros_like(hub_targets), hub_targets, hub_col, (0.45 + 0.50 * verified) * w_graph, 0.007))
        chunks.append(_node_cross_segs(np.zeros((1, 3), dtype=np.float32), 0.095, hub_col, (2.5 + 0.8 * verified) * w_graph, 0.020))

        ce_vis = burst * (1.0 - filter_wave)
        if ce_vis > 0.01:
            r_outer = (g["ce_lengths"] * burst).reshape(-1, 1)
            r_inner = (g["ce_lengths"] * max(0.0, filter_wave - 0.12) * 1.12).reshape(-1, 1)
            p_start = ce_dirs * np.minimum(r_outer, r_inner)
            p_end = ce_dirs * r_outer
            chunks.append(_pack_segs(p_start, p_end, (0.95, 0.24, 0.14), 1.60 * ce_vis * w_graph, 0.010))

        if 0.0 < filter_wave < 0.99:
            r_shell = 0.08 + 2.08 * filter_wave
            e_shell = math.sin(math.pi * filter_wave) * 1.20 * w_graph
            for pl in ("xy", "xz", "yz"):
                chunks.append(_circle_segs(r_shell, 96, pl, (1.00, 0.88, 0.60), e_shell, 0.012))

    return np.vstack(chunks).astype(np.float32) if chunks else np.zeros((0, 11), dtype=np.float32)


def build_act2_geometry(t: float) -> np.ndarray:
    """
    Act 2 (01:35-03:00): Inside the Local Fiber (paced v2)
      - t in [0.000, 0.160): Chapter 02 'Adelic Continuous Bridge' — AddCircle 1 + F_q (q = 5, 7, 11, 13) brisk
      - t in [0.145, 0.420): Quadratic Gauss phases D_1 * F_13 -> 3D Fresnel helices (Mp_2(F_13))
      - t in [0.380, 1.000]: 'Finite Torus vs. L^2' — fast pulsing fourierLp wave loops beyond q=13
    """
    chunks = []
    w_bridge = 1.0 - _smoothstep(0.140, 0.180, t)
    w_helix = _smoothstep(0.145, 0.185, t) * (1.0 - _smoothstep(0.370, 0.430, t))
    w_l2 = _smoothstep(0.370, 0.460, t)

    # --- Phase A: AddCircle 1 + discrete F_q sampling (q = 5, 7, 11, 13, brisk) ---
    if w_bridge > 0.01:
        r_ring = 1.25
        n_ring = 144
        th = np.linspace(0.0, 2.0 * np.pi, n_ring + 1, dtype=np.float32)

        chunks.append(_circle_segs(r_ring, n_ring, "xy", (0.18, 0.72, 0.95), 0.80 * w_bridge, 0.009))

        k_wave = 3.0 if t < 0.082 else 5.0
        r_mod = r_ring + 0.14 * np.sin(k_wave * th - t * 18.0)
        z_mod = 0.09 * np.cos(k_wave * th - t * 18.0)
        pts_wave = np.column_stack([r_mod * np.cos(th), r_mod * np.sin(th), z_mod])
        chunks.append(_pack_segs(pts_wave[:-1], pts_wave[1:], (0.10, 0.85, 0.78), 0.90 * w_bridge, 0.010))

        if t < 0.045:
            q_cur, q_local = 5, _smoothstep(0.004, 0.020, t)
        elif t < 0.082:
            q_cur, q_local = 7, _smoothstep(0.048, 0.064, t)
        elif t < 0.118:
            q_cur, q_local = 11, _smoothstep(0.085, 0.100, t)
        else:
            q_cur, q_local = 13, _smoothstep(0.121, 0.136, t)

        ang_q = (2.0 * np.pi / q_cur) * np.arange(q_cur, dtype=np.float32)
        pts_q = np.column_stack([r_ring * np.cos(ang_q), r_ring * np.sin(ang_q), np.zeros(q_cur, dtype=np.float32)])

        chunks.append(_node_cross_segs(pts_q, 0.052, (1.00, 0.78, 0.36), 2.4 * q_local * w_bridge, 0.014))

        # Discrete Fourier chords F_q: x -> (m * x) mod q
        for m in range(1, min(q_cur, 5)):
            dst = (m * np.arange(q_cur)) % q_cur
            mix = (m - 1) / 3.0
            col_m = (
                0.38 * (1.0 - mix) + 1.00 * mix,
                0.22 * (1.0 - mix) + 0.78 * mix,
                0.92 * (1.0 - mix) + 0.36 * mix,
            )
            chunks.append(_pack_segs(pts_q, pts_q[dst], col_m, 0.30 * q_local * w_bridge, 0.0065))

    # --- Phase B: Quadratic Gauss phases D_1 * F_13 -> 3D helices (brisk unfold) ---
    if w_helix > 0.01:
        q = 13
        alpha_quad = _smoothstep(0.150, 0.245, t)
        unfold = _smoothstep(0.145, 0.265, t)
        x = np.arange(q, dtype=np.float64)
        inv_sqrt_q = 1.0 / math.sqrt(q)
        scale_xy = 1.15
        z_levels = unfold * (np.linspace(-1.0, 1.0, q + 1, dtype=np.float32) * 1.60)
        rot_global = (t - 0.145) * 1.05

        for k in range(q):
            phases = (2.0 * np.pi / q) * (k * x + alpha_quad * ((x * x) % q))
            steps = np.exp(1j * phases) * inv_sqrt_q
            cumsum = np.concatenate([[0j], np.cumsum(steps)]) * scale_xy

            pts = np.column_stack([
                cumsum.real.astype(np.float32),
                cumsum.imag.astype(np.float32),
                z_levels,
            ])
            pts = _rotate_y(pts, rot_global * 0.35)

            u = k / (q - 1)
            col_k = (
                0.38 * (1.0 - u) + 0.10 * u,
                0.22 * (1.0 - u) + 0.85 * u,
                0.92 * (1.0 - u) + 0.78 * u,
            )
            e_k = (0.72 if k not in (0, 1) else 1.55) * w_helix
            if k == 0:
                col_k = (1.00, 0.78, 0.36)
            chunks.append(_pack_segs(pts[:-1], pts[1:], col_k, e_k, 0.011 if k > 0 else 0.016))

            chunks.append(_node_cross_segs(pts[-1:], 0.032, (1.00, 0.78, 0.36), 1.6 * w_helix, 0.010))

        if unfold > 0.08:
            cap = _circle_segs(scale_xy, 96, "xy", (1.00, 0.78, 0.36), 0.78 * unfold * w_helix, 0.008, z_offset=1.60 * unfold)
            cap[:, :3] = _rotate_y(cap[:, :3], rot_global * 0.35)
            cap[:, 3:6] = _rotate_y(cap[:, 3:6], rot_global * 0.35)
            chunks.append(cap)

    # --- Phase C: Finite Torus vs. L^2 — fast 2-beat pulse loops (long wave finale) ---
    if w_l2 > 0.01:
        n_ring = 128
        th = np.linspace(0.0, 2.0 * np.pi, n_ring + 1, dtype=np.float32)
        # 3.5 loop cycles over the remaining ~51 s (cycle = 0.145 * 85 s ~ 12.3 s)
        loop_t = max(0.0, t - 0.385) / 0.145
        beat = loop_t - math.floor(loop_t)          # 0..1 within each loop
        pulse = math.sin(math.pi * beat)            # 0 -> 1 -> 0 (fast expand / settle)
        cycle_idx = math.floor(loop_t)
        phase_fast = (t - 0.385) * 14.0 + 2.0 * math.pi * beat
        swell = 0.55 + 0.45 * pulse
        for m in range(14):
            k_mode = 7 + m
            base_r = 0.62 + m * 0.150 + 0.26 * pulse
            r = base_r + (0.050 + 0.018 * pulse) * np.cos(k_mode * th - phase_fast)
            z = (0.09 + 0.045 * pulse) * np.sin(k_mode * th + phase_fast * 0.65 + cycle_idx * 0.6)
            pts = np.column_stack([r * np.cos(th), r * np.sin(th), z])
            e_m = (0.72 * math.exp(-0.080 * m)) * w_l2 * swell
            col_m = (0.45 + 0.20 * (m / 13.0), 0.74 + 0.10 * (m / 13.0), 0.96)
            chunks.append(_pack_segs(pts[:-1], pts[1:], col_m, e_m, 0.0085))

    return np.vstack(chunks).astype(np.float32) if chunks else np.zeros((0, 11), dtype=np.float32)


def build_act3_geometry(q: int, alpha: float) -> np.ndarray:
    """
    Act 3: Master operator W_q = Pi_G * D_1 * F_q and rank-2 collapse.
    Helices use n_curve = 256 points via Catmull-Rom interpolation (Turn-11 spec).
    HDR budget: core invariants (modes 0, 1) 2.4-3.8, fluctuations 0.3-0.8.
    """
    U, W_q = build_weil_operators(q)
    M_t = (1.0 - alpha) * U + alpha * W_q
    u_mat, s_vals, _ = np.linalg.svd(M_t)

    n_curve = 512
    n_ctrl = 240
    th_ctrl = np.linspace(0.0, 2.0 * np.pi, n_ctrl, dtype=np.float64)
    exp_mat = np.exp(1j * np.outer(th_ctrl, np.arange(1, q + 1, dtype=np.float64)))

    segments = []
    for mode_idx in range(q):
        sigma = float(s_vals[mode_idx])
        if sigma < 1e-4:
            continue
        vec = u_mat[:, mode_idx]
        val_ctrl = exp_mat @ vec
        ang_off = 2.0 * np.pi * mode_idx / q
        ca, sa = math.cos(ang_off), math.sin(ang_off)
        r_sc = 1.45 * sigma
        x_ctrl = r_sc * val_ctrl.real * ca - r_sc * val_ctrl.imag * sa
        y_ctrl = r_sc * val_ctrl.real * sa + r_sc * val_ctrl.imag * ca
        z_ctrl = (th_ctrl / np.pi - 1.0) * (1.8 * sigma)
        ctrl = np.column_stack([x_ctrl, y_ctrl, z_ctrl]).astype(np.float32)
        pts = _catmull_rom_open(ctrl, n_curve)

        if mode_idx < 2:
            col = (1.00, 0.78, 0.36)
            energy, width = 2.40 + 0.80 * alpha, 0.006 + 0.003 * alpha
        else:
            mix = mode_idx / max(1, q - 1)
            col = (0.38 * (1 - mix) + 0.10 * mix, 0.22 * (1 - mix) + 0.85 * mix, 0.92 * (1 - mix) + 0.78 * mix)
            energy, width = 0.78 * (sigma ** 1.5), max(0.005, 0.009 * sigma)

        segments.append(_pack_segs(pts[:-1], pts[1:], col, energy, width))

    return np.vstack(segments) if segments else np.zeros((0, 11), dtype=np.float32)


def build_act4_geometry(t: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Act 4:
      t in [0.0, 0.45): q=5 QuQuint walk (peak at L=2 -> 42.72% vs 25% noise)
      t in [0.45, 1.0]: q=31 dual-QPU Galois separation (ibm_fez left, ibm_kingston right)
    Includes a subtle reference plane at y = -0.8 (HDR energy 0.055).
    """
    segments = []

    w_q5 = max(0.0, 1.0 - max(0.0, (t - 0.38) / 0.12))
    w_q31 = min(1.0, max(0.0, (t - 0.42) / 0.12))

    if w_q5 > 0.01 or w_q31 > 0.01:
        ref_col = (0.30, 0.45, 0.65)
        segments.append(_ref_plane_segs(-2.6, 2.6, -2.6, 2.6, 11, 11, -0.8, ref_col, 0.055, 0.005))

    # --- Part A: q=5 QuQuint grid (5x5 pillars, resonance peak at L=2) ---
    if w_q5 > 0.01:
        step_phase = min(1.0, t / 0.35)
        res_boost = math.exp(-((step_phase - 0.65) ** 2) / 0.04)
        for x in range(5):
            for y in range(5):
                px = (x - 2.0) * 0.55
                pz = (y - 2.0) * 0.55
                is_galois_zero = (x == 0 and y == 0)
                h = (0.45 + 1.35 * res_boost) if is_galois_zero else (0.35 + 0.12 * math.sin(x + y + t * 8.0))
                col = (1.00, 0.78, 0.36) if is_galois_zero else (0.18, 0.72, 0.95)
                e = (2.60 if is_galois_zero else 0.65) * w_q5
                _add_seg(segments, (px, -0.8, pz), (px, -0.8 + h, pz), col, e, 0.022 if is_galois_zero else 0.012)

    # --- Part B: q=31 dual-QPU Galois sector separation ---
    if w_q31 > 0.01:
        mit_blend = min(1.0, max(0.0, (t - 0.62) / 0.25))
        mit_s = mit_blend * mit_blend * (3.0 - 2.0 * mit_blend)

        for side_idx, (x_offset, data) in enumerate([(-1.75, fez), (1.75, kingston)]):
            inv_h = (1.0 - mit_s) * data["galois_inv_base"] + mit_s * data["galois_inv_mit"]
            ort_h = (1.0 - mit_s) * data["galois_ortho_base"] + mit_s * data["galois_ortho_mit"]

            n_ring = 31
            ring_pts = np.array([
                [x_offset + 1.15 * math.cos(2.0 * math.pi * k / n_ring), -0.8, 1.15 * math.sin(2.0 * math.pi * k / n_ring)]
                for k in range(n_ring + 1)
            ], dtype=np.float32)
            segments.append(_pack_segs(ring_pts[:-1], ring_pts[1:], (0.25, 0.35, 0.55), 0.10 * w_q31, 0.006))

            for k in range(n_ring):
                ang = 2.0 * math.pi * k / n_ring
                rx = x_offset + 1.15 * math.cos(ang)
                rz = 1.15 * math.sin(ang)

                if k == 0:
                    h = inv_h * 2.4
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (1.00, 0.78, 0.36), 2.80 * w_q31, 0.028)
                elif k == 2:
                    h = ort_h * 2.4
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (0.38, 0.22, 0.92), 1.60 * w_q31, 0.022)
                else:
                    h = (0.12 + 0.08 * math.cos(k * 1.7 + side_idx)) * (1.0 - 0.2 * mit_s)
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (0.14, 0.55, 0.78), 0.55 * w_q31, 0.009)

    return np.vstack(segments) if segments else np.zeros((0, 11), dtype=np.float32)


def build_act5_geometry(q: int, progress: float) -> np.ndarray:
    """
    Act 5: Artin-Schreier sums S(x^3 + a*x) inside the Deligne circle 2*sqrt(q) (q = 53).
    Deligne circle = theory layer (0.80), Artin-Schreier paths = fluctuations (0.22-0.72).
    """
    x = np.arange(q, dtype=np.int64)
    a_arr = np.arange(q, dtype=np.int64)
    scale = 1.0 / (2.0 * math.sqrt(q))
    max_step = max(1, int(progress * q))

    segments = [_circle_segs(1.0, 180, "xy", (0.85, 0.92, 1.00), 0.80, 0.008)]

    phases = ((x ** 3)[None, :] + a_arr[:, None] * x[None, :]) % q
    steps = np.exp(2j * np.pi * phases / q)
    path = np.concatenate([np.zeros((q, 1), dtype=np.complex128), np.cumsum(steps, axis=1)], axis=1) * scale

    u_arr = a_arr / max(1, q - 1)
    cols = np.column_stack([
        0.18 + 0.80 * (u_arr ** 2),
        0.72 * (1.0 - 0.3 * u_arr) + 0.15 * u_arr,
        0.95 * (1.0 - u_arr) + 0.35 * u_arr,
    ]).astype(np.float32)
    z_layers = ((u_arr - 0.5) * 0.35).astype(np.float32)

    p0 = path[:, :max_step]
    p1 = path[:, 1:max_step + 1]
    z_b = np.broadcast_to(z_layers[:, None], p0.shape)
    p0_xyz = np.stack([p0.real, p0.imag, z_b], axis=-1).reshape(-1, 3)
    p1_xyz = np.stack([p1.real, p1.imag, z_b], axis=-1).reshape(-1, 3)
    col_flat = np.repeat(cols, max_step, axis=0)
    e_flat = np.full((q, max_step), 0.22, dtype=np.float32)
    e_flat[:, -1] = 0.75
    segments.append(_pack_segs(p0_xyz, p1_xyz, col_flat, e_flat.ravel(), 0.0055))

    return np.vstack(segments).astype(np.float32) if segments else np.zeros((0, 11), dtype=np.float32)


def build_act6_geometry(t: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Act 6: N=31 dual-QPU 32-bin QPE spectra (EXP 089 Track A).
      - Markov ghost line (theory, 0.70) vs real hardware counts
      - Baseline -> XY4 dynamical decoupling + Pauli twirling
      - 5 exact QPE peaks [0, 6, 13, 19, 26] at core-invariant energy 2.4-3.8
      - Dashed uniform line at 1/32 = 0.03125 and reference plane at y = -0.8
    """
    segments = []
    mit_raw = min(1.0, max(0.0, (t - 0.35) / 0.40))
    mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)
    pulse_x = -2.2 + 4.4 * mit_raw if 0.0 < mit_raw < 1.0 else -99.0

    y_base = -0.8
    y_scale = 14.5

    segments.append(_ref_plane_segs(-2.4, 2.4, -1.45, 1.45, 9, 7, y_base, (0.30, 0.45, 0.65), 0.050, 0.005))

    for z_offset, data in [(-0.95, fez), (0.95, kingston)]:
        bins_live = (1.0 - mit_s) * data["bins_base"] + mit_s * data["bins_mit"]
        bins_markov = data["bins_markov"]

        _add_seg(segments, (-2.3, y_base, z_offset), (2.3, y_base, z_offset), (0.25, 0.32, 0.45), 0.10, 0.005)

        prev_m_pt = None
        for b in range(32):
            bx = -2.2 + (b / 31.0) * 4.4
            is_peak = b in QPE31_PEAK_BINS
            h_live = float(bins_live[b]) * y_scale
            h_markov = float(bins_markov[b]) * y_scale

            pulse_boost = 1.0 * math.exp(-((bx - pulse_x) ** 2) / 0.05)
            if is_peak:
                col = (1.00, 0.78, 0.36)
                energy = 2.40 + 1.00 * mit_s + pulse_boost
                width = 0.022
            else:
                col = (0.85, 0.24, 0.16)
                energy = 0.58 - 0.08 * mit_s
                width = 0.010

            _add_seg(segments, (bx, y_base, z_offset), (bx, y_base + h_live, z_offset), col, energy, width)

            m_pt = (bx, y_base + h_markov, z_offset)
            if prev_m_pt is not None:
                _add_seg(segments, prev_m_pt, m_pt, (0.18, 0.72, 0.95), 0.70, 0.007)
            prev_m_pt = m_pt

            if is_peak and h_markov > h_live + 0.05:
                _add_seg(segments, (bx, y_base + h_live + 0.03, z_offset), (bx, y_base + h_markov - 0.03, z_offset),
                         (0.35, 0.65, 0.85), 0.28, 0.004)

        y_unif = y_base + 0.03125 * y_scale
        segments.append(_dashed_line_x(-2.3, 2.3, y_unif, z_offset, 40, (0.75, 0.85, 0.95), 0.32, 0.005))

    return np.vstack(segments).astype(np.float32) if segments else np.zeros((0, 11), dtype=np.float32)


# ============================================================================
# 3. GLSL 330 CORE SHADERS — TURN-11 HDR + 4-STAGE DUAL-KAWASE + 10-BIT
# ============================================================================

FILAMENT_VERT = """
#version 330 core
in vec2 in_quad;
in vec3 in_p0;
in vec3 in_p1;
in vec3 in_color;
in float in_energy;
in float in_width;

uniform mat4 u_mvp;
uniform vec2 u_resolution;
uniform float u_focus_dist;
uniform float u_focus_enable;

out vec2 v_uv;
out vec3 v_color;
out float v_energy;
out float v_view_z;
out float v_coc;

void main() {
    vec4 clip0 = u_mvp * vec4(in_p0, 1.0);
    vec4 clip1 = u_mvp * vec4(in_p1, 1.0);
    vec2 ndc0 = clip0.xy / clip0.w;
    vec2 ndc1 = clip1.xy / clip1.w;
    float aspect = u_resolution.x / u_resolution.y;
    vec2 p0_phys = vec2(ndc0.x * aspect, ndc0.y);
    vec2 p1_phys = vec2(ndc1.x * aspect, ndc1.y);
    vec2 dir = p1_phys - p0_phys;
    float len = length(dir);
    vec2 tangent = (len > 1e-6) ? (dir / len) : vec2(1.0, 0.0);
    vec2 normal = vec2(-tangent.y, tangent.x);

    vec4 clip_pos = mix(clip0, clip1, in_quad.x);
    v_view_z = clip_pos.w;
    v_coc = clamp(abs(v_view_z - u_focus_dist) / 3.2, 0.0, 1.0) * u_focus_enable;

    // Minimum screen width 1.35 px against sub-pixel flicker on distance flights.
    float min_ndc_w = 1.35 / u_resolution.y;
    float width_eff = max(in_width, min_ndc_w) * (1.0 + 1.35 * v_coc);

    vec2 offset_phys = normal * in_quad.y * width_eff;
    vec2 offset_ndc = vec2(offset_phys.x / aspect, offset_phys.y);
    clip_pos.xy += offset_ndc * clip_pos.w;

    gl_Position = clip_pos;
    v_uv = in_quad;
    v_color = in_color;
    v_energy = in_energy;
}
"""

FILAMENT_FRAG = """
#version 330 core
in vec2 v_uv;
in vec3 v_color;
in float v_energy;
in float v_view_z;
in float v_coc;
out vec4 fragColor;

void main() {
    float dist = abs(v_uv.y);
    float fog = exp(-0.085 * max(0.0, v_view_z - 2.0));
    float softness = mix(18.0, 4.2, v_coc);
    float energy_att = mix(1.0, 0.36, v_coc) * fog;
    float core = exp(-softness * dist * dist);
    float halo = 0.26 * exp(-3.2 * dist * dist);
    float cap = smoothstep(0.0, 0.08, v_uv.x) * smoothstep(1.0, 0.92, v_uv.x);
    float intensity = (core + halo) * v_energy * energy_att;
    fragColor = vec4(v_color * intensity, 1.0);
}
"""

QUAD_VERT = """
#version 330 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

# Dual-Kawase downsample (center weight 4, four diagonal taps)
KAWASE_DOWN_FRAG = """
#version 330 core
uniform sampler2D u_tex;
uniform vec2 u_texel;
in vec2 v_uv;
out vec4 fragColor;

void main() {
    vec2 h = u_texel * 0.5;
    vec3 c = texture(u_tex, v_uv).rgb * 4.0;
    c += texture(u_tex, v_uv + vec2(-h.x, -h.y)).rgb;
    c += texture(u_tex, v_uv + vec2( h.x, -h.y)).rgb;
    c += texture(u_tex, v_uv + vec2(-h.x,  h.y)).rgb;
    c += texture(u_tex, v_uv + vec2( h.x,  h.y)).rgb;
    fragColor = vec4(c / 8.0, 1.0);
}
"""

# Dual-Kawase upsample (9-tap tent + additive high-resolution blend)
KAWASE_UP_FRAG = """
#version 330 core
uniform sampler2D u_low;
uniform sampler2D u_high;
uniform vec2 u_texel;
in vec2 v_uv;
out vec4 fragColor;

void main() {
    vec2 h = u_texel * 0.5;
    vec3 c = texture(u_low, v_uv).rgb * 4.0;
    c += texture(u_low, v_uv + vec2(-h.x, 0.0)).rgb * 2.0;
    c += texture(u_low, v_uv + vec2( h.x, 0.0)).rgb * 2.0;
    c += texture(u_low, v_uv + vec2(0.0, -h.y)).rgb * 2.0;
    c += texture(u_low, v_uv + vec2(0.0,  h.y)).rgb * 2.0;
    c += texture(u_low, v_uv + vec2(-h.x, -h.y)).rgb;
    c += texture(u_low, v_uv + vec2( h.x, -h.y)).rgb;
    c += texture(u_low, v_uv + vec2(-h.x,  h.y)).rgb;
    c += texture(u_low, v_uv + vec2( h.x,  h.y)).rgb;
    c /= 16.0;
    vec3 hi = texture(u_high, v_uv).rgb;
    fragColor = vec4(hi + c * 0.5, 1.0);
}
"""

# Final ACES tonemapping with Turn-11 radial vignette and 10-bit-safe dither.
# The vertical flip of the sampling coordinate compensates OpenGL's bottom-up FBO
# readback so the raw float16 rows arrive top-down for ffmpeg.
TONEMAP_FRAG = """
#version 330 core
uniform sampler2D u_scene;
uniform sampler2D u_bloom;
uniform float u_bloom_strength;
uniform float u_exposure;
in vec2 v_uv;
out vec4 fragColor;

vec3 aces_film(vec3 x) {
    const float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14;
    return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
    vec2 uv_sample = vec2(v_uv.x, 1.0 - v_uv.y);
    vec2 uv_c = v_uv * 2.0 - 1.0;
    float vignette = clamp(1.0 - 0.22 * dot(uv_c, uv_c), 0.72, 1.0);
    vec3 bg = vec3(0.004, 0.006, 0.012);
    vec3 hdr = (bg + texture(u_scene, uv_sample).rgb + u_bloom_strength * texture(u_bloom, uv_sample).rgb) * vignette;
    vec3 srgb = pow(aces_film(hdr * u_exposure), vec3(1.0 / 2.2));
    float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    fragColor = vec4(clamp(srgb + (n - 0.5) / 1023.0, 0.0, 1.0), 1.0);
}
"""


# ============================================================================
# 4. CAMERA TIMELINE — HERMITE/SMOOTHSTEP SPLINES, BREATHING HOLDS, FOV, MATCH CUTS
# ============================================================================

def perspective(fovy_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fovy_deg) * 0.5)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0], m[1, 1] = f / aspect, f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def look_at(eye, target, up=(0.0, 1.0, 0.0)) -> np.ndarray:
    eye = np.asarray(eye, dtype=np.float32)
    target = np.asarray(target, dtype=np.float32)
    up = np.asarray(up, dtype=np.float32)
    z = eye - target
    z /= (np.linalg.norm(z) + 1e-9)
    up = up - z * float(np.dot(up, z))
    if np.linalg.norm(up) < 1e-5:
        up = np.array([0.0, 0.0, 1.0], dtype=np.float32) - z * z[2]
    up /= (np.linalg.norm(up) + 1e-9)
    x = np.cross(up, z)
    x /= (np.linalg.norm(x) + 1e-9)
    y = np.cross(z, x)
    m = np.eye(4, dtype=np.float32)
    m[0, :3], m[1, :3], m[2, :3] = x, y, z
    m[0, 3], m[1, 3], m[2, 3] = -np.dot(x, eye), -np.dot(y, eye), -np.dot(z, eye)
    return m


def _orbit_eye(dist: float, phi_deg: float, theta_deg: float, center=(0.0, 0.0, 0.0)):
    phi = math.radians(phi_deg)
    th = math.radians(theta_deg)
    cx, cy, cz = center
    return (
        cx + dist * math.sin(phi) * math.sin(th),
        cy + dist * math.cos(phi),
        cz + dist * math.sin(phi) * math.cos(th),
    )


# Key tuples: (t_fraction, eye, target, fov_deg, up)
CAMERA_KEYS = {
    1: [
        (0.000, (-3.20, 0.55, 4.30), (-1.60, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.100, (-0.80, 0.50, 4.15), (-0.40, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.130, (0.00, 0.50, 4.10), (0.00, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.170, (0.00, 0.50, 4.10), (0.00, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.232, (2.60, 0.55, 4.10), (1.40, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.300, (0.35, 0.65, 5.15), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.340, (0.35, 0.65, 5.15), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.380, (0.35, 0.65, 5.15), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.470, (-0.25, 0.72, 5.05), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.579, (0.35, 0.65, 5.15), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.630, _orbit_eye(5.00, 78.0, -12.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.680, _orbit_eye(5.00, 78.0, 6.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.720, _orbit_eye(5.00, 78.0, 6.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.790, _orbit_eye(5.05, 77.0, 20.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.850, _orbit_eye(5.10, 77.0, 37.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.900, _orbit_eye(4.70, 75.0, 26.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (1.000, _orbit_eye(4.12, 74.0, 8.0), (0, 0, 0), 42.0, (0, 1, 0)),
    ],
    2: [
        # Match cut from Act 1 (push-in to ring) -> brisk Adelic Bridge -> Gauss tilt -> L^2 wave orbit
        (0.000, _orbit_eye(4.10, 74.0, 6.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.050, _orbit_eye(4.10, 74.0, 12.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.160, _orbit_eye(4.10, 74.0, 16.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.230, _orbit_eye(4.18, 68.0, 28.0), (0, 0.15, 0), 42.0, (0, 1, 0)),
        (0.300, _orbit_eye(4.20, 66.0, 44.0), (0, 0.15, 0), 42.0, (0, 1, 0)),
        (0.380, _orbit_eye(4.20, 65.0, 62.0), (0, 0.15, 0), 42.0, (0, 1, 0)),
        (0.440, _orbit_eye(5.80, 70.0, 28.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.520, _orbit_eye(6.20, 78.0, -16.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.660, _orbit_eye(6.10, 74.0, 18.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.780, _orbit_eye(6.20, 80.0, -14.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.880, _orbit_eye(6.10, 72.0, 14.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.960, _orbit_eye(5.95, 67.0, -16.0), (0, 0.03, 0), 42.0, (0, 1, 0)),
        (1.000, _orbit_eye(5.85, 64.0, -32.0), (0, 0, 0), 42.0, (0, 1, 0)),
    ],
    3: [
        (0.000, _orbit_eye(4.60, 64.0, -38.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.180, _orbit_eye(4.60, 62.0, 5.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.260, _orbit_eye(4.62, 60.0, 15.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.300, _orbit_eye(4.62, 60.0, 15.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.450, _orbit_eye(4.60, 56.0, 48.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.580, _orbit_eye(4.60, 52.0, 68.0), (0, 0, 0), 38.5, (0, 1, 0)),
        (0.700, _orbit_eye(4.55, 44.0, 82.0), (0, 0, 0), 36.0, (0, 1, 0)),
        (0.800, _orbit_eye(4.45, 28.0, 90.0), (0, 0, 0), 36.0, (0, 1, 0)),
        (0.880, (0.00, 0.24, 4.30), (0, 0, 0), 36.0, (0, 1, 0)),
        (0.940, (0.00, 2.50, 2.70), (0, 0, 0), 39.0, (0, 0.6, -0.5)),
        (1.000, (0.00, 4.90, 0.06), (0, -0.45, 0), 42.0, (0, 0, -1)),
    ],
    4: [
        # Match cut from Act 3 (frontal gold plane) -> top-down on the 5x5 grid.
        (0.000, (0.00, 4.95, 0.04), (0.00, -0.45, 0.0), 42.0, (0, 0, -1)),
        (0.045, (0.00, 4.95, 0.04), (0.00, -0.45, 0.0), 42.0, (0, 0, -1)),
        (0.200, (0.00, 3.20, 3.90), (0.00, -0.20, 0.0), 42.0, (0, 0, -1)),
        (0.280, (0.00, 3.00, 4.25), (0.00, -0.15, 0.0), 42.0, (0, 0, -1)),
        (0.320, (0.00, 3.00, 4.25), (0.00, -0.15, 0.0), 42.0, (0, 0, -1)),
        (0.460, (0.50, 2.80, 4.70), (0.00, 0.00, 0.0), 42.0, (0, 0, -1)),
        (0.540, (0.20, 2.40, 5.30), (0.00, 0.00, 0.0), 42.0, (0, 0, -1)),
        (0.600, (0.30, 2.20, 5.45), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.660, (0.35, 2.00, 5.60), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.710, (0.35, 2.00, 5.60), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.860, (1.60, 1.70, 5.30), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.900, (1.90, 1.65, 5.20), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.950, (1.20, 1.25, 4.20), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (1.000, (0.15, 0.74, 3.30), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
    ],
    5: [
        (0.000, (0.00, 0.70, 3.15), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.030, (0.00, 0.70, 3.15), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.200, (0.30, 1.00, 2.95), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.350, (0.45, 1.15, 2.85), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.390, (0.45, 1.15, 2.85), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.550, (-0.30, 1.30, 2.75), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.620, (0.00, 1.40, 2.70), (0, 0, 0), 39.0, (0, 1, 0)),
        (0.720, (0.10, 1.50, 2.65), (0, 0, 0), 36.0, (0, 1, 0)),
        (0.780, (0.00, 1.90, 2.45), (0, 0, 0), 36.0, (0, 1, 0)),
        (0.880, (0.00, 0.20, 2.95), (0, 0, 0), 37.0, (0, 1, 0)),
        (0.900, (0.00, -0.50, 2.60), (0, 0, 0), 38.0, (0, 0.8, 0.6)),
        (0.960, (0.00, -3.05, 0.35), (0, 0, 0), 38.0, (0, 0, 1)),
        (1.000, (0.00, -3.05, 0.35), (0, 0, 0), 38.0, (0, 0, 1)),
    ],
    6: [
        # Match cut from Act 5 (edge-on Deligne circle = horizontal axis) -> 32-bin spectrum.
        (0.000, (0.00, 0.12, 5.40), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.035, (0.00, 0.12, 5.40), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.150, (-0.70, 1.10, 5.15), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.300, (-1.10, 1.35, 4.95), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.360, (-1.15, 1.40, 4.90), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.620, (0.90, 1.25, 5.05), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.780, (1.25, 1.15, 5.15), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.820, (1.30, 1.16, 5.17), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.950, (1.55, 1.25, 5.25), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (1.000, (1.55, 1.25, 5.25), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
    ],
}

FOCUS_DISTS = {1: 4.35, 2: 4.10, 3: 4.60, 4: 5.80, 5: 3.10, 6: 5.40}


def sample_camera(act: int, t: float, duration_s: float):
    """Hermite/smoothstep spline evaluation with gentle breathing motion (3-4 s holds)."""
    keys = CAMERA_KEYS[act]
    if t <= keys[0][0]:
        k = keys[0]
        eye, tgt, fov, up = k[1], k[2], k[3], k[4]
    else:
        eye = tgt = up = None
        fov = keys[-1][3]
        for i in range(len(keys) - 1):
            k0, k1 = keys[i], keys[i + 1]
            if t <= k1[0]:
                u = (t - k0[0]) / max(1e-9, k1[0] - k0[0])
                s = _smootherstep(0.0, 1.0, u)
                e0, e1 = np.array(k0[1], np.float64), np.array(k1[1], np.float64)
                g0, g1 = np.array(k0[2], np.float64), np.array(k1[2], np.float64)
                u0, u1 = np.array(k0[4], np.float64), np.array(k1[4], np.float64)
                eye = e0 * (1.0 - s) + e1 * s
                tgt = g0 * (1.0 - s) + g1 * s
                fov = k0[3] * (1.0 - s) + k1[3] * s
                up = u0 * (1.0 - s) + u1 * s
                break
        if eye is None:
            k = keys[-1]
            eye, tgt, fov, up = k[1], k[2], k[3], k[4]

    # Subtle organic breathing (never overrides holds, gives life to static holds)
    t_sec = t * duration_s
    br = 0.018
    eye = np.array(eye, dtype=np.float64) + np.array([
        br * math.sin(2.0 * math.pi * t_sec / 7.0),
        0.7 * br * math.cos(2.0 * math.pi * t_sec / 8.3),
        0.5 * br * math.sin(2.0 * math.pi * t_sec / 9.7),
    ])
    return eye.astype(np.float32), np.asarray(tgt, np.float32), float(fov), np.asarray(up, np.float32)


# ============================================================================
# 5. GPU POST-PROCESSING PIPELINE (4-STAGE DUAL-KAWASE + ACES + 10-BIT READBACK)
# ============================================================================

class GpuPostPipeline:
    def __init__(self, ctx: moderngl.Context, width: int, height: int):
        self.ctx = ctx
        self.width = width
        self.height = height

        self.hdr_tex = ctx.texture((width, height), 4, dtype="f2")
        self.hdr_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.hdr_fbo = ctx.framebuffer([self.hdr_tex])

        self.quad_vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], np.float32).tobytes())
        self.prog_down = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=KAWASE_DOWN_FRAG)
        self.prog_up = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=KAWASE_UP_FRAG)
        self.prog_tm = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=TONEMAP_FRAG)

        self.vao_down = ctx.vertex_array(self.prog_down, [(self.quad_vbo, "2f", "in_pos")])
        self.vao_up = ctx.vertex_array(self.prog_up, [(self.quad_vbo, "2f", "in_pos")])
        self.vao_tm = ctx.vertex_array(self.prog_tm, [(self.quad_vbo, "2f", "in_pos")])

        # 4-stage downsample chain: 1/2 -> 1/4 -> 1/8 -> 1/16
        self.mips = []
        mw, mh = width, height
        for _ in range(4):
            mw = max(1, mw // 2)
            mh = max(1, mh // 2)
            tex = ctx.texture((mw, mh), 4, dtype="f2")
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tex.repeat_x = False
            tex.repeat_y = False
            self.mips.append((tex, ctx.framebuffer([tex]), mw, mh))

        # Separate upsample targets avoid read/write feedback on the same texture
        self.ups = []
        for idx in (2, 1, 0):
            _, _, mw, mh = self.mips[idx]
            tex = ctx.texture((mw, mh), 4, dtype="f2")
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tex.repeat_x = False
            tex.repeat_y = False
            self.ups.append((tex, ctx.framebuffer([tex]), mw, mh))

        self.out_tex = ctx.texture((width, height), 4, dtype="f2")
        self.out_fbo = ctx.framebuffer([self.out_tex])

    def tonemap(self, bloom_strength: float = 0.55, exposure: float = 1.15):
        ctx = self.ctx
        # Downsample chain
        prev_tex = self.hdr_tex
        for tex, fbo, mw, mh in self.mips:
            fbo.use()
            ctx.viewport = (0, 0, mw, mh)
            prev_tex.use(0)
            self.prog_down["u_tex"].value = 0
            self.prog_down["u_texel"].value = (1.0 / prev_tex.width, 1.0 / prev_tex.height)
            self.vao_down.render(moderngl.TRIANGLE_STRIP)
            prev_tex = tex

        # Upsample chain: mip 1/16 -> 1/8 -> 1/4 -> 1/2
        low_tex = self.mips[3][0]
        for up_idx, mip_idx in enumerate((2, 1, 0)):
            up_tex, up_fbo, mw, mh = self.ups[up_idx]
            high_tex = self.mips[mip_idx][0]
            up_fbo.use()
            ctx.viewport = (0, 0, mw, mh)
            low_tex.use(0)
            high_tex.use(1)
            self.prog_up["u_low"].value = 0
            self.prog_up["u_high"].value = 1
            self.prog_up["u_texel"].value = (1.0 / low_tex.width, 1.0 / low_tex.height)
            self.vao_up.render(moderngl.TRIANGLE_STRIP)
            low_tex = up_tex

        # Final ACES tonemap + vignette + dither into the readback FBO
        self.out_fbo.use()
        ctx.viewport = (0, 0, self.width, self.height)
        self.hdr_tex.use(0)
        low_tex.use(1)
        self.prog_tm["u_scene"].value = 0
        self.prog_tm["u_bloom"].value = 1
        self.prog_tm["u_bloom_strength"].value = float(bloom_strength)
        self.prog_tm["u_exposure"].value = float(exposure)
        self.vao_tm.render(moderngl.TRIANGLE_STRIP)
        ctx.finish()

    def read_rgb_f16(self) -> bytes:
        return self.out_fbo.read(components=3, dtype="f2")


# ============================================================================
# 6. RENDER LOOP
# ============================================================================

def _dump_png(raw_f16: bytes, width: int, height: int, path: str):
    from PIL import Image
    arr = np.frombuffer(raw_f16, dtype=np.float16).reshape(height, width, 3).astype(np.float32)
    arr8 = np.clip(arr * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(arr8, mode="RGB").save(path)


def render_video(
    act: int,
    width: int,
    height: int,
    fps: int,
    duration_s: float,
    out_path: str,
    use_nvenc: bool,
    json_fez: str | None,
    json_kingston: str | None,
    qp: int = 20,
    dump_frame: float | None = None,
    dump_path: str | None = None,
    ass_path: str | None = None,
):
    fez_data = load_qpu_backend_data(json_fez, "fez")
    king_data = load_qpu_backend_data(json_kingston, "kingston")
    if act in (4, 6):
        print(f"  Data source ibm_fez:      {fez_data['source']}")
        print(f"  Data source ibm_kingston: {king_data['source']}")

    ctx = moderngl.create_standalone_context(backend="egl")
    pipeline = GpuPostPipeline(ctx, width, height)
    prog_fil = ctx.program(vertex_shader=FILAMENT_VERT, fragment_shader=FILAMENT_FRAG)
    prog_fil["u_focus_dist"].value = float(FOCUS_DISTS.get(act, 4.6))
    prog_fil["u_focus_enable"].value = 1.0
    quad_vbo = ctx.buffer(np.array([0.0, -1.0, 1.0, -1.0, 0.0, 1.0, 1.0, 1.0], np.float32).tobytes())

    total_frames = int(round(fps * duration_s))

    if dump_frame is not None:
        frame = int(round(dump_frame * (total_frames - 1)))
        t = frame / max(1, total_frames - 1)
        _render_one_frame(ctx, pipeline, prog_fil, quad_vbo, act, t, width, height, duration_s,
                          fez_data, king_data)
        raw = pipeline.read_rgb_f16()
        dp = dump_path or f"frame_act{act}_{width}x{height}_{t:.3f}.png"
        _dump_png(raw, width, height, dp)
        print(f"Dumped frame {frame} (t={t:.3f}) -> {dp}")
        ctx.release()
        return

    if use_nvenc:
        vcodec = [
            "-c:v", "hevc_nvenc", "-preset", "p2", "-tune", "hq",
            "-rc", "constqp", "-qp", str(qp), "-pix_fmt", "p010le",
            "-profile:v", "main10",
        ]
    else:
        vcodec = ["-c:v", "libx265", "-preset", "fast", "-crf", str(qp), "-pix_fmt", "yuv420p10le", "-profile:v", "main10"]

    vf_args = []
    if ass_path:
        # libass overlays are composited after ACES tonemapping on the raw HDR frames.
        vf_args = ["-vf", f"subtitles={ass_path}"]

    proc = subprocess.Popen([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgbf16le",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0",
        *vf_args,
        *vcodec,
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-movflags", "+faststart", out_path,
    ], stdin=subprocess.PIPE)

    print(f"Rendering Act {act} ({width}x{height} @ {fps} fps, {total_frames} frames, "
          f"{duration_s:.1f} s) -> {out_path}")

    for frame in range(total_frames):
        t = frame / max(1, total_frames - 1)
        _render_one_frame(ctx, pipeline, prog_fil, quad_vbo, act, t, width, height, duration_s,
                          fez_data, king_data)
        raw = pipeline.read_rgb_f16()
        proc.stdin.write(raw)

        if (frame + 1) % (fps * 5) == 0 or frame == total_frames - 1:
            print(f"  Frame {frame + 1}/{total_frames} ({100.0 * (frame + 1) / total_frames:.1f}%)", flush=True)

    proc.stdin.close()
    rc = proc.wait()
    ctx.release()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc} for {out_path}")
    print(f"Done: {out_path}")


def _render_one_frame(ctx, pipeline, prog_fil, quad_vbo, act, t, width, height, duration_s,
                      fez_data, king_data):
    eye, target, fov, up = sample_camera(act, t, duration_s)
    view = look_at(eye, target, up)
    proj = perspective(fov, width / height, 0.1, 100.0)
    mvp = (proj @ view).T.copy()

    if act == 1:
        seg_data = build_act1_geometry(t)
    elif act == 2:
        seg_data = build_act2_geometry(t)
    elif act == 3:
        alpha = _smootherstep(0.20, 0.72, t)
        seg_data = build_act3_geometry(q=13, alpha=alpha)
    elif act == 4:
        seg_data = build_act4_geometry(t, fez_data, king_data)
    elif act == 5:
        seg_data = build_act5_geometry(q=53, progress=min(1.0, t * 1.35))
    else:
        seg_data = build_act6_geometry(t, fez_data, king_data)

    pipeline.hdr_fbo.use()
    ctx.viewport = (0, 0, width, height)
    ctx.clear(0.0, 0.0, 0.0, 1.0)
    ctx.enable(moderngl.BLEND)
    ctx.blend_func = (moderngl.ONE, moderngl.ONE)

    if len(seg_data) > 0:
        inst_vbo = ctx.buffer(seg_data.tobytes())
        vao_fil = ctx.vertex_array(prog_fil, [
            (quad_vbo, "2f", "in_quad"),
            (inst_vbo, "3f 3f 3f 1f 1f /i", "in_p0", "in_p1", "in_color", "in_energy", "in_width"),
        ])
        prog_fil["u_mvp"].write(mvp.tobytes())
        prog_fil["u_resolution"].value = (float(width), float(height))
        vao_fil.render(moderngl.TRIANGLE_STRIP, instances=len(seg_data))
        ctx.finish()
        vao_fil.release()
        inst_vbo.release()

    ctx.disable(moderngl.BLEND)
    pipeline.tonemap(bloom_strength=0.55, exposure=1.15)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[1, 2, 3, 4, 5, 6], default=6)
    p.add_argument("--preview", action="store_true", help="1920x1080 @ 30 fps, 8 s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="3840x2160 @ 60 fps, 12 s")
    p.add_argument("--full", action="store_true", help="Exact act length from the 9:30 master timeline")
    p.add_argument("--nvenc", action="store_true", help="Use NVIDIA hardware encoder (10-bit HEVC)")
    p.add_argument("--json-fez", type=str, default=None, help="Path to EXP-089 ibm_fez raw JSON")
    p.add_argument("--json-kingston", type=str, default=None, help="Path to EXP-089 ibm_kingston raw JSON")
    p.add_argument("--qp", type=int, default=20, help="HEVC quantization parameter (constqp / crf)")
    p.add_argument("--out", type=str, default=None, help="Explicit output path")
    p.add_argument("--fps", type=int, default=None, help="Override frame rate")
    p.add_argument("--duration", type=float, default=None, help="Override duration in seconds")
    p.add_argument("--dump-frame", type=float, default=None, help="Dump a single frame at t_fraction (0..1) as PNG")
    p.add_argument("--dump-path", type=str, default=None, help="PNG path for --dump-frame")
    p.add_argument("--ass", type=str, default=None, help="Optional ASS/SRT overlay file rendered via libass after tonemapping")
    args = p.parse_args()

    w, h, fps, dur = (3840, 2160, 60, 12.0) if args.uhd else (1920, 1080, 30, 8.0)
    if args.full:
        dur = ACT_FULL_DURATIONS[args.act]
    if args.fps is not None:
        fps = args.fps
    if args.duration is not None:
        dur = args.duration
    out_file = args.out or f"finite_fiber_act{args.act}_{w}p{fps}.mp4"
    if args.dump_frame is not None and args.out is None and args.dump_path is None:
        out_file = None

    render_video(
        args.act, w, h, fps, dur, out_file, args.nvenc,
        args.json_fez, args.json_kingston, qp=args.qp,
        dump_frame=args.dump_frame, dump_path=args.dump_path,
        ass_path=args.ass,
    )

```

---

## synth_finite_fiber_audio.py — Procedural stereo audio synth

```python
#!/usr/bin/env python3
"""
The Finite Fiber — Frame-accurate procedural audio synthesis (48 kHz / 32-bit float stereo WAV)
Synchronised with render_finite_fiber_proto.py (Acts 3, 4, 5, 6):
  - Act 3: 13 singular-value oscillators (U -> W_q, rank-2 collapse)
  - Act 4: q=5 QuQuint resonance (L=2) & q=31 dual-QPU stereo separation (fez L / kingston R)
  - Act 5: Artin-Schreier particles (q=53) + 17 GUE modal bells
  - Act 6: N=31 non-Markovian noise -> XY4 filter gate -> 5-peak chord [0, 6, 13, 19, 26]

Usage:
  python3 synth_finite_fiber_audio.py --act 4 --preview
  python3 synth_finite_fiber_audio.py --act 6 --4k \
      --json-fez pt_qpu_nonmarkovian_089_raw_fez.json \
      --json-kingston pt_qpu_nonmarkovian_089_raw_kingston.json
"""

import argparse
import json
import math
import os
import struct
import numpy as np

SR = 48000

ACT_FULL_DURATIONS = {
    1: 95.0,
    2: 85.0,
    3: 80.0,
    4: 95.0,
    5: 110.0,
    6: 105.0,
}
QPE31_PEAK_BINS = [0, 6, 13, 19, 26]

EXP089_DEFAULTS = {
    "fez": {
        "galois_inv_base": 0.82400, "galois_ortho_base": 0.22125,
        "galois_inv_mit": 0.78400,  "galois_ortho_mit": 0.29750,
        "markov_exact5": 0.43079,
        "base_exact5": 0.16946,
        "mit_exact5": 0.19262,
    },
    "kingston": {
        "galois_inv_base": 0.86975, "galois_ortho_base": 0.15950,
        "galois_inv_mit": 0.85075,  "galois_ortho_mit": 0.24275,
        "markov_exact5": 0.52477,
        "base_exact5": 0.20976,
        "mit_exact5": 0.26383,
    },
}


# ============================================================================
# 1. DATA LOADER & MATHEMATICS
# ============================================================================

def _counts_to_exact5(counts_dict: dict) -> float:
    total, hit = 0.0, 0.0
    for k, v in counts_dict.items():
        if isinstance(k, str):
            kc = k.strip().split()[-1]
            idx = int(kc, 2) if set(kc) <= {"0", "1"} else int(kc)
        else:
            idx = int(k)
        if 0 <= idx < 32:
            total += float(v)
            if idx in QPE31_PEAK_BINS:
                hit += float(v)
    return hit / total if total > 0 else 0.0


def load_qpu_audio_data(json_path: str | None, backend_key: str) -> dict:
    d = dict(EXP089_DEFAULTS[backend_key])
    if not json_path or not os.path.isfile(json_path):
        return d
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        for src_key, dst_key in [
            ("baseline_arm0_counts", "base_exact5"),
            ("mitigated_arm0_counts", "mit_exact5"),
            ("arm0_baseline", "base_exact5"),
            ("arm0_mitigated", "mit_exact5"),
        ]:
            if src_key in raw and isinstance(raw[src_key], dict):
                d[dst_key] = _counts_to_exact5(raw[src_key])
        if "baseline" in raw and isinstance(raw["baseline"], dict):
            b_arm = raw["baseline"].get("arm0", raw["baseline"])
            if isinstance(b_arm, dict) and "counts" in b_arm:
                d["base_exact5"] = _counts_to_exact5(b_arm["counts"])
        if "mitigated" in raw and isinstance(raw["mitigated"], dict):
            m_arm = raw["mitigated"].get("arm0", raw["mitigated"])
            if isinstance(m_arm, dict) and "counts" in m_arm:
                d["mit_exact5"] = _counts_to_exact5(m_arm["counts"])
        for k in ("galois_inv_base", "galois_ortho_base", "galois_inv_mit", "galois_ortho_mit"):
            if k in raw:
                d[k] = float(raw[k])

        # EXP-089 real schema: raw_counts_baseline / raw_counts_xy4_twirl
        rb = raw.get("raw_counts_baseline")
        rm = raw.get("raw_counts_xy4_twirl")
        if isinstance(rb, dict) and isinstance(rb.get("arm0_n31_qpe_opt"), dict):
            d["base_exact5"] = _counts_to_exact5(rb["arm0_n31_qpe_opt"])
        if isinstance(rm, dict) and isinstance(rm.get("arm0_n31_qpe_opt"), dict):
            d["mit_exact5"] = _counts_to_exact5(rm["arm0_n31_qpe_opt"])

        def _p0_arm(block, arm):
            counts = block.get(arm) if isinstance(block, dict) else None
            if not isinstance(counts, dict):
                return None
            total = sum(float(v) for v in counts.values())
            return float(counts.get("0", 0)) / total if total > 0 else None

        for block, suffix in ((rb, "base"), (rm, "mit")):
            inv = _p0_arm(block, "arm2_q31_galois_inv")
            ort = _p0_arm(block, "arm3_q31_galois_ortho_k2")
            if inv is not None:
                d[f"galois_inv_{suffix}"] = inv
            if ort is not None:
                d[f"galois_ortho_{suffix}"] = ort
    except Exception as exc:
        print(f"[Warning] Audio loader fallback for {json_path} ({exc})")
    return d


def build_weil_operators(q: int):
    idx = np.arange(q, dtype=np.int64)
    zeta = np.exp(2j * np.pi / q)
    F_q = (zeta ** np.outer(idx, idx)) / np.sqrt(q)
    D_1 = np.diag(zeta ** ((idx * idx) % q))
    Pi_G = np.zeros((q, q), dtype=np.complex128)
    for a in range(1, q):
        M_a = np.zeros((q, q), dtype=np.complex128)
        for x in range(q):
            M_a[(a * x) % q, x] = 1.0
        Pi_G += M_a
    Pi_G /= (q - 1)
    U = D_1 @ F_q
    return U, Pi_G @ U


def compute_artin_schreier_angles(q: int) -> np.ndarray:
    x = np.arange(q, dtype=np.int64)
    angles = np.zeros(q, dtype=np.float64)
    denom = 2.0 * math.sqrt(q)
    for a in range(q):
        s_val = np.sum(np.exp(2j * np.pi * ((x**3 + a * x) % q) / q))
        angles[a] = math.acos(np.clip(s_val.real / denom, -1.0, 1.0))
    return angles


# ============================================================================
# 2. DSP BUILDING BLOCKS
# ============================================================================

def pan_stereo(mono: np.ndarray, pan: float) -> np.ndarray:
    angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (0.25 * math.pi)
    out = np.empty((len(mono), 2), dtype=np.float64)
    out[:, 0] = mono * math.cos(angle)
    out[:, 1] = mono * math.sin(angle)
    return out


def synth_modal_bell(freq: float, dur_s: float, amp: float = 0.25) -> np.ndarray:
    n = int(SR * dur_s)
    t = np.arange(n, dtype=np.float64) / SR
    partials = [(1.00, 1.00, 1.8), (2.00, 0.55, 2.6), (2.76, 0.32, 3.8), (4.07, 0.18, 5.2), (5.43, 0.10, 7.0)]
    sig = np.zeros(n, dtype=np.float64)
    attack = np.minimum(1.0, t / 0.004)
    for ratio, weight, decay in partials:
        f = freq * ratio
        if f < SR * 0.45:
            sig += weight * np.sin(2.0 * np.pi * f * t) * np.exp(-decay * t)
    return sig * attack * amp


def correlated_nonmarkovian_noise(n_samples: int, seed: int, alpha_mem: float = 0.965) -> np.ndarray:
    """
    Generates temporally correlated (non-Markovian) noise via a 1-pole memory filter
    plus slow coherent phase modulation (crosstalk character).
    """
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n_samples)
    # Fast FFT convolution with an exponential memory kernel h[k] = alpha^k
    k_len = 512
    kernel = alpha_mem ** np.arange(k_len, dtype=np.float64)
    kernel /= np.linalg.norm(kernel)
    n_fft = 1 << (n_samples + k_len - 1).bit_length()
    colored = np.fft.irfft(np.fft.rfft(white, n=n_fft) * np.fft.rfft(kernel, n=n_fft), n=n_fft)[:n_samples]
    return colored / (np.std(colored) + 1e-12)


def apply_stereo_reverb(stereo: np.ndarray, rt60: float = 2.6, wet: float = 0.28) -> np.ndarray:
    rng = np.random.default_rng(42)
    ir_len = int(SR * rt60)
    t = np.arange(ir_len, dtype=np.float64) / SR
    env = np.exp(-6.907755 * t / rt60) * np.minimum(1.0, t / 0.025)
    n_fft = 1 << (len(stereo) + ir_len - 1).bit_length()
    wet_sig = np.zeros_like(stereo)
    for ch in range(2):
        ir = rng.standard_normal(ir_len) * env
        ir = np.convolve(ir, np.ones(12) / 12.0, mode="same")
        ir /= (np.linalg.norm(ir) + 1e-12)
        conv = np.fft.irfft(np.fft.rfft(stereo[:, ch], n=n_fft) * np.fft.rfft(ir, n=n_fft), n=n_fft)[:len(stereo)]
        wet_sig[:, ch] = conv
    return (1.0 - wet) * stereo + wet * wet_sig


def write_wav_float32(path: str, stereo: np.ndarray):
    stereo = np.tanh(stereo * 0.95)
    peak = np.max(np.abs(stereo)) + 1e-12
    stereo = (stereo / peak) * 0.89125  # -1.0 dBFS
    data = stereo.astype(np.float32).tobytes()
    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + len(data)))
        f.write(b"WAVEfmt ")
        f.write(struct.pack("<IHHIIHH", 16, 3, 2, SR, SR * 8, 8, 32))
        f.write(b"data")
        f.write(struct.pack("<I", len(data)))
        f.write(data)


# ============================================================================
# 3. ACT SYNTHESISERS (ACTS 1-6)
# ============================================================================

def synth_act1(duration_s: float) -> np.ndarray:
    """
    Prologue & Act 1 (00:00-01:35):
      - t in [0.000, 0.232): 55 Hz sub-bass + harmonic series + 7 golden zero impulses
      - t in [0.232, 0.579): left warm F_q[T] overtone (with reverb), right dry Z clicks (no reverb)
      - t in [0.579, 1.000]: 122 counterexample dissonances -> lock into a pure fifth at 0 sorry
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    wet_bus = np.zeros((n_samples, 2), dtype=np.float64)
    dry_bus = np.zeros((n_samples, 2), dtype=np.float64)

    # --- Phase A: Prologue (55 Hz + harmonic series) ---
    w_pro = np.clip(1.0 - np.maximum(0.0, (t_norm - 0.20) / 0.055), 0.0, 1.0)
    ramp_over = np.clip(t_norm / 0.20, 0.0, 1.0)
    sub = 0.22 * np.sin(2.0 * np.pi * 55.0 * t_audio) * (0.45 + 0.55 * w_pro)
    overtones = (
        0.10 * np.sin(2.0 * np.pi * 110.0 * t_audio)
        + 0.07 * np.sin(2.0 * np.pi * 165.0 * t_audio) * ramp_over
        + 0.05 * np.sin(2.0 * np.pi * 220.0 * t_audio) * (ramp_over ** 1.5)
        + 0.03 * np.sin(2.0 * np.pi * 275.0 * t_audio) * (ramp_over ** 2.0)
    ) * w_pro
    wet_bus += pan_stereo(sub + overtones, 0.0)

    # 7 golden zero impulses in the prologue
    for i, u_pos in enumerate([0.04, 0.075, 0.105, 0.135, 0.16, 0.185, 0.205]):
        idx = int(u_pos * duration_s * SR)
        bell = synth_modal_bell(220.0 * (1.0 + 0.25 * (i % 4)), dur_s=1.4, amp=0.075)
        nb = min(len(bell), n_samples - idx)
        if nb > 0:
            wet_bus[idx:idx + nb] += pan_stereo(bell[:nb], -0.45 + 0.15 * i)

    # --- Phase B: Multiplicity Barrier (Split Stereo) ---
    w_bar = (
        np.clip((t_norm - 0.215) / 0.045, 0.0, 1.0)
        * np.clip(1.0 - np.maximum(0.0, (t_norm - 0.55) / 0.05), 0.0, 1.0)
    )
    # Left (-0.68): warm, continuous F_q[T] string pad with gentle vibrato
    vib = 0.003 * np.sin(2.0 * np.pi * 4.8 * t_audio)
    phase_f = 2.0 * np.pi * 110.0 * np.cumsum(1.0 + vib) / SR
    fq_pad = (
        0.18 * np.sin(phase_f)
        + 0.10 * np.sin(2.0 * phase_f)
        + 0.06 * np.sin(3.0 * phase_f)
        + 0.03 * np.sin(4.0 * phase_f)
    ) * w_bar
    wet_bus += pan_stereo(fq_pad, -0.68)

    # Right (+0.68): dry, woody click impulses (no reverb on dry_bus)
    rng = np.random.default_rng(1969)
    n_clicks = max(14, int(duration_s * 0.45))
    click_u = np.linspace(0.245, 0.555, n_clicks) + rng.uniform(-0.003, 0.003, size=n_clicks)
    for k, u_pos in enumerate(np.clip(click_u, 0.24, 0.56)):
        idx = int(u_pos * duration_s * SR)
        click_len = min(int(0.018 * SR), n_samples - idx)
        if click_len > 0:
            tk = np.arange(click_len, dtype=np.float64) / SR
            fc = 1150.0 + (k % 5) * 280.0
            wood = (
                0.24 * np.sin(2.0 * np.pi * fc * tk)
                + 0.12 * np.sin(2.0 * np.pi * (fc * 1.93) * tk)
            ) * np.exp(-320.0 * tk)
            dry_bus[idx:idx + click_len] += pan_stereo(wood, 0.68)

    # --- Phase C: 122 counterexamples -> pure fifth at '0 sorry' ---
    w_ce = (
        np.clip((t_norm - 0.60) / 0.08, 0.0, 1.0)
        * np.clip(1.0 - np.maximum(0.0, (t_norm - 0.76) / 0.08), 0.0, 1.0)
    )
    # Dissonant minor second during the amber-red glow
    friction = (
        0.11 * np.sin(2.0 * np.pi * 220.00 * t_audio)
        + 0.10 * np.sin(2.0 * np.pi * 233.08 * t_audio)
        + 0.06 * np.sin(2.0 * np.pi * 311.13 * t_audio)
    ) * w_ce
    wet_bus += pan_stereo(friction, 0.0)

    # 122 fine counterexample shards in stereo space
    for i in range(122):
        onset_u = 0.615 + (i / 122.0) * 0.145
        idx = int(onset_u * duration_s * SR)
        g_len = min(int(0.022 * SR), n_samples - idx)
        if g_len > 0:
            tg = np.arange(g_len, dtype=np.float64) / SR
            fg = 440.0 + ((i * 73) % 1050)
            shard = 0.055 * np.sin(2.0 * np.pi * fg * tg) * np.exp(-210.0 * tg)
            wet_bus[idx:idx + g_len] += pan_stereo(shard, math.cos(i * 2.39996) * 0.85)

    # Lock into a pure fifth (A2 + E3 + A3 + E4) + verification bell
    w_ver = np.clip((t_norm - 0.76) / 0.10, 0.0, 1.0)
    fifth = (
        0.20 * np.sin(2.0 * np.pi * 110.0 * t_audio)
        + 0.15 * np.sin(2.0 * np.pi * 165.0 * t_audio)
        + 0.09 * np.sin(2.0 * np.pi * 220.0 * t_audio)
        + 0.05 * np.sin(2.0 * np.pi * 330.0 * t_audio)
    ) * w_ver
    wet_bus += pan_stereo(fifth, 0.0)

    v_idx = int(0.84 * duration_s * SR)
    v_bell = synth_modal_bell(659.25, dur_s=max(1.2, duration_s * 0.15), amp=0.16)
    nvb = min(len(v_bell), n_samples - v_idx)
    if nvb > 0:
        wet_bus[v_idx:v_idx + nvb] += pan_stereo(v_bell[:nvb], 0.0)

    out = apply_stereo_reverb(wet_bus, rt60=2.6, wet=0.32) + dry_bus
    fade_in = min(int(SR * 0.35), n_samples // 4)
    fade_out = min(int(SR * 0.65), n_samples // 4)
    out[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    out[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return out


def synth_act2(duration_s: float) -> np.ndarray:
    """
    Act 2 (01:35-03:00): Inside the Local Fiber (paced v2)
      - t in [0.000, 0.180): brisk AddCircle 1 pad + plucked overtones for q in {5, 7, 11, 13}
      - t in [0.145, 0.385): phase-modulated arpeggios from D_1 = diag(zeta_13^{x^2})
      - t in [0.385, 1.000]: pulsing L^2 wave-loop cycles with wide hall reverb
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # Continuous choir pad for AddCircle 1 (C2 + G2 + C3)
    slow_swell = 0.78 + 0.22 * np.sin(2.0 * np.pi * (t_norm * 2.5))
    pad_gain = 1.0 - 0.30 * np.clip((t_norm - 0.42) / 0.58, 0.0, 1.0)
    pad = (
        0.16 * np.sin(2.0 * np.pi * 65.41 * t_audio)
        + 0.11 * np.sin(2.0 * np.pi * 98.00 * t_audio)
        + 0.07 * np.sin(2.0 * np.pi * 130.81 * t_audio)
    ) * slow_swell * pad_gain
    stereo += pan_stereo(pad, 0.0)

    # --- Phase A: brisk sequence q in {5, 7, 11, 13} synchronised with build_act2_geometry ---
    windows = [
        (0.004, 0.045, 5),
        (0.048, 0.082, 7),
        (0.085, 0.118, 11),
        (0.121, 0.165, 13),
    ]
    for u0, u1, q_val in windows:
        for k in range(q_val):
            onset_u = u0 + (k / max(1, q_val)) * (u1 - u0) * 0.88
            idx = int(onset_u * duration_s * SR)
            n_p = min(int(0.45 * SR), n_samples - idx)
            if n_p > 0:
                tp = np.arange(n_p, dtype=np.float64) / SR
                f_k = 220.0 * (2.0 ** (k / q_val))
                env = np.minimum(1.0, tp / 0.005) * np.exp(-6.5 * tp)
                pluck = (0.095 * np.sin(2.0 * np.pi * f_k * tp) + 0.032 * np.sin(4.0 * np.pi * f_k * tp)) * env
                stereo[idx:idx + n_p] += pan_stereo(pluck, math.cos(2.0 * math.pi * k / q_val) * 0.72)

    # --- Phase B: quadratic Gauss phases D_1 * F_13 (2 passes of 13 steps each) ---
    q = 13
    n_steps = 2 * q
    for s_i in range(n_steps):
        x = s_i % q
        phi = ((x * x) % q) / float(q)
        onset_u = 0.150 + (s_i / n_steps) * (0.385 - 0.150)
        idx = int(onset_u * duration_s * SR)
        n_g = min(int(0.55 * SR), n_samples - idx)
        if n_g > 0:
            tg = np.arange(n_g, dtype=np.float64) / SR
            fc = 261.63 * (2.0 ** (phi * 1.5))
            mod_env = np.exp(-9.0 * tg)
            pm_idx = 0.65 + 1.85 * phi
            voice = 0.09 * np.sin(2.0 * np.pi * fc * tg + pm_idx * mod_env * np.sin(4.0 * np.pi * fc * tg))
            voice *= np.minimum(1.0, tg / 0.006) * np.exp(-4.5 * tg)
            stereo[idx:idx + n_g] += pan_stereo(voice, math.cos(2.0 * math.pi * phi) * 0.80)

    # --- Phase C: finite torus vs. L^2 — 4 pulsing loop cycles of 14 fourierLp modes k = 7..20 ---
    loop_len_u = 0.145
    n_cycles = 5
    for cyc in range(n_cycles):
        cyc_start_u = 0.385 + cyc * loop_len_u
        if cyc_start_u >= 0.99:
            break
        for m in range(14):
            k_mode = 7 + m
            onset_u = cyc_start_u + (m / 14.0) * loop_len_u * 0.55
            if onset_u >= 0.995:
                continue
            idx = int(onset_u * duration_s * SR)
            n_r = min(int(3.2 * SR), n_samples - idx)
            if n_r > 0:
                tr = np.arange(n_r, dtype=np.float64) / SR
                f_mode = min(6500.0, 130.81 * (k_mode / 2.0))
                fade_m = np.minimum(1.0, tr / 0.35) * np.exp(-1.6 * tr)
                amp_m = (0.026 * math.exp(-0.08 * m)) * (0.75 + 0.25 * cyc) * max(0.35, 1.0 - 0.12 * cyc)
                ring = amp_m * np.sin(2.0 * np.pi * f_mode * tr) * fade_m
                stereo[idx:idx + n_r] += pan_stereo(ring, math.sin(k_mode * 1.15 + cyc * 0.8) * 0.90)
            # rhythmic low pulse at cycle start (beat accent)
        p_idx = int(cyc_start_u * duration_s * SR)
        n_pulse = min(int(1.2 * SR), n_samples - p_idx)
        if n_pulse > 0:
            tb = np.arange(n_pulse, dtype=np.float64) / SR
            pulse_wave = 0.10 * np.sin(2.0 * np.pi * 55.0 * tb) * np.minimum(1.0, tb / 0.04) * np.exp(-3.2 * tb)
            stereo[p_idx:p_idx + n_pulse] += pan_stereo(pulse_wave, 0.0)

    fade_in = min(int(SR * 0.35), n_samples // 4)
    fade_out = min(int(SR * 0.85), n_samples // 4)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return apply_stereo_reverb(stereo, rt60=3.6, wet=0.36)


def synth_act3(fps: int, duration_s: float, q: int = 13) -> np.ndarray:
    total_frames = int(fps * duration_s)
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_frames = np.linspace(0.0, duration_s, total_frames)

    U, W_q = build_weil_operators(q)
    sigma_curves = np.zeros((q, total_frames), dtype=np.float64)
    for f in range(total_frames):
        u = f / max(1, total_frames - 1)
        alpha = u * u * (3.0 - 2.0 * u)
        _, sigma_curves[:, f], _ = np.linalg.svd((1.0 - alpha) * U + alpha * W_q)

    stereo = pan_stereo(0.14 * np.sin(2.0 * np.pi * 55.0 * t_audio), 0.0)
    base_freqs = [110.0, 165.0] + [220.0 * (2.0 ** (k / q)) for k in range(2, q)]

    for m in range(q):
        sig_env = np.interp(t_audio, t_frames, sigma_curves[m])
        if m < 2:
            phase = 2.0 * np.pi * base_freqs[m] * t_audio
            voice = (0.24 * np.sin(phase) + 0.07 * np.sin(2.0 * phase)) * sig_env
            pan = -0.18 if m == 0 else 0.18
        else:
            f_inst = base_freqs[m] * (0.88 + 0.12 * sig_env)
            phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
            voice = np.sin(phase) * (0.11 * (sig_env ** 1.6))
            pan = math.cos(2.0 * math.pi * m / q) * 0.75
        stereo += pan_stereo(voice, pan)

    fade = int(SR * 0.4)
    stereo[:fade] *= np.linspace(0.0, 1.0, fade)[:, None]
    stereo[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    return apply_stereo_reverb(stereo, rt60=2.8, wet=0.30)


def synth_act4(duration_s: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Act 4:
      - t in [0.0, 0.45): q=5 QuQuint walk (peak at L=2 -> resonance chord + shot clicks)
      - t in [0.45, 1.0]: q=31 dual-QPU stereo separation (fez left, kingston right)
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    w_q5 = np.clip(1.0 - np.maximum(0.0, (t_norm - 0.38) / 0.12), 0.0, 1.0)
    w_q31 = np.clip((t_norm - 0.42) / 0.12, 0.0, 1.0)

    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # --- Part A: q=5 QuQuint walk & L=2 resonance ---
    step_phase = np.minimum(1.0, t_norm / 0.35)
    res_boost = np.exp(-((step_phase - 0.65) ** 2) / 0.04)  # Exactly synchronised with the render peak

    # 5 diskrete Walk-Taktpulse (L = 0..4)
    for step_idx in range(5):
        onset_s = (0.04 + step_idx * 0.075) * duration_s
        s_idx = int(onset_s * SR)
        is_l2 = (step_idx == 2)
        bell = synth_modal_bell(440.0 if is_l2 else 220.0 * (1.0 + 0.15 * step_idx), 0.7 if is_l2 else 0.25,
                                amp=0.22 if is_l2 else 0.09)
        n_b = min(len(bell), n_samples - s_idx)
        if n_b > 0:
            stereo[s_idx:s_idx + n_b] += pan_stereo(bell[:n_b], 0.0)

    # Warm resonance chord at L = 2 (D2 + A2 + F#3)
    q5_chord = (
        0.18 * np.sin(2.0 * np.pi * 146.83 * t_audio)
        + 0.14 * np.sin(2.0 * np.pi * 220.00 * t_audio)
        + 0.10 * np.sin(2.0 * np.pi * 369.99 * t_audio)
    ) * (0.25 + 0.75 * res_boost) * w_q5
    stereo += pan_stereo(q5_chord, 0.0)

    # Subtle hardware shot clicks during the q=5 overlap
    rng = np.random.default_rng(63)
    shot_times = rng.uniform(0.18 * duration_s, 0.40 * duration_s, size=90)
    for st in shot_times:
        idx = int(st * SR)
        if idx + 120 < n_samples:
            tk = np.arange(120, dtype=np.float64) / SR
            click = 0.035 * np.sin(2.0 * np.pi * 3200.0 * tk) * np.exp(-80.0 * tk)
            stereo[idx:idx + 120] += pan_stereo(click, rng.uniform(-0.5, 0.5))

    # --- Part B: q=31 dual-QPU stereo separation (fez left, kingston right) ---
    mit_blend = np.clip((t_norm - 0.62) / 0.25, 0.0, 1.0)
    mit_s = mit_blend * mit_blend * (3.0 - 2.0 * mit_blend)

    for pan_pos, data, f_root in [(-0.72, fez, 110.0), (0.72, kingston, 110.45)]:
        inv_env = ((1.0 - mit_s) * data["galois_inv_base"] + mit_s * data["galois_inv_mit"]) * w_q31
        ort_env = ((1.0 - mit_s) * data["galois_ortho_base"] + mit_s * data["galois_ortho_mit"]) * w_q31

        # Invariant sector (k=0): clear fifth
        v_inv = (0.26 * np.sin(2.0 * np.pi * f_root * t_audio)
                 + 0.15 * np.sin(2.0 * np.pi * (f_root * 1.5) * t_audio)) * inv_env
        # Orthogonal sector (k=2): lower, slightly beating secondary layer
        v_ort = (0.14 * np.sin(2.0 * np.pi * (f_root * 1.414) * t_audio)) * ort_env

        stereo += pan_stereo(v_inv + v_ort, pan_pos)

    fade = int(SR * 0.4)
    stereo[:fade] *= np.linspace(0.0, 1.0, fade)[:, None]
    stereo[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    return apply_stereo_reverb(stereo, rt60=2.6, wet=0.28)


def synth_act5(duration_s: float, q: int = 53) -> np.ndarray:
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    pad = 0.13 * np.sin(2.0 * np.pi * 82.41 * t_audio) + 0.08 * np.sin(2.0 * np.pi * 123.61 * t_audio)
    stereo = pan_stereo(pad, 0.0)

    angles = compute_artin_schreier_angles(q)
    raw_sp = np.diff(np.sort(angles))
    norm_sp = raw_sp / (np.mean(raw_sp) + 1e-12)

    draw_end = duration_s / 1.35
    for a in range(q):
        s_idx = int((a / q) * draw_end * 0.92 * SR)
        freq = 330.0 * (2.0 ** (angles[a] / math.pi * 1.5))
        n_g = min(int(SR * 0.55), n_samples - s_idx)
        if n_g > 0:
            tg = np.arange(n_g, dtype=np.float64) / SR
            grain = 0.055 * np.sin(2.0 * np.pi * freq * tg) * (np.sin(np.pi * tg / 0.55) ** 2)
            stereo[s_idx:s_idx + n_g] += pan_stereo(grain, math.cos(angles[a]) * 0.8)

    n_bells = 17
    bell_indices = np.linspace(0, len(norm_sp) - 1, n_bells, dtype=int)
    for idx_pos, sp_idx in enumerate(bell_indices):
        delta_j = float(norm_sp[sp_idx])
        s_idx = int((0.55 + (idx_pos / max(1, n_bells - 1)) * 0.33) * duration_s * SR)
        bell = synth_modal_bell(293.66 * (2.0 ** (np.clip(delta_j, 0.15, 2.6) * 0.65)), 2.4, amp=0.14)
        n_b = min(len(bell), n_samples - s_idx)
        if n_b > 0:
            stereo[s_idx:s_idx + n_b] += pan_stereo(bell[:n_b], ((idx_pos / max(1, n_bells - 1)) * 2.0 - 1.0) * 0.65)

    fade_in, fade_out = int(SR * 0.35), int(SR * 0.8)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return apply_stereo_reverb(stereo, rt60=3.2, wet=0.34)


def synth_act6(duration_s: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Act 6: N=31 dual-QPU XY4 filter gate from non-Markovian noise
    into the 5-peak chord [0, 6, 13, 19, 26] (fez left, kingston right).
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    # Exactly synchronised with render_finite_fiber_proto.py (t in [0.35, 0.75])
    mit_raw = np.clip((t_norm - 0.35) / 0.40, 0.0, 1.0)
    mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)

    # Rhythmic XY4 echo pulse during the activation phase (8 Hz)
    xy4_active = ((t_norm >= 0.35) & (t_norm <= 0.75)).astype(np.float64)
    xy4_gate = 1.0 - 0.32 * xy4_active * (0.5 - 0.5 * np.cos(2.0 * np.pi * 8.0 * t_audio))

    # 1. Deep 55 Hz sub drone (carries the 944-depth circuit)
    stereo = pan_stereo(0.16 * np.sin(2.0 * np.pi * 55.0 * t_audio), 0.0)

    # 2. 5-peak chord from the exact QPE bins [0, 6, 13, 19, 26]
    #    Frequency mapping: f_b = 110 Hz * 2^(b / 16) -> open, harmonically shimmering 5-tone chord
    peak_freqs = [110.0 * (2.0 ** (b / 16.0)) for b in QPE31_PEAK_BINS]

    for seed, pan_pos, data in [(8901, -0.65, fez), (8902, 0.65, kingston)]:
        # Correlated non-Markovian noise (drops under XY4 but never vanishes completely!)
        nm_noise = correlated_nonmarkovian_noise(n_samples, seed=seed, alpha_mem=0.968)
        # Honest remaining gap to the Markovian prediction sets the residual noise floor
        gap_ratio = max(0.25, 1.0 - (data["mit_exact5"] / max(1e-6, data["markov_exact5"])))
        noise_env = (0.22 * (1.0 - mit_s) + 0.14 * gap_ratio * mit_s) * xy4_gate
        stereo += pan_stereo(nm_noise * noise_env, pan_pos)

        # 5-peak chord grows out of the noise proportional to the real exact5 mass
        exact5_live = (1.0 - mit_s) * data["base_exact5"] + mit_s * data["mit_exact5"]
        chord = np.zeros(n_samples, dtype=np.float64)
        for i, freq in enumerate(peak_freqs):
            # Slight temporal stagger as the 5 peaks settle in
            detune = 1.0 + (0.0015 if pan_pos > 0 else -0.0015)
            chord += (0.22 / (1.0 + 0.25 * i)) * np.sin(2.0 * np.pi * freq * detune * t_audio)

        # Signal emerges clearly with exact5_live * xy4_gate (kingston louder/more present than fez)
        signal_env = (exact5_live * 1.45) * (0.35 + 0.65 * mit_s) * xy4_gate
        stereo += pan_stereo(chord * signal_env, pan_pos)

    # 3. One last high closing bell at the end of Act 6 (The Open Horizon)
    end_bell_idx = int(0.82 * duration_s * SR)
    end_bell = synth_modal_bell(440.0, dur_s=max(1.2, duration_s * 0.18), amp=0.14)
    n_eb = min(len(end_bell), n_samples - end_bell_idx)
    if n_eb > 0:
        stereo[end_bell_idx:end_bell_idx + n_eb] += pan_stereo(end_bell[:n_eb], 0.0)

    fade_in, fade_out = int(SR * 0.4), int(SR * 0.9)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return apply_stereo_reverb(stereo, rt60=3.0, wet=0.32)


# ============================================================================
# 4. CLI
# ============================================================================

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[1, 2, 3, 4, 5, 6], default=6)
    p.add_argument("--preview", action="store_true", help="30fps, 8.0s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="60fps, 12.0s")
    p.add_argument("--full", action="store_true", help="Exact act length from the 9:30 master timeline")
    p.add_argument("--json-fez", type=str, default=None, help="Path to EXP-089 ibm_fez raw JSON")
    p.add_argument("--json-kingston", type=str, default=None, help="Path to EXP-089 ibm_kingston raw JSON")
    p.add_argument("--out", type=str, default=None, help="Explicit output WAV path")
    args = p.parse_args()

    fps, dur = (60, 12.0) if args.uhd else (30, 8.0)
    if args.full:
        dur = ACT_FULL_DURATIONS[args.act]
    tag = "full" if args.full else ("2160p60" if args.uhd else "1080p30")
    out_wav = args.out or f"finite_fiber_act{args.act}_{tag}.wav"

    fez_data = load_qpu_audio_data(args.json_fez, "fez")
    king_data = load_qpu_audio_data(args.json_kingston, "kingston")

    print(f"Synthesising Act {args.act} ({dur:.1f}s @ {SR} Hz stereo) -> {out_wav}")
    if args.act == 1:
        audio = synth_act1(dur)
    elif args.act == 2:
        audio = synth_act2(dur)
    elif args.act == 3:
        audio = synth_act3(fps, dur)
    elif args.act == 4:
        audio = synth_act4(dur, fez_data, king_data)
    elif args.act == 5:
        audio = synth_act5(dur)
    else:
        audio = synth_act6(dur, fez_data, king_data)

    write_wav_float32(out_wav, audio)
    print("Done.")

```

---

## build_master_overlays.py — ASS HUD overlays, bridge banners, SRT generator

```python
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
        return 36
    if max_line_len <= 68:
        return 48
    if max_line_len <= 84:
        return 44
    if max_line_len <= 104:
        return 38
    return 34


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
            continue
        m = t_re.search(lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        t0 = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        t1 = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        text = "\n".join(lines[2:])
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
Style: HUD,JetBrains Mono,48,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Counter,JetBrains Mono,40,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Legend,JetBrains Mono,30,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,7,192,192,130,1
Style: Sub,JetBrains Mono,46,&H00F5EEE8,&H000000FF,&H00080503,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,192,192,130,1
Style: TC,JetBrains Mono,36,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,9,192,192,130,1
Style: Bridge,JetBrains Mono,40,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,192,192,130,1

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


def guide_line_event(t0: float, t1: float, y: int = 1872, width: int = 420, thick: int = 1) -> str:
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
    y = 1818
    # Gold swatch (ibm_fez)
    out.append(ev(
        t0, t1, "HUD",
        f"{{\\an7\\pos(192,{y + 4})\\p1\\1c{C_GOLD}\\1a&00&}}m 0 0 l 18 0 l 18 18 l 0 18{{\\p0}}",
        layer=1,
    ))
    out.append(hud_event(t0, t1, "ibm_fez", 222, y, style="Legend", size=30, color=C_GOLD))
    # Cyan swatch (ibm_kingston)
    x2 = 414
    out.append(ev(
        t0, t1, "HUD",
        f"{{\\an7\\pos({x2},{y + 4})\\p1\\1c{C_CYAN}\\1a&00&}}m 0 0 l 18 0 l 18 18 l 0 18{{\\p0}}",
        layer=1,
    ))
    out.append(hud_event(t0, t1, "ibm_kingston", x2 + 30, y, style="Legend", size=30, color=C_CYAN))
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
        events.append(hud_event(t0, t1, txt, 3648, 130, style="TC", size=36, color=C_MUTED,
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
        out.append(hud_event(0.0, 22.0, "PROLOG · The Finite Fiber", 192, 130, size=48))
        out.append(hud_event(0.0, 22.0, "Re(s) = 1/2 · Zeta23: >2/3 simple · >5/6 distinct", 192, 215,
                             size=38, color=C_CYAN))
        out.append(hud_event(0.5, 22.0, f"critical line · {7} zero nodes sampled", 192, 1730,
                             style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 2: Multiplicity Barrier (22-55 s)
        out.append(hud_event(22.0, 55.0, "01 · The Multiplicity Barrier", 192, 130, size=48))
        out.append(hud_event(22.0, 55.0, "F_q[T] (smooth derivation)  |  Z (discrete lattice, no linear derivation)",
                             192, 215, size=36, color=C_CYAN))
        out.append(hud_event(22.0, 55.0, "Stepanov 1969 · d^k/dx^k smooth vs. discrete lattice", 192, 1730,
                             style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 3: Lean-4 corpus (55-95 s)
        out.append(hud_event(55.0, 95.0, "01 · The Verified Corpus", 192, 130, size=48))
        out.append(hud_event(55.0, 95.0, "MasterKernel.lean → MasterAssemblyVerified.lean", 192, 215,
                             size=38, color=C_CYAN))
        out.append(hud_event(55.0, 73.0, "MasterKernel.lean · 122 counterexamples at c = 2", 192, 1730,
                             style="Counter", size=40, color=C_AMBER))
        out.append(hud_event(73.0, 95.0, "340 files · 4,876 theorems · 0 sorry · 0 custom axioms · 298/298 Prop",
                             192, 1730, style="Counter", size=38, color=C_GOLD))

    elif act == 2:
        # v2 pacing: brisk Bridge (0–15.3 s), Gauss (15.3–32.7 s), L^2 wave loops (32.7–85 s)
        out.append(hud_event(0.0, 15.3, "02 · Adelic Continuous Bridge", 192, 130, size=48))
        out.append(hud_event(0.0, 15.3, "AddCircle 1 sampled on Z/qZ (q = 5, 7, 11, 13)", 192, 215,
                             size=40, color=C_CYAN))
        q_steps = [(0.0, dur * 0.045, 5), (dur * 0.045, dur * 0.082, 7),
                   (dur * 0.082, dur * 0.118, 11), (dur * 0.118, 15.3, 13)]
        for a, b, qv in q_steps:
            out.append(hud_event(a, b, f"q = {qv} · sampled torsion points · discrete Fourier F_q",
                                 192, 1730, style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 2: Quadratic Gauss phases (15.3–32.7 s local)
        out.append(hud_event(15.3, 32.7, "02 · Quadratic Gauss Phases", 192, 130, size=48))
        out.append(hud_event(15.3, 32.7, "D_1 · F_13 in Z[ζ_13] · normalized Gauss-sum helices", 192, 215,
                             size=40, color=C_GOLD))
        out.append(hud_event(15.3, 32.7, "q = 13 · |G_k(13)| = 1 · 3D Fresnel helices in Mp_2(F_13)", 192, 1730,
                             style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 3: Finite Torus vs. L^2 wave loops (32.7–85 s local, 4 cycles of ~12.3 s)
        out.append(hud_event(32.7, 85.0, "02 · Finite Torus vs. L²", 192, 130, size=48))
        out.append(hud_event(32.7, 85.0, "finite_prime_torus_does_not_saturate_L2", 192, 215,
                             size=38, color=C_CYAN))
        loop_len = dur * 0.145
        loop_starts = [32.7 + k * loop_len for k in range(5)]
        for k in range(5):
            a = loop_starts[k]
            b = loop_starts[k + 1] if k + 1 < len(loop_starts) else 85.0
            if a >= 84.0:
                continue
            label = "wave loop (fast pulse)" if k == 4 else f"wave loop {k + 1}/4 (2-beat pulse)"
            out.append(hud_event(a, min(b, 85.0), f"L² modes k = 7..20 · {label}",
                                 192, 1730, style="Counter", size=40, color=C_SOFT_WHITE))

    elif act == 3:
        # Beat 1: Master Operator (0-20 s)
        out.append(hud_event(0.0, 20.0, "03 · The Master Operator", 192, 130, size=48))
        out.append(hud_event(0.0, 20.0, "W_q = Π_G · D_1 · F_q  (q = 13, EXP 073)", 192, 215,
                             size=42, color=C_CYAN))
        out.append(hud_event(0.0, 20.0, "U = D_1 · F_q unitary → σ_i = 1.000000 for all 13 modes", 192, 1730,
                             style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 2: Rank-2 Collapse (20-55 s) — live sigma_rest = 1 - alpha
        out.append(hud_event(20.0, 55.0, "03 · The Rank-2 Collapse", 192, 130, size=48))
        out.append(hud_event(20.0, 55.0, "q = 5 → 7 → 11 → 13 · σ = [1, 1, 0, …, 0] · rest < 10^-15",
                             192, 215, size=40, color=C_GOLD))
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
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 3: Finite Scope (55-80 s)
        out.append(hud_event(55.0, 80.0, "03 · Finite Scope", 192, 130, size=48))
        out.append(hud_event(55.0, 80.0, "W_q W_q† = Π_G · finite scope only (C^q)", 192, 215,
                             size=42, color=C_CYAN))
        for k in range(55, 80):
            tl = float(k)
            t = tl / 80.0
            alpha = smootherstep(0.20, 0.72, t)
            rest = max(0.0, 1.0 - alpha)
            if rest < 1e-6:
                txt = "σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings"
            else:
                txt = f"σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = {rest:.6f}"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=40, color=C_SOFT_WHITE))

    elif act == 4:
        # Beat 1: q=5 Quantum Random Walk (0-35 s)
        out.append(hud_event(0.0, 35.0, "04 · Quantum Random Walk", 192, 130, size=48))
        out.append(hud_event(0.0, 35.0, "q = 5 · L = ⌊√5⌋ = 2 · R₂ = 42.72% vs. 25% noise (EXP 060)",
                             192, 215, size=38, color=C_CYAN))
        out.append(hud_event(0.0, 35.0, "statevector resonance L = 2 · 5×5 walk grid", 192, 1730,
                             style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 2: ibm_fez hardware (35-60 s)
        out.append(hud_event(35.0, 60.0, "04 · ibm_fez Hardware", 192, 130, size=48))
        out.append(hud_event(35.0, 60.0, "EXP 063: P_{L=2}(q₀=0) = 98.08% · EXP 067: Δθ 0.07–0.38%",
                             192, 215, size=38, color=C_GOLD))
        out.append(hud_event(35.0, 60.0, "job dc1f7ids2omc738ahl0g · job dc1kabqnj2vs73dffch0", 192, 1730,
                             style="Counter", size=38, color=C_SOFT_WHITE))
        # Beat 3: Dual-QPU Galois Separation q=31 (60-95 s) — live sep interpolation
        out.append(hud_event(60.0, 95.0, "04 · Dual-QPU Galois Separation", 192, 130, size=48))
        out.append(hud_event(60.0, 95.0, "EXP 089 Track B (q = 31) · k=0 invariant (gold) · k=2 orthogonal (violet)",
                             192, 215, size=36, color=C_CYAN))
        out.extend(chip_legend_events(60.0, 95.0))
        for k in range(60, 95):
            tl = float(k)
            t = tl / 95.0
            mit_blend = min(1.0, max(0.0, (t - 0.62) / 0.25))
            mit_s = mit_blend * mit_blend * (3.0 - 2.0 * mit_blend)
            f_sep = (1.0 - mit_s) * EXP089_FEZ["sep_base"] + mit_s * EXP089_FEZ["sep_mit"]
            k_sep = (1.0 - mit_s) * EXP089_KINGSTON["sep_base"] + mit_s * EXP089_KINGSTON["sep_mit"]
            txt = f"separation: fez {f_sep:.4f} | kingston {k_sep:.4f}  →  0.4865 / 0.6080"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=40, color=C_SOFT_WHITE))

    elif act == 5:
        # Beat 1: Artin-Schreier / Deligne (0-35 s)
        out.append(hud_event(0.0, 35.0, "05 · Artin–Schreier", 192, 130, size=48))
        out.append(hud_event(0.0, 35.0, "|S(x³ + ax)| ≤ 2√q · Deligne bound (EXP 064)", 192, 215,
                             size=42, color=C_CYAN))
        for k in range(0, 35):
            tl = float(k)
            t = tl / 110.0
            progress = min(1.0, t * 1.35)
            n_paths = int(round(progress * 53))
            txt = f"q = 53 · paths {n_paths:02d}/53 · max ratio to Deligne 0.9554"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=40, color=C_SOFT_WHITE))
        # Beat 2: Wigner Semicircle (35-70 s)
        out.append(hud_event(35.0, 70.0, "05 · Wigner Semicircle", 192, 130, size=48))
        out.append(hud_event(35.0, 70.0, "EXP 066 · q ≤ 1009 · m₂ = 1/4 · m₄ = 1/8 · m₆ = 5/64",
                             192, 215, size=40, color=C_GOLD))
        out.append(hud_event(35.0, 70.0, "μ₃ ramification at q ≡ 1 (mod 3) · H-WST-1..3 confirmed · H-WST-4 refuted (max D_KS = 0.0517)",
                             192, 1730, style="Counter", size=36, color=C_SOFT_WHITE))
        # Beat 3: GUE Level Spacing (70-110 s)
        out.append(hud_event(70.0, 110.0, "05 · GUE Level Spacing", 192, 130, size=48))
        out.append(hud_event(70.0, 110.0, "EXP 068–071 · P(s < 0.2) = 0.00 · C = 1.491",
                             192, 215, size=40, color=C_CYAN))
        m = EXP071_METRICS
        out.append(hud_event(70.0, 110.0,
                             f"{m['n_zeros']} unfolded zeros · s̄ = 1.000 · s_min = 0.386 · min K(τ) = 0.0112 · QPU ref. 0.9808",
                             192, 1730, style="Counter", size=38, color=C_SOFT_WHITE))

    elif act == 6:
        # Beat 1: Physical Frontier N=31 (0-35 s)
        out.append(hud_event(0.0, 35.0, "06 · Physical Frontier (N = 31)", 192, 130, size=48))
        out.append(hud_event(0.0, 35.0, "337 CZ · depth 942 / 944 · EXP 088 / EXP 089",
                             192, 215, size=42, color=C_CYAN))
        out.extend(chip_legend_events(0.0, 105.0))
        for k in range(0, 35):
            tl = float(k)
            t = tl / 105.0
            mit_raw = min(1.0, max(0.0, (t - 0.35) / 0.40))
            mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)
            f_v = (1.0 - mit_s) * EXP089_FEZ["base_exact5"] + mit_s * EXP089_FEZ["mit_exact5"]
            k_v = (1.0 - mit_s) * EXP089_KINGSTON["base_exact5"] + mit_s * EXP089_KINGSTON["mit_exact5"]
            txt = (f"exact5 (RO): fez {f_v:.4f} | kingston {k_v:.4f} · "
                   f"Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125")
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=34, color=C_SOFT_WHITE))
        # Beat 2: XY4 + Pauli Twirling + RO (35-70 s)
        out.append(hud_event(35.0, 70.0, "06 · XY4 + Pauli Twirling + RO", 192, 130, size=48))
        out.append(hud_event(35.0, 70.0, "5 QPE peaks [0, 6, 13, 19, 26] · z = 6.33 / 18.74",
                             192, 215, size=40, color=C_GOLD))
        for k in range(35, 70):
            tl = float(k)
            t = tl / 105.0
            mit_raw = min(1.0, max(0.0, (t - 0.35) / 0.40))
            mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)
            f_v = (1.0 - mit_s) * EXP089_FEZ["base_exact5"] + mit_s * EXP089_FEZ["mit_exact5"]
            k_v = (1.0 - mit_s) * EXP089_KINGSTON["base_exact5"] + mit_s * EXP089_KINGSTON["mit_exact5"]
            txt = f"exact5 (RO): fez {f_v:.4f} | kingston {k_v:.4f} · H_089_nm_sim_closer_to_088 = False"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=38, color=C_SOFT_WHITE))
        # Beat 3: The Open Horizon (70-105 s)
        out.append(hud_event(70.0, 105.0, "The Open Horizon", 192, 130, size=48))
        out.append(hud_event(70.0, 105.0, "riemann-nuclear-synthesis · 2026", 192, 215,
                             size=42, color=C_CYAN))
        for k in range(70, 85):
            tl = float(k)
            txt = "exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)"
            out.append(hud_event(tl, tl + 1.0, txt, 192, 1730, style="Counter", size=38, color=C_SOFT_WHITE))
        out.append(hud_event(85.0, 105.0,
                             "EXP 063 dc1f7ids2omc738ahl0g · EXP 067 dc1kabqnj2vs73dffch0",
                             192, 1700, style="Counter", size=36, color=C_SOFT_WHITE))
        out.append(hud_event(85.0, 105.0,
                             "EXP 089 jobs fez dcgek9oo52fc7383s6j0 / kingston dcgfq6o51mas73dhfdjg",
                             192, 1755, style="Counter", size=36, color=C_SOFT_WHITE))
        out.append(hud_event(85.0, 105.0,
                             "prereg SHA-256: EXP 088 031ade29… · EXP 089 ee399876…",
                             192, 1810, style="Counter", size=36, color=C_MUTED))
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
                      f"{{\\an8\\pos(1920,310)\\fad(500,0)}}" + txt, layer=4))
    if act > 1 and (act - 1) in captions:
        # Start of this act (continue the same banner, fade out over first 2.2 s)
        txt = captions[act - 1]
        out.append(ev(0.0, 2.2, "Bridge",
                      f"{{\\an8\\pos(1920,310)\\fad(0,600)}}" + txt, layer=4))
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
        max_len = max(len(x) for x in wrapped)
        fsize = subtitle_fontsize(max_len, n_lines=len(wrapped))
        ass_text = "\\N".join(line.replace("{", "\\{").replace("}", "\\}") for line in wrapped)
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

    # Fix the superscript minus in source SRT files and rewrite master SRT cleanly
    (BASE_DIR / "overlays_acts3_6_verified_en.srt").write_text(
        format_srt(srt36), encoding="utf-8"
    )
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

```

---

## manim_safe.py — Manim safe-area layout helpers

```python
#!/usr/bin/env python3
"""Safe-area layout helpers for Manim CE scenes (The Finite Fiber).

Manim's default frame is 14.222 x 8.0 scene units (16:9).  The helpers below
keep every graphic, axes label, formula and caption inside a fixed safe area
so that nothing is clipped at the frame edge regardless of render resolution
(480p15 QA, 720p30, 1080p30, 4K60).
"""

from manim import UP, DOWN, LEFT, RIGHT, ORIGIN, VGroup, config

FRAME_W = float(config.frame_width)    # 14.222...
FRAME_H = float(config.frame_height)   # 8.0

# 5 % left/right margin, ~10 % top/bottom reserved for title / timecode / subtitles
SAFE_W = FRAME_W * 0.88                # 12.515 units
SAFE_H = FRAME_H * 0.80                # 6.400 units


def fit_in_safe(mobj, max_w=SAFE_W, max_h=SAFE_H, center=None):
    """Scale mobj proportionally into max_w x max_h, optionally recenter."""
    if mobj.width > max_w + 1e-6:
        mobj.scale_to_fit_width(max_w)
    if mobj.height > max_h + 1e-6:
        mobj.scale_to_fit_height(max_h)
    if center is not None:
        mobj.move_to(center)
    return mobj


def fit_width(mobj, max_w=SAFE_W):
    """Shrink mobj horizontally only if wider than max_w."""
    if mobj.width > max_w + 1e-6:
        mobj.scale_to_fit_width(max_w)
    return mobj


def fit_height(mobj, max_h=SAFE_H):
    """Shrink mobj vertically only if taller than max_h."""
    if mobj.height > max_h + 1e-6:
        mobj.scale_to_fit_height(max_h)
    return mobj


def keep_inside(mobj, margin=0.5, max_w=None, max_h=None):
    """Ensure mobj lies inside [-(W/2), W/2] x [-(H/2), H/2] minus margin.

    Scales down if necessary, then shifts back inside the bordered box.
    """
    if max_w is None:
        max_w = FRAME_W - 2 * margin
    if max_h is None:
        max_h = FRAME_H - 2 * margin
    half_w, half_h = max_w / 2.0, max_h / 2.0
    if mobj.width > 2 * half_w + 1e-6:
        mobj.scale_to_fit_width(2 * half_w)
    if mobj.height > 2 * half_h + 1e-6:
        mobj.scale_to_fit_height(2 * half_h)

    left, right = mobj.get_left()[0], mobj.get_right()[0]
    bottom, top = mobj.get_bottom()[1], mobj.get_top()[1]
    dx = 0.0
    if left < -half_w:
        dx = -half_w - left
    elif right > half_w:
        dx = half_w - right
    dy = 0.0
    if bottom < -half_h:
        dy = -half_h - bottom
    elif top > half_h:
        dy = half_h - top
    if abs(dx) > 1e-6 or abs(dy) > 1e-6:
        mobj.shift(RIGHT * dx + UP * dy)
    return mobj


def safe_area_guide(margin=0.5):
    """Return a red dashed rectangle marking the safe area for QA renders."""
    from manim import DashedVMobject, Rectangle, RED
    w = FRAME_W - 2 * margin
    h = FRAME_H - 2 * margin
    rect = Rectangle(width=w, height=h, stroke_color=RED, stroke_width=2.0)
    return DashedVMobject(rect, num_dashes=60)

```

---

## manim_acts1_2.py — Manim CE scenes Act 1 (Multiplicity) + Act 2 (Adelic Bridge)

```python
#!/usr/bin/env python3
"""
manim_acts1_2.py — Standalone Manim-CE visualisation for Acts 1 & 2
of 'The Finite Fiber' (2D + 3D with LaTeX labels, safe-area layout).

Usage:
  manim -pqh manim_acts1_2.py Act1MultiplicityBarrier
  manim -pqh manim_acts1_2.py Act2AdelicBridge
  manim -pqh -a manim_acts1_2.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from manim import *

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manim_safe import fit_in_safe, fit_width, fit_height, keep_inside, SAFE_W, SAFE_H

# Unified HDR-inspired colour palette (matches render_finite_fiber_proto.py)
BG_VOID = "#030508"
C_CYAN = "#2EB8F2"
C_TEAL = "#1AD9C7"
C_VIOLET = "#6138EB"
C_GOLD = "#FFC75C"
C_AMBER = "#F23D24"
C_SOFT_WHITE = "#E8EEF5"

config.background_color = BG_VOID


class Act1MultiplicityBarrier(Scene):
    """Prologue & Act 1: critical line, F_q[T] vs. Z and 122 counterexamples -> 0 sorry."""

    def construct(self):
        # 1. Prologue: critical line Re(s) = 1/2
        title = fit_width(Text("The Finite Fiber", font_size=46, color=C_SOFT_WHITE, weight=LIGHT), 11.0)
        subtitle = fit_width(
            MathTex(
                r"\operatorname{Re}(s) = \tfrac{1}{2} \quad \cdot \quad \text{Zeta23: } >\!\tfrac{2}{3}\text{ simple},\ >\!\tfrac{5}{6}\text{ distinct}",
                font_size=26,
                color=C_CYAN,
            ),
            11.2,
        ).next_to(title, DOWN, buff=0.35)

        crit_line = Line(LEFT * 5.1, RIGHT * 5.1, color=C_CYAN, stroke_width=3).shift(DOWN * 1.15)
        zero_positions = [-3.7, -2.5, -1.3, -0.1, 1.1, 2.4, 3.7]
        zero_dots = VGroup(*[
            Dot(crit_line.point_from_proportion((x + 5.1) / 10.2), radius=0.075, color=C_GOLD)
            for x in zero_positions
        ])

        self.play(FadeIn(title, shift=UP * 0.2), Create(crit_line), run_time=1.4)
        self.play(
            Write(subtitle),
            LaggedStart(*[GrowFromCenter(d) for d in zero_dots], lag_ratio=0.12),
            run_time=1.6,
        )
        self.wait(0.8)
        self.play(FadeOut(title), FadeOut(subtitle), FadeOut(crit_line), FadeOut(zero_dots), run_time=0.9)

        # 2. Split view: The Multiplicity Barrier (F_q[T] vs. Z)
        header = fit_width(Text("01 · The Multiplicity Barrier", font_size=32, color=C_SOFT_WHITE), 11.5).to_edge(
            UP, buff=0.55
        )
        divider = Line(UP * 2.45, DOWN * 2.45, color=GREY_D, stroke_width=2)

        # Left side: smooth polynomials over F_q[T] and formal derivatives
        ax_left = Axes(
            x_range=[-1.6, 1.6, 0.8],
            y_range=[-1.1, 1.4, 0.5],
            x_length=5.2,
            y_length=3.2,
            tips=False,
            axis_config={"color": GREY_C, "stroke_width": 1.6},
        ).shift(LEFT * 3.25 + DOWN * 0.12)

        lbl_fq = fit_width(
            MathTex(r"\mathbb{F}_q[T] : \text{ formal derivation } \frac{d}{dx}", font_size=24, color=C_CYAN), 5.2
        ).next_to(ax_left, UP, buff=0.22)

        p0 = ax_left.plot(lambda x: 0.72 * (x**2 - 1.0) ** 2 - 0.15, x_range=[-1.42, 1.42], color=C_CYAN, stroke_width=3.5)
        p1 = ax_left.plot(lambda x: 0.28 * (4.0 * x * (x**2 - 1.0)) - 0.15, x_range=[-1.42, 1.42], color=C_TEAL, stroke_width=3.0)
        p2 = ax_left.plot(lambda x: 0.08 * (12.0 * x**2 - 4.0) - 0.15, x_range=[-1.42, 1.42], color=C_GOLD, stroke_width=3.0)

        eq_p0 = fit_width(MathTex(r"P(x) = (x^2 - 1)^2", font_size=23, color=C_CYAN), 5.2).next_to(
            ax_left, DOWN, buff=0.22
        )
        eq_p1 = fit_width(MathTex(r"P'(x) = 4x(x^2 - 1)", font_size=23, color=C_TEAL), 5.2).next_to(
            ax_left, DOWN, buff=0.22
        )
        eq_p2 = fit_width(MathTex(r"P''(x) = 12x^2 - 4", font_size=23, color=C_GOLD), 5.2).next_to(
            ax_left, DOWN, buff=0.22
        )

        # Right side: rigid discrete grid Z (no linear derivation)
        ax_right = Axes(
            x_range=[-4.5, 4.5, 1.0],
            y_range=[-1.1, 1.4, 0.5],
            x_length=5.2,
            y_length=3.2,
            tips=False,
            axis_config={"color": GREY_C, "stroke_width": 1.6},
        ).shift(RIGHT * 3.25 + DOWN * 0.12)

        lbl_z = fit_width(MathTex(r"\mathbb{Z} : \text{ no linear derivation}", font_size=24, color=C_AMBER), 5.2).next_to(
            ax_right, UP, buff=0.22
        )

        z_vals = np.arange(-4, 5, 1)
        z_pts = [ax_right.c2p(float(k), 0.72 * ((k / 3.0) ** 2 - 1.0) ** 2 - 0.15) for k in z_vals]
        z_stems = VGroup(*[
            Line(ax_right.c2p(float(k), -0.15), pt, color=C_AMBER, stroke_width=2.0, stroke_opacity=0.65)
            for k, pt in zip(z_vals, z_pts)
        ])
        z_dots = VGroup(*[Dot(pt, radius=0.065, color=C_AMBER) for pt in z_pts])

        # Fracturing difference shards visualising failure over Z
        rng = np.random.default_rng(1969)
        shards = VGroup()
        for i in range(len(z_pts) - 1):
            a = z_pts[i] + np.array([0.0, float(rng.uniform(-0.22, 0.22)), 0.0])
            b = z_pts[i + 1] + np.array([0.0, float(rng.uniform(-0.28, 0.28)), 0.0])
            shards.add(Line(a, b, color=C_AMBER, stroke_width=2.6))

        eq_z = fit_width(
            MathTex(r"\Delta f(n) = f(n+1) - f(n) \;\text{(product rule fails)}", font_size=21, color=C_AMBER), 5.2
        ).next_to(ax_right, DOWN, buff=0.22)

        self.play(Write(header), Create(divider), run_time=0.9)
        self.play(Create(ax_left), Write(lbl_fq), Create(ax_right), Write(lbl_z), run_time=1.3)
        self.play(Create(p0), Write(eq_p0), Create(z_stems), FadeIn(z_dots), Write(eq_z), run_time=1.5)
        self.wait(0.6)
        self.play(Transform(p0.copy(), p1), ReplacementTransform(eq_p0, eq_p1), Create(shards), run_time=1.4)
        self.wait(0.5)
        self.play(
            Create(p2),
            ReplacementTransform(eq_p1, eq_p2),
            shards.animate.shift(UP * 0.14).set_opacity(0.45),
            run_time=1.4,
        )
        self.wait(0.9)

        # Transition to the Lean-4 error correction (122 counterexamples -> 0 sorry)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.8)

        lean_title = fit_width(
            Text("Lean-4 Corpus · Zero-sorry Transition", font_size=30, color=C_SOFT_WHITE), 11.5
        ).to_edge(UP, buff=0.55)

        old_box = VGroup(
            RoundedRectangle(width=5.5, height=1.65, corner_radius=0.15, color=C_AMBER, stroke_width=2.5),
            VGroup(
                fit_width(Text("MasterKernel.lean (legacy sorry)", font_size=20, color=C_AMBER), 4.95),
                fit_width(MathTex(r"122\text{ counterexamples at } c = 2", font_size=23, color=C_SOFT_WHITE), 4.95),
            ).arrange(DOWN, buff=0.18),
        ).shift(LEFT * 3.05 + DOWN * 0.15)

        arrow = Arrow(LEFT * 0.30, RIGHT * 0.30, color=C_GOLD, stroke_width=4, buff=0.0).shift(DOWN * 0.15)

        new_box = VGroup(
            RoundedRectangle(width=5.5, height=1.65, corner_radius=0.15, color=C_GOLD, stroke_width=2.8),
            VGroup(
                fit_width(Text("MasterAssemblyVerified.lean", font_size=20, color=C_GOLD), 4.95),
                fit_width(MathTex(r"0\text{ sorry} \;\cdot\; 0\text{ custom axioms}", font_size=23, color=C_SOFT_WHITE), 4.95),
            ).arrange(DOWN, buff=0.18),
        ).shift(RIGHT * 3.05 + DOWN * 0.15)

        stats = fit_width(
            MathTex(
                r"340\text{ files} \;\cdot\; 4{,}876\text{ theorems} \;\cdot\; 298/298\text{ Prop fields}",
                font_size=25,
                color=C_CYAN,
            ),
            11.2,
        ).to_edge(DOWN, buff=0.90)

        self.play(Write(lean_title), FadeIn(old_box, shift=UP * 0.15), run_time=1.2)
        self.wait(0.6)
        self.play(GrowArrow(arrow), FadeIn(new_box, shift=RIGHT * 0.2), run_time=1.2)
        self.play(Write(stats), run_time=1.1)
        self.wait(1.4)


class Act2AdelicBridge(ThreeDScene):
    """Act 2 (3D): AddCircle 1 -> F_q sampling -> D_1*F_13 Gauss helices -> L^2 non-saturation."""

    def construct(self):
        self.set_camera_orientation(phi=0 * DEGREES, theta=-90 * DEGREES, zoom=1.55)

        # Fixed 2D overlays in 3D space (kept inside the safe area)
        header = fit_width(Text("02 · Adelic Continuous Bridge", font_size=30, color=C_SOFT_WHITE), 11.5).to_corner(
            UL, buff=0.50
        )
        formula_bridge = fit_width(
            MathTex(
                r"(F_q)_{k,x} = \frac{1}{\sqrt{q}} e^{2\pi i k x / q} \quad (\text{AddCircle } 1)",
                font_size=23,
                color=C_CYAN,
            ),
            10.2,
        ).to_corner(DL, buff=0.50)
        self.add_fixed_in_frame_mobjects(header, formula_bridge)

        # 1. Continuous torus ring AddCircle 1 + standing wave e^{2*pi*i*k*x}
        r_ring = 2.0
        base_circle = Circle(radius=r_ring, color=C_CYAN, stroke_width=2.8)
        angles_w = np.linspace(0.0, 2.0 * np.pi, 160)
        wave_pts = [
            np.array([
                (r_ring + 0.18 * math.sin(5.0 * a)) * math.cos(a),
                (r_ring + 0.18 * math.sin(5.0 * a)) * math.sin(a),
                0.12 * math.cos(5.0 * a),
            ])
            for a in angles_w
        ]
        standing_wave = VMobject(color=C_TEAL, stroke_width=2.6)
        standing_wave.set_points_as_corners(wave_pts)

        self.play(Write(header), Write(formula_bridge), Create(base_circle), Create(standing_wave), run_time=1.8)

        # 2. Discrete torsion points x/q for q = 5, 7, 13 with Fourier chords
        prev_group = None
        prev_label = None
        for q_val in (5, 7, 13):
            q_label = fit_width(
                MathTex(rf"q = {q_val} \;\subset\; \mathbb{{Z}}/{q_val}\mathbb{{Z}}", font_size=23, color=C_GOLD), 4.6
            ).to_corner(UR, buff=0.50)
            self.add_fixed_in_frame_mobjects(q_label)

            pts_q = [
                np.array([
                    r_ring * math.cos(2.0 * math.pi * x / q_val),
                    r_ring * math.sin(2.0 * math.pi * x / q_val),
                    0.0,
                ])
                for x in range(q_val)
            ]
            dots = VGroup(*[Dot(pt, radius=0.065, color=C_GOLD) for pt in pts_q])
            chords = VGroup()
            for m in (1, 2):
                for x in range(q_val):
                    chords.add(
                        Line(
                            pts_q[x],
                            pts_q[(m * x) % q_val],
                            color=C_VIOLET if m == 1 else C_GOLD,
                            stroke_width=1.4,
                            stroke_opacity=0.55,
                        )
                    )
            grp = VGroup(chords, dots)

            if prev_group is None:
                self.play(FadeIn(q_label), Create(chords), FadeIn(dots), run_time=1.4)
            else:
                self.play(FadeOut(prev_label), FadeOut(prev_group), FadeIn(q_label), Create(chords), FadeIn(dots), run_time=1.2)
            self.wait(0.45)
            prev_group = grp
            prev_label = q_label

        # 3. 3D tilt move: quadratic Gauss phases D_1 * F_13 -> 3D Fresnel helices
        formula_gauss = fit_width(
            MathTex(
                r"G_k(n) = \frac{1}{\sqrt{13}} \sum_{x=0}^{n-1} \zeta_{13}^{\,x^2 + kx}, \qquad |G_k(13)| = 1",
                font_size=24,
                color=C_GOLD,
            ),
            10.2,
        ).to_corner(DL, buff=0.50)
        self.add_fixed_in_frame_mobjects(formula_gauss)
        self.play(
            FadeOut(formula_bridge),
            FadeOut(prev_group),
            FadeOut(standing_wave),
            FadeIn(formula_gauss),
            run_time=0.9,
        )

        self.move_camera(phi=62 * DEGREES, theta=-48 * DEGREES, zoom=1.42, run_time=2.2)

        q = 13
        scale_xy = 1.85
        z_grid = np.linspace(-1.45, 1.45, q + 1)
        x_arr = np.arange(q, dtype=np.float64)
        helices = VGroup()
        end_dots = VGroup()
        selected_k = [0, 2, 5, 8, 11]
        palette = [C_GOLD, C_TEAL, C_CYAN, C_VIOLET, C_TEAL]

        for k, col in zip(selected_k, palette):
            steps = np.exp(2j * np.pi * ((x_arr * x_arr + k * x_arr) % q) / q) / math.sqrt(q)
            cumsum = np.concatenate([[0j], np.cumsum(steps)]) * scale_xy
            h_pts = [np.array([z.real, z.imag, z_val]) for z, z_val in zip(cumsum, z_grid)]
            curve = VMobject(color=col, stroke_width=3.2 if k == 0 else 2.2)
            curve.set_points_as_corners(h_pts)
            helices.add(curve)
            end_dots.add(Dot3D(point=h_pts[-1], radius=0.065, color=C_GOLD))

        unit_cap = Circle(radius=scale_xy, color=C_GOLD, stroke_width=2.0).move_to(np.array([0.0, 0.0, 1.45]))
        self.play(
            LaggedStart(*[Create(h) for h in helices], lag_ratio=0.14),
            Create(unit_cap),
            run_time=2.8,
        )
        self.play(FadeIn(end_dots), run_time=0.6)
        self.begin_ambient_camera_rotation(rate=0.22)
        self.wait(1.6)
        self.stop_ambient_camera_rotation()

        # 4. Pullback: Finite Prime Torus does not saturate L^2
        formula_l2 = fit_width(
            MathTex(
                r"\text{finite\_prime\_torus\_does\_not\_saturate\_}L^2 \quad (|k| > 6)",
                font_size=23,
                color=C_CYAN,
            ),
            10.2,
        ).to_corner(DL, buff=0.50)
        self.add_fixed_in_frame_mobjects(formula_l2)
        self.play(
            FadeOut(formula_gauss),
            FadeOut(helices),
            FadeOut(unit_cap),
            FadeOut(end_dots),
            FadeIn(formula_l2),
            run_time=0.8,
        )

        outer_rings = VGroup()
        th_l2 = np.linspace(0.0, 2.0 * np.pi, 140)
        for m in range(10):
            k_mode = 7 + 2 * m
            r_out = 1.25 + m * 0.27
            pts_o = [
                np.array([
                    (r_out + 0.09 * math.cos(k_mode * a)) * math.cos(a),
                    (r_out + 0.09 * math.cos(k_mode * a)) * math.sin(a),
                    0.14 * math.sin(k_mode * a),
                ])
                for a in th_l2
            ]
            ring = VMobject(color=C_CYAN, stroke_width=1.8, stroke_opacity=max(0.22, 0.82 - 0.07 * m))
            ring.set_points_as_corners(pts_o)
            outer_rings.add(ring)

        self.move_camera(phi=54 * DEGREES, theta=-32 * DEGREES, zoom=1.08, run_time=2.0)
        self.play(LaggedStart(*[Create(r) for r in outer_rings], lag_ratio=0.12), run_time=2.4)
        self.begin_ambient_camera_rotation(rate=0.14)
        self.wait(1.8)
        self.stop_ambient_camera_rotation()
        self.wait(1.2)

```

---

## manim_acts3_6.py — Manim CE scenes Acts 3-6

```python
#!/usr/bin/env python3
"""
manim_acts3_6.py — standalone Manim CE visualisation for Acts 3–6
of 'The Finite Fiber' (2D/3D with LaTeX labels, safe-area layout).

Usage:
  manim -pqh manim_acts3_6.py Act3Rank2Collapse
  manim -pqh manim_acts3_6.py Act4QuantumWalkAndGalois
  manim -pqh manim_acts3_6.py Act5DeligneWignerGUE
  manim -pqh manim_acts3_6.py Act6NonMarkovianHorizon
  manim -pqh -a manim_acts3_6.py

All numerical values come from the verified experiment JSONs in the parent
directory (EXP 064 / 066 / 068–071 / 073 / 089) with deterministic fallbacks.
Every name, docstring, comment and on-screen label is in English.
"""

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from manim import *

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manim_safe import fit_in_safe, fit_width, fit_height, keep_inside, SAFE_W, SAFE_H

# Unified HDR-inspired colour palette (matches render_finite_fiber_proto.py)
BG_VOID      = "#030508"
C_CYAN       = "#2EB8F2"
C_TEAL       = "#1AD9C7"
C_TEAL_LIGHT = "#5CE0D8"
C_VIOLET     = "#6138EB"
C_GOLD       = "#FFC75C"
C_AMBER      = "#F23D24"
C_ORANGE     = "#FF8C42"
C_SOFT_WHITE = "#E8EEF5"
C_GREY_LIGHT = "#9CB4C8"
C_GREY_MID   = "#5C7088"

# Aliases kept for compatibility with the Act 5/6 symbolic names
TEAL_A = C_TEAL_LIGHT
TEAL_B = C_TEAL
GOLD_B = C_GOLD
BLUE_B = C_CYAN
PURPLE_B = C_VIOLET
RED_C = C_AMBER
GREY_B = C_GREY_LIGHT
GREY_C = C_GREY_MID
WHITE = C_SOFT_WHITE
AMBER = C_ORANGE
ORANGE = C_ORANGE

config.background_color = BG_VOID

# Documented EXP-089 values (verified against docs/exp089_nonmarkovian_goedel_ledger.md)
QPE31_PEAK_BINS = [0, 6, 13, 19, 26]
EXP089_DATA = {
    "fez": {
        "label": "ibm_fez",
        "galois_inv_base": 0.82400, "galois_ortho_base": 0.22125, "galois_sep_base": 0.60275,
        "galois_inv_mit": 0.78400,  "galois_ortho_mit": 0.29750,  "galois_sep_mit": 0.48650,
        "markov_exact5": 0.43079,
        "base_exact5": 0.16946, "base_z": 2.30,
        "mit_exact5": 0.19262,  "mit_z": 6.33,
        "raw_base_exact5": 0.17075, "raw_mit_exact5": 0.19200,
        "seed": 8901,
    },
    "kingston": {
        "label": "ibm_kingston",
        "galois_inv_base": 0.86975, "galois_ortho_base": 0.15950, "galois_sep_base": 0.71025,
        "galois_inv_mit": 0.85075,  "galois_ortho_mit": 0.24275,  "galois_sep_mit": 0.60800,
        "markov_exact5": 0.52477,
        "base_exact5": 0.20976, "base_z": 9.32,
        "mit_exact5": 0.26383,  "mit_z": 18.74,
        "raw_base_exact5": 0.20850, "raw_mit_exact5": 0.25975,
        "seed": 8902,
    },
}


# ============================================================================
# DETERMINISTIC MATHEMATICS & DATA HELPERS
# ============================================================================

def build_weil_operators(q: int):
    """Exact Weil operators U = D_1 F_q and W_q = Pi_G U on C^q."""
    idx = np.arange(q, dtype=np.int64)
    zeta = np.exp(2j * np.pi / q)
    f_q = (zeta ** np.outer(idx, idx)) / math.sqrt(q)
    d_1 = np.diag(zeta ** ((idx * idx) % q))
    pi_g = np.zeros((q, q), dtype=np.complex128)
    for a in range(1, q):
        m_a = np.zeros((q, q), dtype=np.complex128)
        for x in range(q):
            m_a[(a * x) % q, x] = 1.0
        pi_g += m_a
    pi_g /= (q - 1)
    u_op = d_1 @ f_q
    return u_op, pi_g @ u_op


def artin_schreier_cos_angles(q: int) -> np.ndarray:
    """Exact normalised Frobenius values cos(theta_a) = S(x^3 + a*x) / (2*sqrt(q)) for prime q."""
    x = np.arange(q, dtype=np.int64)
    x3 = (((x * x) % q) * x) % q
    denom = 2.0 * math.sqrt(q)
    vals = np.empty(q, dtype=np.float64)
    chunk = 64
    for start in range(0, q, chunk):
        stop = min(q, start + chunk)
        a_arr = np.arange(start, stop, dtype=np.int64)[:, None]
        phases = (x3[None, :] + a_arr * x[None, :]) % q
        # For odd q the trace S(x^3 + ax) is strictly real.
        s_real = np.sum(np.cos((2.0 * np.pi / q) * phases), axis=1)
        vals[start:stop] = np.clip(s_real / denom, -1.0, 1.0)
    return vals


def _counts_to_32bins(counts_dict: dict) -> np.ndarray:
    """Convert Qiskit 5-bit counts into a normalised 32-bin probability vector."""
    arr = np.zeros(32, dtype=np.float64)
    total = 0.0
    for k, v in counts_dict.items():
        if isinstance(k, str):
            kc = k.strip().split()[-1]
            idx = int(kc, 2) if set(kc) <= {"0", "1"} else int(kc)
        else:
            idx = int(k)
        if 0 <= idx < 32:
            arr[idx] += float(v)
            total += float(v)
    return arr / total if total > 0 else arr


def _bins_from_exact5(exact5_mass: float, seed: int) -> np.ndarray:
    """Deterministic 32-bin fallback distribution with the documented exact-5 mass."""
    rng = np.random.default_rng(seed)
    bins = np.zeros(32, dtype=np.float64)
    p_weights = np.array([1.05, 0.98, 1.02, 0.96, 0.99], dtype=np.float64)
    p_weights /= p_weights.sum()
    for b, w in zip(QPE31_PEAK_BINS, p_weights):
        bins[b] = exact5_mass * w
    rem = max(0.0, 1.0 - exact5_mass)
    non_peaks = [i for i in range(32) if i not in QPE31_PEAK_BINS]
    noise = rng.uniform(0.82, 1.18, size=len(non_peaks))
    noise /= noise.sum()
    for i, w in zip(non_peaks, noise):
        bins[i] = rem * w
    return bins


def _json_candidates(filename: str) -> list[str]:
    here = os.path.dirname(os.path.abspath(__file__))
    return [
        os.path.join(here, "..", filename),
        os.path.join(here, filename),
        os.path.join(os.getcwd(), filename),
        os.path.join("/run/media/julian/ML4/riemann", filename),
        os.path.join("/run/media/julian/ML4/riemann/render_finite_fiber", filename),
    ]


def load_exp089_data(backend_key: str):
    """Return (baseline_32bins, mitigated_32bins, markov_32bins, source) for a backend key."""
    info = EXP089_DATA[backend_key]
    seed = info["seed"]
    b_base = _bins_from_exact5(info["raw_base_exact5"], seed)
    b_mit = _bins_from_exact5(info["raw_mit_exact5"], seed + 1)
    b_mark = _bins_from_exact5(info["markov_exact5"], seed + 2)
    src = "EXP-089 ledger fallback"

    for path in _json_candidates(f"pt_qpu_nonmarkovian_089_raw_{backend_key}.json"):
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except Exception:
            continue
        rb = raw.get("raw_counts_baseline")
        rm = raw.get("raw_counts_xy4_twirl")
        if isinstance(rb, dict) and isinstance(rb.get("arm0_n31_qpe_opt"), dict):
            b_base = _counts_to_32bins(rb["arm0_n31_qpe_opt"])
            src = path
        if isinstance(rm, dict) and isinstance(rm.get("arm0_n31_qpe_opt"), dict):
            b_mit = _counts_to_32bins(rm["arm0_n31_qpe_opt"])
            src = path
        # Legacy schema support
        for block, dst in ((raw.get("baseline"), "base"), (raw.get("mitigated"), "mit")):
            if isinstance(block, dict):
                arm = block.get("arm0", block)
                if isinstance(arm, dict) and isinstance(arm.get("counts"), dict):
                    arr = _counts_to_32bins(arm["counts"])
                    if dst == "base":
                        b_base = arr
                    else:
                        b_mit = arr
                    src = path
        break
    return b_base, b_mit, b_mark, src


def load_exp071_spacings() -> tuple[np.ndarray, str]:
    """Return the consecutive spacings of the 52 unfolded Riemann zeros from EXP 071."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "..", "pt_prime_gue_071_raw.json"),
        os.path.join(here, "pt_prime_gue_071_raw.json"),
        os.path.join(os.getcwd(), "pt_prime_gue_071_raw.json"),
        "/run/media/julian/ML4/riemann/pt_prime_gue_071_raw.json",
    ]
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            zeros = np.asarray(raw["results"]["unfolded_zeros"], dtype=np.float64)
            if zeros.ndim == 1 and len(zeros) > 2:
                return np.diff(np.sort(zeros)), path
        except Exception:
            continue

    # Deterministic fallback sampled from the GUE Wigner surmise P(s) = (32/pi^2) s^2 exp(-4 s^2 / pi).
    # With s = sqrt(Y), Y ~ Gamma(shape=3/2, scale=pi/4) reproduces this density exactly.
    rng = np.random.default_rng(71)
    samples = np.sqrt(rng.gamma(shape=1.5, scale=math.pi / 4.0, size=51))
    return np.asarray(samples, dtype=np.float64), "fallback GUE Wigner surmise"


def make_timecode(tc_str: str) -> Text:
    return fit_width(Text(tc_str, font_size=18, color=GREY_B), 2.6).to_corner(UR, buff=0.45)


# ============================================================================
# ACT 3 (03:00–04:20): THE RANK-2 COLLAPSE
# ============================================================================

class Act3Rank2Collapse(ThreeDScene):
    """Act 3 (3D + fixed SVD HUD): U = D_1 F_q -> W_q = Pi_G U, rank-2 collapse."""

    def construct(self):
        self.set_camera_orientation(phi=62 * DEGREES, theta=-38 * DEGREES, zoom=0.96)

        header = fit_width(
            Text("03 · The Rank-2 Collapse", font_size=31, color=C_SOFT_WHITE, weight=LIGHT), 11.5
        ).to_corner(UL, buff=0.48)
        tc = make_timecode("03:00 – 04:20")
        eq_master = fit_width(
            MathTex(
                r"W_q = \Pi_G \cdot D_1 \cdot F_q \qquad (q = 13,\ \text{EXP 073})",
                font_size=24,
                color=C_CYAN,
            ),
            9.5,
        ).to_corner(DL, buff=0.48)
        self.add_fixed_in_frame_mobjects(header, tc, eq_master)

        # 3D singular-mode helices for q = 13 (unitary U first, then collapse to W_q)
        q = 13
        u_op, w_q = build_weil_operators(q)
        u0, s0, _ = np.linalg.svd(u_op)
        u1, s1, _ = np.linalg.svd(w_q)

        def build_helix_group(u_mat, s_vals, alpha_val: float) -> VGroup:
            grp = VGroup()
            t_grid = np.linspace(0.0, 2.0 * np.pi, 64)
            for m in range(q):
                sigma = max(0.02, float(s_vals[m]))
                if alpha_val > 0.99 and m >= 2:
                    # Fluctuation modes collapsed below 1e-15
                    continue
                vec = u_mat[:, m]
                ang_off = 2.0 * math.pi * m / q
                pts = []
                for th in t_grid:
                    val = sum(vec[k] * np.exp(1j * (k + 1) * th) for k in range(q))
                    r_sc = 1.05 * sigma
                    x = r_sc * val.real * math.cos(ang_off) - r_sc * val.imag * math.sin(ang_off)
                    y = r_sc * val.real * math.sin(ang_off) + r_sc * val.imag * math.cos(ang_off)
                    z = (th / math.pi - 1.0) * (1.25 * sigma)
                    pts.append(np.array([x, y, z]))
                if m < 2:
                    col = C_GOLD
                    sw = 3.2 + 1.1 * alpha_val
                    op = 0.95
                else:
                    col = interpolate_color(ManimColor(C_VIOLET), ManimColor(C_TEAL), m / (q - 1))
                    sw = max(0.8, 2.0 * sigma)
                    op = max(0.08, 0.72 * (sigma ** 1.3))
                curve = VMobject(color=col, stroke_width=sw, stroke_opacity=op)
                curve.set_points_as_corners(pts)
                grp.add(curve)
            return grp

        # Fixed SVD bar chart at lower right
        svd_title = fit_width(MathTex(r"\sigma_i(M_t)", font_size=21, color=C_SOFT_WHITE), 3.0)
        svd_base = Line(ORIGIN, RIGHT * 3.10, color=GREY_C, stroke_width=1.4)
        bars = VGroup()
        bar_w = 0.13
        gap = 0.055
        for i in range(q):
            bar_col = C_GOLD if i < 2 else interpolate_color(ManimColor(C_VIOLET), ManimColor(C_TEAL), i / (q - 1))
            rect = Rectangle(
                width=bar_w,
                height=1.15 * float(s0[i]),
                fill_color=bar_col,
                fill_opacity=0.88 if i < 2 else 0.72,
                stroke_width=0.6,
                stroke_color=C_SOFT_WHITE if i < 2 else bar_col,
            )
            rect.move_to(svd_base.get_left() + RIGHT * (0.14 + i * (bar_w + gap)))
            rect.align_to(svd_base, DOWN)
            bars.add(rect)
        svd_panel = VGroup(svd_base, bars)
        svd_panel.to_corner(DR, buff=0.50).shift(UP * 0.15)
        svd_title.next_to(svd_panel, UP, buff=0.14)
        self.add_fixed_in_frame_mobjects(svd_title, svd_base, bars)

        grp_stage0 = build_helix_group(u0, s0, 0.0).shift(UP * 0.12)
        self.play(
            Write(header), FadeIn(tc), Write(eq_master),
            FadeIn(svd_title), Create(svd_base), FadeIn(bars),
            LaggedStart(*[Create(c) for c in grp_stage0], lag_ratio=0.06),
            run_time=2.2,
        )
        self.wait(0.8)

        # Transition alpha = 0.0 -> 0.55 -> 1.0 (Galois projector Pi_G switches on)
        eq_proj = fit_width(
            MathTex(
                r"M_t = (1 - \alpha)\,U + \alpha\,\Pi_G U, \qquad \Pi_G = \frac{1}{q-1}\sum_{a \in \mathbb{F}_q^\times} M_a",
                font_size=22,
                color=C_GOLD,
            ),
            9.5,
        ).to_corner(DL, buff=0.48)
        self.add_fixed_in_frame_mobjects(eq_proj)
        self.play(FadeOut(eq_master), FadeIn(eq_proj), run_time=0.6)

        self.begin_ambient_camera_rotation(rate=0.18)
        for alpha in (0.55, 1.0):
            m_t = (1.0 - alpha) * u_op + alpha * w_q
            u_cur, s_cur, _ = np.linalg.svd(m_t)
            grp_next = build_helix_group(u_cur, s_cur, alpha).shift(UP * 0.12)
            bar_anims = []
            for i in range(q):
                new_h = max(0.012, 1.15 * float(s_cur[i]))
                new_op = 0.95 if i < 2 else max(0.08, 0.72 * float(s_cur[i]))
                bar_anims.append(
                    bars[i].animate.stretch_to_fit_height(new_h, about_edge=DOWN).set_fill(opacity=new_op)
                )
            self.play(
                ReplacementTransform(grp_stage0, grp_next),
                *bar_anims,
                run_time=2.0,
            )
            grp_stage0 = grp_next
            self.wait(0.5)

        self.stop_ambient_camera_rotation()

        # Invariant 2D plane and Gram identity
        inv_plane = Square(
            side_length=2.9,
            fill_color=C_GOLD,
            fill_opacity=0.08,
            stroke_color=C_GOLD,
            stroke_width=1.8,
        ).shift(UP * 0.12)
        eq_gram = fit_width(
            MathTex(
                r"W_q W_q^\dagger = \Pi_G \quad \cdot \quad \sigma = [1.000000,\ 1.000000,\ 0,\dots,0] \quad (\text{rest} < 10^{-15})",
                font_size=20,
                color=C_GOLD,
            ),
            9.5,
        ).to_corner(DL, buff=0.48)
        self.add_fixed_in_frame_mobjects(eq_gram)
        self.move_camera(phi=38 * DEGREES, theta=-90 * DEGREES, zoom=0.98, run_time=1.8)
        self.play(FadeOut(eq_proj), FadeIn(eq_gram), Create(inv_plane), run_time=1.4)

        scope_note = fit_width(
            Text(
                "Finite scope: C^q for tested q in {3, 5, 7, 11, 13} · EXP 073: H-UCM-1,3,4 confirmed, H-UCM-2 refuted",
                font_size=16,
                color=GREY_B,
            ),
            11.0,
        ).next_to(header, DOWN, aligned_edge=LEFT, buff=0.16)
        self.add_fixed_in_frame_mobjects(scope_note)
        self.play(FadeIn(scope_note), run_time=0.6)
        self.wait(1.8)


# ============================================================================
# ACT 4 (04:20–05:55): QUANTUM RANDOM WALK & DUAL-QPU GALOIS SEPARATION
# ============================================================================

class Act4QuantumWalkAndGalois(ThreeDScene):
    """Act 4 (3D): q=5 QuQuint walk (EXP 060/063/067) -> q=31 dual-QPU Galois orbits (EXP 089)."""

    def construct(self):
        self.set_camera_orientation(phi=58 * DEGREES, theta=-44 * DEGREES, zoom=1.02)

        header = fit_width(
            Text("04 · Quantum Walk & Galois Separation", font_size=31, color=C_SOFT_WHITE, weight=LIGHT), 10.5
        ).to_corner(UL, buff=0.48)
        tc = make_timecode("04:20 – 05:55")
        eq_q5 = fit_width(
            MathTex(
                r"q = 5,\ L = \lfloor\sqrt{5}\rfloor = 2 \quad \cdot \quad R_2 = 42.72\,\% \text{ vs. } 25\,\% \text{ noise (EXP 060)}",
                font_size=21,
                color=C_CYAN,
            ),
            10.5,
        ).to_corner(DL, buff=0.48)
        self.add_fixed_in_frame_mobjects(header, tc, eq_q5)

        # --- Part A: 5x5 pillar grid (q = 5), scaled to stay inside the safe area ---
        grid_q5 = VGroup()
        pillars_q5 = []
        for x in range(5):
            for y in range(5):
                px, py = (x - 2.0) * 0.64, (y - 2.0) * 0.64
                is_zero = (x == 0 and y == 0)
                col = C_GOLD if is_zero else C_CYAN
                base_h = 0.25 if is_zero else 0.18 + 0.04 * ((x + y) % 3)
                p = Prism(
                    dimensions=[0.28, 0.28, base_h],
                    fill_color=col,
                    fill_opacity=0.82 if is_zero else 0.48,
                    stroke_width=0.5,
                    stroke_color=col,
                )
                p.move_to(np.array([px, py, base_h * 0.5 - 0.45]))
                pillars_q5.append((is_zero, p, px, py))
                grid_q5.add(p)

        self.play(Write(header), FadeIn(tc), Write(eq_q5), FadeIn(grid_q5), run_time=1.8)

        # Step L=2 resonance peak
        step_badge = fit_width(
            MathTex(r"L = 2 \;\; (\text{Stepanov depth } \lfloor\sqrt{q}\rfloor)", font_size=22, color=C_GOLD), 6.2
        ).to_corner(UR, buff=0.48).shift(DOWN * 0.55)
        self.add_fixed_in_frame_mobjects(step_badge)
        anims = []
        for is_zero, p, px, py in pillars_q5:
            target_h = 2.00 if is_zero else 0.30 + 0.08 * math.sin(px + py)
            p_target = Prism(
                dimensions=[0.28, 0.28, target_h],
                fill_color=C_GOLD if is_zero else C_CYAN,
                fill_opacity=0.92 if is_zero else 0.45,
                stroke_width=0.6,
                stroke_color=C_GOLD if is_zero else C_CYAN,
            )
            p_target.move_to(np.array([px, py, target_h * 0.5 - 0.45]))
            anims.append(Transform(p, p_target))
        self.play(FadeIn(step_badge), *anims, run_time=1.8)

        # Hardware overlay EXP 063 / EXP 067 (ibm_fez)
        rng = np.random.default_rng(63)
        shot_dots = VGroup(*[
            Dot3D(
                point=np.array([
                    -1.35 + float(rng.normal(0.0, 0.12)),
                    -1.35 + float(rng.normal(0.0, 0.12)),
                    1.50 + float(rng.normal(0.0, 0.10)),
                ]),
                radius=0.04,
                color=C_GOLD,
            )
            for _ in range(42)
        ])
        eq_fez = fit_width(
            MathTex(
                r"\text{ibm\_fez} \;\cdot\; \text{EXP 063: } P_{L=2}(q_0=0) = 98.08\,\% \;\cdot\; \text{EXP 067: } \Delta\theta \in [0.07,\,0.38]\,\%",
                font_size=20,
                color=C_GOLD,
            ),
            10.5,
        ).to_corner(DL, buff=0.48)
        self.add_fixed_in_frame_mobjects(eq_fez)
        self.play(FadeOut(eq_q5), FadeIn(eq_fez), LaggedStart(*[FadeIn(d) for d in shot_dots], lag_ratio=0.02), run_time=1.6)
        self.wait(1.0)

        # --- Part B: jump to q = 31 dual-QPU Galois sector separation (EXP 089 Track B) ---
        self.play(FadeOut(grid_q5), FadeOut(shot_dots), FadeOut(step_badge), FadeOut(eq_fez), run_time=0.8)

        eq_q31 = fit_width(
            MathTex(
                r"\text{EXP 089 Track B } (q = 31): \quad \text{fez sep } = 0.4865 \quad|\quad \text{kingston sep } = 0.6080",
                font_size=21,
                color=C_GOLD,
            ),
            10.5,
        ).to_corner(DL, buff=0.48)
        legend_q31 = VGroup(
            VGroup(Dot(color=C_GOLD, radius=0.06), MathTex(r"k=0\text{ invariant}", font_size=19, color=C_GOLD)).arrange(RIGHT, buff=0.12),
            VGroup(Dot(color=C_VIOLET, radius=0.06), MathTex(r"k=2\text{ orthogonal}", font_size=19, color=C_VIOLET)).arrange(RIGHT, buff=0.12),
        ).arrange(RIGHT, buff=0.40).next_to(header, DOWN, aligned_edge=LEFT, buff=0.14)
        legend_q31 = fit_width(legend_q31, 10.0)
        self.add_fixed_in_frame_mobjects(eq_q31, legend_q31)

        rings_grp = VGroup()
        mit_objs = []
        chip_labels = VGroup()
        for x_off, key, screen_x in [(-2.45, "fez", -2.45), (2.45, "kingston", 2.45)]:
            info = EXP089_DATA[key]

            # Base ring (31 orbits)
            ring = Circle(radius=1.28, color=C_GREY_MID, stroke_width=1.6, stroke_opacity=0.65)
            ring.move_to(np.array([x_off, 0.0, -0.45]))

            # Background orbits (k != 0, 2)
            bg_pillars = VGroup()
            for k in range(31):
                if k in (0, 2):
                    continue
                ang = 2.0 * math.pi * k / 31.0
                px = x_off + 1.28 * math.cos(ang)
                py = 1.28 * math.sin(ang)
                h_bg = 0.22 + 0.08 * math.cos(k * 1.7)
                st = Line(
                    np.array([px, py, -0.45]),
                    np.array([px, py, -0.45 + h_bg]),
                    color=C_CYAN,
                    stroke_width=2.0,
                    stroke_opacity=0.45,
                )
                bg_pillars.add(st)

            # k = 0 (invariant, gold) & k = 2 (orthogonal, violet) — baseline
            ang0, ang2 = 0.0, 4.0 * math.pi / 31.0
            p0_xy = (x_off + 1.28 * math.cos(ang0), 1.28 * math.sin(ang0))
            p2_xy = (x_off + 1.28 * math.cos(ang2), 1.28 * math.sin(ang2))

            h_inv_b = 2.15 * info["galois_inv_base"]
            h_ort_b = 2.15 * info["galois_ortho_base"]
            h_inv_m = 2.15 * info["galois_inv_mit"]
            h_ort_m = 2.15 * info["galois_ortho_mit"]

            col_inv_b = Prism(dimensions=[0.24, 0.24, h_inv_b], fill_color=C_GOLD, fill_opacity=0.90, stroke_width=0.6, stroke_color=C_SOFT_WHITE)
            col_inv_b.move_to(np.array([p0_xy[0], p0_xy[1], -0.45 + h_inv_b * 0.5]))

            col_ort_b = Prism(dimensions=[0.24, 0.24, h_ort_b], fill_color=C_VIOLET, fill_opacity=0.82, stroke_width=0.6, stroke_color=C_VIOLET)
            col_ort_b.move_to(np.array([p2_xy[0], p2_xy[1], -0.45 + h_ort_b * 0.5]))

            # Target pillars after XY4 + Pauli Twirling + RO
            col_inv_m = Prism(dimensions=[0.24, 0.24, h_inv_m], fill_color=C_GOLD, fill_opacity=0.95, stroke_width=0.8, stroke_color=C_SOFT_WHITE)
            col_inv_m.move_to(np.array([p0_xy[0], p0_xy[1], -0.45 + h_inv_m * 0.5]))

            col_ort_m = Prism(dimensions=[0.24, 0.24, h_ort_m], fill_color=C_VIOLET, fill_opacity=0.85, stroke_width=0.8, stroke_color=C_TEAL_LIGHT)
            col_ort_m.move_to(np.array([p2_xy[0], p2_xy[1], -0.45 + h_ort_m * 0.5]))

            rings_grp.add(ring, bg_pillars, col_inv_b, col_ort_b)
            mit_objs.append((col_inv_b, col_inv_m, col_ort_b, col_ort_m))

            # Fixed chip label (baseline)
            lbl = VGroup(
                Text(info["label"], font_size=20, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{base}}}} = {info['galois_sep_base']:.4f}",
                    font_size=18,
                    color=C_TEAL_LIGHT,
                ),
            ).arrange(DOWN, buff=0.08).move_to(np.array([screen_x, -2.45, 0.0]))
            chip_labels.add(lbl)

        self.add_fixed_in_frame_mobjects(chip_labels)
        self.move_camera(phi=60 * DEGREES, theta=-90 * DEGREES, zoom=1.02, run_time=1.8)
        self.play(
            FadeIn(eq_q31),
            FadeIn(legend_q31),
            FadeIn(rings_grp),
            FadeIn(chip_labels),
            run_time=1.8,
        )
        self.wait(0.9)

        # XY4 + Pauli Twirling + RO blend
        mit_badge = fit_width(
            Text("XY4 DD + Pauli Twirling + RO", font_size=20, color=C_ORANGE), 5.6
        ).to_corner(UR, buff=0.48).shift(DOWN * 0.55)
        chip_labels_mit = VGroup()
        for (_, key, screen_x) in [(-2.45, "fez", -2.45), (2.45, "kingston", 2.45)]:
            info = EXP089_DATA[key]
            lbl_m = VGroup(
                Text(info["label"], font_size=20, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{XY4+RO}}}} = {info['galois_sep_mit']:.4f}",
                    font_size=18,
                    color=C_GOLD,
                ),
            ).arrange(DOWN, buff=0.08).move_to(np.array([screen_x, -2.45, 0.0]))
            chip_labels_mit.add(lbl_m)

        self.add_fixed_in_frame_mobjects(mit_badge, chip_labels_mit)
        mit_anims = [
            Transform(ib, im) for (ib, im, _, _) in mit_objs
        ] + [
            Transform(ob, om) for (_, _, ob, om) in mit_objs
        ]
        self.play(
            FadeIn(mit_badge),
            FadeOut(chip_labels),
            FadeIn(chip_labels_mit),
            *mit_anims,
            run_time=2.0,
        )
        self.begin_ambient_camera_rotation(rate=0.14)
        self.wait(1.8)
        self.stop_ambient_camera_rotation()

        # Clean fade-out of all 3D and HUD objects at the end of Act 4
        self.play(
            FadeOut(header),
            FadeOut(tc),
            FadeOut(eq_q31),
            FadeOut(legend_q31),
            FadeOut(mit_badge),
            FadeOut(chip_labels_mit),
            FadeOut(rings_grp),
            run_time=1.0,
        )


# ============================================================================
# ACT 5 (05:55–07:45): ARTIN–SCHREIER, WIGNER SEMICIRCLE & GUE LEVEL SPACING
# ============================================================================

class Act5DeligneWignerGUE(Scene):
    """Act 5: Artin–Schreier Deligne bound (EXP 064/066) and GUE level spacing (EXP 068–071)."""

    def construct(self):
        self.camera.background_color = BG_VOID

        # --- Title & overlay header ---
        title = fit_width(
            Text("05 · Artin–Schreier · Wigner · GUE", font_size=30, color=C_CYAN, weight=LIGHT), 10.0
        ).to_edge(UP, buff=0.42)
        tc = make_timecode("05:55 – 07:45")
        subtitle = fit_width(
            Text("EXP 064 · 066 · 068–071", font_size=18, color=GREY_B), 5.0
        ).next_to(title, DOWN, buff=0.12)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(tc), FadeIn(subtitle), run_time=0.8)

        # --- Formulas: Deligne–Weil & Wigner surmise ---
        deligne_tex = MathTex(
            r"|S(x^3 + ax)| \le 2\sqrt{q}",
            r"\qquad",
            r"P_{\mathrm{GUE}}(s) = \frac{32}{\pi^2} s^2 \exp\!\left(-\frac{4}{\pi} s^2\right)",
            font_size=25,
        ).next_to(subtitle, DOWN, buff=0.24)
        deligne_tex = fit_width(deligne_tex, 6.4)
        deligne_tex[0].set_color(TEAL_B)
        deligne_tex[2].set_color(GOLD_B)
        self.play(Write(deligne_tex), run_time=1.4)

        # Moments & finite-dimension note (EXP 066, q <= 1009; H-WST-4 mu_3 ramification at q = 1 mod 3)
        exp066_note = fit_width(
            MathTex(
                r"\text{EXP 066 } (q \le 1009):\ m_2 = \tfrac{1}{4},\ m_4 = \tfrac{1}{8},\ m_6 = \tfrac{5}{64}\quad (\mu_3\text{ at } q \equiv 1 \pmod{3})",
                font_size=17,
                color=GREY_B,
            ),
            7.6,
        ).next_to(deligne_tex, DOWN, buff=0.14)
        self.play(FadeIn(exp066_note, shift=UP * 0.1), run_time=0.9)

        # --- Axes: Wigner surmise vs Poisson vs EXP-071 prime-zero spacings ---
        axes = Axes(
            x_range=[0, 3.2, 0.5],
            y_range=[0, 1.1, 0.2],
            x_length=7.2,
            y_length=3.25,
            axis_config={"color": GREY_B, "include_tip": True, "font_size": 18},
            x_axis_config={"numbers_to_include": [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]},
            y_axis_config={"numbers_to_include": [0, 0.2, 0.4, 0.6, 0.8, 1.0]},
        ).to_edge(DOWN, buff=0.72).shift(LEFT * 0.95)

        x_label = axes.get_x_axis_label(MathTex("s", font_size=22), edge=RIGHT, direction=RIGHT, buff=0.15)
        y_label = axes.get_y_axis_label(MathTex("P(s)", font_size=22), edge=UP, direction=UP, buff=0.15)

        poisson_curve = axes.plot(lambda s: np.exp(-s), x_range=[0.0, 3.1], color=RED_C, stroke_width=2.5)
        gue_curve = axes.plot(
            lambda s: (32.0 / (np.pi ** 2)) * (s ** 2) * np.exp(-(4.0 / np.pi) * (s ** 2)),
            x_range=[0.0, 3.1],
            color=GOLD_B,
            stroke_width=3.5,
        )

        # Empirical histogram from the 52 unfolded Riemann-zero spacings (EXP 071)
        spacings, spacing_src = load_exp071_spacings()
        edges = np.linspace(0.0, 3.0, 16)
        hist, _ = np.histogram(spacings, bins=edges, density=True)
        bw = edges[1] - edges[0]
        bars = VGroup()
        for i, dens in enumerate(hist):
            if dens <= 0.0:
                continue
            center = float(edges[i] + 0.5 * bw)
            w_scene = axes.c2p(bw, 0)[0] - axes.c2p(0, 0)[0]
            h_scene = axes.c2p(0, float(dens))[1] - axes.c2p(0, 0)[1]
            if h_scene <= 0.01:
                continue
            rect = Rectangle(
                width=w_scene * 0.88,
                height=h_scene,
                fill_color=TEAL_B,
                fill_opacity=0.45,
                stroke_color=TEAL_A,
                stroke_width=1.1,
            ).move_to(axes.c2p(center, float(dens) / 2.0))
            bars.add(rect)

        self.play(Create(axes), Write(x_label), Write(y_label), run_time=1.0)
        self.play(Create(poisson_curve), run_time=0.8)
        self.play(Create(gue_curve), LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.06), run_time=1.8)

        # --- Legend & verified EXP 068–071 metrics (right side, clear of formula) ---
        legend = VGroup(
            VGroup(Line(ORIGIN, RIGHT * 0.35, color=GOLD_B, stroke_width=3.5), Text("GUE (β = 2)", font_size=14, color=GOLD_B)).arrange(RIGHT, buff=0.12),
            VGroup(Line(ORIGIN, RIGHT * 0.35, color=RED_C, stroke_width=2.5), Text("Poisson (uncorrelated)", font_size=14, color=RED_C)).arrange(RIGHT, buff=0.12),
            VGroup(Square(side_length=0.18, fill_color=TEAL_B, fill_opacity=0.5, stroke_color=TEAL_A), Text("EXP 071 Riemann zeros (n = 52)", font_size=14, color=TEAL_B)).arrange(RIGHT, buff=0.12),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
        legend = fit_width(legend, 3.9).to_corner(UR, buff=0.42).shift(DOWN * 1.38)

        metric_box = RoundedRectangle(
            corner_radius=0.12,
            width=4.25,
            height=1.85,
            color=TEAL_B,
            fill_color="#0D1624",
            fill_opacity=0.85,
        )
        metric_text = VGroup(
            fit_width(Text("EXP 068–071 · GUE Level Spacing", font_size=14, color=GREY_B), 3.85),
            fit_width(MathTex(r"P(s < 0.2) = 0.00", font_size=21, color=TEAL_B), 3.85),
            fit_width(MathTex(r"C = 1.491 \quad \cdot \quad \min K(\tau) = 0.0112", font_size=17, color=GOLD_B), 3.85),
            fit_width(MathTex(r"\text{EXP 071: } \overline{s} = 1.000,\ s_{\min} = 0.386,\ \text{QPU ref. } 0.9808", font_size=15, color=GREY_B), 3.85),
        ).arrange(DOWN, buff=0.09).move_to(metric_box)
        metric_overlay = VGroup(metric_box, metric_text).next_to(legend, DOWN, buff=0.30, aligned_edge=RIGHT)

        self.play(FadeIn(legend), FadeIn(metric_overlay, shift=LEFT * 0.2), run_time=1.0)
        self.wait(2.5)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.8)


# ============================================================================
# ACT 6 (07:45–09:30): NON-MARKOVIAN HORIZON (VERIFIED EXP 089 TRACK A)
# ============================================================================

class Act6NonMarkovianHorizon(Scene):
    """Act 6: N = 31 QPE spectra for ibm_fez and ibm_kingston (EXP 089 Track A)."""

    def construct(self):
        self.camera.background_color = BG_VOID

        # --- Title & overlay header ---
        title = fit_width(
            Text("06 · Non-Markovian Horizon", font_size=30, color=PURPLE_B, weight=LIGHT), 9.0
        ).to_edge(UP, buff=0.40)
        tc = make_timecode("07:45 – 09:30")
        subtitle = fit_width(
            Text("EXP 089 · N = 31 QPE spectra · 337 CZ · depth 942 / 944", font_size=18, color=GREY_B), 8.0
        ).next_to(title, DOWN, buff=0.12)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(tc), FadeIn(subtitle), run_time=0.8)

        # --- Two side-by-side 32-bin spectra (ibm_fez left, ibm_kingston right) ---
        y_max = 0.12
        panels = []
        for idx_panel, (key, x_shift) in enumerate((("fez", -3.45), ("kingston", 3.45))):
            info = EXP089_DATA[key]
            b_base, b_mit, b_mark, src = load_exp089_data(key)

            ax = Axes(
                x_range=[0, 31, 5],
                y_range=[0, y_max, 0.02],
                x_length=3.35,
                y_length=2.45,
                axis_config={"color": GREY_B, "include_tip": False, "font_size": 12},
                x_axis_config={"numbers_to_include": [0, 5, 10, 15, 20, 25, 30]},
                y_axis_config={"numbers_to_include": [0, 0.03, 0.06, 0.09, 0.12]},
            ).move_to(np.array([x_shift, -0.95, 0.0]))

            panel_title = fit_width(
                Text(info["label"], font_size=18, color=C_SOFT_WHITE, weight=LIGHT), 3.2
            ).next_to(ax, UP, buff=0.14)
            x_lbl = fit_width(MathTex(r"\text{QPE bin } b", font_size=15), 1.9).next_to(ax, DOWN, buff=0.22)
            y_lbl = fit_width(MathTex(r"P(b)", font_size=16), 0.9).next_to(ax, LEFT, buff=0.72)

            # Dashed uniform line at 1/32 = 0.03125
            y_unif = 1.0 / 32.0
            unif_line = DashedLine(
                ax.c2p(0, y_unif),
                ax.c2p(31, y_unif),
                color=GREY_B,
                stroke_width=1.8,
                dash_length=0.09,
            )
            unif_lbl = fit_width(
                MathTex(r"1/32 = 0.03125", font_size=14, color=GREY_B), 1.6
            ).next_to(ax.c2p(31, y_unif), LEFT, buff=0.08).shift(UP * 0.12)

            bars_base = VGroup()
            bars_mit = VGroup()
            bw_scene = ax.c2p(0.34, 0)[0] - ax.c2p(0, 0)[0]
            for b in range(32):
                hb = ax.c2p(0, float(b_base[b]))[1] - ax.c2p(0, 0)[1]
                hm = ax.c2p(0, float(b_mit[b]))[1] - ax.c2p(0, 0)[1]
                is_peak = b in QPE31_PEAK_BINS
                col_b = C_CYAN if not is_peak else C_GOLD
                col_m = C_TEAL_LIGHT if not is_peak else C_ORANGE
                rect_b = Rectangle(
                    width=bw_scene,
                    height=max(0.012, hb),
                    fill_color=col_b,
                    fill_opacity=0.42,
                    stroke_width=0.6,
                    stroke_color=col_b,
                ).move_to(ax.c2p(b - 0.22, float(b_base[b]) / 2.0))
                rect_m = Rectangle(
                    width=bw_scene,
                    height=max(0.012, hm),
                    fill_color=col_m,
                    fill_opacity=0.78,
                    stroke_width=0.6,
                    stroke_color=col_m,
                ).move_to(ax.c2p(b + 0.22, float(b_mit[b]) / 2.0))
                bars_base.add(rect_b)
                bars_mit.add(rect_m)

            # Peak-bin markers above the five expected exact-5 bins
            peak_marks = VGroup(*[
                MathTex(rf"{b}", font_size=13, color=C_GOLD).next_to(ax.c2p(b, y_max), DOWN, buff=0.04)
                for b in QPE31_PEAK_BINS
            ])

            panel = VGroup(ax, panel_title, x_lbl, y_lbl, unif_line, unif_lbl, bars_base, bars_mit, peak_marks)
            panels.append(panel)

        # Legend (global, below subtitle, above plots)
        legend = VGroup(
            VGroup(Square(side_length=0.16, fill_color=C_CYAN, fill_opacity=0.45, stroke_color=C_CYAN, stroke_width=0.8),
                   Text("Baseline", font_size=15, color=C_CYAN)).arrange(RIGHT, buff=0.10),
            VGroup(Square(side_length=0.16, fill_color=C_TEAL_LIGHT, fill_opacity=0.75, stroke_color=C_TEAL_LIGHT, stroke_width=0.8),
                   Text("XY4 + Pauli Twirling + RO", font_size=15, color=C_TEAL_LIGHT)).arrange(RIGHT, buff=0.10),
            VGroup(Square(side_length=0.16, fill_color=C_ORANGE, fill_opacity=0.80, stroke_color=C_ORANGE, stroke_width=0.8),
                   Text("exact-5 peak bins [0, 6, 13, 19, 26]", font_size=15, color=C_ORANGE)).arrange(RIGHT, buff=0.10),
        ).arrange(RIGHT, buff=0.32)
        legend = fit_width(legend, 11.5).next_to(subtitle, DOWN, buff=0.14)

        self.play(FadeIn(legend), Create(panels[0][0]), Create(panels[1][0]), run_time=1.2)
        self.play(
            *[FadeIn(p) for p in panels],
            LaggedStart(*[GrowFromEdge(r, DOWN) for r in list(panels[0][6]) + list(panels[1][6])], lag_ratio=0.01),
            run_time=1.8,
        )
        self.play(
            LaggedStart(*[GrowFromEdge(r, DOWN) for r in list(panels[0][7]) + list(panels[1][7])], lag_ratio=0.01),
            run_time=1.6,
        )

        # Verified metrics overlay
        metric_line = fit_width(
            MathTex(
                r"\text{Markov NoiseModel exact-5: } 0.431\ (\text{fez})\ /\ 0.525\ (\text{kingston})\ [\text{RO}]",
                font_size=16,
                color=GREY_B,
            ),
            10.5,
        ).next_to(legend, DOWN, buff=0.14)
        metric_line2 = fit_width(
            MathTex(
                r"\text{Hardware exact-5 (RO): } 0.169 \to 0.193\ (\text{fez},\ z: 2.30 \to 6.33) \quad|\quad 0.210 \to 0.264\ (\text{kingston},\ z: 9.32 \to 18.74)",
                font_size=15,
                color=C_SOFT_WHITE,
            ),
            11.5,
        ).next_to(metric_line, DOWN, buff=0.08)
        self.play(FadeIn(metric_line, shift=UP * 0.08), FadeIn(metric_line2, shift=UP * 0.08), run_time=1.0)

        # Honest verdict footer (two lines, fits safely)
        footer_box = RoundedRectangle(
            corner_radius=0.10,
            width=11.2,
            height=0.95,
            color=PURPLE_B,
            fill_color="#110E1F",
            fill_opacity=0.92,
        )
        footer_txt = VGroup(
            fit_width(
                Text(
                    "EXP 089 verdict: XY4 + Twirling + RO lifts exact-5 above 1/32,",
                    font_size=15,
                    color=C_SOFT_WHITE,
                ),
                10.3,
            ),
            fit_width(
                Text(
                    "yet a wide gap remains to the Markovian prediction (H_089_nm_sim_closer_to_088 = False).",
                    font_size=15,
                    color=C_SOFT_WHITE,
                ),
                10.3,
            ),
        ).arrange(DOWN, buff=0.10).move_to(footer_box)
        footer = VGroup(footer_box, footer_txt).to_edge(DOWN, buff=0.24)

        self.play(FadeIn(footer, shift=UP * 0.12), run_time=1.1)
        self.wait(2.6)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=1.0)

```

---

## build_manim_explainer.py — Builds narrated Manim explainer mp4

```python
#!/usr/bin/env python3
"""
build_manim_explainer.py — Build a clear, narrated English explainer video from the
six safe-area Manim CE scenes (Acts 1-6 of 'The Finite Fiber').

Design (v2):
  * Canvas 1920x1080@30, background #020306 (matched to the Manim clips).
  * Each Manim clip is trimmed after its built-in fade-in and before its fade-out,
    then played once in calm slow motion (0.24x..1.0x) so its visuals span the
    narration time; any remaining time holds the final diagram with a slow 5% zoom.
  * The 16:9 clip is scaled to 1728x972 and placed top-center, leaving a clean
    108 px bottom band for burned-in English subtitles (ASS, opaque box) — no
    subtitles collide with equations.
  * A dark bridge card (NEXT act + bridge phrase) appears over the lower third
    during the final hold, matching the master v2 bridge banners.
  * espeak-ng narration (en-gb-x-rp, speed 145, pitch 42, amp 175) over a soft
    procedural pad; segments joined with 0.6 s xfade/acrossfade.
  * Outputs: explainer/the_finite_fiber_manim_explainer_en.mp4, .srt, manifest.

All on-screen numbers are the verified EXP values; narration stays explanatory and
never introduces invented claims.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
MANIM_DIR = BASE / "manim_renders"
OUT_DIR = BASE / "explainer"
SR = 48000
FONT = "/usr/share/fonts/TTF/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

sys.path.insert(0, str(BASE.parent / "presentation"))
import narration  # noqa: E402

ACTS = [
    {
        "n": 1,
        "file": "Act1MultiplicityBarrier.mp4",
        "title": "01 · The Multiplicity Barrier",
        "bridge": "Breaking the barrier: from multiplicity to phase",
        "trim_out": 19.45,
        "narration": (
            "Every non-trivial zero of the Riemann zeta function is conjectured to sit on "
            "the critical line, real part one half. Zeta twenty-three tells us more than two thirds "
            "are simple and more than five sixths are distinct. "
            "Over the finite polynomial ring F q of T, formal derivation is smooth and controllable. "
            "Over the ordinary integers Z, discrete differences shatter that structure: the product rule fails. "
            "To make the proof machine-checked, 122 counterexamples in the legacy kernel are eliminated, "
            "turning three hundred forty Lean files and 4,876 theorems into a zero-sorry assembly."
        ),
    },
    {
        "n": 2,
        "file": "Act2AdelicBridge.mp4",
        "title": "02 · Adelic Continuous Bridge",
        "bridge": "Projecting onto two degrees of freedom",
        "trim_out": 23.25,
        "narration": (
            "Now we bridge the discrete and the continuous. "
            "A circle, AddCircle one, is sampled at torsion points for q equals five, seven, eleven and thirteen; "
            "the Fourier chords fill the ring. "
            "At q equals thirteen, quadratic Gauss phases twist the steps into three-dimensional Fresnel helices, "
            "each returning to the unit circle with normalized magnitude one. "
            "But a finite prime torus beyond q equals thirteen never saturates the whole L-two space: "
            "the missing modes keep pulsing as expanding wave rings."
        ),
    },
    {
        "n": 3,
        "file": "Act3Rank2Collapse.mp4",
        "title": "03 · The Rank-2 Collapse",
        "bridge": "Two directions become a walk",
        "trim_out": 14.15,
        "narration": (
            "Here is the master operator W q, the Galois projector Pi G composed with D one times F q, "
            "tested at q equals thirteen in experiment zero seven three. "
            "Unitary first: all thirteen singular values equal one. "
            "Turning on the average over all q minus one scalings collapses every fluctuation mode below ten to the minus fifteen. "
            "Only two directions survive: singular values one, one, and zero for the rest. "
            "This holds in the finite space C to the q; the global Riemann hypothesis remains out of scope."
        ),
    },
    {
        "n": 4,
        "file": "Act4QuantumWalkAndGalois.mp4",
        "title": "04 · Quantum Walk & Galois Separation",
        "bridge": "From discrete symmetry to random spectra",
        "trim_out": 15.45,
        "narration": (
            "From a walk on the group, take q equals five. "
            "The depth L equals floor square root of five, that is two, and the resonance holds nearly forty-three percent "
            "against twenty-five percent uniform noise. "
            "On the ibm fez quantum processor, the peak survives at ninety-eight percent, and a difference angle below zero point four percent. "
            "Scaling to q equals thirty-one on two quantum processors, "
            "the invariant orbit and the orthogonal orbit separate cleanly, and the separation drops to zero point four eight six five on fez "
            "and zero point six hundred eight on kingston."
        ),
    },
    {
        "n": 5,
        "file": "Act5DeligneWignerGUE.mp4",
        "title": "05 · Artin–Schreier · Wigner · GUE",
        "bridge": "Beyond the spectrum: memory at the horizon",
        "trim_out": 10.40,
        "narration": (
            "Now for the statistics. "
            "Artin Schreier sums S of x cubed plus a x are bounded by Deligne at two square root of q. "
            "Up to q over one thousand, the moments match the semicircle, with a ramification at q congruent to one mod three. "
            "For the fifty-two unfolded Riemann zeros of experiment zero seventy-one, "
            "the nearest spacings repel: the probability below zero point two vanishes, "
            "and the coefficient sits near one point four nine one, close to random-matrix prediction zero point nine eight one."
        ),
    },
    {
        "n": 6,
        "file": "Act6NonMarkovianHorizon.mp4",
        "title": "06 · Non-Markovian Horizon",
        "bridge": "The open horizon",
        "trim_out": 10.35,
        "narration": (
            "Finally, the physical horizon: thirty-one qubits, depth nine hundred forty-two over nine hundred forty-four. "
            "The five expected peaks sit at bins zero, six, thirteen, nineteen and twenty-six. "
            "Baseline hardware gives one hundred sixty-nine thousandths on fez and two hundred ten on kingston, "
            "z scores two point three and nine point three. "
            "With XY4 dynamical decoupling, Pauli twirling and readout, they rise to one hundred ninety-three and two hundred sixty-four thousandths, "
            "z scores six point three and eighteen point seven. "
            "The signal clears uniform noise, yet the gap to the Markovian prediction remains open."
        ),
    },
]


def run(cmd, **kw):
    if "input" not in kw:
        kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    try:
        return subprocess.run(cmd, check=True, **kw)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(f"CMD FAILED: {' '.join(map(str, cmd))}\n")
        if exc.stderr:
            sys.stderr.write(exc.stderr.decode(errors="replace") + "\n")
        raise


def probe_duration(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", str(path)]).stdout.decode().strip()
    return float(out)


def synth_espeak(text: str, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw = out_wav.with_name(out_wav.stem + "_raw.wav")
    run(["espeak-ng", "-v", narration.ESPEAK_VOICE,
         "-s", str(narration.ESPEAK_SPEED),
         "-p", str(narration.ESPEAK_PITCH),
         "-a", str(narration.ESPEAK_AMPLITUDE),
         "-w", str(raw), text])
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
         "-ac", "2", "-ar", str(SR), "-c:a", "pcm_f32le", str(out_wav)])
    raw.unlink(missing_ok=True)
    return probe_duration(out_wav)


def build_bed(duration_s: float, pad_root_hz: float, seed: int) -> np.ndarray:
    """Soft procedural pad under the narration so the track is not dry."""
    n = int(duration_s * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)
    for idx, mult in enumerate((1.0, 1.5, 2.0, 0.5)):
        f = pad_root_hz * mult
        ph = 2.0 * np.pi * f * t + rng.uniform(0, 2 * np.pi)
        amp = 0.026 / (1.0 + idx * 0.7)
        env = 0.55 + 0.25 * np.sin(2.0 * np.pi * (0.08 + 0.02 * idx) * t + idx)
        out[:, 0] += amp * np.sin(ph) * env
        out[:, 1] += amp * np.sin(ph * 1.002 + 0.5) * env
    out[:, 0] += 0.030 * np.sin(2.0 * np.pi * 55.0 * t)
    out[:, 1] += 0.030 * np.sin(2.0 * np.pi * 55.0 * t)
    fi = int(0.6 * SR)
    fo = int(1.2 * SR)
    out[:fi] *= np.linspace(0, 1, fi)[:, None]
    out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return out.astype(np.float32)


def write_f32(path: Path, arr: np.ndarray):
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR),
         "-i", "-", "-c:a", "pcm_f32le", str(path)], input=arr.astype(np.float32).tobytes())


def read_f32(path: Path) -> np.ndarray:
    out = run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
               "-ac", "2", "-ar", str(SR), "-"]).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, 2).copy()


def srt_ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; c = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{c:03d}"


def ass_ts(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h = cs // 360000; cs %= 360000
    m = cs // 6000; cs %= 6000
    s = cs // 100; c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def split_chunks(text: str, max_len: int = 88):
    words = text.split()
    chunks, cur = [], ""
    for w in words:
        if cur and len(cur) + len(w) + 1 > max_len:
            chunks.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        chunks.append(cur)
    return chunks


def find_font() -> str:
    for cand in (FONT, FONT_BOLD, "/usr/share/fonts/noto/NotoSans-Regular.ttf"):
        if Path(cand).exists():
            return cand
    raise FileNotFoundError("no usable TrueType font found")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seg_dir = OUT_DIR / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    font = find_font()
    crossfade = 0.6
    lead_s = 0.5
    tail_s = 1.0
    bridge_hold = 2.6
    trim_in = 0.45
    min_speed = 0.24
    clip_w, clip_h = 1728, 972
    pad_x = (1920 - clip_w) // 2  # 96

    global_entries = []
    seg_meta = []
    t_cursor = 0.0

    for idx, act in enumerate(ACTS):
        n = act["n"]
        vpath = MANIM_DIR / act["file"]
        if not vpath.exists():
            raise FileNotFoundError(vpath)
        vdur = probe_duration(vpath)

        narr_wav = seg_dir / f"act{n}_narration.wav"
        adur = synth_espeak(act["narration"], narr_wav)

        seg_dur = lead_s + adur + tail_s + bridge_hold
        want_play = lead_s + adur + tail_s

        trim_out = min(act["trim_out"], vdur - 0.02)
        eff = max(0.5, trim_out - trim_in)
        ratio = eff / want_play
        speed = max(min_speed, min(1.0, ratio))
        play_dur = eff / speed
        hold_dur = max(0.05, seg_dur - play_dur)
        print(
            f"Act {n}: vdur={vdur:.2f}s trim=({trim_in:.2f},{trim_out:.2f}) eff={eff:.2f}s "
            f"narr={adur:.2f}s seg={seg_dur:.2f}s speed={speed:.3f}x play={play_dur:.2f}s hold={hold_dur:.2f}s"
        )

        # --- Audio: narration over pad ---
        narr = read_f32(narr_wav)
        n_tot = int(round(seg_dur * SR))
        mix = build_bed(seg_dur, pad_root_hz=82.41 * (1.0 + 0.04 * idx), seed=500 + n)
        if len(mix) < n_tot:
            mix = np.pad(mix, ((0, n_tot - len(mix)), (0, 0)))
        mix = mix[:n_tot].copy()
        i0 = int(lead_s * SR)
        n_copy = min(len(narr), n_tot - i0)
        peak = float(np.max(np.abs(narr))) or 1.0
        narr_scaled = narr * (0.78 / peak)
        mix[i0:i0 + n_copy] += narr_scaled[:n_copy]
        fi = int(0.15 * SR)
        fo = int(0.45 * SR)
        mix[:fi] *= np.linspace(0, 1, fi)[:, None]
        mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
        mix = np.clip(mix, -0.98, 0.98)
        seg_wav = seg_dir / f"act{n}_mix.wav"
        write_f32(seg_wav, mix)

        # --- Local subtitle cues (word-proportional) ---
        chunks = split_chunks(act["narration"])
        total_words = len(act["narration"].split())
        local_cues = []
        t_n = lead_s
        for ch in chunks:
            n_w = len(ch.split())
            dur_ch = max(1.4, adur * n_w / total_words)
            start = max(lead_s, min(t_n, lead_s + adur - 0.3))
            end = min(lead_s + adur + 0.25, start + dur_ch)
            if end - start >= 0.8:
                local_cues.append((start, end, ch))
            t_n = start + dur_ch

        card_in = seg_dur - bridge_hold
        card_out = seg_dur - 0.30
        global_entries.append((t_cursor + card_in, t_cursor + card_out, f"→ {act['bridge']}"))
        for a, b, txt in local_cues:
            global_entries.append((t_cursor + a, t_cursor + b, txt))

        # --- ASS subtitles in the bottom 108 px band ---
        ass_path = seg_dir / f"act{n}_subs.ass"
        ass_lines = [
            "[Script Info]",
            "ScriptType: v4.00+",
            "PlayResX: 1920",
            "PlayResY: 1080",
            "WrapStyle: 0",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
             "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
             "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"),
            ("Style: Sub,DejaVu Sans,30,&H00F2F6FB,&H000000FF,&H00030609,&H00030609,"
             "0,0,0,0,100,100,0,0,3,8,0,2,70,70,26,1"),
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]
        for a, b, txt in local_cues:
            safe = txt.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
            ass_lines.append(f"Dialogue: 0,{ass_ts(a)},{ass_ts(b)},Sub,,0,0,0,,{safe}")
        ass_path.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")

        next_act = ACTS[(idx + 1) % len(ACTS)]
        card_sub_txt = seg_dir / f"act{n}_card_sub.txt"
        if idx < len(ACTS) - 1:
            card_sub_txt.write_text(f"NEXT  ·  {next_act['title']}", encoding="utf-8")
        else:
            card_sub_txt.write_text("END OF THE MANIM TOUR  ·  FULL 9:30 MASTER AVAILABLE", encoding="utf-8")
        card_main_txt = seg_dir / f"act{n}_card_main.txt"
        card_main_txt.write_text(act["bridge"], encoding="utf-8")

        # --- Video filter: slow-mo clip -> zoom hold -> pad -> subs -> bridge card ---
        zoom_expr = f"1+0.05*clip((t-{play_dur:.3f})/{hold_dur:.3f},0,1)"
        vf = (
            f"trim=start={trim_in:.3f}:end={trim_out:.3f},setpts=(PTS-STARTPTS)/{speed:.5f},"
            f"fps=30,scale={clip_w}:{clip_h}:flags=lanczos,format=yuv420p,"
            f"tpad=stop_mode=clone:stop_duration={seg_dur + 1.0:.3f},"
            f"trim=duration={seg_dur:.3f},setpts=PTS-STARTPTS,"
            f"scale=w='trunc({clip_w}*({zoom_expr})/2)*2':h=-2:eval=frame,"
            f"crop=w={clip_w}:h={clip_h}:x='(iw-{clip_w})/2':y='(ih-{clip_h})/2',"
            f"pad=1920:1080:{pad_x}:0:color=0x020306,"
            # fade clip to clean background before the bridge card (prevents overlap)
            f"fade=t=out:st={card_in:.2f}:d=0.45,"
            # bottom band separator
            f"drawbox=x=0:y={clip_h}:w=iw:h=2:color=0x1D3A42@0.9:t=fill,"
            f"subtitles=filename='{ass_path.as_posix()}',"
            # bridge card panel
            f"drawbox=x=140:y=735:w=1640:h=170:color=0x020306@0.86:t=fill:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawbox=x=140:y=735:w=1640:h=3:color=0x5CE0D8@0.95:t=fill:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawbox=x=140:y=902:w=1640:h=3:color=0x5CE0D8@0.55:t=fill:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawtext=fontfile={font}:textfile={card_sub_txt.as_posix()}:fontcolor=0x8FE3DE:"
            f"fontsize=25:x=(w-text_w)/2:y=756:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawtext=fontfile={font}:textfile={card_main_txt.as_posix()}:fontcolor=0xF0F7FA:"
            f"fontsize=44:x=(w-text_w)/2:y=806:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})'"
        )

        seg_mp4 = seg_dir / f"act{n}_seg.mp4"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(vpath), "-i", str(seg_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
            "-t", f"{seg_dur:.3f}", "-movflags", "+faststart", str(seg_mp4),
        ])

        seg_meta.append({
            "n": n, "file": act["file"], "title": act["title"],
            "video_dur": vdur, "trim_in": trim_in, "trim_out": trim_out,
            "speed": speed, "play_dur": play_dur, "hold_dur": hold_dur,
            "narration_dur": adur, "seg_dur": seg_dur,
            "seg_mp4": str(seg_mp4), "start_global": t_cursor,
        })
        t_cursor += seg_dur - crossfade

    # --- Final assembly with 0.6 s crossfades ---
    final = OUT_DIR / "the_finite_fiber_manim_explainer_en.mp4"
    seg_paths = [Path(m["seg_mp4"]) for m in seg_meta]
    durs = [probe_duration(p) for p in seg_paths]
    n_seg = len(seg_paths)
    inputs = []
    for p in seg_paths:
        inputs += ["-i", str(p)]

    fc = []
    vprev = "[0:v]"
    aprev = "[0:a]"
    offset = 0.0
    for i in range(1, n_seg):
        offset += durs[i - 1] - crossfade
        vout = f"[v{i}]"
        aout = f"[a{i}]"
        fc.append(f"{vprev}[{i}:v]xfade=transition=fade:duration={crossfade}:offset={offset:.4f}{vout}")
        fc.append(f"{aprev}[{i}:a]acrossfade=d={crossfade}:c1=tri:c2=tri{aout}")
        vprev, aprev = vout, aout

    total_expected = sum(durs) - crossfade * (n_seg - 1)
    fc.append(f"{vprev}fade=t=in:st=0:d=0.5,fade=t=out:st={total_expected - 0.8:.3f}:d=0.8[vf]")
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(fc),
        "-map", "[vf]", "-map", aprev,
        "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-t", f"{total_expected:.3f}", "-movflags", "+faststart", str(final),
    ])

    # --- Global SRT ---
    srt_path = final.with_suffix(".srt")
    global_entries.sort(key=lambda e: e[0])
    lines = []
    for i, (a, b, txt) in enumerate(global_entries, 1):
        lines.append(f"{i}\n{srt_ts(a)} --> {srt_ts(b)}\n{txt}\n")
    srt_path.write_text("\n".join(lines), encoding="utf-8")

    total = probe_duration(final)
    print(f"\nfinal: {final} ({total:.2f}s, expected {total_expected:.2f}s)")
    print(f"srt:   {srt_path}")
    manifest = {
        "output": str(final),
        "srt": str(srt_path),
        "duration_s": total,
        "expected_s": total_expected,
        "segments": seg_meta,
    }
    (OUT_DIR / "explainer_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

```

---

## build_fast_loops.py — Builds fast loops incl. extended Act-2 wave ending

```python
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

```

---

## hud_act1.ass — ASS HUD Act 1

```ass
[Script Info]
Title: The Finite Fiber — 9:30 Master (English HUD)
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HUD,JetBrains Mono,48,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Counter,JetBrains Mono,40,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Legend,JetBrains Mono,30,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,7,192,192,130,1
Style: Sub,JetBrains Mono,46,&H00F5EEE8,&H000000FF,&H00080503,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,192,192,130,1
Style: TC,JetBrains Mono,36,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,9,192,192,130,1
Style: Bridge,JetBrains Mono,40,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,192,192,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text

Dialogue: 0,0:00:00.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(192,1872)\p1\1c&HF5EEE8&\1a&B3&}m 0 0 l 420 0 l 420 1 l 0 1{\p0}
Dialogue: 1,0:00:00.00,0:00:22.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}PROLOG · The Finite Fiber
Dialogue: 1,0:00:00.00,0:00:22.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs38\1c&HF2B82E&}Re(s) = 1/2 · Zeta23: >2/3 simple · >5/6 distinct
Dialogue: 1,0:00:00.50,0:00:22.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}critical line · 7 zero nodes sampled
Dialogue: 1,0:00:22.00,0:00:55.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}01 · The Multiplicity Barrier
Dialogue: 1,0:00:22.00,0:00:55.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs36\1c&HF2B82E&}F_q[T] (smooth derivation)  |  Z (discrete lattice, no linear derivation)
Dialogue: 1,0:00:22.00,0:00:55.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}Stepanov 1969 · d^k/dx^k smooth vs. discrete lattice
Dialogue: 1,0:00:55.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}01 · The Verified Corpus
Dialogue: 1,0:00:55.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs38\1c&HF2B82E&}MasterKernel.lean → MasterAssemblyVerified.lean
Dialogue: 1,0:00:55.00,0:01:13.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&H243DF2&}MasterKernel.lean · 122 counterexamples at c = 2
Dialogue: 1,0:01:13.00,0:01:35.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&H5CC7FF&}340 files · 4,876 theorems · 0 sorry · 0 custom axioms · 298/298 Prop
Dialogue: 4,0:01:32.80,0:01:35.00,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(500,0)}Breaking the barrier: from multiplicity to phase
Dialogue: 3,0:00:00.00,0:00:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:00 / 09:30
Dialogue: 3,0:00:01.00,0:00:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:01 / 09:30
Dialogue: 3,0:00:02.00,0:00:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:02 / 09:30
Dialogue: 3,0:00:03.00,0:00:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:03 / 09:30
Dialogue: 3,0:00:04.00,0:00:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:04 / 09:30
Dialogue: 3,0:00:05.00,0:00:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:05 / 09:30
Dialogue: 3,0:00:06.00,0:00:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:06 / 09:30
Dialogue: 3,0:00:07.00,0:00:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:07 / 09:30
Dialogue: 3,0:00:08.00,0:00:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:08 / 09:30
Dialogue: 3,0:00:09.00,0:00:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:09 / 09:30
Dialogue: 3,0:00:10.00,0:00:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:10 / 09:30
Dialogue: 3,0:00:11.00,0:00:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:11 / 09:30
Dialogue: 3,0:00:12.00,0:00:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:12 / 09:30
Dialogue: 3,0:00:13.00,0:00:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:13 / 09:30
Dialogue: 3,0:00:14.00,0:00:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:14 / 09:30
Dialogue: 3,0:00:15.00,0:00:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:15 / 09:30
Dialogue: 3,0:00:16.00,0:00:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:16 / 09:30
Dialogue: 3,0:00:17.00,0:00:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:17 / 09:30
Dialogue: 3,0:00:18.00,0:00:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:18 / 09:30
Dialogue: 3,0:00:19.00,0:00:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:19 / 09:30
Dialogue: 3,0:00:20.00,0:00:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:20 / 09:30
Dialogue: 3,0:00:21.00,0:00:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:21 / 09:30
Dialogue: 3,0:00:22.00,0:00:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:22 / 09:30
Dialogue: 3,0:00:23.00,0:00:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:23 / 09:30
Dialogue: 3,0:00:24.00,0:00:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:24 / 09:30
Dialogue: 3,0:00:25.00,0:00:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:25 / 09:30
Dialogue: 3,0:00:26.00,0:00:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:26 / 09:30
Dialogue: 3,0:00:27.00,0:00:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:27 / 09:30
Dialogue: 3,0:00:28.00,0:00:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:28 / 09:30
Dialogue: 3,0:00:29.00,0:00:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:29 / 09:30
Dialogue: 3,0:00:30.00,0:00:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:30 / 09:30
Dialogue: 3,0:00:31.00,0:00:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:31 / 09:30
Dialogue: 3,0:00:32.00,0:00:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:32 / 09:30
Dialogue: 3,0:00:33.00,0:00:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:33 / 09:30
Dialogue: 3,0:00:34.00,0:00:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:34 / 09:30
Dialogue: 3,0:00:35.00,0:00:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:35 / 09:30
Dialogue: 3,0:00:36.00,0:00:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:36 / 09:30
Dialogue: 3,0:00:37.00,0:00:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:37 / 09:30
Dialogue: 3,0:00:38.00,0:00:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:38 / 09:30
Dialogue: 3,0:00:39.00,0:00:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:39 / 09:30
Dialogue: 3,0:00:40.00,0:00:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:40 / 09:30
Dialogue: 3,0:00:41.00,0:00:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:41 / 09:30
Dialogue: 3,0:00:42.00,0:00:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:42 / 09:30
Dialogue: 3,0:00:43.00,0:00:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:43 / 09:30
Dialogue: 3,0:00:44.00,0:00:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:44 / 09:30
Dialogue: 3,0:00:45.00,0:00:46.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:45 / 09:30
Dialogue: 3,0:00:46.00,0:00:47.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:46 / 09:30
Dialogue: 3,0:00:47.00,0:00:48.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:47 / 09:30
Dialogue: 3,0:00:48.00,0:00:49.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:48 / 09:30
Dialogue: 3,0:00:49.00,0:00:50.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:49 / 09:30
Dialogue: 3,0:00:50.00,0:00:51.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:50 / 09:30
Dialogue: 3,0:00:51.00,0:00:52.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:51 / 09:30
Dialogue: 3,0:00:52.00,0:00:53.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:52 / 09:30
Dialogue: 3,0:00:53.00,0:00:54.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:53 / 09:30
Dialogue: 3,0:00:54.00,0:00:55.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:54 / 09:30
Dialogue: 3,0:00:55.00,0:00:56.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:55 / 09:30
Dialogue: 3,0:00:56.00,0:00:57.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:56 / 09:30
Dialogue: 3,0:00:57.00,0:00:58.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:57 / 09:30
Dialogue: 3,0:00:58.00,0:00:59.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:58 / 09:30
Dialogue: 3,0:00:59.00,0:01:00.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}00:59 / 09:30
Dialogue: 3,0:01:00.00,0:01:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:00 / 09:30
Dialogue: 3,0:01:01.00,0:01:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:01 / 09:30
Dialogue: 3,0:01:02.00,0:01:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:02 / 09:30
Dialogue: 3,0:01:03.00,0:01:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:03 / 09:30
Dialogue: 3,0:01:04.00,0:01:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:04 / 09:30
Dialogue: 3,0:01:05.00,0:01:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:05 / 09:30
Dialogue: 3,0:01:06.00,0:01:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:06 / 09:30
Dialogue: 3,0:01:07.00,0:01:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:07 / 09:30
Dialogue: 3,0:01:08.00,0:01:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:08 / 09:30
Dialogue: 3,0:01:09.00,0:01:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:09 / 09:30
Dialogue: 3,0:01:10.00,0:01:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:10 / 09:30
Dialogue: 3,0:01:11.00,0:01:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:11 / 09:30
Dialogue: 3,0:01:12.00,0:01:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:12 / 09:30
Dialogue: 3,0:01:13.00,0:01:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:13 / 09:30
Dialogue: 3,0:01:14.00,0:01:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:14 / 09:30
Dialogue: 3,0:01:15.00,0:01:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:15 / 09:30
Dialogue: 3,0:01:16.00,0:01:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:16 / 09:30
Dialogue: 3,0:01:17.00,0:01:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:17 / 09:30
Dialogue: 3,0:01:18.00,0:01:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:18 / 09:30
Dialogue: 3,0:01:19.00,0:01:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:19 / 09:30
Dialogue: 3,0:01:20.00,0:01:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:20 / 09:30
Dialogue: 3,0:01:21.00,0:01:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:21 / 09:30
Dialogue: 3,0:01:22.00,0:01:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:22 / 09:30
Dialogue: 3,0:01:23.00,0:01:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:23 / 09:30
Dialogue: 3,0:01:24.00,0:01:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:24 / 09:30
Dialogue: 3,0:01:25.00,0:01:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:25 / 09:30
Dialogue: 3,0:01:26.00,0:01:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:26 / 09:30
Dialogue: 3,0:01:27.00,0:01:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:27 / 09:30
Dialogue: 3,0:01:28.00,0:01:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:28 / 09:30
Dialogue: 3,0:01:29.00,0:01:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:29 / 09:30
Dialogue: 3,0:01:30.00,0:01:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:30 / 09:30
Dialogue: 3,0:01:31.00,0:01:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:31 / 09:30
Dialogue: 3,0:01:32.00,0:01:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:32 / 09:30
Dialogue: 3,0:01:33.00,0:01:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:33 / 09:30
Dialogue: 3,0:01:34.00,0:01:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:34 / 09:30
Dialogue: 2,0:00:00.50,0:00:10.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs48}The Finite Fiber — Every zeta zero sits on Re(s) = 1/2.\NZeta23: more than 2/3 simple, more than 5/6 distinct.
Dialogue: 2,0:00:22.00,0:00:54.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs48}01 · The Multiplicity Barrier\NOver F_q[T] smooth polynomials differentiate; over the integers Z,\Ndiscrete differences shatter smoothness.
Dialogue: 2,0:00:55.00,0:01:13.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs48}MasterKernel.lean · 122 counterexamples exposed at c = 2.
Dialogue: 2,0:01:14.00,0:01:34.50,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}Lean-4 Corpus · Zero-sorry Transition:\N340 files · 4,876 theorems · 0 sorry · 0 custom axioms · 298/298 Prop fields.

```

---

## hud_act2.ass — ASS HUD Act 2

```ass
[Script Info]
Title: The Finite Fiber — 9:30 Master (English HUD)
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HUD,JetBrains Mono,48,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Counter,JetBrains Mono,40,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Legend,JetBrains Mono,30,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,7,192,192,130,1
Style: Sub,JetBrains Mono,46,&H00F5EEE8,&H000000FF,&H00080503,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,192,192,130,1
Style: TC,JetBrains Mono,36,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,9,192,192,130,1
Style: Bridge,JetBrains Mono,40,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,192,192,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text

Dialogue: 0,0:00:00.00,0:01:25.00,HUD,,0,0,0,,{\an7\pos(192,1872)\p1\1c&HF5EEE8&\1a&B3&}m 0 0 l 420 0 l 420 1 l 0 1{\p0}
Dialogue: 1,0:00:00.00,0:00:15.30,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}02 · Adelic Continuous Bridge
Dialogue: 1,0:00:00.00,0:00:15.30,HUD,,0,0,0,,{\an7\pos(192,215)\fs40\1c&HF2B82E&}AddCircle 1 sampled on Z/qZ (q = 5, 7, 11, 13)
Dialogue: 1,0:00:00.00,0:00:03.82,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 5 · sampled torsion points · discrete Fourier F_q
Dialogue: 1,0:00:03.82,0:00:06.97,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 7 · sampled torsion points · discrete Fourier F_q
Dialogue: 1,0:00:06.97,0:00:10.03,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 11 · sampled torsion points · discrete Fourier F_q
Dialogue: 1,0:00:10.03,0:00:15.30,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 13 · sampled torsion points · discrete Fourier F_q
Dialogue: 1,0:00:15.30,0:00:32.70,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}02 · Quadratic Gauss Phases
Dialogue: 1,0:00:15.30,0:00:32.70,HUD,,0,0,0,,{\an7\pos(192,215)\fs40\1c&H5CC7FF&}D_1 · F_13 in Z[ζ_13] · normalized Gauss-sum helices
Dialogue: 1,0:00:15.30,0:00:32.70,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 13 · |G_k(13)| = 1 · 3D Fresnel helices in Mp_2(F_13)
Dialogue: 1,0:00:32.70,0:01:25.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}02 · Finite Torus vs. L²
Dialogue: 1,0:00:32.70,0:01:25.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs38\1c&HF2B82E&}finite_prime_torus_does_not_saturate_L2
Dialogue: 1,0:00:32.70,0:00:45.03,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}L² modes k = 7..20 · wave loop 1/4 (2-beat pulse)
Dialogue: 1,0:00:45.03,0:00:57.35,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}L² modes k = 7..20 · wave loop 2/4 (2-beat pulse)
Dialogue: 1,0:00:57.35,0:01:09.68,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}L² modes k = 7..20 · wave loop 3/4 (2-beat pulse)
Dialogue: 1,0:01:09.68,0:01:22.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}L² modes k = 7..20 · wave loop 4/4 (2-beat pulse)
Dialogue: 1,0:01:22.00,0:01:25.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}L² modes k = 7..20 · wave loop (fast pulse)
Dialogue: 4,0:01:22.80,0:01:25.00,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(500,0)}Projecting onto two degrees of freedom
Dialogue: 4,0:00:00.00,0:00:02.20,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(0,600)}Breaking the barrier: from multiplicity to phase
Dialogue: 3,0:00:00.00,0:00:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:35 / 09:30
Dialogue: 3,0:00:01.00,0:00:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:36 / 09:30
Dialogue: 3,0:00:02.00,0:00:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:37 / 09:30
Dialogue: 3,0:00:03.00,0:00:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:38 / 09:30
Dialogue: 3,0:00:04.00,0:00:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:39 / 09:30
Dialogue: 3,0:00:05.00,0:00:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:40 / 09:30
Dialogue: 3,0:00:06.00,0:00:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:41 / 09:30
Dialogue: 3,0:00:07.00,0:00:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:42 / 09:30
Dialogue: 3,0:00:08.00,0:00:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:43 / 09:30
Dialogue: 3,0:00:09.00,0:00:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:44 / 09:30
Dialogue: 3,0:00:10.00,0:00:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:45 / 09:30
Dialogue: 3,0:00:11.00,0:00:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:46 / 09:30
Dialogue: 3,0:00:12.00,0:00:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:47 / 09:30
Dialogue: 3,0:00:13.00,0:00:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:48 / 09:30
Dialogue: 3,0:00:14.00,0:00:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:49 / 09:30
Dialogue: 3,0:00:15.00,0:00:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:50 / 09:30
Dialogue: 3,0:00:16.00,0:00:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:51 / 09:30
Dialogue: 3,0:00:17.00,0:00:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:52 / 09:30
Dialogue: 3,0:00:18.00,0:00:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:53 / 09:30
Dialogue: 3,0:00:19.00,0:00:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:54 / 09:30
Dialogue: 3,0:00:20.00,0:00:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:55 / 09:30
Dialogue: 3,0:00:21.00,0:00:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:56 / 09:30
Dialogue: 3,0:00:22.00,0:00:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:57 / 09:30
Dialogue: 3,0:00:23.00,0:00:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:58 / 09:30
Dialogue: 3,0:00:24.00,0:00:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}01:59 / 09:30
Dialogue: 3,0:00:25.00,0:00:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:00 / 09:30
Dialogue: 3,0:00:26.00,0:00:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:01 / 09:30
Dialogue: 3,0:00:27.00,0:00:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:02 / 09:30
Dialogue: 3,0:00:28.00,0:00:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:03 / 09:30
Dialogue: 3,0:00:29.00,0:00:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:04 / 09:30
Dialogue: 3,0:00:30.00,0:00:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:05 / 09:30
Dialogue: 3,0:00:31.00,0:00:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:06 / 09:30
Dialogue: 3,0:00:32.00,0:00:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:07 / 09:30
Dialogue: 3,0:00:33.00,0:00:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:08 / 09:30
Dialogue: 3,0:00:34.00,0:00:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:09 / 09:30
Dialogue: 3,0:00:35.00,0:00:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:10 / 09:30
Dialogue: 3,0:00:36.00,0:00:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:11 / 09:30
Dialogue: 3,0:00:37.00,0:00:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:12 / 09:30
Dialogue: 3,0:00:38.00,0:00:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:13 / 09:30
Dialogue: 3,0:00:39.00,0:00:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:14 / 09:30
Dialogue: 3,0:00:40.00,0:00:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:15 / 09:30
Dialogue: 3,0:00:41.00,0:00:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:16 / 09:30
Dialogue: 3,0:00:42.00,0:00:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:17 / 09:30
Dialogue: 3,0:00:43.00,0:00:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:18 / 09:30
Dialogue: 3,0:00:44.00,0:00:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:19 / 09:30
Dialogue: 3,0:00:45.00,0:00:46.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:20 / 09:30
Dialogue: 3,0:00:46.00,0:00:47.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:21 / 09:30
Dialogue: 3,0:00:47.00,0:00:48.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:22 / 09:30
Dialogue: 3,0:00:48.00,0:00:49.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:23 / 09:30
Dialogue: 3,0:00:49.00,0:00:50.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:24 / 09:30
Dialogue: 3,0:00:50.00,0:00:51.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:25 / 09:30
Dialogue: 3,0:00:51.00,0:00:52.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:26 / 09:30
Dialogue: 3,0:00:52.00,0:00:53.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:27 / 09:30
Dialogue: 3,0:00:53.00,0:00:54.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:28 / 09:30
Dialogue: 3,0:00:54.00,0:00:55.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:29 / 09:30
Dialogue: 3,0:00:55.00,0:00:56.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:30 / 09:30
Dialogue: 3,0:00:56.00,0:00:57.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:31 / 09:30
Dialogue: 3,0:00:57.00,0:00:58.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:32 / 09:30
Dialogue: 3,0:00:58.00,0:00:59.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:33 / 09:30
Dialogue: 3,0:00:59.00,0:01:00.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:34 / 09:30
Dialogue: 3,0:01:00.00,0:01:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:35 / 09:30
Dialogue: 3,0:01:01.00,0:01:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:36 / 09:30
Dialogue: 3,0:01:02.00,0:01:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:37 / 09:30
Dialogue: 3,0:01:03.00,0:01:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:38 / 09:30
Dialogue: 3,0:01:04.00,0:01:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:39 / 09:30
Dialogue: 3,0:01:05.00,0:01:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:40 / 09:30
Dialogue: 3,0:01:06.00,0:01:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:41 / 09:30
Dialogue: 3,0:01:07.00,0:01:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:42 / 09:30
Dialogue: 3,0:01:08.00,0:01:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:43 / 09:30
Dialogue: 3,0:01:09.00,0:01:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:44 / 09:30
Dialogue: 3,0:01:10.00,0:01:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:45 / 09:30
Dialogue: 3,0:01:11.00,0:01:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:46 / 09:30
Dialogue: 3,0:01:12.00,0:01:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:47 / 09:30
Dialogue: 3,0:01:13.00,0:01:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:48 / 09:30
Dialogue: 3,0:01:14.00,0:01:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:49 / 09:30
Dialogue: 3,0:01:15.00,0:01:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:50 / 09:30
Dialogue: 3,0:01:16.00,0:01:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:51 / 09:30
Dialogue: 3,0:01:17.00,0:01:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:52 / 09:30
Dialogue: 3,0:01:18.00,0:01:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:53 / 09:30
Dialogue: 3,0:01:19.00,0:01:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:54 / 09:30
Dialogue: 3,0:01:20.00,0:01:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:55 / 09:30
Dialogue: 3,0:01:21.00,0:01:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:56 / 09:30
Dialogue: 3,0:01:22.00,0:01:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:57 / 09:30
Dialogue: 3,0:01:23.00,0:01:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:58 / 09:30
Dialogue: 3,0:01:24.00,0:01:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}02:59 / 09:30
Dialogue: 2,0:00:00.50,0:00:15.20,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}02 · Adelic Continuous Bridge\NAddCircle 1 sampled on Z/qZ (q = 5, 7, 11, 13) — discrete Fourier chords approach\Nthe continuous circle.
Dialogue: 2,0:00:15.70,0:00:32.60,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}02 · Quadratic Gauss Phases\ND_1 · F_13 in Z[ζ_13]: normalized Gauss-sum helices unfold in 3D with |G_k(13)| = 1.
Dialogue: 2,0:00:33.00,0:01:24.50,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}02 · Finite Torus vs. L²\Nfinite_prime_torus_does_not_saturate_L2: fast pulsing fourierLp modes beyond q = 13.

```

---

## hud_act3.ass — ASS HUD Act 3

```ass
[Script Info]
Title: The Finite Fiber — 9:30 Master (English HUD)
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HUD,JetBrains Mono,48,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Counter,JetBrains Mono,40,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Legend,JetBrains Mono,30,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,7,192,192,130,1
Style: Sub,JetBrains Mono,46,&H00F5EEE8,&H000000FF,&H00080503,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,192,192,130,1
Style: TC,JetBrains Mono,36,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,9,192,192,130,1
Style: Bridge,JetBrains Mono,40,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,192,192,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text

Dialogue: 0,0:00:00.00,0:01:20.00,HUD,,0,0,0,,{\an7\pos(192,1872)\p1\1c&HF5EEE8&\1a&B3&}m 0 0 l 420 0 l 420 1 l 0 1{\p0}
Dialogue: 1,0:00:00.00,0:00:20.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}03 · The Master Operator
Dialogue: 1,0:00:00.00,0:00:20.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs42\1c&HF2B82E&}W_q = Π_G · D_1 · F_q  (q = 13, EXP 073)
Dialogue: 1,0:00:00.00,0:00:20.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}U = D_1 · F_q unitary → σ_i = 1.000000 for all 13 modes
Dialogue: 1,0:00:20.00,0:00:55.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}03 · The Rank-2 Collapse
Dialogue: 1,0:00:20.00,0:00:55.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs40\1c&H5CC7FF&}q = 5 → 7 → 11 → 13 · σ = [1, 1, 0, …, 0] · rest < 10^-15
Dialogue: 1,0:00:20.00,0:00:21.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.992343
Dialogue: 1,0:00:21.00,0:00:22.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.985617
Dialogue: 1,0:00:22.00,0:00:23.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.976113
Dialogue: 1,0:00:23.00,0:00:24.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.963572
Dialogue: 1,0:00:24.00,0:00:25.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.947817
Dialogue: 1,0:00:25.00,0:00:26.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.928756
Dialogue: 1,0:00:26.00,0:00:27.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.906365
Dialogue: 1,0:00:27.00,0:00:28.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.880692
Dialogue: 1,0:00:28.00,0:00:29.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.851846
Dialogue: 1,0:00:29.00,0:00:30.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.819994
Dialogue: 1,0:00:30.00,0:00:31.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.785352
Dialogue: 1,0:00:31.00,0:00:32.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.748183
Dialogue: 1,0:00:32.00,0:00:33.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.708788
Dialogue: 1,0:00:33.00,0:00:34.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.667501
Dialogue: 1,0:00:34.00,0:00:35.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.624686
Dialogue: 1,0:00:35.00,0:00:36.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.580726
Dialogue: 1,0:00:36.00,0:00:37.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.536022
Dialogue: 1,0:00:37.00,0:00:38.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.490986
Dialogue: 1,0:00:38.00,0:00:39.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.446033
Dialogue: 1,0:00:39.00,0:00:40.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.401578
Dialogue: 1,0:00:40.00,0:00:41.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.358029
Dialogue: 1,0:00:41.00,0:00:42.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.315780
Dialogue: 1,0:00:42.00,0:00:43.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.275208
Dialogue: 1,0:00:43.00,0:00:44.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.236664
Dialogue: 1,0:00:44.00,0:00:45.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.200472
Dialogue: 1,0:00:45.00,0:00:46.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.166917
Dialogue: 1,0:00:46.00,0:00:47.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.136245
Dialogue: 1,0:00:47.00,0:00:48.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.108651
Dialogue: 1,0:00:48.00,0:00:49.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.084281
Dialogue: 1,0:00:49.00,0:00:50.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.063220
Dialogue: 1,0:00:50.00,0:00:51.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.045488
Dialogue: 1,0:00:51.00,0:00:52.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.031034
Dialogue: 1,0:00:52.00,0:00:53.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.019734
Dialogue: 1,0:00:53.00,0:00:54.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.011377
Dialogue: 1,0:00:54.00,0:00:55.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.005669
Dialogue: 1,0:00:55.00,0:01:20.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}03 · Finite Scope
Dialogue: 1,0:00:55.00,0:01:20.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs42\1c&HF2B82E&}W_q W_q† = Π_G · finite scope only (C^q)
Dialogue: 1,0:00:55.00,0:00:56.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.002218
Dialogue: 1,0:00:56.00,0:00:57.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.000537
Dialogue: 1,0:00:57.00,0:00:58.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  σ_rest = 0.000029
Dialogue: 1,0:00:58.00,0:00:59.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:00:59.00,0:01:00.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:00.00,0:01:01.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:01.00,0:01:02.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:02.00,0:01:03.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:03.00,0:01:04.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:04.00,0:01:05.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:05.00,0:01:06.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:06.00,0:01:07.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:07.00,0:01:08.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:08.00,0:01:09.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:09.00,0:01:10.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:10.00,0:01:11.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:11.00,0:01:12.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:12.00,0:01:13.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:13.00,0:01:14.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:14.00,0:01:15.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:15.00,0:01:16.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:16.00,0:01:17.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:17.00,0:01:18.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:18.00,0:01:19.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 1,0:01:19.00,0:01:20.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}σ₁ = 1.000000  σ₂ = 1.000000  rest < 1e-15 · Π_G over all q−1 scalings
Dialogue: 4,0:01:17.80,0:01:20.00,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(500,0)}Two directions become a walk
Dialogue: 4,0:00:00.00,0:00:02.20,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(0,600)}Projecting onto two degrees of freedom
Dialogue: 3,0:00:00.00,0:00:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:00 / 09:30
Dialogue: 3,0:00:01.00,0:00:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:01 / 09:30
Dialogue: 3,0:00:02.00,0:00:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:02 / 09:30
Dialogue: 3,0:00:03.00,0:00:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:03 / 09:30
Dialogue: 3,0:00:04.00,0:00:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:04 / 09:30
Dialogue: 3,0:00:05.00,0:00:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:05 / 09:30
Dialogue: 3,0:00:06.00,0:00:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:06 / 09:30
Dialogue: 3,0:00:07.00,0:00:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:07 / 09:30
Dialogue: 3,0:00:08.00,0:00:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:08 / 09:30
Dialogue: 3,0:00:09.00,0:00:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:09 / 09:30
Dialogue: 3,0:00:10.00,0:00:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:10 / 09:30
Dialogue: 3,0:00:11.00,0:00:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:11 / 09:30
Dialogue: 3,0:00:12.00,0:00:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:12 / 09:30
Dialogue: 3,0:00:13.00,0:00:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:13 / 09:30
Dialogue: 3,0:00:14.00,0:00:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:14 / 09:30
Dialogue: 3,0:00:15.00,0:00:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:15 / 09:30
Dialogue: 3,0:00:16.00,0:00:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:16 / 09:30
Dialogue: 3,0:00:17.00,0:00:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:17 / 09:30
Dialogue: 3,0:00:18.00,0:00:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:18 / 09:30
Dialogue: 3,0:00:19.00,0:00:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:19 / 09:30
Dialogue: 3,0:00:20.00,0:00:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:20 / 09:30
Dialogue: 3,0:00:21.00,0:00:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:21 / 09:30
Dialogue: 3,0:00:22.00,0:00:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:22 / 09:30
Dialogue: 3,0:00:23.00,0:00:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:23 / 09:30
Dialogue: 3,0:00:24.00,0:00:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:24 / 09:30
Dialogue: 3,0:00:25.00,0:00:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:25 / 09:30
Dialogue: 3,0:00:26.00,0:00:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:26 / 09:30
Dialogue: 3,0:00:27.00,0:00:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:27 / 09:30
Dialogue: 3,0:00:28.00,0:00:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:28 / 09:30
Dialogue: 3,0:00:29.00,0:00:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:29 / 09:30
Dialogue: 3,0:00:30.00,0:00:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:30 / 09:30
Dialogue: 3,0:00:31.00,0:00:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:31 / 09:30
Dialogue: 3,0:00:32.00,0:00:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:32 / 09:30
Dialogue: 3,0:00:33.00,0:00:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:33 / 09:30
Dialogue: 3,0:00:34.00,0:00:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:34 / 09:30
Dialogue: 3,0:00:35.00,0:00:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:35 / 09:30
Dialogue: 3,0:00:36.00,0:00:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:36 / 09:30
Dialogue: 3,0:00:37.00,0:00:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:37 / 09:30
Dialogue: 3,0:00:38.00,0:00:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:38 / 09:30
Dialogue: 3,0:00:39.00,0:00:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:39 / 09:30
Dialogue: 3,0:00:40.00,0:00:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:40 / 09:30
Dialogue: 3,0:00:41.00,0:00:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:41 / 09:30
Dialogue: 3,0:00:42.00,0:00:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:42 / 09:30
Dialogue: 3,0:00:43.00,0:00:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:43 / 09:30
Dialogue: 3,0:00:44.00,0:00:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:44 / 09:30
Dialogue: 3,0:00:45.00,0:00:46.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:45 / 09:30
Dialogue: 3,0:00:46.00,0:00:47.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:46 / 09:30
Dialogue: 3,0:00:47.00,0:00:48.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:47 / 09:30
Dialogue: 3,0:00:48.00,0:00:49.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:48 / 09:30
Dialogue: 3,0:00:49.00,0:00:50.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:49 / 09:30
Dialogue: 3,0:00:50.00,0:00:51.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:50 / 09:30
Dialogue: 3,0:00:51.00,0:00:52.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:51 / 09:30
Dialogue: 3,0:00:52.00,0:00:53.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:52 / 09:30
Dialogue: 3,0:00:53.00,0:00:54.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:53 / 09:30
Dialogue: 3,0:00:54.00,0:00:55.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:54 / 09:30
Dialogue: 3,0:00:55.00,0:00:56.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:55 / 09:30
Dialogue: 3,0:00:56.00,0:00:57.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:56 / 09:30
Dialogue: 3,0:00:57.00,0:00:58.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:57 / 09:30
Dialogue: 3,0:00:58.00,0:00:59.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:58 / 09:30
Dialogue: 3,0:00:59.00,0:01:00.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}03:59 / 09:30
Dialogue: 3,0:01:00.00,0:01:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:00 / 09:30
Dialogue: 3,0:01:01.00,0:01:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:01 / 09:30
Dialogue: 3,0:01:02.00,0:01:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:02 / 09:30
Dialogue: 3,0:01:03.00,0:01:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:03 / 09:30
Dialogue: 3,0:01:04.00,0:01:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:04 / 09:30
Dialogue: 3,0:01:05.00,0:01:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:05 / 09:30
Dialogue: 3,0:01:06.00,0:01:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:06 / 09:30
Dialogue: 3,0:01:07.00,0:01:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:07 / 09:30
Dialogue: 3,0:01:08.00,0:01:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:08 / 09:30
Dialogue: 3,0:01:09.00,0:01:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:09 / 09:30
Dialogue: 3,0:01:10.00,0:01:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:10 / 09:30
Dialogue: 3,0:01:11.00,0:01:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:11 / 09:30
Dialogue: 3,0:01:12.00,0:01:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:12 / 09:30
Dialogue: 3,0:01:13.00,0:01:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:13 / 09:30
Dialogue: 3,0:01:14.00,0:01:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:14 / 09:30
Dialogue: 3,0:01:15.00,0:01:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:15 / 09:30
Dialogue: 3,0:01:16.00,0:01:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:16 / 09:30
Dialogue: 3,0:01:17.00,0:01:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:17 / 09:30
Dialogue: 3,0:01:18.00,0:01:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:18 / 09:30
Dialogue: 3,0:01:19.00,0:01:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:19 / 09:30
Dialogue: 2,0:00:00.00,0:00:18.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}03 · The Master Operator\NW_q = Π_G · D_1 · F_q (EXP 073). First U = D_1 F_q acts unitarily: every mode has\Nσ_i = 1.
Dialogue: 2,0:00:18.00,0:00:55.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}03 · The Rank-2 Collapse\Nq = 5 → 7 → 11 → 13. Averaging over all q−1 Galois scalings leaves exactly rank 2:\Nσ = [1, 1, 0, …, 0], rest < 10^-15.
Dialogue: 2,0:00:55.00,0:01:20.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}03 · Finite Scope\NW_q W_q† = Π_G holds inside C^q for the tested q. This is a finite-space identity —\Nnot a proof of the global Riemann Hypothesis.

```

---

## hud_act4.ass — ASS HUD Act 4

```ass
[Script Info]
Title: The Finite Fiber — 9:30 Master (English HUD)
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HUD,JetBrains Mono,48,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Counter,JetBrains Mono,40,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Legend,JetBrains Mono,30,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,7,192,192,130,1
Style: Sub,JetBrains Mono,46,&H00F5EEE8,&H000000FF,&H00080503,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,192,192,130,1
Style: TC,JetBrains Mono,36,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,9,192,192,130,1
Style: Bridge,JetBrains Mono,40,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,192,192,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text

Dialogue: 0,0:00:00.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(192,1872)\p1\1c&HF5EEE8&\1a&B3&}m 0 0 l 420 0 l 420 1 l 0 1{\p0}
Dialogue: 1,0:00:00.00,0:00:35.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}04 · Quantum Random Walk
Dialogue: 1,0:00:00.00,0:00:35.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs38\1c&HF2B82E&}q = 5 · L = ⌊√5⌋ = 2 · R₂ = 42.72% vs. 25% noise (EXP 060)
Dialogue: 1,0:00:00.00,0:00:35.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}statevector resonance L = 2 · 5×5 walk grid
Dialogue: 1,0:00:35.00,0:01:00.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}04 · ibm_fez Hardware
Dialogue: 1,0:00:35.00,0:01:00.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs38\1c&H5CC7FF&}EXP 063: P_{L=2}(q₀=0) = 98.08% · EXP 067: Δθ 0.07–0.38%
Dialogue: 1,0:00:35.00,0:01:00.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}job dc1f7ids2omc738ahl0g · job dc1kabqnj2vs73dffch0
Dialogue: 1,0:01:00.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}04 · Dual-QPU Galois Separation
Dialogue: 1,0:01:00.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs36\1c&HF2B82E&}EXP 089 Track B (q = 31) · k=0 invariant (gold) · k=2 orthogonal (violet)
Dialogue: 1,0:01:00.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(192,1822)\p1\1c&H5CC7FF&\1a&00&}m 0 0 l 18 0 l 18 18 l 0 18{\p0}
Dialogue: 1,0:01:00.00,0:01:35.00,Legend,,0,0,0,,{\an7\pos(222,1818)\fs30\1c&H5CC7FF&}ibm_fez
Dialogue: 1,0:01:00.00,0:01:35.00,HUD,,0,0,0,,{\an7\pos(414,1822)\p1\1c&HF2B82E&\1a&00&}m 0 0 l 18 0 l 18 18 l 0 18{\p0}
Dialogue: 1,0:01:00.00,0:01:35.00,Legend,,0,0,0,,{\an7\pos(444,1818)\fs30\1c&HF2B82E&}ibm_kingston
Dialogue: 1,0:01:00.00,0:01:01.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.6020 | kingston 0.7096  →  0.4865 / 0.6080
Dialogue: 1,0:01:01.00,0:01:02.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.6002 | kingston 0.7080  →  0.4865 / 0.6080
Dialogue: 1,0:01:02.00,0:01:03.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5973 | kingston 0.7055  →  0.4865 / 0.6080
Dialogue: 1,0:01:03.00,0:01:04.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5936 | kingston 0.7022  →  0.4865 / 0.6080
Dialogue: 1,0:01:04.00,0:01:05.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5890 | kingston 0.6981  →  0.4865 / 0.6080
Dialogue: 1,0:01:05.00,0:01:06.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5837 | kingston 0.6935  →  0.4865 / 0.6080
Dialogue: 1,0:01:06.00,0:01:07.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5778 | kingston 0.6883  →  0.4865 / 0.6080
Dialogue: 1,0:01:07.00,0:01:08.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5714 | kingston 0.6827  →  0.4865 / 0.6080
Dialogue: 1,0:01:08.00,0:01:09.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5646 | kingston 0.6767  →  0.4865 / 0.6080
Dialogue: 1,0:01:09.00,0:01:10.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5576 | kingston 0.6705  →  0.4865 / 0.6080
Dialogue: 1,0:01:10.00,0:01:11.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5503 | kingston 0.6641  →  0.4865 / 0.6080
Dialogue: 1,0:01:11.00,0:01:12.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5430 | kingston 0.6577  →  0.4865 / 0.6080
Dialogue: 1,0:01:12.00,0:01:13.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5357 | kingston 0.6512  →  0.4865 / 0.6080
Dialogue: 1,0:01:13.00,0:01:14.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5285 | kingston 0.6449  →  0.4865 / 0.6080
Dialogue: 1,0:01:14.00,0:01:15.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5215 | kingston 0.6388  →  0.4865 / 0.6080
Dialogue: 1,0:01:15.00,0:01:16.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5149 | kingston 0.6330  →  0.4865 / 0.6080
Dialogue: 1,0:01:16.00,0:01:17.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5087 | kingston 0.6276  →  0.4865 / 0.6080
Dialogue: 1,0:01:17.00,0:01:18.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.5031 | kingston 0.6226  →  0.4865 / 0.6080
Dialogue: 1,0:01:18.00,0:01:19.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4981 | kingston 0.6182  →  0.4865 / 0.6080
Dialogue: 1,0:01:19.00,0:01:20.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4939 | kingston 0.6145  →  0.4865 / 0.6080
Dialogue: 1,0:01:20.00,0:01:21.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4905 | kingston 0.6115  →  0.4865 / 0.6080
Dialogue: 1,0:01:21.00,0:01:22.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4881 | kingston 0.6094  →  0.4865 / 0.6080
Dialogue: 1,0:01:22.00,0:01:23.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4868 | kingston 0.6082  →  0.4865 / 0.6080
Dialogue: 1,0:01:23.00,0:01:24.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:24.00,0:01:25.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:25.00,0:01:26.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:26.00,0:01:27.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:27.00,0:01:28.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:28.00,0:01:29.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:29.00,0:01:30.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:30.00,0:01:31.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:31.00,0:01:32.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:32.00,0:01:33.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:33.00,0:01:34.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 1,0:01:34.00,0:01:35.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}separation: fez 0.4865 | kingston 0.6080  →  0.4865 / 0.6080
Dialogue: 4,0:01:32.80,0:01:35.00,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(500,0)}From discrete symmetry to random spectra
Dialogue: 4,0:00:00.00,0:00:02.20,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(0,600)}Two directions become a walk
Dialogue: 3,0:00:00.00,0:00:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:20 / 09:30
Dialogue: 3,0:00:01.00,0:00:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:21 / 09:30
Dialogue: 3,0:00:02.00,0:00:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:22 / 09:30
Dialogue: 3,0:00:03.00,0:00:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:23 / 09:30
Dialogue: 3,0:00:04.00,0:00:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:24 / 09:30
Dialogue: 3,0:00:05.00,0:00:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:25 / 09:30
Dialogue: 3,0:00:06.00,0:00:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:26 / 09:30
Dialogue: 3,0:00:07.00,0:00:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:27 / 09:30
Dialogue: 3,0:00:08.00,0:00:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:28 / 09:30
Dialogue: 3,0:00:09.00,0:00:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:29 / 09:30
Dialogue: 3,0:00:10.00,0:00:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:30 / 09:30
Dialogue: 3,0:00:11.00,0:00:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:31 / 09:30
Dialogue: 3,0:00:12.00,0:00:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:32 / 09:30
Dialogue: 3,0:00:13.00,0:00:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:33 / 09:30
Dialogue: 3,0:00:14.00,0:00:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:34 / 09:30
Dialogue: 3,0:00:15.00,0:00:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:35 / 09:30
Dialogue: 3,0:00:16.00,0:00:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:36 / 09:30
Dialogue: 3,0:00:17.00,0:00:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:37 / 09:30
Dialogue: 3,0:00:18.00,0:00:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:38 / 09:30
Dialogue: 3,0:00:19.00,0:00:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:39 / 09:30
Dialogue: 3,0:00:20.00,0:00:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:40 / 09:30
Dialogue: 3,0:00:21.00,0:00:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:41 / 09:30
Dialogue: 3,0:00:22.00,0:00:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:42 / 09:30
Dialogue: 3,0:00:23.00,0:00:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:43 / 09:30
Dialogue: 3,0:00:24.00,0:00:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:44 / 09:30
Dialogue: 3,0:00:25.00,0:00:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:45 / 09:30
Dialogue: 3,0:00:26.00,0:00:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:46 / 09:30
Dialogue: 3,0:00:27.00,0:00:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:47 / 09:30
Dialogue: 3,0:00:28.00,0:00:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:48 / 09:30
Dialogue: 3,0:00:29.00,0:00:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:49 / 09:30
Dialogue: 3,0:00:30.00,0:00:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:50 / 09:30
Dialogue: 3,0:00:31.00,0:00:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:51 / 09:30
Dialogue: 3,0:00:32.00,0:00:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:52 / 09:30
Dialogue: 3,0:00:33.00,0:00:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:53 / 09:30
Dialogue: 3,0:00:34.00,0:00:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:54 / 09:30
Dialogue: 3,0:00:35.00,0:00:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:55 / 09:30
Dialogue: 3,0:00:36.00,0:00:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:56 / 09:30
Dialogue: 3,0:00:37.00,0:00:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:57 / 09:30
Dialogue: 3,0:00:38.00,0:00:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:58 / 09:30
Dialogue: 3,0:00:39.00,0:00:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}04:59 / 09:30
Dialogue: 3,0:00:40.00,0:00:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:00 / 09:30
Dialogue: 3,0:00:41.00,0:00:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:01 / 09:30
Dialogue: 3,0:00:42.00,0:00:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:02 / 09:30
Dialogue: 3,0:00:43.00,0:00:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:03 / 09:30
Dialogue: 3,0:00:44.00,0:00:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:04 / 09:30
Dialogue: 3,0:00:45.00,0:00:46.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:05 / 09:30
Dialogue: 3,0:00:46.00,0:00:47.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:06 / 09:30
Dialogue: 3,0:00:47.00,0:00:48.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:07 / 09:30
Dialogue: 3,0:00:48.00,0:00:49.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:08 / 09:30
Dialogue: 3,0:00:49.00,0:00:50.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:09 / 09:30
Dialogue: 3,0:00:50.00,0:00:51.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:10 / 09:30
Dialogue: 3,0:00:51.00,0:00:52.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:11 / 09:30
Dialogue: 3,0:00:52.00,0:00:53.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:12 / 09:30
Dialogue: 3,0:00:53.00,0:00:54.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:13 / 09:30
Dialogue: 3,0:00:54.00,0:00:55.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:14 / 09:30
Dialogue: 3,0:00:55.00,0:00:56.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:15 / 09:30
Dialogue: 3,0:00:56.00,0:00:57.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:16 / 09:30
Dialogue: 3,0:00:57.00,0:00:58.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:17 / 09:30
Dialogue: 3,0:00:58.00,0:00:59.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:18 / 09:30
Dialogue: 3,0:00:59.00,0:01:00.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:19 / 09:30
Dialogue: 3,0:01:00.00,0:01:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:20 / 09:30
Dialogue: 3,0:01:01.00,0:01:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:21 / 09:30
Dialogue: 3,0:01:02.00,0:01:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:22 / 09:30
Dialogue: 3,0:01:03.00,0:01:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:23 / 09:30
Dialogue: 3,0:01:04.00,0:01:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:24 / 09:30
Dialogue: 3,0:01:05.00,0:01:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:25 / 09:30
Dialogue: 3,0:01:06.00,0:01:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:26 / 09:30
Dialogue: 3,0:01:07.00,0:01:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:27 / 09:30
Dialogue: 3,0:01:08.00,0:01:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:28 / 09:30
Dialogue: 3,0:01:09.00,0:01:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:29 / 09:30
Dialogue: 3,0:01:10.00,0:01:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:30 / 09:30
Dialogue: 3,0:01:11.00,0:01:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:31 / 09:30
Dialogue: 3,0:01:12.00,0:01:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:32 / 09:30
Dialogue: 3,0:01:13.00,0:01:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:33 / 09:30
Dialogue: 3,0:01:14.00,0:01:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:34 / 09:30
Dialogue: 3,0:01:15.00,0:01:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:35 / 09:30
Dialogue: 3,0:01:16.00,0:01:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:36 / 09:30
Dialogue: 3,0:01:17.00,0:01:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:37 / 09:30
Dialogue: 3,0:01:18.00,0:01:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:38 / 09:30
Dialogue: 3,0:01:19.00,0:01:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:39 / 09:30
Dialogue: 3,0:01:20.00,0:01:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:40 / 09:30
Dialogue: 3,0:01:21.00,0:01:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:41 / 09:30
Dialogue: 3,0:01:22.00,0:01:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:42 / 09:30
Dialogue: 3,0:01:23.00,0:01:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:43 / 09:30
Dialogue: 3,0:01:24.00,0:01:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:44 / 09:30
Dialogue: 3,0:01:25.00,0:01:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:45 / 09:30
Dialogue: 3,0:01:26.00,0:01:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:46 / 09:30
Dialogue: 3,0:01:27.00,0:01:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:47 / 09:30
Dialogue: 3,0:01:28.00,0:01:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:48 / 09:30
Dialogue: 3,0:01:29.00,0:01:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:49 / 09:30
Dialogue: 3,0:01:30.00,0:01:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:50 / 09:30
Dialogue: 3,0:01:31.00,0:01:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:51 / 09:30
Dialogue: 3,0:01:32.00,0:01:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:52 / 09:30
Dialogue: 3,0:01:33.00,0:01:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:53 / 09:30
Dialogue: 3,0:01:34.00,0:01:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:54 / 09:30
Dialogue: 2,0:00:00.00,0:00:35.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs48}04 · Quantum Random Walk\NOn q = 5, the depth L = ⌊√5⌋ = 2 resonance holds 42.72 % vs.\N25 % uniform noise (EXP 060, statevector).
Dialogue: 2,0:00:35.00,0:01:00.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs48}04 · ibm_fez Hardware\Nibm_fez confirms the peak: EXP 063 gives P_\{L=2\}(q_0=0) = 98.08 %;\NEXP 067 sees Δθ between 0.07 and 0.38 %.
Dialogue: 2,0:01:00.00,0:01:35.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}04 · Dual-QPU Galois Separation\NAt q = 31, the k=0 orbit (gold) is invariant and k=2 (violet) orthogonal:\Nseparation drops from 0.6028 → 0.4865 on fez and 0.7103 → 0.6080 on kingston.

```

---

## hud_act5.ass — ASS HUD Act 5

```ass
[Script Info]
Title: The Finite Fiber — 9:30 Master (English HUD)
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HUD,JetBrains Mono,48,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Counter,JetBrains Mono,40,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Legend,JetBrains Mono,30,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,7,192,192,130,1
Style: Sub,JetBrains Mono,46,&H00F5EEE8,&H000000FF,&H00080503,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,192,192,130,1
Style: TC,JetBrains Mono,36,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,9,192,192,130,1
Style: Bridge,JetBrains Mono,40,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,192,192,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text

Dialogue: 0,0:00:00.00,0:01:50.00,HUD,,0,0,0,,{\an7\pos(192,1872)\p1\1c&HF5EEE8&\1a&B3&}m 0 0 l 420 0 l 420 1 l 0 1{\p0}
Dialogue: 1,0:00:00.00,0:00:35.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}05 · Artin–Schreier
Dialogue: 1,0:00:00.00,0:00:35.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs42\1c&HF2B82E&}|S(x³ + ax)| ≤ 2√q · Deligne bound (EXP 064)
Dialogue: 1,0:00:00.00,0:00:01.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 00/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:01.00,0:00:02.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 01/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:02.00,0:00:03.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 01/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:03.00,0:00:04.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 02/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:04.00,0:00:05.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 03/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:05.00,0:00:06.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 03/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:06.00,0:00:07.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 04/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:07.00,0:00:08.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 05/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:08.00,0:00:09.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 05/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:09.00,0:00:10.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 06/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:10.00,0:00:11.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 07/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:11.00,0:00:12.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 07/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:12.00,0:00:13.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 08/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:13.00,0:00:14.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 08/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:14.00,0:00:15.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 09/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:15.00,0:00:16.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 10/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:16.00,0:00:17.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 10/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:17.00,0:00:18.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 11/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:18.00,0:00:19.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 12/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:19.00,0:00:20.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 12/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:20.00,0:00:21.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 13/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:21.00,0:00:22.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 14/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:22.00,0:00:23.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 14/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:23.00,0:00:24.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 15/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:24.00,0:00:25.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 16/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:25.00,0:00:26.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 16/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:26.00,0:00:27.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 17/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:27.00,0:00:28.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 18/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:28.00,0:00:29.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 18/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:29.00,0:00:30.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 19/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:30.00,0:00:31.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 20/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:31.00,0:00:32.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 20/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:32.00,0:00:33.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 21/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:33.00,0:00:34.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 21/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:34.00,0:00:35.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs40\1c&HF5EEE8&}q = 53 · paths 22/53 · max ratio to Deligne 0.9554
Dialogue: 1,0:00:35.00,0:01:10.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}05 · Wigner Semicircle
Dialogue: 1,0:00:35.00,0:01:10.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs40\1c&H5CC7FF&}EXP 066 · q ≤ 1009 · m₂ = 1/4 · m₄ = 1/8 · m₆ = 5/64
Dialogue: 1,0:00:35.00,0:01:10.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs36\1c&HF5EEE8&}μ₃ ramification at q ≡ 1 (mod 3) · H-WST-1..3 confirmed · H-WST-4 refuted (max D_KS = 0.0517)
Dialogue: 1,0:01:10.00,0:01:50.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}05 · GUE Level Spacing
Dialogue: 1,0:01:10.00,0:01:50.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs40\1c&HF2B82E&}EXP 068–071 · P(s < 0.2) = 0.00 · C = 1.491
Dialogue: 1,0:01:10.00,0:01:50.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}52 unfolded zeros · s̄ = 1.000 · s_min = 0.386 · min K(τ) = 0.0112 · QPU ref. 0.9808
Dialogue: 4,0:01:47.80,0:01:50.00,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(500,0)}Beyond the spectrum: memory at the horizon
Dialogue: 4,0:00:00.00,0:00:02.20,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(0,600)}From discrete symmetry to random spectra
Dialogue: 3,0:00:00.00,0:00:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:55 / 09:30
Dialogue: 3,0:00:01.00,0:00:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:56 / 09:30
Dialogue: 3,0:00:02.00,0:00:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:57 / 09:30
Dialogue: 3,0:00:03.00,0:00:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:58 / 09:30
Dialogue: 3,0:00:04.00,0:00:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}05:59 / 09:30
Dialogue: 3,0:00:05.00,0:00:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:00 / 09:30
Dialogue: 3,0:00:06.00,0:00:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:01 / 09:30
Dialogue: 3,0:00:07.00,0:00:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:02 / 09:30
Dialogue: 3,0:00:08.00,0:00:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:03 / 09:30
Dialogue: 3,0:00:09.00,0:00:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:04 / 09:30
Dialogue: 3,0:00:10.00,0:00:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:05 / 09:30
Dialogue: 3,0:00:11.00,0:00:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:06 / 09:30
Dialogue: 3,0:00:12.00,0:00:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:07 / 09:30
Dialogue: 3,0:00:13.00,0:00:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:08 / 09:30
Dialogue: 3,0:00:14.00,0:00:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:09 / 09:30
Dialogue: 3,0:00:15.00,0:00:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:10 / 09:30
Dialogue: 3,0:00:16.00,0:00:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:11 / 09:30
Dialogue: 3,0:00:17.00,0:00:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:12 / 09:30
Dialogue: 3,0:00:18.00,0:00:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:13 / 09:30
Dialogue: 3,0:00:19.00,0:00:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:14 / 09:30
Dialogue: 3,0:00:20.00,0:00:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:15 / 09:30
Dialogue: 3,0:00:21.00,0:00:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:16 / 09:30
Dialogue: 3,0:00:22.00,0:00:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:17 / 09:30
Dialogue: 3,0:00:23.00,0:00:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:18 / 09:30
Dialogue: 3,0:00:24.00,0:00:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:19 / 09:30
Dialogue: 3,0:00:25.00,0:00:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:20 / 09:30
Dialogue: 3,0:00:26.00,0:00:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:21 / 09:30
Dialogue: 3,0:00:27.00,0:00:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:22 / 09:30
Dialogue: 3,0:00:28.00,0:00:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:23 / 09:30
Dialogue: 3,0:00:29.00,0:00:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:24 / 09:30
Dialogue: 3,0:00:30.00,0:00:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:25 / 09:30
Dialogue: 3,0:00:31.00,0:00:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:26 / 09:30
Dialogue: 3,0:00:32.00,0:00:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:27 / 09:30
Dialogue: 3,0:00:33.00,0:00:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:28 / 09:30
Dialogue: 3,0:00:34.00,0:00:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:29 / 09:30
Dialogue: 3,0:00:35.00,0:00:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:30 / 09:30
Dialogue: 3,0:00:36.00,0:00:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:31 / 09:30
Dialogue: 3,0:00:37.00,0:00:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:32 / 09:30
Dialogue: 3,0:00:38.00,0:00:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:33 / 09:30
Dialogue: 3,0:00:39.00,0:00:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:34 / 09:30
Dialogue: 3,0:00:40.00,0:00:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:35 / 09:30
Dialogue: 3,0:00:41.00,0:00:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:36 / 09:30
Dialogue: 3,0:00:42.00,0:00:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:37 / 09:30
Dialogue: 3,0:00:43.00,0:00:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:38 / 09:30
Dialogue: 3,0:00:44.00,0:00:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:39 / 09:30
Dialogue: 3,0:00:45.00,0:00:46.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:40 / 09:30
Dialogue: 3,0:00:46.00,0:00:47.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:41 / 09:30
Dialogue: 3,0:00:47.00,0:00:48.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:42 / 09:30
Dialogue: 3,0:00:48.00,0:00:49.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:43 / 09:30
Dialogue: 3,0:00:49.00,0:00:50.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:44 / 09:30
Dialogue: 3,0:00:50.00,0:00:51.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:45 / 09:30
Dialogue: 3,0:00:51.00,0:00:52.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:46 / 09:30
Dialogue: 3,0:00:52.00,0:00:53.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:47 / 09:30
Dialogue: 3,0:00:53.00,0:00:54.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:48 / 09:30
Dialogue: 3,0:00:54.00,0:00:55.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:49 / 09:30
Dialogue: 3,0:00:55.00,0:00:56.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:50 / 09:30
Dialogue: 3,0:00:56.00,0:00:57.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:51 / 09:30
Dialogue: 3,0:00:57.00,0:00:58.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:52 / 09:30
Dialogue: 3,0:00:58.00,0:00:59.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:53 / 09:30
Dialogue: 3,0:00:59.00,0:01:00.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:54 / 09:30
Dialogue: 3,0:01:00.00,0:01:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:55 / 09:30
Dialogue: 3,0:01:01.00,0:01:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:56 / 09:30
Dialogue: 3,0:01:02.00,0:01:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:57 / 09:30
Dialogue: 3,0:01:03.00,0:01:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:58 / 09:30
Dialogue: 3,0:01:04.00,0:01:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}06:59 / 09:30
Dialogue: 3,0:01:05.00,0:01:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:00 / 09:30
Dialogue: 3,0:01:06.00,0:01:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:01 / 09:30
Dialogue: 3,0:01:07.00,0:01:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:02 / 09:30
Dialogue: 3,0:01:08.00,0:01:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:03 / 09:30
Dialogue: 3,0:01:09.00,0:01:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:04 / 09:30
Dialogue: 3,0:01:10.00,0:01:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:05 / 09:30
Dialogue: 3,0:01:11.00,0:01:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:06 / 09:30
Dialogue: 3,0:01:12.00,0:01:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:07 / 09:30
Dialogue: 3,0:01:13.00,0:01:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:08 / 09:30
Dialogue: 3,0:01:14.00,0:01:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:09 / 09:30
Dialogue: 3,0:01:15.00,0:01:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:10 / 09:30
Dialogue: 3,0:01:16.00,0:01:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:11 / 09:30
Dialogue: 3,0:01:17.00,0:01:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:12 / 09:30
Dialogue: 3,0:01:18.00,0:01:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:13 / 09:30
Dialogue: 3,0:01:19.00,0:01:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:14 / 09:30
Dialogue: 3,0:01:20.00,0:01:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:15 / 09:30
Dialogue: 3,0:01:21.00,0:01:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:16 / 09:30
Dialogue: 3,0:01:22.00,0:01:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:17 / 09:30
Dialogue: 3,0:01:23.00,0:01:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:18 / 09:30
Dialogue: 3,0:01:24.00,0:01:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:19 / 09:30
Dialogue: 3,0:01:25.00,0:01:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:20 / 09:30
Dialogue: 3,0:01:26.00,0:01:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:21 / 09:30
Dialogue: 3,0:01:27.00,0:01:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:22 / 09:30
Dialogue: 3,0:01:28.00,0:01:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:23 / 09:30
Dialogue: 3,0:01:29.00,0:01:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:24 / 09:30
Dialogue: 3,0:01:30.00,0:01:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:25 / 09:30
Dialogue: 3,0:01:31.00,0:01:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:26 / 09:30
Dialogue: 3,0:01:32.00,0:01:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:27 / 09:30
Dialogue: 3,0:01:33.00,0:01:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:28 / 09:30
Dialogue: 3,0:01:34.00,0:01:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:29 / 09:30
Dialogue: 3,0:01:35.00,0:01:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:30 / 09:30
Dialogue: 3,0:01:36.00,0:01:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:31 / 09:30
Dialogue: 3,0:01:37.00,0:01:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:32 / 09:30
Dialogue: 3,0:01:38.00,0:01:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:33 / 09:30
Dialogue: 3,0:01:39.00,0:01:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:34 / 09:30
Dialogue: 3,0:01:40.00,0:01:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:35 / 09:30
Dialogue: 3,0:01:41.00,0:01:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:36 / 09:30
Dialogue: 3,0:01:42.00,0:01:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:37 / 09:30
Dialogue: 3,0:01:43.00,0:01:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:38 / 09:30
Dialogue: 3,0:01:44.00,0:01:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:39 / 09:30
Dialogue: 3,0:01:45.00,0:01:46.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:40 / 09:30
Dialogue: 3,0:01:46.00,0:01:47.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:41 / 09:30
Dialogue: 3,0:01:47.00,0:01:48.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:42 / 09:30
Dialogue: 3,0:01:48.00,0:01:49.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:43 / 09:30
Dialogue: 3,0:01:49.00,0:01:50.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:44 / 09:30
Dialogue: 2,0:00:00.00,0:00:35.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}05 · Artin–Schreier\N|S(x³ + ax)| ≤ 2√q (EXP 064, Deligne bound). Pairing x with −x returns every path to\Nthe real axis inside the Deligne circle.
Dialogue: 2,0:00:35.00,0:01:10.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs36}05 · Wigner Semicircle\NEXP 066 up to q = 1009: m₂ = 1/4, m₄ = 1/8, m₆ = 5/64, with μ₃ ramification at q ≡ 1\N(mod 3).\NH-WST-1..3 confirmed; H-WST-4 refuted (max D_KS = 0.0517).
Dialogue: 2,0:01:10.00,0:01:50.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}05 · GUE Level Spacing\NEXP 068–071: P(s < 0.2) = 0.00 and C = 1.491 against the 1-parameter curve.\NThe high-genus limit g → ∞ remains the boundary.

```

---

## hud_act6.ass — ASS HUD Act 6

```ass
[Script Info]
Title: The Finite Fiber — 9:30 Master (English HUD)
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HUD,JetBrains Mono,48,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Counter,JetBrains Mono,40,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,130,1
Style: Legend,JetBrains Mono,30,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,7,192,192,130,1
Style: Sub,JetBrains Mono,46,&H00F5EEE8,&H000000FF,&H00080503,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,192,192,130,1
Style: TC,JetBrains Mono,36,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,1,0,9,192,192,130,1
Style: Bridge,JetBrains Mono,40,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,192,192,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text

Dialogue: 0,0:00:00.00,0:01:45.00,HUD,,0,0,0,,{\an7\pos(192,1872)\p1\1c&HF5EEE8&\1a&B3&}m 0 0 l 420 0 l 420 1 l 0 1{\p0}
Dialogue: 1,0:00:00.00,0:00:35.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}06 · Physical Frontier (N = 31)
Dialogue: 1,0:00:00.00,0:00:35.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs42\1c&HF2B82E&}337 CZ · depth 942 / 944 · EXP 088 / EXP 089
Dialogue: 1,0:00:00.00,0:01:45.00,HUD,,0,0,0,,{\an7\pos(192,1822)\p1\1c&H5CC7FF&\1a&00&}m 0 0 l 18 0 l 18 18 l 0 18{\p0}
Dialogue: 1,0:00:00.00,0:01:45.00,Legend,,0,0,0,,{\an7\pos(222,1818)\fs30\1c&H5CC7FF&}ibm_fez
Dialogue: 1,0:00:00.00,0:01:45.00,HUD,,0,0,0,,{\an7\pos(414,1822)\p1\1c&HF2B82E&\1a&00&}m 0 0 l 18 0 l 18 18 l 0 18{\p0}
Dialogue: 1,0:00:00.00,0:01:45.00,Legend,,0,0,0,,{\an7\pos(444,1818)\fs30\1c&HF2B82E&}ibm_kingston
Dialogue: 1,0:00:00.00,0:00:01.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:01.00,0:00:02.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:02.00,0:00:03.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:03.00,0:00:04.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:04.00,0:00:05.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:05.00,0:00:06.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:06.00,0:00:07.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:07.00,0:00:08.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:08.00,0:00:09.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:09.00,0:00:10.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:10.00,0:00:11.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:11.00,0:00:12.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:12.00,0:00:13.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:13.00,0:00:14.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:14.00,0:00:15.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:15.00,0:00:16.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:16.00,0:00:17.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:17.00,0:00:18.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:18.00,0:00:19.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:19.00,0:00:20.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:20.00,0:00:21.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:21.00,0:00:22.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:22.00,0:00:23.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:23.00,0:00:24.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:24.00,0:00:25.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:25.00,0:00:26.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:26.00,0:00:27.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:27.00,0:00:28.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:28.00,0:00:29.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:29.00,0:00:30.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:30.00,0:00:31.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:31.00,0:00:32.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:32.00,0:00:33.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:33.00,0:00:34.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:34.00,0:00:35.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs34\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · Markov ghost 0.4308 / 0.5248 · uniform 1/32 = 0.03125
Dialogue: 1,0:00:35.00,0:01:10.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}06 · XY4 + Pauli Twirling + RO
Dialogue: 1,0:00:35.00,0:01:10.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs40\1c&H5CC7FF&}5 QPE peaks [0, 6, 13, 19, 26] · z = 6.33 / 18.74
Dialogue: 1,0:00:35.00,0:00:36.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:36.00,0:00:37.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:37.00,0:00:38.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2098 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:38.00,0:00:39.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1695 | kingston 0.2099 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:39.00,0:00:40.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1697 | kingston 0.2102 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:40.00,0:00:41.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1699 | kingston 0.2107 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:41.00,0:00:42.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1701 | kingston 0.2113 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:42.00,0:00:43.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1705 | kingston 0.2121 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:43.00,0:00:44.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1708 | kingston 0.2130 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:44.00,0:00:45.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1713 | kingston 0.2140 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:45.00,0:00:46.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1718 | kingston 0.2152 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:46.00,0:00:47.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1723 | kingston 0.2165 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:47.00,0:00:48.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1729 | kingston 0.2178 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:48.00,0:00:49.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1736 | kingston 0.2193 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:49.00,0:00:50.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1742 | kingston 0.2209 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:50.00,0:00:51.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1749 | kingston 0.2225 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:51.00,0:00:52.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1756 | kingston 0.2242 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:52.00,0:00:53.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1764 | kingston 0.2260 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:53.00,0:00:54.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1772 | kingston 0.2278 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:54.00,0:00:55.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1780 | kingston 0.2296 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:55.00,0:00:56.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1788 | kingston 0.2315 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:56.00,0:00:57.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1796 | kingston 0.2334 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:57.00,0:00:58.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1804 | kingston 0.2353 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:58.00,0:00:59.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1812 | kingston 0.2373 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:00:59.00,0:01:00.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1821 | kingston 0.2392 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:00.00,0:01:01.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1829 | kingston 0.2411 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:01.00,0:01:02.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1837 | kingston 0.2430 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:02.00,0:01:03.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1845 | kingston 0.2449 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:03.00,0:01:04.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1853 | kingston 0.2467 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:04.00,0:01:05.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1861 | kingston 0.2485 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:05.00,0:01:06.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1868 | kingston 0.2502 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:06.00,0:01:07.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1875 | kingston 0.2519 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:07.00,0:01:08.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1882 | kingston 0.2535 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:08.00,0:01:09.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1888 | kingston 0.2550 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:09.00,0:01:10.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1895 | kingston 0.2564 · H_089_nm_sim_closer_to_088 = False
Dialogue: 1,0:01:10.00,0:01:45.00,HUD,,0,0,0,,{\an7\pos(192,130)\fs48}The Open Horizon
Dialogue: 1,0:01:10.00,0:01:45.00,HUD,,0,0,0,,{\an7\pos(192,215)\fs42\1c&HF2B82E&}riemann-nuclear-synthesis · 2026
Dialogue: 1,0:01:10.00,0:01:11.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:11.00,0:01:12.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:12.00,0:01:13.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:13.00,0:01:14.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:14.00,0:01:15.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:15.00,0:01:16.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:16.00,0:01:17.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:17.00,0:01:18.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:18.00,0:01:19.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:19.00,0:01:20.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:20.00,0:01:21.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:21.00,0:01:22.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:22.00,0:01:23.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:23.00,0:01:24.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:24.00,0:01:25.00,Counter,,0,0,0,,{\an7\pos(192,1730)\fs38\1c&HF5EEE8&}exact5 (RO): fez 0.1926 | kingston 0.2638 · gap to Markov stays open (H_089 = False)
Dialogue: 1,0:01:25.00,0:01:45.00,Counter,,0,0,0,,{\an7\pos(192,1700)\fs36\1c&HF5EEE8&}EXP 063 dc1f7ids2omc738ahl0g · EXP 067 dc1kabqnj2vs73dffch0
Dialogue: 1,0:01:25.00,0:01:45.00,Counter,,0,0,0,,{\an7\pos(192,1755)\fs36\1c&HF5EEE8&}EXP 089 jobs fez dcgek9oo52fc7383s6j0 / kingston dcgfq6o51mas73dhfdjg
Dialogue: 1,0:01:25.00,0:01:45.00,Counter,,0,0,0,,{\an7\pos(192,1810)\fs36\1c&HC8B49C&}prereg SHA-256: EXP 088 031ade29… · EXP 089 ee399876…
Dialogue: 4,0:00:00.00,0:00:02.20,Bridge,,0,0,0,,{\an8\pos(1920,310)\fad(0,600)}Beyond the spectrum: memory at the horizon
Dialogue: 3,0:00:00.00,0:00:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:45 / 09:30
Dialogue: 3,0:00:01.00,0:00:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:46 / 09:30
Dialogue: 3,0:00:02.00,0:00:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:47 / 09:30
Dialogue: 3,0:00:03.00,0:00:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:48 / 09:30
Dialogue: 3,0:00:04.00,0:00:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:49 / 09:30
Dialogue: 3,0:00:05.00,0:00:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:50 / 09:30
Dialogue: 3,0:00:06.00,0:00:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:51 / 09:30
Dialogue: 3,0:00:07.00,0:00:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:52 / 09:30
Dialogue: 3,0:00:08.00,0:00:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:53 / 09:30
Dialogue: 3,0:00:09.00,0:00:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:54 / 09:30
Dialogue: 3,0:00:10.00,0:00:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:55 / 09:30
Dialogue: 3,0:00:11.00,0:00:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:56 / 09:30
Dialogue: 3,0:00:12.00,0:00:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:57 / 09:30
Dialogue: 3,0:00:13.00,0:00:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:58 / 09:30
Dialogue: 3,0:00:14.00,0:00:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}07:59 / 09:30
Dialogue: 3,0:00:15.00,0:00:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:00 / 09:30
Dialogue: 3,0:00:16.00,0:00:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:01 / 09:30
Dialogue: 3,0:00:17.00,0:00:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:02 / 09:30
Dialogue: 3,0:00:18.00,0:00:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:03 / 09:30
Dialogue: 3,0:00:19.00,0:00:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:04 / 09:30
Dialogue: 3,0:00:20.00,0:00:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:05 / 09:30
Dialogue: 3,0:00:21.00,0:00:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:06 / 09:30
Dialogue: 3,0:00:22.00,0:00:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:07 / 09:30
Dialogue: 3,0:00:23.00,0:00:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:08 / 09:30
Dialogue: 3,0:00:24.00,0:00:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:09 / 09:30
Dialogue: 3,0:00:25.00,0:00:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:10 / 09:30
Dialogue: 3,0:00:26.00,0:00:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:11 / 09:30
Dialogue: 3,0:00:27.00,0:00:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:12 / 09:30
Dialogue: 3,0:00:28.00,0:00:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:13 / 09:30
Dialogue: 3,0:00:29.00,0:00:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:14 / 09:30
Dialogue: 3,0:00:30.00,0:00:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:15 / 09:30
Dialogue: 3,0:00:31.00,0:00:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:16 / 09:30
Dialogue: 3,0:00:32.00,0:00:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:17 / 09:30
Dialogue: 3,0:00:33.00,0:00:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:18 / 09:30
Dialogue: 3,0:00:34.00,0:00:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:19 / 09:30
Dialogue: 3,0:00:35.00,0:00:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:20 / 09:30
Dialogue: 3,0:00:36.00,0:00:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:21 / 09:30
Dialogue: 3,0:00:37.00,0:00:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:22 / 09:30
Dialogue: 3,0:00:38.00,0:00:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:23 / 09:30
Dialogue: 3,0:00:39.00,0:00:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:24 / 09:30
Dialogue: 3,0:00:40.00,0:00:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:25 / 09:30
Dialogue: 3,0:00:41.00,0:00:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:26 / 09:30
Dialogue: 3,0:00:42.00,0:00:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:27 / 09:30
Dialogue: 3,0:00:43.00,0:00:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:28 / 09:30
Dialogue: 3,0:00:44.00,0:00:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:29 / 09:30
Dialogue: 3,0:00:45.00,0:00:46.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:30 / 09:30
Dialogue: 3,0:00:46.00,0:00:47.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:31 / 09:30
Dialogue: 3,0:00:47.00,0:00:48.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:32 / 09:30
Dialogue: 3,0:00:48.00,0:00:49.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:33 / 09:30
Dialogue: 3,0:00:49.00,0:00:50.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:34 / 09:30
Dialogue: 3,0:00:50.00,0:00:51.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:35 / 09:30
Dialogue: 3,0:00:51.00,0:00:52.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:36 / 09:30
Dialogue: 3,0:00:52.00,0:00:53.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:37 / 09:30
Dialogue: 3,0:00:53.00,0:00:54.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:38 / 09:30
Dialogue: 3,0:00:54.00,0:00:55.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:39 / 09:30
Dialogue: 3,0:00:55.00,0:00:56.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:40 / 09:30
Dialogue: 3,0:00:56.00,0:00:57.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:41 / 09:30
Dialogue: 3,0:00:57.00,0:00:58.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:42 / 09:30
Dialogue: 3,0:00:58.00,0:00:59.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:43 / 09:30
Dialogue: 3,0:00:59.00,0:01:00.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:44 / 09:30
Dialogue: 3,0:01:00.00,0:01:01.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:45 / 09:30
Dialogue: 3,0:01:01.00,0:01:02.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:46 / 09:30
Dialogue: 3,0:01:02.00,0:01:03.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:47 / 09:30
Dialogue: 3,0:01:03.00,0:01:04.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:48 / 09:30
Dialogue: 3,0:01:04.00,0:01:05.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:49 / 09:30
Dialogue: 3,0:01:05.00,0:01:06.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:50 / 09:30
Dialogue: 3,0:01:06.00,0:01:07.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:51 / 09:30
Dialogue: 3,0:01:07.00,0:01:08.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:52 / 09:30
Dialogue: 3,0:01:08.00,0:01:09.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:53 / 09:30
Dialogue: 3,0:01:09.00,0:01:10.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:54 / 09:30
Dialogue: 3,0:01:10.00,0:01:11.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:55 / 09:30
Dialogue: 3,0:01:11.00,0:01:12.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:56 / 09:30
Dialogue: 3,0:01:12.00,0:01:13.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:57 / 09:30
Dialogue: 3,0:01:13.00,0:01:14.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:58 / 09:30
Dialogue: 3,0:01:14.00,0:01:15.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}08:59 / 09:30
Dialogue: 3,0:01:15.00,0:01:16.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:00 / 09:30
Dialogue: 3,0:01:16.00,0:01:17.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:01 / 09:30
Dialogue: 3,0:01:17.00,0:01:18.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:02 / 09:30
Dialogue: 3,0:01:18.00,0:01:19.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:03 / 09:30
Dialogue: 3,0:01:19.00,0:01:20.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:04 / 09:30
Dialogue: 3,0:01:20.00,0:01:21.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:05 / 09:30
Dialogue: 3,0:01:21.00,0:01:22.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:06 / 09:30
Dialogue: 3,0:01:22.00,0:01:23.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:07 / 09:30
Dialogue: 3,0:01:23.00,0:01:24.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:08 / 09:30
Dialogue: 3,0:01:24.00,0:01:25.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:09 / 09:30
Dialogue: 3,0:01:25.00,0:01:26.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:10 / 09:30
Dialogue: 3,0:01:26.00,0:01:27.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:11 / 09:30
Dialogue: 3,0:01:27.00,0:01:28.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:12 / 09:30
Dialogue: 3,0:01:28.00,0:01:29.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:13 / 09:30
Dialogue: 3,0:01:29.00,0:01:30.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:14 / 09:30
Dialogue: 3,0:01:30.00,0:01:31.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:15 / 09:30
Dialogue: 3,0:01:31.00,0:01:32.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:16 / 09:30
Dialogue: 3,0:01:32.00,0:01:33.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:17 / 09:30
Dialogue: 3,0:01:33.00,0:01:34.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:18 / 09:30
Dialogue: 3,0:01:34.00,0:01:35.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:19 / 09:30
Dialogue: 3,0:01:35.00,0:01:36.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:20 / 09:30
Dialogue: 3,0:01:36.00,0:01:37.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:21 / 09:30
Dialogue: 3,0:01:37.00,0:01:38.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:22 / 09:30
Dialogue: 3,0:01:38.00,0:01:39.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:23 / 09:30
Dialogue: 3,0:01:39.00,0:01:40.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:24 / 09:30
Dialogue: 3,0:01:40.00,0:01:41.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:25 / 09:30
Dialogue: 3,0:01:41.00,0:01:42.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:26 / 09:30
Dialogue: 3,0:01:42.00,0:01:43.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:27 / 09:30
Dialogue: 3,0:01:43.00,0:01:44.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:28 / 09:30
Dialogue: 3,0:01:44.00,0:01:45.00,TC,,0,0,0,,{\an9\pos(3648,130)\fs36\1c&HC8B49C&}09:29 / 09:30
Dialogue: 2,0:00:00.00,0:00:35.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}06 · Physical Frontier (N = 31)\NEXP 088 / 089 on 337 CZ (depth 942 / 944). Uniform 1/32 = 0.03125;\NMarkovian ghost line 0.431 / 0.525 [RO]; fez baseline 0.169, z = 2.30.
Dialogue: 2,0:00:35.00,0:01:10.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}06 · XY4 + Pauli Twirling + RO\NPeak bins [0, 6, 13, 19, 26] lift to 0.193 / 0.264 (z = 6.33 / 18.74) — above 1/32,\Nyet still far from the Markovian prediction (H_089_nm_sim_closer_to_088 = False).
Dialogue: 2,0:01:10.00,0:01:45.00,Sub,,0,0,0,,{\an2\pos(1920,2030)\fs44}The Open Horizon\NThe bridge between the finite fiber and the global adelic continuum remains open.

```

---

## overlays_acts1_2_en.srt — SRT captions Acts 1-2

```srt
1
00:00:00,500 --> 00:00:10,000
The Finite Fiber — Every zeta zero sits on Re(s) = 1/2.
Zeta23: more than 2/3 simple, more than 5/6 distinct.

2
00:00:22,000 --> 00:00:54,000
01 · The Multiplicity Barrier
Over F_q[T] smooth polynomials differentiate; over the integers Z, discrete differences shatter smoothness.

3
00:00:55,000 --> 00:01:13,000
MasterKernel.lean · 122 counterexamples exposed at c = 2.

4
00:01:14,000 --> 00:01:34,500
Lean-4 Corpus · Zero-sorry Transition:
340 files · 4,876 theorems · 0 sorry · 0 custom axioms · 298/298 Prop fields.

5
00:01:35,500 --> 00:01:50,200
02 · Adelic Continuous Bridge
AddCircle 1 sampled on Z/qZ (q = 5, 7, 11, 13) — discrete Fourier chords approach the continuous circle.

6
00:01:50,700 --> 00:02:07,600
02 · Quadratic Gauss Phases
D_1 · F_13 in Z[ζ_13]: normalized Gauss-sum helices unfold in 3D with |G_k(13)| = 1.

7
00:02:08,000 --> 00:02:59,500
02 · Finite Torus vs. L²
finite_prime_torus_does_not_saturate_L2: fast pulsing fourierLp modes beyond q = 13.

```

---

## overlays_acts3_6_verified_en.srt — SRT captions Acts 3-6 (verified)

```srt
1
00:00:00,000 --> 00:00:18,000
03 · The Master Operator
W_q = Π_G · D_1 · F_q (EXP 073). First U = D_1 F_q acts unitarily: every mode has σ_i = 1.

2
00:00:18,000 --> 00:00:55,000
03 · The Rank-2 Collapse
q = 5 → 7 → 11 → 13. Averaging over all q−1 Galois scalings leaves exactly rank 2:
σ = [1, 1, 0, …, 0], rest < 10^-15.

3
00:00:55,000 --> 00:01:20,000
03 · Finite Scope
W_q W_q† = Π_G holds inside C^q for the tested q. This is a finite-space identity — not a proof of the global Riemann Hypothesis.

4
00:01:20,000 --> 00:01:55,000
04 · Quantum Random Walk
On q = 5, the depth L = ⌊√5⌋ = 2 resonance holds 42.72 % vs. 25 % uniform noise (EXP 060, statevector).

5
00:01:55,000 --> 00:02:20,000
04 · ibm_fez Hardware
ibm_fez confirms the peak: EXP 063 gives P_{L=2}(q_0=0) = 98.08 %; EXP 067 sees Δθ between 0.07 and 0.38 %.

6
00:02:20,000 --> 00:02:55,000
04 · Dual-QPU Galois Separation
At q = 31, the k=0 orbit (gold) is invariant and k=2 (violet) orthogonal:
separation drops from 0.6028 → 0.4865 on fez and 0.7103 → 0.6080 on kingston.

7
00:02:55,000 --> 00:03:30,000
05 · Artin–Schreier
|S(x³ + ax)| ≤ 2√q (EXP 064, Deligne bound). Pairing x with −x returns every path to the real axis inside the Deligne circle.

8
00:03:30,000 --> 00:04:05,000
05 · Wigner Semicircle
EXP 066 up to q = 1009: m₂ = 1/4, m₄ = 1/8, m₆ = 5/64, with μ₃ ramification at q ≡ 1 (mod 3).
H-WST-1..3 confirmed; H-WST-4 refuted (max D_KS = 0.0517).

9
00:04:05,000 --> 00:04:45,000
05 · GUE Level Spacing
EXP 068–071: P(s < 0.2) = 0.00 and C = 1.491 against the 1-parameter curve. The high-genus limit g → ∞ remains the boundary.

10
00:04:45,000 --> 00:05:20,000
06 · Physical Frontier (N = 31)
EXP 088 / 089 on 337 CZ (depth 942 / 944). Uniform 1/32 = 0.03125; Markovian ghost line 0.431 / 0.525 [RO]; fez baseline 0.169, z = 2.30.

11
00:05:20,000 --> 00:05:55,000
06 · XY4 + Pauli Twirling + RO
Peak bins [0, 6, 13, 19, 26] lift to 0.193 / 0.264 (z = 6.33 / 18.74) — above 1/32, yet still far from the Markovian prediction (H_089_nm_sim_closer_to_088 = False).

12
00:05:55,000 --> 00:06:30,000
The Open Horizon
The bridge between the finite fiber and the global adelic continuum remains open.

```

---

## the_finite_fiber_9m30s_master_en.srt — SRT full master v2

```srt
1
00:00:00,500 --> 00:00:10,000
The Finite Fiber — Every zeta zero sits on Re(s) = 1/2.
Zeta23: more than 2/3 simple, more than 5/6 distinct.

2
00:00:22,000 --> 00:00:54,000
01 · The Multiplicity Barrier
Over F_q[T] smooth polynomials differentiate; over the integers Z,
discrete differences shatter smoothness.

3
00:00:55,000 --> 00:01:13,000
MasterKernel.lean · 122 counterexamples exposed at c = 2.

4
00:01:14,000 --> 00:01:34,500
Lean-4 Corpus · Zero-sorry Transition:
340 files · 4,876 theorems · 0 sorry · 0 custom axioms · 298/298 Prop fields.

5
00:01:35,500 --> 00:01:50,200
02 · Adelic Continuous Bridge
AddCircle 1 sampled on Z/qZ (q = 5, 7, 11, 13) — discrete Fourier chords approach the
continuous circle.

6
00:01:50,700 --> 00:02:07,600
02 · Quadratic Gauss Phases
D_1 · F_13 in Z[ζ_13]: normalized Gauss-sum helices unfold in 3D with |G_k(13)| = 1.

7
00:02:08,000 --> 00:02:59,500
02 · Finite Torus vs. L²
finite_prime_torus_does_not_saturate_L2: fast pulsing fourierLp modes beyond q = 13.

8
00:03:00,000 --> 00:03:18,000
03 · The Master Operator
W_q = Π_G · D_1 · F_q (EXP 073). First U = D_1 F_q acts unitarily: every mode has σ_i = 1.

9
00:03:18,000 --> 00:03:55,000
03 · The Rank-2 Collapse
q = 5 → 7 → 11 → 13. Averaging over all q−1 Galois scalings leaves exactly rank 2:
σ = [1, 1, 0, …, 0], rest < 10^-15.

10
00:03:55,000 --> 00:04:20,000
03 · Finite Scope
W_q W_q† = Π_G holds inside C^q for the tested q. This is a finite-space identity — not a
proof of the global Riemann Hypothesis.

11
00:04:20,000 --> 00:04:55,000
04 · Quantum Random Walk
On q = 5, the depth L = ⌊√5⌋ = 2 resonance holds 42.72 % vs. 25 % uniform noise (EXP 060,
statevector).

12
00:04:55,000 --> 00:05:20,000
04 · ibm_fez Hardware
ibm_fez confirms the peak: EXP 063 gives P_{L=2}(q_0=0) = 98.08 %;
EXP 067 sees Δθ between 0.07 and 0.38 %.

13
00:05:20,000 --> 00:05:55,000
04 · Dual-QPU Galois Separation
At q = 31, the k=0 orbit (gold) is invariant and k=2 (violet) orthogonal:
separation drops from 0.6028 → 0.4865 on fez and 0.7103 → 0.6080 on kingston.

14
00:05:55,000 --> 00:06:30,000
05 · Artin–Schreier
|S(x³ + ax)| ≤ 2√q (EXP 064, Deligne bound). Pairing x with −x returns every path to the
real axis inside the Deligne circle.

15
00:06:30,000 --> 00:07:05,000
05 · Wigner Semicircle
EXP 066 up to q = 1009: m₂ = 1/4, m₄ = 1/8, m₆ = 5/64, with μ₃ ramification at q ≡ 1 (mod
3).
H-WST-1..3 confirmed; H-WST-4 refuted (max D_KS = 0.0517).

16
00:07:05,000 --> 00:07:45,000
05 · GUE Level Spacing
EXP 068–071: P(s < 0.2) = 0.00 and C = 1.491 against the 1-parameter curve.
The high-genus limit g → ∞ remains the boundary.

17
00:07:45,000 --> 00:08:20,000
06 · Physical Frontier (N = 31)
EXP 088 / 089 on 337 CZ (depth 942 / 944). Uniform 1/32 = 0.03125;
Markovian ghost line 0.431 / 0.525 [RO]; fez baseline 0.169, z = 2.30.

18
00:08:20,000 --> 00:08:55,000
06 · XY4 + Pauli Twirling + RO
Peak bins [0, 6, 13, 19, 26] lift to 0.193 / 0.264 (z = 6.33 / 18.74) — above 1/32,
yet still far from the Markovian prediction (H_089_nm_sim_closer_to_088 = False).

19
00:08:55,000 --> 00:09:30,000
The Open Horizon
The bridge between the finite fiber and the global adelic continuum remains open.

```
