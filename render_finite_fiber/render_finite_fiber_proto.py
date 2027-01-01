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
from pathlib import Path
import hashlib
from functools import lru_cache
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


try:
    from .exp089_counts import decode_counts, load_archived_counts, MARKOV_RAW, MARKOV_RO
except ImportError:  # standalone script entry point
    from exp089_counts import decode_counts, load_archived_counts, MARKOV_RAW, MARKOV_RO


def _counts_to_32bins(counts_dict: dict) -> np.ndarray:
    counts = np.asarray(decode_counts(counts_dict, 5), dtype=np.float64)
    return counts / counts.sum()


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
    """Real raw bins and separately labelled illustrative model bins."""
    d = dict(EXP089_DEFAULTS[backend_key])
    raw = load_archived_counts(backend_key, json_path)
    for suffix in ("base", "mit"):
        counts = np.asarray(raw[f"counts_{suffix}"], dtype=np.float64)
        d[f"bins_{suffix}"] = counts / counts.sum()
        d[f"raw_{suffix}_exact5"] = raw[f"raw_{suffix}_exact5"]
        for label in ("inv", "ortho"):
            d[f"galois_{label}_{suffix}"] = raw[f"galois_{label}_{suffix}"]
    d.update({"source": raw["source"], "input_sha256": raw["input_sha256"],
              "markov_exact5": MARKOV_RAW[backend_key],
              "markov_ro_exact5": MARKOV_RO[backend_key],
              "markov_source": "illustrative per-bin distribution constrained to raw model exact-five mass"})
    seed_base = 101 if backend_key == "fez" else 202
    d["bins_markov"] = _synthetic_32bins_from_exact5(d["markov_exact5"], seed_base + 2)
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
        alpha_quad = _smoothstep(0.140, 0.215, t)
        unfold = _smoothstep(0.145, 0.255, t)
        x = np.arange(q, dtype=np.float64)
        inv_sqrt_q = 1.0 / math.sqrt(q)
        scale_xy = 0.95
        z_levels = unfold * (np.linspace(-1.0, 1.0, q + 1, dtype=np.float32) * 1.45)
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
            cap = _circle_segs(scale_xy, 96, "xy", (1.00, 0.78, 0.36), 0.78 * unfold * w_helix, 0.008, z_offset=1.45 * unfold)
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


@lru_cache(maxsize=8)
def _act3_modes(q: int):
    """Fixed projector-adapted left basis avoids arbitrary SVD swaps/phases.

    For prime q, P projects onto delta_0 and the uniform nonzero orbit.
    M(alpha) = ((1-alpha)I+alpha P) U, U unitary, so its singular
    values are 1,1 and 1-alpha. Helmert contrasts span the complement.
    """
    if q < 2:
        raise ValueError("q >= 2 required")
    basis = np.zeros((q, q), dtype=np.float64)
    basis[0, 0] = 1.0
    basis[1:, 1] = 1.0 / math.sqrt(q - 1)
    for k in range(2, q):
        basis[1:k, k] = 1.0 / math.sqrt(k * (k - 1))
        basis[k, k] = -(k - 1) / math.sqrt(k * (k - 1))
    basis.setflags(write=False)
    return basis


@lru_cache(maxsize=8)
def _act3_curves(q: int):
    theta = np.linspace(0.0, 2.0 * np.pi, 240, dtype=np.float64)
    modes = np.exp(1j * np.outer(theta, np.arange(1, q + 1))) @ _act3_modes(q)
    theta.setflags(write=False)
    modes.setflags(write=False)
    return theta, modes


def build_act3_geometry(q: int, alpha: float) -> np.ndarray:
    """
    Act 3: Master operator W_q = Pi_G * D_1 * F_q and rank-2 collapse.
    Helices use n_curve = 256 points via Catmull-Rom interpolation (Turn-11 spec).
    HDR budget: core invariants (modes 0, 1) 2.4-3.8, fluctuations 0.3-0.8.
    """
    if not 0 <= alpha <= 1:
        raise ValueError("alpha must be in [0,1]")
    th_ctrl, curves = _act3_curves(q)
    n_curve = 512

    segments = []
    for mode_idx in range(q):
        sigma = 1.0 if mode_idx < 2 else 1.0 - alpha
        if sigma < 1e-4:
            continue
        val_ctrl = curves[:, mode_idx]
        ang_off = 2.0 * np.pi * mode_idx / q
        ca, sa = math.cos(ang_off), math.sin(ang_off)
        r_sc = 0.95 * sigma
        x_ctrl = r_sc * val_ctrl.real * ca - r_sc * val_ctrl.imag * sa
        y_ctrl = r_sc * val_ctrl.real * sa + r_sc * val_ctrl.imag * ca
        z_ctrl = (th_ctrl / np.pi - 1.0) * (1.15 * sigma)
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
      q=5 until the 0.55–0.67 fade: QuQuint walk (peak at L=2 -> 42.72% vs 25% noise)
      q=31 from the 0.59–0.71 fade: dual-QPU Galois separation (ibm_fez left, ibm_kingston right)
    Includes a subtle reference plane at y = -0.8 (HDR energy 0.055).
    """
    segments = []

    w_q5 = max(0.0, 1.0 - max(0.0, (t - 0.55) / 0.12))
    w_q31 = min(1.0, max(0.0, (t - 0.59) / 0.12))

    if w_q5 > 0.01 or w_q31 > 0.01:
        ref_col = (0.30, 0.45, 0.65)
        segments.append(_ref_plane_segs(-2.35, 2.35, -2.35, 2.35, 11, 11, -0.8, ref_col, 0.055, 0.005))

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
                    h = inv_h * 1.75
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (1.00, 0.78, 0.36), 2.80 * w_q31, 0.028)
                elif k == 2:
                    h = ort_h * 1.75
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (0.38, 0.22, 0.92), 1.60 * w_q31, 0.022)
                else:
                    h = (0.12 + 0.08 * math.cos(k * 1.7 + side_idx)) * (1.0 - 0.2 * mit_s)
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (0.14, 0.55, 0.78), 0.55 * w_q31, 0.009)

    return np.vstack(segments) if segments else np.zeros((0, 11), dtype=np.float32)


@lru_cache(maxsize=8)
def _act5_partial_sums(q: int):
    x = np.arange(q, dtype=np.int64)
    a = np.arange(q, dtype=np.int64)
    phases = ((x ** 3)[None, :] + a[:, None] * x[None, :]) % q
    steps = np.exp(2j * np.pi * phases / q)
    path = np.concatenate([np.zeros((q, 1), dtype=np.complex128), np.cumsum(steps, axis=1)], axis=1)
    path /= 2.0 * math.sqrt(q)
    path.setflags(write=False)
    return path


def build_act5_geometry(q: int, progress: float, t: float = 0.0) -> np.ndarray:
    """
    Act 5: Artin-Schreier sums S(x^3 + a*x) inside the Deligne cylinder |S| <= 2*sqrt(q) (q = 53).
    Starts as a compact layered circle (t <= 0.42), then smoothly unfolds vertically along the
    parameter axis a = 0..q-1 (z in [-1.55, +1.55]) so looking edge-on reveals every winding slice
    clearly separated inside the Deligne tube — visually echoing Harrison Wolf's "Into the Eye"
    (youtu.be/oj-dlj8Lj3c), where the third axis unfolds planar exponential sums into 3D stacks.
    Deligne rings/cage = theory layer, Artin-Schreier paths = fluctuations, a=43 peak + real-axis
    endpoint spine = core invariants.
    """
    a_arr = np.arange(q, dtype=np.int64)
    max_step = max(1, int(progress * q))

    # Smooth vertical stretch: 0.55 during frontal intro -> 3.10 full cylinder by t = 0.90
    stretch = _smootherstep(0.42, 0.90, t)
    z_half = 0.275 + 1.275 * stretch  # 0.275 -> 1.55 (total height 0.55 -> 3.10)

    segments = []
    # Main central Deligne bound circle (a ~ 26)
    segments.append(_circle_segs(1.0, 180, "xy", (0.85, 0.92, 1.00), 0.78, 0.008, z_offset=0.0))

    # Deligne cylinder rings & subtle cage rails emerge as the vertical axis stretches
    if stretch > 0.04:
        ring_e = 0.42 * stretch
        for a_tick in (0, 13, 26, 39, 52):
            if a_tick == 26:
                continue
            zt = ((a_tick / max(1, q - 1)) - 0.5) * (2.0 * z_half)
            is_end = a_tick in (0, 52)
            col_r = (0.36, 0.80, 0.96) if is_end else (0.58, 0.78, 0.92)
            segments.append(_circle_segs(1.0, 128, "xy", col_r, ring_e * (1.25 if is_end else 0.72),
                                         0.006 if is_end else 0.004, z_offset=zt))

        # 4 subtle vertical cage rails at (+-2*sqrt(q), 0) and (0, +-2*sqrt(q))
        rail_pts0 = np.array([[1.0, 0.0, -z_half], [-1.0, 0.0, -z_half],
                              [0.0, 1.0, -z_half], [0.0, -1.0, -z_half]], dtype=np.float32)
        rail_pts1 = rail_pts0.copy()
        rail_pts1[:, 2] = z_half
        segments.append(_pack_segs(rail_pts0, rail_pts1, (0.32, 0.58, 0.78), 0.22 * stretch, 0.0038))

        # Central vertical axis (0, 0, z) with tick marks at a = 0, 13, 26, 39, 52
        segments.append(_pack_segs([[0.0, 0.0, -z_half]], [[0.0, 0.0, z_half]],
                                   (0.70, 0.84, 0.95), 0.45 * stretch, 0.0045))
        for a_tick in range(0, q, 5):
            zt = ((a_tick / max(1, q - 1)) - 0.5) * (2.0 * z_half)
            tw = 0.065 if a_tick % 10 == 0 else 0.035
            segments.append(_pack_segs([[-tw, 0.0, zt]], [[tw, 0.0, zt]],
                                       (0.78, 0.88, 0.98), 0.50 * stretch, 0.004))

    path = _act5_partial_sums(q)

    u_arr = a_arr / max(1, q - 1)
    cols = np.column_stack([
        0.18 + 0.80 * (u_arr ** 2),
        0.72 * (1.0 - 0.3 * u_arr) + 0.15 * u_arr,
        0.95 * (1.0 - u_arr) + 0.35 * u_arr,
    ]).astype(np.float32)
    z_layers = ((u_arr - 0.5) * (2.0 * z_half)).astype(np.float32)

    p0 = path[:, :max_step]
    p1 = path[:, 1:max_step + 1]
    z_b = np.broadcast_to(z_layers[:, None], p0.shape)
    p0_xyz = np.stack([p0.real, p0.imag, z_b], axis=-1).reshape(-1, 3)
    p1_xyz = np.stack([p1.real, p1.imag, z_b], axis=-1).reshape(-1, 3)
    col_flat = np.repeat(cols, max_step, axis=0)
    e_flat = np.full((q, max_step), 0.25 + 0.14 * stretch, dtype=np.float32)
    e_flat[:, -1] = 0.78
    segments.append(_pack_segs(p0_xyz, p1_xyz, col_flat, e_flat.ravel(), 0.0058))

    # Highlight endpoints (x <-> -x pairing pins every S(x^3+ax) onto the real axis Im S = 0)
    if max_step >= 2:
        ep = path[:, max_step]
        ep_xyz = np.column_stack([ep.real.astype(np.float32),
                                  ep.imag.astype(np.float32),
                                  z_layers])
        if max_step == q:
            # Subtle connected real-axis spine so the stacked spirals stay readable
            segments.append(_pack_segs(ep_xyz[:-1], ep_xyz[1:],
                                       (1.00, 0.80, 0.36), 0.22 + 0.14 * stretch, 0.0036))
        segments.append(_node_cross_segs(ep_xyz, 0.022 + 0.006 * stretch,
                                         (1.00, 0.82, 0.38), 1.05 + 0.40 * stretch, 0.006))

    # Highlight the maximal q=53 path (a = 43, |S|/(2*sqrt(53)) = 0.9419) in luminous gold
    ratios = np.abs(path[:, -1])
    a_peak = int(np.argmax(ratios))
    pk_pts = np.column_stack([
        path[a_peak, :max_step + 1].real.astype(np.float32),
        path[a_peak, :max_step + 1].imag.astype(np.float32),
        np.full(max_step + 1, z_layers[a_peak], dtype=np.float32),
    ])
    segments.append(_pack_segs(pk_pts[:-1], pk_pts[1:],
                               (1.00, 0.78, 0.32), 1.55 + 0.85 * stretch, 0.011))
    segments.append(_node_cross_segs(pk_pts[-1:], 0.050,
                                     (1.00, 0.88, 0.50), 2.8, 0.014))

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
        (0.000, (-3.00, 0.55, 5.40), (-0.80, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.100, (-0.40, 0.50, 5.50), (-0.30, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.130, (0.00, 0.50, 5.20), (0.00, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.170, (0.00, 0.50, 5.20), (0.00, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.232, (1.30, 0.55, 6.00), (0.60, 0.0, 0.0), 42.0, (0, 1, 0)),
        (0.300, (0.35, 0.65, 5.80), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.340, (0.35, 0.65, 5.80), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.380, (0.35, 0.65, 5.80), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.470, (-0.25, 0.72, 5.70), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.579, (0.35, 0.65, 5.80), (0.00, -0.05, 0.0), 42.0, (0, 1, 0)),
        (0.630, _orbit_eye(5.80, 78.0, -12.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.680, _orbit_eye(5.80, 78.0, 6.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.720, _orbit_eye(5.80, 78.0, 6.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.790, _orbit_eye(5.90, 77.0, 20.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.850, _orbit_eye(6.10, 77.0, 37.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.900, _orbit_eye(6.20, 75.0, 26.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (1.000, _orbit_eye(6.20, 74.0, 8.0), (0, 0, 0), 42.0, (0, 1, 0)),
    ],
    2: [
        # Match cut from Act 1 (push-in to ring) -> brisk Adelic Bridge -> Gauss tilt -> L^2 wave orbit
        (0.000, _orbit_eye(5.30, 74.0, 6.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.050, _orbit_eye(5.30, 74.0, 12.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.160, _orbit_eye(6.20, 74.0, 16.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.230, _orbit_eye(6.40, 68.0, 28.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.300, _orbit_eye(6.50, 66.0, 44.0), (0, 0.10, 0), 42.0, (0, 1, 0)),
        (0.380, _orbit_eye(6.90, 65.0, 62.0), (0, 0.10, 0), 42.0, (0, 1, 0)),
        (0.440, _orbit_eye(8.80, 70.0, 28.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.520, _orbit_eye(9.60, 78.0, -16.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.660, _orbit_eye(9.50, 74.0, 18.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.780, _orbit_eye(9.60, 80.0, -14.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.880, _orbit_eye(9.50, 72.0, 14.0), (0, 0.05, 0), 42.0, (0, 1, 0)),
        (0.960, _orbit_eye(9.30, 67.0, -16.0), (0, 0.03, 0), 42.0, (0, 1, 0)),
        (1.000, _orbit_eye(9.10, 64.0, -32.0), (0, 0, 0), 42.0, (0, 1, 0)),
    ],
    3: [
        (0.000, _orbit_eye(6.60, 64.0, -38.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.180, _orbit_eye(6.60, 62.0, 5.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.260, _orbit_eye(6.70, 60.0, 15.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.300, _orbit_eye(6.70, 60.0, 15.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.450, _orbit_eye(8.10, 56.0, 48.0), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.580, _orbit_eye(8.20, 52.0, 68.0), (0, 0, 0), 40.0, (0, 1, 0)),
        (0.700, _orbit_eye(8.20, 44.0, 82.0), (0, 0, 0), 39.0, (0, 1, 0)),
        (0.800, _orbit_eye(8.50, 28.0, 90.0), (0, 0, 0), 39.0, (0, 1, 0)),
        (0.880, (0.00, 0.24, 8.20), (0, 0, 0), 39.0, (0, 1, 0)),
        (0.940, (0.00, 3.00, 6.20), (0, 0, 0), 40.0, (0, 0.6, -0.5)),
        (1.000, (0.00, 6.60, 0.10), (0, -0.45, 0), 42.0, (0, 0, -1)),
    ],
    4: [
        # Match cut from Act 3 (frontal gold plane) -> top-down on the 5x5 grid.
        (0.000, (0.00, 6.60, 0.06), (0.00, -0.45, 0.0), 42.0, (0, 0, -1)),
        (0.045, (0.00, 6.60, 0.06), (0.00, -0.45, 0.0), 42.0, (0, 0, -1)),
        (0.200, (0.00, 4.60, 5.30), (0.00, -0.20, 0.0), 42.0, (0, 0, -1)),
        (0.280, (0.00, 4.30, 5.60), (0.00, -0.15, 0.0), 42.0, (0, 0, -1)),
        (0.320, (0.00, 4.30, 5.60), (0.00, -0.15, 0.0), 42.0, (0, 0, -1)),
        (0.460, (0.50, 3.90, 6.20), (0.00, 0.00, 0.0), 42.0, (0, 0, -1)),
        (0.540, (0.20, 3.40, 6.80), (0.00, 0.00, 0.0), 42.0, (0, 0, -1)),
        (0.600, (0.30, 2.80, 6.90), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.660, (0.35, 2.55, 6.90), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.710, (0.35, 2.55, 6.90), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.860, (1.40, 2.05, 6.90), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.900, (1.60, 1.95, 6.80), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (0.950, (1.20, 1.75, 6.70), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
        (1.000, (0.80, 1.45, 6.60), (0.00, 0.00, 0.0), 42.0, (0, 1, 0)),
    ],
    5: [
        (0.000, (0.00, 0.55, 3.60), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.030, (0.00, 0.55, 3.60), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.200, (0.28, 0.85, 3.40), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.350, (0.42, 1.05, 3.30), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.390, (0.42, 1.05, 3.30), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.540, (-0.35, 1.45, 3.85), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.640, (0.00, 1.75, 4.35), (0, 0, 0), 40.0, (0, 0.92, 0.35)),
        (0.760, (0.20, -4.35, 3.65), (0, 0, 0), 39.0, (0, 0.35, 0.94)),
        (0.860, (0.35, -5.65, 2.35), (0, 0, 0), 39.0, (0, 0.18, 0.98)),
        (0.930, (0.25, -6.10, 1.85), (0, 0, 0), 39.0, (0, 0.10, 0.995)),
        (1.000, (-0.15, -6.15, 1.75), (0, 0, 0), 39.0, (0, 0.10, 0.995)),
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

FOCUS_DISTS = {1: 5.80, 2: 7.80, 3: 7.60, 4: 6.90, 5: 5.40, 6: 5.40}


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


def _rgbf16_to_rgb48(raw: bytes) -> bytes:
    """Convert tonemapped 0..1 RGB to portable packed unsigned 16-bit RGB."""
    arr = np.frombuffer(raw, dtype=np.float16).astype(np.float32)
    return np.rint(np.clip(np.nan_to_num(arr, nan=0., posinf=1., neginf=0.), 0., 1.) * 65535).astype("<u2").tobytes()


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
    if width <= 0 or height <= 0 or width % 2 or height % 2 or fps <= 0 or not math.isfinite(duration_s) or duration_s <= 0:
        raise ValueError("positive even dimensions, fps and duration required")
    if round(fps * duration_s) < 1:
        raise ValueError("duration must include at least one frame")
    if dump_frame is not None and not 0 <= dump_frame <= 1:
        raise ValueError("dump frame must be in [0,1]")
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

    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.stem + ".partial" + target.suffix)
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb48le",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0",
        *vf_args,
        *vcodec,
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-movflags", "+faststart", str(temporary),
    ], stdin=subprocess.PIPE)

    print(f"Rendering Act {act} ({width}x{height} @ {fps} fps, {total_frames} frames, "
          f"{duration_s:.1f} s) -> {out_path}")

    try:
        for frame in range(total_frames):
            t = frame / max(1, total_frames - 1)
            _render_one_frame(ctx, pipeline, prog_fil, quad_vbo, act, t, width, height, duration_s,
                              fez_data, king_data)
            proc.stdin.write(_rgbf16_to_rgb48(pipeline.read_rgb_f16()))
            if (frame + 1) % (fps * 5) == 0 or frame == total_frames - 1:
                print(f"  Frame {frame + 1}/{total_frames} ({100.0 * (frame + 1) / total_frames:.1f}%)", flush=True)
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg exited with code {proc.returncode} for {out_path}")
        temporary.replace(target)
        manifest = {"act": act, "width": width, "height": height, "fps": fps,
                    "frames": total_frames, "duration": total_frames / fps,
                    "encoder": "hevc_nvenc" if use_nvenc else "libx265",
                    "sources": {name: {k: data[k] for k in ("source", "markov_source", "input_sha256") if k in data}
                                for name, data in (("fez", fez_data), ("kingston", king_data))}}
        target.with_suffix(target.suffix + ".json").write_text(json.dumps(manifest, indent=2) + "\n")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
        ctx.release()
        temporary.unlink(missing_ok=True)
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
        seg_data = build_act5_geometry(q=53, progress=min(1.0, t * 1.35), t=t)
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
    p.add_argument("--size", help="Override dimensions WxH (e.g. 640x360 for QA)")
    p.add_argument("--fps", type=int, default=None, help="Override frame rate")
    p.add_argument("--duration", type=float, default=None, help="Override duration in seconds")
    p.add_argument("--dump-frame", type=float, default=None, help="Dump a single frame at t_fraction (0..1) as PNG")
    p.add_argument("--dump-path", type=str, default=None, help="PNG path for --dump-frame")
    p.add_argument("--ass", type=str, default=None, help="Optional ASS/SRT overlay file rendered via libass after tonemapping")
    args = p.parse_args()

    w, h, fps, dur = (3840, 2160, 60, 12.0) if args.uhd else (1920, 1080, 30, 8.0)
    if args.size:
        try:
            w, h = map(int, args.size.lower().split("x"))
        except ValueError:
            p.error("--size must be WIDTHxHEIGHT")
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
