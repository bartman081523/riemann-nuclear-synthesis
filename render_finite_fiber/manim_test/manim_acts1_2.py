#!/usr/bin/env python3
"""
manim_acts1_2.py — Eigenständige Manim-CE-Visualisierung für Akt 1 & Akt 2
von 'The Finite Fiber' (2D + 3D mit LaTeX-Labels).

Aufruf:
  manim -pqh manim_acts1_2.py Act1MultiplicityBarrier
  manim -pqh manim_acts1_2.py Act2AdelicBridge
  manim -pqh -a manim_acts1_2.py
"""

import math
import numpy as np
from manim import *

# Einheitliche HDR-inspirierte Farbpalette (entspricht render_finite_fiber_proto.py)
BG_VOID = "#030508"
C_CYAN = "#2EB8F2"
C_TEAL = "#1AD9C7"
C_VIOLET = "#6138EB"
C_GOLD = "#FFC75C"
C_AMBER = "#F23D24"
C_SOFT_WHITE = "#E8EEF5"

config.background_color = BG_VOID


class Act1MultiplicityBarrier(Scene):
    """Prolog & Akt 1: Kritische Gerade, F_q[T] vs. Z und 122 Gegenbeispiele -> 0 sorry."""

    def construct(self):
        # 1. Prolog: Kritische Gerade Re(s) = 1/2
        title = Text("The Finite Fiber", font_size=46, color=C_SOFT_WHITE, weight=LIGHT)
        subtitle = MathTex(
            r"\operatorname{Re}(s) = \tfrac{1}{2} \quad\cdot\quad \text{Zeta23: } >\!\tfrac{2}{3}\text{ simple},\ >\!\tfrac{5}{6}\text{ distinct}",
            font_size=28,
            color=C_CYAN,
        ).next_to(title, DOWN, buff=0.35)

        crit_line = Line(LEFT * 5.8, RIGHT * 5.8, color=C_CYAN, stroke_width=3).shift(DOWN * 1.4)
        zero_positions = [-4.2, -2.8, -1.4, -0.1, 1.1, 2.6, 4.1]
        zero_dots = VGroup(*[
            Dot(crit_line.point_from_proportion((x + 5.8) / 11.6), radius=0.075, color=C_GOLD)
            for x in zero_positions
        ])

        self.play(FadeIn(title, shift=UP * 0.2), Create(crit_line), run_time=1.4)
        self.play(Write(subtitle), LaggedStart(*[GrowFromCenter(d) for d in zero_dots], lag_ratio=0.12), run_time=1.6)
        self.wait(0.8)
        self.play(FadeOut(title), FadeOut(subtitle), FadeOut(crit_line), FadeOut(zero_dots), run_time=0.9)

        # 2. Split-Ansicht: The Multiplicity Barrier (F_q[T] vs. Z)
        header = Text("01 · The Multiplicity Barrier", font_size=34, color=C_SOFT_WHITE).to_edge(UP, buff=0.38)
        divider = Line(UP * 2.55, DOWN * 2.55, color=GREY_D, stroke_width=2)

        # Linke Seite: Glattes Polynom über F_q[T] und formale Ableitungen
        ax_left = Axes(
            x_range=[-1.6, 1.6, 0.8],
            y_range=[-1.1, 1.4, 0.5],
            x_length=5.3,
            y_length=3.6,
            tips=False,
            axis_config={"color": GREY_C, "stroke_width": 1.6},
        ).shift(LEFT * 3.3 + DOWN * 0.25)

        lbl_fq = MathTex(r"\mathbb{F}_q[T] : \text{ formale Ableitung } \frac{d}{dx}", font_size=26, color=C_CYAN)
        lbl_fq.next_to(ax_left, UP, buff=0.25)

        p0 = ax_left.plot(lambda x: 0.72 * (x**2 - 1.0) ** 2 - 0.15, x_range=[-1.42, 1.42], color=C_CYAN, stroke_width=3.5)
        p1 = ax_left.plot(lambda x: 0.28 * (4.0 * x * (x**2 - 1.0)) - 0.15, x_range=[-1.42, 1.42], color=C_TEAL, stroke_width=3.0)
        p2 = ax_left.plot(lambda x: 0.08 * (12.0 * x**2 - 4.0) - 0.15, x_range=[-1.42, 1.42], color=C_GOLD, stroke_width=3.0)

        eq_p0 = MathTex(r"P(x) = (x^2 - 1)^2", font_size=24, color=C_CYAN).next_to(ax_left, DOWN, buff=0.25)
        eq_p1 = MathTex(r"P'(x) = 4x(x^2 - 1)", font_size=24, color=C_TEAL).next_to(ax_left, DOWN, buff=0.25)
        eq_p2 = MathTex(r"P''(x) = 12x^2 - 4", font_size=24, color=C_GOLD).next_to(ax_left, DOWN, buff=0.25)

        # Rechte Seite: Starres diskretes Gitter Z (keine lineare Derivation)
        ax_right = Axes(
            x_range=[-4.5, 4.5, 1.0],
            y_range=[-1.1, 1.4, 0.5],
            x_length=5.3,
            y_length=3.6,
            tips=False,
            axis_config={"color": GREY_C, "stroke_width": 1.6},
        ).shift(RIGHT * 3.3 + DOWN * 0.25)

        lbl_z = MathTex(r"\mathbb{Z} : \text{ keine lineare Derivation}", font_size=26, color=C_AMBER)
        lbl_z.next_to(ax_right, UP, buff=0.25)

        z_vals = np.arange(-4, 5, 1)
        z_pts = [ax_right.c2p(float(k), 0.72 * ((k / 3.0) ** 2 - 1.0) ** 2 - 0.15) for k in z_vals]
        z_stems = VGroup(*[
            Line(ax_right.c2p(float(k), -0.15), pt, color=C_AMBER, stroke_width=2.0, stroke_opacity=0.65)
            for k, pt in zip(z_vals, z_pts)
        ])
        z_dots = VGroup(*[Dot(pt, radius=0.065, color=C_AMBER) for pt in z_pts])

        # Zerbrechende Differenzen-Splitter als Visualisierung des Scheiterns über Z
        rng = np.random.default_rng(1969)
        shards = VGroup()
        for i in range(len(z_pts) - 1):
            a = z_pts[i] + np.array([0.0, float(rng.uniform(-0.22, 0.22)), 0.0])
            b = z_pts[i + 1] + np.array([0.0, float(rng.uniform(-0.28, 0.28)), 0.0])
            shards.add(Line(a, b, color=C_AMBER, stroke_width=2.6))

        eq_z = MathTex(r"\Delta f(n) = f(n+1) - f(n) \;\text{(Produktregel bricht)}", font_size=22, color=C_AMBER)
        eq_z.next_to(ax_right, DOWN, buff=0.25)

        self.play(Write(header), Create(divider), run_time=0.9)
        self.play(Create(ax_left), Write(lbl_fq), Create(ax_right), Write(lbl_z), run_time=1.3)
        self.play(Create(p0), Write(eq_p0), Create(z_stems), FadeIn(z_dots), Write(eq_z), run_time=1.5)
        self.wait(0.6)
        self.play(Transform(p0.copy(), p1), ReplacementTransform(eq_p0, eq_p1), Create(shards), run_time=1.4)
        self.wait(0.5)
        self.play(Create(p2), ReplacementTransform(eq_p1, eq_p2), shards.animate.shift(UP * 0.14).set_opacity(0.45), run_time=1.4)
        self.wait(0.9)

        # Übergang zur Lean-4-Fehlerkorrektur (122 Gegenbeispiele -> 0 sorry)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.8)

        lean_title = Text("Lean-4 Corpus · Zero-sorry Transition", font_size=34, color=C_SOFT_WHITE).to_edge(UP, buff=0.55)
        old_box = VGroup(
            RoundedRectangle(width=5.4, height=1.5, corner_radius=0.15, color=C_AMBER, stroke_width=2.5),
            VGroup(
                Text("MasterKernel.lean (legacy sorry)", font_size=24, color=C_AMBER),
                MathTex(r"122\text{ Gegenbeispiele bei } c = 2", font_size=26, color=C_SOFT_WHITE),
            ).arrange(DOWN, buff=0.2),
        ).shift(LEFT * 3.1)

        arrow = Arrow(LEFT * 0.25, RIGHT * 0.25, color=C_GOLD, stroke_width=4, buff=0.05)

        new_box = VGroup(
            RoundedRectangle(width=5.4, height=1.5, corner_radius=0.15, color=C_GOLD, stroke_width=2.8),
            VGroup(
                Text("MasterAssemblyVerified.lean", font_size=24, color=C_GOLD),
                MathTex(r"0\text{ sorry} \;\cdot\; 0\text{ custom axioms}", font_size=26, color=C_SOFT_WHITE),
            ).arrange(DOWN, buff=0.2),
        ).shift(RIGHT * 3.1)

        stats = MathTex(
            r"340\text{ files} \;\cdot\; 4{,}876\text{ theorems} \;\cdot\; 298/298\text{ Prop fields}",
            font_size=28,
            color=C_CYAN,
        ).to_edge(DOWN, buff=1.1)

        self.play(Write(lean_title), FadeIn(old_box, shift=UP * 0.15), run_time=1.2)
        self.wait(0.6)
        self.play(GrowArrow(arrow), FadeIn(new_box, shift=RIGHT * 0.2), run_time=1.2)
        self.play(Write(stats), run_time=1.1)
        self.wait(1.4)


class Act2AdelicBridge(ThreeDScene):
    """Akt 2 (3D): AddCircle 1 -> F_q-Abtastung -> D_1*F_13 Gauß-Helices -> L^2-Nicht-Sättigung."""

    def construct(self):
        self.set_camera_orientation(phi=0 * DEGREES, theta=-90 * DEGREES, zoom=0.92)

        # Fixierte 2D-Overlays im 3D-Raum
        header = Text("02 · Adelic Continuous Bridge", font_size=32, color=C_SOFT_WHITE).to_corner(UL, buff=0.35)
        formula_bridge = MathTex(
            r"(F_q)_{k,x} = \frac{1}{\sqrt{q}} e^{2\pi i k x / q} \quad (\text{AddCircle } 1)",
            font_size=26,
            color=C_CYAN,
        ).to_corner(DL, buff=0.38)
        self.add_fixed_in_frame_mobjects(header, formula_bridge)

        # 1. Kontinuierlicher Torusring AddCircle 1 + stehende Welle e^{2*pi*i*k*x}
        r_ring = 1.9
        base_circle = Circle(radius=r_ring, color=C_CYAN, stroke_width=2.8)
        angles_w = np.linspace(0.0, 2.0 * np.pi, 160)
        wave_pts = [
            np.array([(r_ring + 0.18 * math.sin(5.0 * a)) * math.cos(a),
                      (r_ring + 0.18 * math.sin(5.0 * a)) * math.sin(a),
                      0.12 * math.cos(5.0 * a)])
            for a in angles_w
        ]
        standing_wave = VMobject(color=C_TEAL, stroke_width=2.6)
        standing_wave.set_points_as_corners(wave_pts)

        self.play(Write(header), Write(formula_bridge), Create(base_circle), Create(standing_wave), run_time=1.8)

        # 2. Diskrete Torsionspunkte x/q für q = 5 -> 7 -> 13 mit Fourier-Sehnen
        prev_group = None
        for q_val in (5, 7, 13):
            q_label = MathTex(rf"q = {q_val} \;\subset\; \mathbb{{Z}}/{q_val}\mathbb{{Z}}", font_size=26, color=C_GOLD).to_corner(UR, buff=0.40)
            self.add_fixed_in_frame_mobjects(q_label)

            pts_q = [
                np.array([r_ring * math.cos(2.0 * math.pi * x / q_val),
                          r_ring * math.sin(2.0 * math.pi * x / q_val),
                          0.0])
                for x in range(q_val)
            ]
            dots = VGroup(*[Dot(pt, radius=0.065, color=C_GOLD) for pt in pts_q])
            chords = VGroup()
            for m in (1, 2):
                for x in range(q_val):
                    chords.add(Line(
                        pts_q[x],
                        pts_q[(m * x) % q_val],
                        color=C_VIOLET if m == 1 else C_GOLD,
                        stroke_width=1.4,
                        stroke_opacity=0.55,
                    ))
            grp = VGroup(chords, dots)

            if prev_group is None:
                self.play(FadeIn(q_label), Create(chords), FadeIn(dots), run_time=1.4)
            else:
                self.play(FadeOut(prev_label), FadeOut(prev_group), FadeIn(q_label), Create(chords), FadeIn(dots), run_time=1.2)
            self.wait(0.45)
            prev_group = grp
            prev_label = q_label

        # 3. 3D-Kippbewegung: Quadratische Gauß-Phasen D_1 * F_13 -> 3D-Fresnel-Helices
        formula_gauss = MathTex(
            r"G_k(n) = \frac{1}{\sqrt{13}} \sum_{x=0}^{n-1} \zeta_{13}^{\,x^2 + kx}, \qquad |G_k(13)| = 1",
            font_size=25,
            color=C_GOLD,
        ).to_corner(DL, buff=0.38)
        self.add_fixed_in_frame_mobjects(formula_gauss)
        self.play(FadeOut(formula_bridge), FadeOut(prev_group), FadeOut(standing_wave), FadeIn(formula_gauss), run_time=0.9)

        self.move_camera(phi=66 * DEGREES, theta=-48 * DEGREES, zoom=0.84, run_time=2.2)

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
        self.play(LaggedStart(*[Create(h) for h in helices], lag_ratio=0.18), Create(unit_cap), run_time=2.8)
        self.play(FadeIn(end_dots), run_time=0.6)
        self.begin_ambient_camera_rotation(rate=0.22)
        self.wait(1.6)
        self.stop_ambient_camera_rotation()

        # 4. Pullback: Finite Prime Torus does not saturate L^2
        formula_l2 = MathTex(
            r"\text{finite\_prime\_torus\_does\_not\_saturate\_}L^2 \quad (|k| > 6)",
            font_size=24,
            color=C_CYAN,
        ).to_corner(DL, buff=0.38)
        self.add_fixed_in_frame_mobjects(formula_l2)

        outer_rings = VGroup()
        th_l2 = np.linspace(0.0, 2.0 * np.pi, 140)
        for m in range(7):
            k_mode = 7 + 2 * m
            r_out = 2.65 + m * 0.55
            pts_o = [
                np.array([(r_out + 0.08 * math.cos(k_mode * a)) * math.cos(a),
                          (r_out + 0.08 * math.cos(k_mode * a)) * math.sin(a),
                          0.16 * math.sin(k_mode * a)])
                for a in th_l2
            ]
            ring = VMobject(color=C_CYAN, stroke_width=1.8, stroke_opacity=max(0.22, 0.80 - 0.09 * m))
            ring.set_points_as_corners(pts_o)
            outer_rings.add(ring)

        self.play(FadeOut(formula_gauss), FadeIn(formula_l2), run_time=0.6)
        self.move_camera(phi=56 * DEGREES, theta=-32 * DEGREES, zoom=0.46, run_time=2.0)
        self.play(LaggedStart(*[Create(r) for r in outer_rings], lag_ratio=0.14), run_time=2.4)
        self.wait(1.5)
