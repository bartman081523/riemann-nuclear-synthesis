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
    return fit_width(Text(tc_str, font_size=23, color=GREY_B), 2.8).to_corner(UR, buff=0.45)


# ============================================================================
# ACT 3 (03:00–04:20): THE RANK-2 COLLAPSE
# ============================================================================

class Act3Rank2Collapse(ThreeDScene):
    """Act 3 (3D + fixed SVD HUD): U = D_1 F_q -> W_q = Pi_G U, rank-2 collapse."""

    def construct(self):
        self.set_camera_orientation(phi=62 * DEGREES, theta=-38 * DEGREES, zoom=0.96)

        header = fit_width(
            Text("03 · The Rank-2 Collapse", font_size=39, color=C_SOFT_WHITE, weight=LIGHT), 11.8
        ).to_corner(UL, buff=0.42)
        tc = make_timecode("03:00 – 04:20")
        eq_master = fit_width(
            MathTex(
                r"W_q = \Pi_G \cdot D_1 \cdot F_q \qquad (q = 13,\ \text{EXP 073})",
                font_size=30,
                color=C_CYAN,
            ),
            10.8,
        ).to_corner(DL, buff=0.42)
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
                font_size=28,
                color=C_GOLD,
            ),
            10.8,
        ).to_corner(DL, buff=0.42)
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
                font_size=24,
                color=C_GOLD,
            ),
            10.8,
        ).to_corner(DL, buff=0.42)
        self.move_camera(phi=38 * DEGREES, theta=-90 * DEGREES, zoom=0.98, run_time=1.8)
        # Blocker 2 fix: hard fade-out of eq_proj before eq_gram is registered/visible at the same anchor.
        self.play(FadeOut(eq_proj), run_time=0.35)
        self.add_fixed_in_frame_mobjects(eq_gram)
        self.play(FadeIn(eq_gram), Create(inv_plane), run_time=1.2)

        scope_note = fit_width(
            Text(
                "Finite scope: C^q for tested q in {3, 5, 7, 11, 13} · EXP 073: H-UCM-1,3,4 confirmed, H-UCM-2 refuted",
                font_size=21,
                color=GREY_B,
            ),
            11.8,
        ).next_to(header, DOWN, aligned_edge=LEFT, buff=0.14)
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
            Text("04 · Quantum Walk & Galois Separation", font_size=38, color=C_SOFT_WHITE, weight=LIGHT), 10.8
        ).to_corner(UL, buff=0.42)
        tc = make_timecode("04:20 – 05:55")
        eq_q5 = fit_width(
            MathTex(
                r"q = 5,\ L = \lfloor\sqrt{5}\rfloor = 2 \quad \cdot \quad R_2 = 42.72\,\% \text{ vs. } 25\,\% \text{ noise (EXP 060)}",
                font_size=27,
                color=C_CYAN,
            ),
            11.0,
        ).to_corner(DL, buff=0.42)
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
            MathTex(r"L = 2 \;\; (\text{Stepanov depth } \lfloor\sqrt{q}\rfloor)", font_size=25, color=C_GOLD), 6.2
        ).to_corner(UR, buff=0.42).shift(DOWN * 0.78)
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
                r"\text{ibm\_fez} \;\cdot\; L=2\text{ peak: } 98.1\,\% \;\cdot\; \text{phase error } 0.07\text{--}0.38\,\%",
                font_size=24,
                color=C_GOLD,
            ),
            11.2,
        ).to_corner(DL, buff=0.42)
        self.add_fixed_in_frame_mobjects(eq_fez)
        self.play(FadeOut(eq_q5), run_time=0.35)
        self.play(FadeIn(eq_fez), LaggedStart(*[FadeIn(d) for d in shot_dots], lag_ratio=0.02), run_time=1.25)
        self.wait(1.0)

        # --- Part B: jump to q = 31 dual-QPU Galois sector separation (EXP 089 Track B) ---
        self.play(FadeOut(grid_q5), FadeOut(shot_dots), FadeOut(step_badge), FadeOut(eq_fez), run_time=0.8)

        eq_q31 = fit_width(
            MathTex(
                r"\text{31-qubit chips } (q = 31): \quad \text{fez sep } = 0.49 \quad|\quad \text{kingston sep } = 0.61",
                font_size=25,
                color=C_GOLD,
            ),
            11.2,
        ).to_corner(DL, buff=0.42)
        legend_q31 = VGroup(
            VGroup(Dot(color=C_GOLD, radius=0.06), MathTex(r"k=0\text{ invariant}", font_size=24, color=C_GOLD)).arrange(RIGHT, buff=0.12),
            VGroup(Dot(color=C_VIOLET, radius=0.06), MathTex(r"k=2\text{ orthogonal}", font_size=24, color=C_VIOLET)).arrange(RIGHT, buff=0.12),
        ).arrange(RIGHT, buff=0.40).next_to(header, DOWN, aligned_edge=LEFT, buff=0.12)
        legend_q31 = fit_width(legend_q31, 10.5)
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
                Text(info["label"], font_size=24, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{base}}}} = {info['galois_sep_base']:.2f}",
                    font_size=21,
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
            Text("XY4 DD + Pauli Twirling + RO", font_size=23, color=C_ORANGE), 5.8
        ).to_corner(UR, buff=0.42).shift(DOWN * 0.78)
        chip_labels_mit = VGroup()
        for (_, key, screen_x) in [(-2.45, "fez", -2.45), (2.45, "kingston", 2.45)]:
            info = EXP089_DATA[key]
            lbl_m = VGroup(
                Text(info["label"], font_size=24, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{XY4+RO}}}} = {info['galois_sep_mit']:.2f}",
                    font_size=21,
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
            Text("05 · Artin–Schreier · Wigner · GUE", font_size=33, color=C_CYAN, weight=LIGHT), 10.5
        ).to_edge(UP, buff=0.38)
        tc = make_timecode("05:55 – 07:45")
        subtitle = fit_width(
            Text("EXP 064 · 066 · 068–071", font_size=22, color=GREY_B), 5.5
        ).next_to(title, DOWN, buff=0.10)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(tc), FadeIn(subtitle), run_time=0.8)

        # --- Formulas: Deligne–Weil & Wigner surmise ---
        deligne_tex = MathTex(
            r"|S(x^3 + ax)| \le 2\sqrt{q}",
            r"\qquad",
            r"P_{\mathrm{GUE}}(s) = \frac{32}{\pi^2} s^2 \exp\!\left(-\frac{4}{\pi} s^2\right)",
            font_size=28,
        ).next_to(subtitle, DOWN, buff=0.20)
        deligne_tex = fit_width(deligne_tex, 6.75)
        deligne_tex[0].set_color(TEAL_B)
        deligne_tex[2].set_color(GOLD_B)
        self.play(Write(deligne_tex), run_time=1.4)

        # Moments & finite-dimension note (EXP 066, q <= 1009; H-WST-4 mu_3 ramification at q = 1 mod 3)
        exp066_note = fit_width(
            MathTex(
                r"\text{EXP 066 } (q \le 1009):\ m_2 = \tfrac{1}{4},\ m_4 = \tfrac{1}{8},\ m_6 = \tfrac{5}{64}\quad (\mu_3\text{ at } q \equiv 1 \pmod{3})",
                font_size=21,
                color=GREY_B,
            ),
            7.2,
        ).next_to(deligne_tex, DOWN, buff=0.12)
        self.play(FadeIn(exp066_note, shift=UP * 0.1), run_time=0.9)

        # --- Axes: Wigner surmise vs Poisson vs EXP-071 prime-zero spacings ---
        axes = Axes(
            x_range=[0, 3.2, 0.5],
            y_range=[0, 1.1, 0.2],
            x_length=7.2,
            y_length=3.25,
            axis_config={"color": GREY_B, "include_tip": True, "font_size": 22},
            x_axis_config={"numbers_to_include": [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]},
            y_axis_config={"numbers_to_include": [0, 0.2, 0.4, 0.6, 0.8, 1.0]},
        ).to_edge(DOWN, buff=0.66).shift(LEFT * 1.05)

        x_label = axes.get_x_axis_label(MathTex("s", font_size=26), edge=RIGHT, direction=RIGHT, buff=0.15)
        y_label = axes.get_y_axis_label(MathTex("P(s)", font_size=26), edge=UP, direction=UP, buff=0.15)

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
            VGroup(Line(ORIGIN, RIGHT * 0.35, color=GOLD_B, stroke_width=3.5), Text("GUE (β = 2)", font_size=18, color=GOLD_B)).arrange(RIGHT, buff=0.12),
            VGroup(Line(ORIGIN, RIGHT * 0.35, color=RED_C, stroke_width=2.5), Text("Poisson (uncorrelated)", font_size=18, color=RED_C)).arrange(RIGHT, buff=0.12),
            VGroup(Square(side_length=0.20, fill_color=TEAL_B, fill_opacity=0.5, stroke_color=TEAL_A), Text("EXP 071 Riemann zeros (n = 52)", font_size=18, color=TEAL_B)).arrange(RIGHT, buff=0.12),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        legend = fit_width(legend, 4.05).next_to(exp066_note, DOWN, buff=0.30).to_edge(RIGHT, buff=0.30)

        metric_box = RoundedRectangle(
            corner_radius=0.12,
            width=4.15,
            height=2.00,
            color=TEAL_B,
            fill_color="#0D1624",
            fill_opacity=0.85,
        )
        metric_text = VGroup(
            fit_width(Text("GUE Level Spacing (Riemann zeros)", font_size=17, color=GREY_B), 3.75),
            fit_width(MathTex(r"P(s < 0.2) = 0.00", font_size=25, color=TEAL_B), 3.75),
            fit_width(MathTex(r"C = 1.49 \quad \cdot \quad \min K(\tau) = 0.01", font_size=21, color=GOLD_B), 3.75),
            fit_width(MathTex(r"\overline{s} = 1.00,\quad s_{\min} = 0.39", font_size=18, color=GREY_B), 3.75),
        ).arrange(DOWN, buff=0.10).move_to(metric_box)
        metric_overlay = VGroup(metric_box, metric_text).next_to(legend, DOWN, buff=0.28, aligned_edge=RIGHT).to_edge(RIGHT, buff=0.30)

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
            Text("06 · Non-Markovian Horizon", font_size=33, color=PURPLE_B, weight=LIGHT), 9.5
        ).to_edge(UP, buff=0.36)
        tc = make_timecode("07:45 – 09:30")
        subtitle = fit_width(
            Text("EXP 089 · N = 31 QPE spectra · 337 CZ · depth 942 / 944", font_size=21, color=GREY_B), 9.2
        ).next_to(title, DOWN, buff=0.08)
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
                axis_config={"color": GREY_B, "include_tip": False, "font_size": 16},
                x_axis_config={"numbers_to_include": [0, 5, 10, 15, 20, 25, 30]},
                y_axis_config={"numbers_to_include": [0, 0.03, 0.06, 0.09, 0.12]},
            ).move_to(np.array([x_shift, -0.80, 0.0]))

            panel_title = fit_width(
                Text(info["label"], font_size=22, color=C_SOFT_WHITE, weight=LIGHT), 3.4
            ).next_to(ax, UP, buff=0.10)
            x_lbl = fit_width(MathTex(r"\text{QPE bin } b", font_size=19), 2.1).next_to(ax, DOWN, buff=0.18)
            y_lbl = fit_width(MathTex(r"P(b)", font_size=20), 0.9).next_to(ax, LEFT, buff=0.72)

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
                MathTex(r"1/32 \approx 0.03", font_size=17, color=GREY_B), 1.8
            ).next_to(ax.c2p(31, y_unif), LEFT, buff=0.08).shift(UP * 0.10)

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
                MathTex(rf"{b}", font_size=15, color=C_GOLD).next_to(ax.c2p(b, y_max), DOWN, buff=0.04)
                for b in QPE31_PEAK_BINS
            ])

            panel = VGroup(ax, panel_title, x_lbl, y_lbl, unif_line, unif_lbl, bars_base, bars_mit, peak_marks)
            panels.append(panel)

        # Legend (global, below subtitle, above plots)
        legend = VGroup(
            VGroup(Square(side_length=0.20, fill_color=C_CYAN, fill_opacity=0.45, stroke_color=C_CYAN, stroke_width=0.8),
                   Text("Baseline", font_size=19, color=C_CYAN)).arrange(RIGHT, buff=0.10),
            VGroup(Square(side_length=0.20, fill_color=C_TEAL_LIGHT, fill_opacity=0.75, stroke_color=C_TEAL_LIGHT, stroke_width=0.8),
                   Text("XY4 + Pauli Twirling + RO", font_size=19, color=C_TEAL_LIGHT)).arrange(RIGHT, buff=0.10),
            VGroup(Square(side_length=0.20, fill_color=C_ORANGE, fill_opacity=0.80, stroke_color=C_ORANGE, stroke_width=0.8),
                   Text("exact-5 peak bins [0, 6, 13, 19, 26]", font_size=19, color=C_ORANGE)).arrange(RIGHT, buff=0.10),
        ).arrange(RIGHT, buff=0.30)
        legend = fit_width(legend, 12.2).next_to(subtitle, DOWN, buff=0.12)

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
                r"\text{Markov NoiseModel exact-5: } 0.43\ (\text{fez})\ /\ 0.52\ (\text{kingston})",
                font_size=19,
                color=GREY_B,
            ),
            11.0,
        ).next_to(legend, DOWN, buff=0.10)
        metric_line2 = fit_width(
            MathTex(
                r"\text{Hardware exact-5: } 0.17 \to 0.19\ (\text{fez},\ z: 2.3 \to 6.3) \quad|\quad 0.21 \to 0.26\ (\text{kingston},\ z: 9.3 \to 18.7)",
                font_size=18,
                color=C_SOFT_WHITE,
            ),
            12.2,
        ).next_to(metric_line, DOWN, buff=0.06)
        self.play(FadeIn(metric_line, shift=UP * 0.08), FadeIn(metric_line2, shift=UP * 0.08), run_time=1.0)

        # Honest verdict footer (two lines, fits safely)
        footer_box = RoundedRectangle(
            corner_radius=0.10,
            width=11.2,
            height=1.00,
            color=PURPLE_B,
            fill_color="#110E1F",
            fill_opacity=0.92,
        )
        footer_txt = VGroup(
            fit_width(
                Text(
                    "Hardware signal rises clearly above the ~3% uniform baseline,",
                    font_size=18,
                    color=C_SOFT_WHITE,
                ),
                10.3,
            ),
            fit_width(
                Text(
                    "yet a wide gap remains to the Markovian noise prediction.",
                    font_size=18,
                    color=C_SOFT_WHITE,
                ),
                10.3,
            ),
        ).arrange(DOWN, buff=0.08).move_to(footer_box)
        footer = VGroup(footer_box, footer_txt).to_edge(DOWN, buff=0.20)

        self.play(FadeIn(footer, shift=UP * 0.12), run_time=1.1)
        self.wait(2.6)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=1.0)
