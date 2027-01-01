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
        title = fit_width(Text("The Finite Fiber", font_size=54, color=C_SOFT_WHITE, weight=LIGHT), 11.5)
        subtitle = fit_width(
            MathTex(
                r"\operatorname{Re}(s) = \tfrac{1}{2} \quad \cdot \quad \text{Zeta23: } >\!\tfrac{2}{3}\text{ simple},\ >\!\tfrac{5}{6}\text{ distinct}",
                font_size=31,
                color=C_CYAN,
            ),
            11.8,
        ).next_to(title, DOWN, buff=0.30)

        crit_line = Line(LEFT * 5.1, RIGHT * 5.1, color=C_CYAN, stroke_width=3).shift(DOWN * 1.25)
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
        header = fit_width(Text("01 · The Multiplicity Barrier", font_size=37, color=C_SOFT_WHITE), 11.8).to_edge(
            UP, buff=0.50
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
            MathTex(r"\mathbb{F}_q[T] : \text{ formal derivation } \frac{d}{dx}", font_size=28, color=C_CYAN), 5.3
        ).next_to(ax_left, UP, buff=0.18)

        p0 = ax_left.plot(lambda x: 0.72 * (x**2 - 1.0) ** 2 - 0.15, x_range=[-1.42, 1.42], color=C_CYAN, stroke_width=3.5)
        p1 = ax_left.plot(lambda x: 0.28 * (4.0 * x * (x**2 - 1.0)) - 0.15, x_range=[-1.42, 1.42], color=C_TEAL, stroke_width=3.0)
        p2 = ax_left.plot(lambda x: 0.08 * (12.0 * x**2 - 4.0) - 0.15, x_range=[-1.42, 1.42], color=C_GOLD, stroke_width=3.0)

        eq_p0 = fit_width(MathTex(r"P(x) = (x^2 - 1)^2", font_size=28, color=C_CYAN), 5.3).next_to(
            ax_left, DOWN, buff=0.18
        )
        eq_p1 = fit_width(MathTex(r"P'(x) = 4x(x^2 - 1)", font_size=28, color=C_TEAL), 5.3).next_to(
            ax_left, DOWN, buff=0.18
        )
        eq_p2 = fit_width(MathTex(r"P''(x) = 12x^2 - 4", font_size=28, color=C_GOLD), 5.3).next_to(
            ax_left, DOWN, buff=0.18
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

        lbl_z = fit_width(MathTex(r"\mathbb{Z} : \text{ no linear derivation}", font_size=28, color=C_AMBER), 5.3).next_to(
            ax_right, UP, buff=0.18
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
            MathTex(r"\Delta f(n) = f(n+1) - f(n) \;\text{(product rule fails)}", font_size=25, color=C_AMBER), 5.5
        ).next_to(ax_right, DOWN, buff=0.18)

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
            Text("Formal Proof Checking · Lean 4", font_size=35, color=C_SOFT_WHITE), 11.8
        ).to_edge(UP, buff=0.50)

        old_box = VGroup(
            RoundedRectangle(width=5.8, height=1.95, corner_radius=0.15, color="#FF6B5B", stroke_width=2.5),
            VGroup(
                fit_width(Text("Early Draft ('sorry' = unproven gap)", font_size=22, color="#FF6B5B"), 5.3),
                fit_width(Text("122 counterexamples found by machine", font_size=23, color=C_SOFT_WHITE), 5.3),
            ).arrange(DOWN, buff=0.18),
        ).shift(LEFT * 3.05 + DOWN * 0.15)

        arrow = Arrow(LEFT * 0.25, RIGHT * 0.25, color=C_GOLD, stroke_width=4, buff=0.0).shift(DOWN * 0.15)

        new_box = VGroup(
            RoundedRectangle(width=5.8, height=1.95, corner_radius=0.15, color=C_GOLD, stroke_width=2.8),
            VGroup(
                fit_width(Text("Rebuilt Finite-Field Foundation", font_size=22, color=C_GOLD), 5.3),
                fit_width(Text("4,876 theorems · 0 'sorry' gaps left", font_size=23, color=C_SOFT_WHITE), 5.3),
            ).arrange(DOWN, buff=0.18),
        ).shift(RIGHT * 3.05 + DOWN * 0.15)

        stats = fit_width(
            Text("Every step machine-checked down to core logic · 0 unproven leaps", font_size=25, color=C_CYAN),
            11.6,
        ).to_edge(DOWN, buff=0.80)

        self.play(Write(lean_title), FadeIn(old_box, shift=UP * 0.15), run_time=1.2)
        self.wait(0.6)
        self.play(GrowArrow(arrow), FadeIn(new_box, shift=RIGHT * 0.2), run_time=1.2)
        self.play(Write(stats), run_time=1.1)
        self.wait(1.4)


class Act2AdelicBridge(ThreeDScene):
    """Act 2 (3D): AddCircle 1 -> F_q sampling -> D_1*F_13 Gauss helices -> L^2 non-saturation."""

    def construct(self):
        self.set_camera_orientation(phi=0 * DEGREES, theta=-90 * DEGREES, zoom=1.18)

        # Fixed 2D overlays in 3D space (kept inside the safe area)
        header = fit_width(Text("02 · Adelic Continuous Bridge", font_size=35, color=C_SOFT_WHITE), 11.8).to_corner(
            UL, buff=0.50
        )
        formula_bridge = fit_width(
            MathTex(
                r"(F_q)_{k,x} = \frac{1}{\sqrt{q}} e^{2\pi i k x / q} \quad (\text{AddCircle } 1)",
                font_size=27,
                color=C_CYAN,
            ),
            10.5,
        ).to_corner(DL, buff=0.50)
        self.add_fixed_in_frame_mobjects(header, formula_bridge)

        # 1. Continuous torus ring AddCircle 1 + standing wave e^{2*pi*i*k*x}
        r_ring = 1.80
        ring_center = np.array([0.0, 0.0, 0.0])
        base_circle = Circle(radius=r_ring, color=C_CYAN, stroke_width=2.8).move_to(ring_center)
        angles_w = np.linspace(0.0, 2.0 * np.pi, 160)
        wave_pts = [
            np.array([
                ring_center[0] + (r_ring + 0.18 * math.sin(5.0 * a)) * math.cos(a),
                ring_center[1] + (r_ring + 0.18 * math.sin(5.0 * a)) * math.sin(a),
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
                MathTex(rf"q = {q_val} \;\subset\; \mathbb{{Z}}/{q_val}\mathbb{{Z}}", font_size=27, color=C_GOLD), 4.8
            ).to_corner(UR, buff=0.50)
            self.add_fixed_in_frame_mobjects(q_label)

            pts_q = [
                np.array([
                    ring_center[0] + r_ring * math.cos(2.0 * math.pi * x / q_val),
                    ring_center[1] + r_ring * math.sin(2.0 * math.pi * x / q_val),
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
                font_size=28,
                color=C_GOLD,
            ),
            10.5,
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
                font_size=27,
                color=C_CYAN,
            ),
            10.5,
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
