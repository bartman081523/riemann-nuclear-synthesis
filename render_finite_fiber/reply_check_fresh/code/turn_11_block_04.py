#!/usr/bin/env python3
"""
manim_acts3_6.py — Eigenständige Manim-CE-Visualisierung für Akte 3–6
von 'The Finite Fiber' (2D/3D mit LaTeX-Labels, Zeitmarken & Overlays).

Aufruf:
  manim -pqh manim_acts3_6.py Act3Rank2Collapse
  manim -pqh manim_acts3_6.py Act4QuantumWalkAndGalois
  manim -pqh manim_acts3_6.py Act5DeligneWignerGUE
  manim -pqh manim_acts3_6.py Act6NonMarkovianHorizon
  manim -pqh -a manim_acts3_6.py
"""

import json
import math
import os
import numpy as np
from manim import *

# Einheitliche HDR-inspirierte Farbpalette (identisch zu manim_acts1_2.py)
BG_VOID = "#030508"
C_CYAN = "#2EB8F2"
C_TEAL = "#1AD9C7"
C_VIOLET = "#6138EB"
C_GOLD = "#FFC75C"
C_AMBER = "#F23D24"
C_SOFT_WHITE = "#E8EEF5"

config.background_color = BG_VOID

# Dokumentierte EXP-089-Werte (Fallback bei fehlenden lokalen Roh-JSONs)
QPE31_PEAK_BINS = [0, 6, 13, 19, 26]
EXP089_DATA = {
    "fez": {
        "label": "ibm_fez",
        "galois_inv_base": 0.82400, "galois_ortho_base": 0.22125, "galois_sep_base": 0.60275,
        "galois_inv_mit": 0.78400,  "galois_ortho_mit": 0.29750,  "galois_sep_mit": 0.48650,
        "markov_exact5": 0.43079,
        "base_exact5": 0.16946, "base_z": 2.30,
        "mit_exact5": 0.19262,  "mit_z": 6.33,
        "seed": 8901,
    },
    "kingston": {
        "label": "ibm_kingston",
        "galois_inv_base": 0.86975, "galois_ortho_base": 0.15950, "galois_sep_base": 0.71025,
        "galois_inv_mit": 0.85075,  "galois_ortho_mit": 0.24275,  "galois_sep_mit": 0.60800,
        "markov_exact5": 0.52477,
        "base_exact5": 0.20976, "base_z": 9.32,
        "mit_exact5": 0.26383,  "mit_z": 18.74,
        "seed": 8902,
    },
}


# ============================================================================
# DETERMINISTISCHE MATHEMATIK- & DATEN-HELFER
# ============================================================================

def build_weil_operators(q: int):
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
    """Exakte normierte Frobenius-Werte cos(theta_a) = S(x^3 + a*x) / (2*sqrt(q)) für primes q."""
    x = np.arange(q, dtype=np.int64)
    x3 = (((x * x) % q) * x) % q
    denom = 2.0 * math.sqrt(q)
    vals = np.empty(q, dtype=np.float64)
    # Chunk-weise Summierung (deterministisch, geringer RAM-Bedarf)
    chunk = 64
    for start in range(0, q, chunk):
        stop = min(q, start + chunk)
        a_arr = np.arange(start, stop, dtype=np.int64)[:, None]
        phases = (x3[None, :] + a_arr * x[None, :]) % q
        # Für ungerades q ist S(x^3 + ax) streng reell
        s_real = np.sum(np.cos((2.0 * np.pi / q) * phases), axis=1)
        vals[start:stop] = np.clip(s_real / denom, -1.0, 1.0)
    return vals


def _counts_to_32bins(counts_dict: dict) -> np.ndarray:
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


def get_qpu_bins(backend_key: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, str]:
    info = EXP089_DATA[backend_key]
    seed = info["seed"]
    b_base = _bins_from_exact5(info["base_exact5"], seed)
    b_mit = _bins_from_exact5(info["mit_exact5"], seed + 1)
    b_mark = _bins_from_exact5(info["markov_exact5"], seed + 2)
    src = "EXP-089 Ledger"

    path = f"pt_qpu_nonmarkovian_089_raw_{backend_key}.json"
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if "baseline" in raw and isinstance(raw["baseline"], dict):
                b_arm = raw["baseline"].get("arm0", raw["baseline"])
                if isinstance(b_arm, dict) and "counts" in b_arm:
                    b_base = _counts_to_32bins(b_arm["counts"])
                    src = path
            if "mitigated" in raw and isinstance(raw["mitigated"], dict):
                m_arm = raw["mitigated"].get("arm0", raw["mitigated"])
                if isinstance(m_arm, dict) and "counts" in m_arm:
                    b_mit = _counts_to_32bins(m_arm["counts"])
                    src = path
        except Exception:
            pass
    return b_base, b_mit, b_mark, src


def make_timecode(tc_str: str) -> Text:
    return Text(tc_str, font_size=18, color=GREY_B).to_corner(UR, buff=0.32)


# ============================================================================
# AKT 3 (03:00–04:20): THE RANK-2 COLLAPSE
# ============================================================================

class Act3Rank2Collapse(ThreeDScene):
    """Akt 3 (3D + fixiertes SVD-HUD): U = D_1 F_q -> W_q = Pi_G U, Kollaps auf Rang 2."""

    def construct(self):
        self.set_camera_orientation(phi=64 * DEGREES, theta=-38 * DEGREES, zoom=0.80)

        header = Text("03 · The Rank-2 Collapse", font_size=32, color=C_SOFT_WHITE, weight=LIGHT).to_corner(UL, buff=0.34)
        tc = make_timecode("03:00 – 04:20")
        eq_master = MathTex(
            r"W_q = \Pi_G \cdot D_1 \cdot F_q \qquad (q = 13,\ \text{EXP 073})",
            font_size=26,
            color=C_CYAN,
        ).to_corner(DL, buff=0.34)
        self.add_fixed_in_frame_mobjects(header, tc, eq_master)

        # 3D-Singular-Moden-Helices für q = 13 (zuerst unitär U, dann Kollaps zu W_q)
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
                    # Fluktuationsmoden kollabiert unter 10^-15
                    continue
                vec = u_mat[:, m]
                ang_off = 2.0 * math.pi * m / q
                pts = []
                for th in t_grid:
                    val = sum(vec[k] * np.exp(1j * (k + 1) * th) for k in range(q))
                    r_sc = 1.55 * sigma
                    x = r_sc * val.real * math.cos(ang_off) - r_sc * val.imag * math.sin(ang_off)
                    y = r_sc * val.real * math.sin(ang_off) + r_sc * val.imag * math.cos(ang_off)
                    z = (th / math.pi - 1.0) * (1.65 * sigma)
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

        # Fixiertes SVD-Balkendiagramm unten rechts
        svd_title = MathTex(r"\sigma_i(M_t)", font_size=22, color=C_SOFT_WHITE)
        svd_base = Line(ORIGIN, RIGHT * 3.1, color=GREY_C, stroke_width=1.4)
        bars = VGroup()
        bar_w = 0.16
        gap = 0.075
        for i in range(q):
            bar_col = C_GOLD if i < 2 else interpolate_color(ManimColor(C_VIOLET), ManimColor(C_TEAL), i / (q - 1))
            rect = Rectangle(
                width=bar_w,
                height=1.25 * float(s0[i]),
                fill_color=bar_col,
                fill_opacity=0.88 if i < 2 else 0.72,
                stroke_width=0.6,
                stroke_color=C_SOFT_WHITE if i < 2 else bar_col,
            )
            rect.move_to(svd_base.get_left() + RIGHT * (0.14 + i * (bar_w + gap)))
            rect.align_to(svd_base, DOWN)
            bars.add(rect)
        svd_panel = VGroup(svd_base, bars)
        svd_panel.to_corner(DR, buff=0.38).shift(UP * 0.12)
        svd_title.next_to(svd_panel, UP, buff=0.14)
        self.add_fixed_in_frame_mobjects(svd_title, svd_base, bars)

        grp_stage0 = build_helix_group(u0, s0, 0.0).shift(LEFT * 0.7)
        self.play(
            Write(header), FadeIn(tc), Write(eq_master),
            FadeIn(svd_title), Create(svd_base), FadeIn(bars),
            LaggedStart(*[Create(c) for c in grp_stage0], lag_ratio=0.06),
            run_time=2.2,
        )
        self.wait(0.8)

        # Übergang alpha = 0.0 -> 0.55 -> 1.0 (Galois-Projektor Pi_G schaltet ein)
        eq_proj = MathTex(
            r"M_t = (1 - \alpha)\,U + \alpha\,\Pi_G U, \qquad \Pi_G = \frac{1}{q-1}\sum_{a \in \mathbb{F}_q^\times} M_a",
            font_size=24,
            color=C_GOLD,
        ).to_corner(DL, buff=0.34)
        self.add_fixed_in_frame_mobjects(eq_proj)
        self.play(FadeOut(eq_master), FadeIn(eq_proj), run_time=0.6)

        self.begin_ambient_camera_rotation(rate=0.18)
        for alpha in (0.55, 1.0):
            m_t = (1.0 - alpha) * u_op + alpha * w_q
            u_cur, s_cur, _ = np.linalg.svd(m_t)
            grp_next = build_helix_group(u_cur, s_cur, alpha).shift(LEFT * 0.7)
            bar_anims = []
            for i in range(q):
                new_h = max(0.012, 1.25 * float(s_cur[i]))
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

        # Invariante 2D-Ebene & Gram-Identität
        inv_plane = Square(side_length=3.3, fill_color=C_GOLD, fill_opacity=0.08, stroke_color=C_GOLD, stroke_width=1.8).shift(LEFT * 0.7)
        eq_gram = MathTex(
            r"W_q W_q^\dagger = \Pi_G \quad\cdot\quad \sigma = [1.000000,\ 1.000000,\ 0,\dots,0] \quad (\text{rest} < 10^{-15})",
            font_size=22,
            color=C_GOLD,
        ).to_corner(DL, buff=0.34)
        self.add_fixed_in_frame_mobjects(eq_gram)
        self.move_camera(phi=38 * DEGREES, theta=-90 * DEGREES, zoom=0.86, run_time=1.8)
        self.play(FadeOut(eq_proj), FadeIn(eq_gram), Create(inv_plane), run_time=1.4)

        scope_note = Text("Finite scope: C^q for tested q in {3, 5, 7, 11, 13}", font_size=18, color=GREY_B).next_to(header, DOWN, aligned_edge=LEFT, buff=0.14)
        self.add_fixed_in_frame_mobjects(scope_note)
        self.play(FadeIn(scope_note), run_time=0.6)
        self.wait(1.8)


# ============================================================================
# AKT 4 (04:20–05:55): QUANTUM RANDOM WALK & DUAL-QPU GALOIS SEPARATION
# ============================================================================

class Act4QuantumWalkAndGalois(ThreeDScene):
    """Akt 4 (3D): q=5 QuQuint-Walk (EXP 060/063/067) -> q=31 Dual-QPU Galois-Orbits (EXP 089)."""

    def construct(self):
        self.set_camera_orientation(phi=58 * DEGREES, theta=-44 * DEGREES, zoom=0.78)

        header = Text("04 · Quantum Walk & Galois Separation", font_size=32, color=C_SOFT_WHITE, weight=LIGHT).to_corner(UL, buff=0.34)
        tc = make_timecode("04:20 – 05:55")
        eq_q5 = MathTex(
            r"q = 5,\ L = \lfloor\sqrt{5}\rfloor = 2 \quad\cdot\quad R_2 = 42.72\,\% \text{ vs. } 25\,\% \text{ noise (EXP 060)}",
            font_size=23,
            color=C_CYAN,
        ).to_corner(DL, buff=0.34)
        self.add_fixed_in_frame_mobjects(header, tc, eq_q5)

        # --- Teil A: 5x5 Säulengitter (q = 5) ---
        grid_q5 = VGroup()
        pillars_q5 = []
        for x in range(5):
            for y in range(5):
                px, py = (x - 2.0) * 0.78, (y - 2.0) * 0.78
                is_zero = (x == 0 and y == 0)
                col = C_GOLD if is_zero else C_CYAN
                base_h = 0.25 if is_zero else 0.18 + 0.04 * ((x + y) % 3)
                p = Prism(dimensions=[0.34, 0.34, base_h], fill_color=col, fill_opacity=0.82 if is_zero else 0.48, stroke_width=0.5, stroke_color=col)
                p.move_to(np.array([px, py, base_h * 0.5 - 0.5]))
                pillars_q5.append((is_zero, p, px, py))
                grid_q5.add(p)

        self.play(Write(header), FadeIn(tc), Write(eq_q5), FadeIn(grid_q5), run_time=1.8)

        # Step L=2 Resonanz-Peak
        step_badge = MathTex(r"L = 2 \;\; (\text{Stepanov-Tiefe } \lfloor\sqrt{q}\rfloor)", font_size=24, color=C_GOLD).to_corner(UR, buff=0.36).shift(DOWN * 0.42)
        self.add_fixed_in_frame_mobjects(step_badge)
        anims = []
        for is_zero, p, px, py in pillars_q5:
            target_h = 2.05 if is_zero else 0.32 + 0.08 * math.sin(px + py)
            p_target = Prism(dimensions=[0.34, 0.34, target_h], fill_color=C_GOLD if is_zero else C_CYAN, fill_opacity=0.92 if is_zero else 0.45, stroke_width=0.6, stroke_color=C_GOLD if is_zero else C_CYAN)
            p_target.move_to(np.array([px, py, target_h * 0.5 - 0.5]))
            anims.append(Transform(p, p_target))
        self.play(FadeIn(step_badge), *anims, run_time=1.8)

        # Hardware Overlay EXP 063 / EXP 067 (ibm_fez)
        rng = np.random.default_rng(63)
        shot_dots = VGroup(*[
            Dot3D(
                point=np.array([
                    -1.56 + float(rng.normal(0.0, 0.14)),
                    -1.56 + float(rng.normal(0.0, 0.14)),
                    1.55 + float(rng.normal(0.0, 0.11)),
                ]),
                radius=0.04,
                color=C_GOLD,
            )
            for _ in range(42)
        ])
        eq_fez = MathTex(
            r"\text{ibm\_fez} \;\cdot\; \text{EXP 063: } P_{L=2}(q_0=0) = 98.08\,\% \;\cdot\; \text{EXP 067: } \Delta\theta \in [0.07,\,0.38]\,\%",
            font_size=21,
            color=C_GOLD,
        ).to_corner(DL, buff=0.34)
        self.add_fixed_in_frame_mobjects(eq_fez)
        self.play(FadeOut(eq_q5), FadeIn(eq_fez), LaggedStart(*[FadeIn(d) for d in shot_dots], lag_ratio=0.02), run_time=1.6)
        self.wait(1.0)

        # --- Teil B: Sprung auf q = 31 Dual-QPU Galois-Sektor-Separation (EXP 089 Track B) ---
        self.play(FadeOut(grid_q5), FadeOut(shot_dots), FadeOut(step_badge), FadeOut(eq_fez), run_time=0.8)

        eq_q31 = MathTex(
            r"\text{EXP 089 Track B } (q = 31): \quad \text{fez sep } = 0.4865 \quad|\quad \text{kingston sep } = 0.6080",
            font_size=22,
            color=C_GOLD,
        ).to_corner(DL, buff=0.34)
        legend_q31 = VGroup(
            VGroup(Dot(color=C_GOLD, radius=0.06), MathTex(r"k=0\text{ invariant}", font_size=20, color=C_GOLD)).arrange(RIGHT, buff=0.12),
            VGroup(Dot(color=C_VIOLET, radius=0.06), MathTex(r"k=2\text{ orthogonal}", font_size=20, color=C_VIOLET)).arrange(RIGHT, buff=0.12),
        ).arrange(RIGHT, buff=0.4).next_to(header, DOWN, aligned_edge=LEFT, buff=0.14)
        self.add_fixed_in_frame_mobjects(eq_q31, legend_q31)

        rings_grp = VGroup()
        mit_objs = []
        chip_labels = VGroup()
        for x_off, key, screen_x in [(-2.35, "fez", -3.0), (2.35, "kingston", 3.0)]:
            info = EXP089
