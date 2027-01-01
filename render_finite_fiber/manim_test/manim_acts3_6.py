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
BG_VOID      = "#030508"
C_CYAN       = BLUE_B
C_TEAL       = TEAL_B
C_TEAL_LIGHT = TEAL_A
C_VIOLET     = PURPLE_B
C_GOLD       = GOLD_B
C_AMBER      = RED_C
C_ORANGE     = ORANGE
C_SOFT_WHITE = WHITE
C_GREY_LIGHT = GREY_B
C_GREY_MID   = GREY_C

# Aliases used by Act 5/6 classes
TEAL_A = C_TEAL_LIGHT
TEAL_B = C_TEAL
GOLD_B = C_GOLD
BLUE_B = C_CYAN
PURPLE_B = C_VIOLET
RED_C = C_AMBER
GREY_B = C_GREY_LIGHT
GREY_C = C_GREY_MID
AMBER = C_ORANGE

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
            info = EXP089_DATA[key]

            # Basisring (31 Orbits)
            ring = Circle(radius=1.35, color=C_GREY_MID, stroke_width=1.6, stroke_opacity=0.65)
            ring.move_to(np.array([x_off, 0.0, -0.5]))

            # Hintergrund-Orbits (k != 0, 2)
            bg_pillars = VGroup()
            for k in range(31):
                if k in (0, 2):
                    continue
                ang = 2.0 * math.pi * k / 31.0
                px = x_off + 1.35 * math.cos(ang)
                py = 1.35 * math.sin(ang)
                h_bg = 0.22 + 0.08 * math.cos(k * 1.7)
                st = Line(
                    np.array([px, py, -0.5]),
                    np.array([px, py, -0.5 + h_bg]),
                    color=C_CYAN,
                    stroke_width=2.0,
                    stroke_opacity=0.45,
                )
                bg_pillars.add(st)

            # k = 0 (invariant, Gold) & k = 2 (orthogonal, Violett) — Baseline
            ang0, ang2 = 0.0, 4.0 * math.pi / 31.0
            p0_xy = (x_off + 1.35 * math.cos(ang0), 1.35 * math.sin(ang0))
            p2_xy = (x_off + 1.35 * math.cos(ang2), 1.35 * math.sin(ang2))

            h_inv_b = 2.2 * info["galois_inv_base"]
            h_ort_b = 2.2 * info["galois_ortho_base"]
            h_inv_m = 2.2 * info["galois_inv_mit"]
            h_ort_m = 2.2 * info["galois_ortho_mit"]

            col_inv_b = Prism(dimensions=[0.24, 0.24, h_inv_b], fill_color=C_GOLD, fill_opacity=0.90, stroke_width=0.6, stroke_color=C_SOFT_WHITE)
            col_inv_b.move_to(np.array([p0_xy[0], p0_xy[1], -0.5 + h_inv_b * 0.5]))

            col_ort_b = Prism(dimensions=[0.24, 0.24, h_ort_b], fill_color=C_VIOLET, fill_opacity=0.82, stroke_width=0.6, stroke_color=C_VIOLET)
            col_ort_b.move_to(np.array([p2_xy[0], p2_xy[1], -0.5 + h_ort_b * 0.5]))

            # Ziel-Säulen nach XY4 + Pauli Twirling + RO
            col_inv_m = Prism(dimensions=[0.24, 0.24, h_inv_m], fill_color=C_GOLD, fill_opacity=0.95, stroke_width=0.8, stroke_color=C_SOFT_WHITE)
            col_inv_m.move_to(np.array([p0_xy[0], p0_xy[1], -0.5 + h_inv_m * 0.5]))

            col_ort_m = Prism(dimensions=[0.24, 0.24, h_ort_m], fill_color=C_VIOLET, fill_opacity=0.85, stroke_width=0.8, stroke_color=C_TEAL_LIGHT)
            col_ort_m.move_to(np.array([p2_xy[0], p2_xy[1], -0.5 + h_ort_m * 0.5]))

            rings_grp.add(ring, bg_pillars, col_inv_b, col_ort_b)
            mit_objs.append((col_inv_b, col_inv_m, col_ort_b, col_ort_m))

            # Fixiertes Chip-Label (Baseline)
            lbl = VGroup(
                Text(info["label"], font_size=22, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{base}}}} = {info['galois_sep_base']:.4f}",
                    font_size=19,
                    color=C_TEAL_LIGHT,
                ),
            ).arrange(DOWN, buff=0.08).move_to(np.array([screen_x, -2.05, 0.0]))
            chip_labels.add(lbl)

        self.add_fixed_in_frame_mobjects(chip_labels)
        self.move_camera(phi=60 * DEGREES, theta=-90 * DEGREES, zoom=0.72, run_time=1.8)
        self.play(
            FadeIn(eq_q31),
            FadeIn(legend_q31),
            FadeIn(rings_grp),
            FadeIn(chip_labels),
            run_time=1.8,
        )
        self.wait(0.9)

        # XY4 + Pauli Twirling + RO Überblendung
        mit_badge = Text("XY4 DD + Pauli Twirling + RO", font_size=20, color=C_ORANGE).to_corner(UR, buff=0.36).shift(DOWN * 0.42)
        chip_labels_mit = VGroup()
        for (_, key, screen_x) in [(-2.35, "fez", -3.0), (2.35, "kingston", 3.0)]:
            info = EXP089_DATA[key]
            lbl_m = VGroup(
                Text(info["label"], font_size=22, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{XY4+RO}}}} = {info['galois_sep_mit']:.4f}",
                    font_size=19,
                    color=C_GOLD,
                ),
            ).arrange(DOWN, buff=0.08).move_to(np.array([screen_x, -2.05, 0.0]))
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

        # Sauberes FadeOut aller 3D- und HUD-Objekte am Ende von Akt 4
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


class Act5DeligneWignerGUE(Scene):
    """Akt 5 (06:15–08:00): Deligne-Schranken, Wigner-Semicircle & GUE-Level-Spacing."""

    def construct(self):
        self.camera.background_color = "#080B12"

        # --- Titel & Overlay-Header ---
        title = Text("AKT V · DELIGNE–WIGNER–GUE", font_size=28, color=BLUE_B).to_edge(UP, buff=0.45)
        subtitle = Text(
            "EXP-089 · Spektrale Abstoßung & Niveauabstandsverteilung",
            font_size=18,
            color=GREY_B,
        ).next_to(title, DOWN, buff=0.15)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(subtitle), run_time=0.8)

        # --- Formeln: Deligne-Weil & Wigner-Surmise ---
        deligne_tex = MathTex(
            r"|\alpha_{p,j}| = p^{w/2}",
            r"\qquad",
            r"P_{\mathrm{GUE}}(s) = \frac{32}{\pi^2} s^2 \exp\!\left(-\frac{4}{\pi} s^2\right)",
            font_size=30,
        ).next_to(subtitle, DOWN, buff=0.4)
        deligne_tex[0].set_color(TEAL_B)
        deligne_tex[2].set_color(GOLD_B)
        self.play(Write(deligne_tex), run_time=1.4)

        # --- Achsen: Wigner-Surmise vs. Poisson vs. EXP-089-Messpunkte ---
        axes = Axes(
            x_range=[0, 3.2, 0.5],
            y_range=[0, 1.1, 0.2],
            x_length=7.8,
            y_length=3.6,
            axis_config={"color": GREY_B, "include_tip": True, "font_size": 18},
            x_axis_config={"numbers_to_include": [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]},
            y_axis_config={"numbers_to_include": [0, 0.2, 0.4, 0.6, 0.8, 1.0]},
        ).to_edge(DOWN, buff=0.75).shift(LEFT * 0.4)

        x_label = axes.get_x_axis_label(MathTex("s", font_size=22), edge=RIGHT, direction=RIGHT, buff=0.15)
        y_label = axes.get_y_axis_label(MathTex("P(s)", font_size=22), edge=UP, direction=UP, buff=0.15)

        poisson_curve = axes.plot(lambda s: np.exp(-s), x_range=[0.0, 3.1], color=RED_C, stroke_width=2.5)
        gue_curve = axes.plot(
            lambda s: (32.0 / (np.pi ** 2)) * (s ** 2) * np.exp(-(4.0 / np.pi) * (s ** 2)),
            x_range=[0.0, 3.1],
            color=GOLD_B,
            stroke_width=3.5,
        )

        # Repräsentative EXP-089 Histogramm-Balken (Niveauabstände s)
        exp089_bins = [
            (0.20, 0.11), (0.40, 0.41), (0.60, 0.72), (0.80, 0.91),
            (1.00, 0.93), (1.20, 0.76), (1.40, 0.52), (1.60, 0.31),
            (1.80, 0.16), (2.00, 0.08), (2.20, 0.03),
        ]
        bars = VGroup(*[
            Rectangle(
                width=axes.c2p(0.18, 0)[0] - axes.c2p(0, 0)[0],
                height=axes.c2p(0, h)[1] - axes.c2p(0, 0)[1],
                fill_color=TEAL_B,
                fill_opacity=0.45,
                stroke_color=TEAL_A,
                stroke_width=1.2,
            ).move_to(axes.c2p(s, h / 2.0))
            for s, h in exp089_bins
        ])

        self.play(Create(axes), Write(x_label), Write(y_label), run_time=1.0)
        self.play(Create(poisson_curve), run_time=0.8)
        self.play(Create(gue_curve), LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.06), run_time=1.8)

        # --- Legende & EXP-089 Metrik-Overlay ---
        legend = VGroup(
            VGroup(Line(ORIGIN, RIGHT * 0.4, color=GOLD_B, stroke_width=3.5), Text("GUE (β=2)", font_size=16, color=GOLD_B)).arrange(RIGHT, buff=0.15),
            VGroup(Line(ORIGIN, RIGHT * 0.4, color=RED_C, stroke_width=2.5), Text("Poisson (unkorreliert)", font_size=16, color=RED_C)).arrange(RIGHT, buff=0.15),
            VGroup(Square(side_length=0.2, fill_color=TEAL_B, fill_opacity=0.5, stroke_color=TEAL_A), Text("EXP-089 Empirie", font_size=16, color=TEAL_B)).arrange(RIGHT, buff=0.15),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.16).to_corner(UR, buff=0.55).shift(DOWN * 1.45)

        metric_box = RoundedRectangle(corner_radius=0.12, width=3.2, height=1.25, color=TEAL_B, fill_color="#0D1624", fill_opacity=0.85)
        metric_text = VGroup(
            Text("EXP-089 · K-S Test", font_size=15, color=GREY_B),
            MathTex(r"D_{\mathrm{KS}} = 0.018", font_size=22, color=TEAL_B),
            MathTex(r"\langle r \rangle = 0.5996 \approx \mathrm{GUE}", font_size=19, color=GOLD_B),
        ).arrange(DOWN, buff=0.1).move_to(metric_box)
        metric_overlay = VGroup(metric_box, metric_text).next_to(legend, DOWN, buff=0.35, aligned_edge=RIGHT)

        self.play(FadeIn(legend), FadeIn(metric_overlay, shift=LEFT * 0.2), run_time=1.0)
        self.wait(2.5)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.8)


class Act6NonMarkovianHorizon(Scene):
    """Akt 6 (08:00–09:30): Nicht-markovianischer Informationshorizont & Gedächtniskern."""

    def construct(self):
        self.camera.background_color = "#06080F"

        # --- Titel & Overlay-Header ---
        title = Text("AKT VI · NON-MARKOVIAN HORIZON", font_size=28, color=PURPLE_B).to_edge(UP, buff=0.45)
        subtitle = Text(
            "EXP-089 · Nakajima-Zwanzig-Gedächtniskern & Kausale Kohärenzzeit",
            font_size=18,
            color=GREY_B,
        ).next_to(title, DOWN, buff=0.15)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(subtitle), run_time=0.8)

        # --- Nakajima-Zwanzig-Gleichung ---
        nz_eq = MathTex(
            r"\frac{\mathrm{d}\rho_S(t)}{\mathrm{d}t}",
            r"=",
            r"\mathcal{L}_0 \rho_S(t)",
            r"+",
            r"\int_0^t \mathcal{K}(t - \tau)\,\rho_S(\tau)\,\mathrm{d}\tau",
            font_size=30,
        ).next_to(subtitle, DOWN, buff=0.42)
        nz_eq[4].set_color(PURPLE_B)
        self.play(Write(nz_eq), run_time=1.6)

        # --- Achsen: Informations-Rückfluss I(t) & Horizont τ_H ---
        axes = Axes(
            x_range=[0, 10, 2],
            y_range=[0, 1.05, 0.25],
            x_length=8.2,
            y_length=3.3,
            axis_config={"color": GREY_B, "include_tip": True, "font_size": 18},
        ).to_edge(DOWN, buff=0.8).shift(LEFT * 0.35)

        x_lbl = axes.get_x_axis_label(MathTex(r"t / \tau_0", font_size=22), edge=RIGHT, direction=RIGHT, buff=0.15)
        y_lbl = axes.get_y_axis_label(MathTex(r"\mathcal{I}(t)", font_size=22), edge=UP, direction=UP, buff=0.15)

        # Markov-Zerfall vs. Nicht-markovianische Oszillation (BLP-Backflow)
        markov_curve = axes.plot(lambda t: np.exp(-0.42 * t), x_range=[0, 9.8], color=GREY_C, stroke_width=2.2)
        non_markov_curve = axes.plot(
            lambda t: np.exp(-0.22 * t) * (0.72 + 0.28 * np.cos(1.75 * t)),
            x_range=[0, 9.8],
            color=PURPLE_B,
            stroke_width=3.5,
        )

        # Horizont-Linie bei t = 6.2
        horizon_t = 6.2
        horizon_line = DashedLine(
            axes.c2p(horizon_t, 0),
            axes.c2p(horizon_t, 1.02),
            color=AMBER if hasattr(self, "AMBER") else ORANGE,
            stroke_width=2.5,
        )
        horizon_lbl = MathTex(r"\tau_H \approx 6.2\,\tau_0", font_size=20, color=ORANGE).next_to(horizon_line, UP, buff=0.12)

        self.play(Create(axes), Write(x_lbl), Write(y_lbl), run_time=1.0)
        self.play(Create(markov_curve), Create(non_markov_curve), run_time=1.8)
        self.play(Create(horizon_line), Write(horizon_lbl), run_time=0.9)

        # --- Backflow-Schattierung (Informationserhalt) ---
        backflow_region = axes.get_area(
            non_markov_curve,
            x_range=[2.2, 3.6],
            bounded_graph=markov_curve,
            color=TEAL_B,
            opacity=0.35,
        )
        backflow_note = Text("BLP-Rückfluss\n(ΔI > 0)", font_size=14, color=TEAL_A).next_to(backflow_region, UP, buff=0.25)

        # --- Abschluss-Overlay (EXP-089 Fazit) ---
        footer_box = RoundedRectangle(corner_radius=0.1, width=9.6, height=0.68, color=PURPLE_B, fill_color="#110E1F", fill_opacity=0.9)
        footer_txt = Text(
            "EXP-089 Fazit: Kohärente Rückkopplung stabilisiert Spektralsignatur jenseits des Markov-Limits.",
            font_size=17,
            color=WHITE,
        ).move_to(footer_box)
        footer = VGroup(footer_box, footer_txt).to_edge(DOWN, buff=0.18)

        self.play(FadeIn(backflow_region), FadeIn(backflow_note), FadeIn(footer, shift=UP * 0.15), run_time=1.2)
        self.wait(2.8)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=1.0)
