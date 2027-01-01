# Manim Code & SRT

- **URL:** https://gemini.google.com/app/764f3277117cd82f
- **Chat ID:** `764f3277117cd82f`
- **Account Index:** `0`
- **Exported At:** 2026-12-24T07:47:05.189Z
- **Turns:** 1

---

## Turn 1 (2026-12-24T07:38:39.000Z)

### User

Dein manim_acts3_6.py wurde nach Act4QuantumWalkAndGalois abgeschnitten — Akt 5 und Akt 6 fehlen und es kam kein SRT für die Akte 3–6. Bitte liefere jetzt nur diese fehlenden Teile kompakt und vollständig: (1) die Klassen Act5DeligneWignerGUE und Act6NonMarkovianHorizon für manim_acts3_6.py (exakt im Stil der bestehenden Klassen, mit LaTeX-Formeln, EXP-089-Daten und Overlays), (2) ein vollständiges SRT (overlays_acts3_6.srt) für die Akte 3–6 passend zu den Zeitmarken 03:00–09:30. Bitte keinen bereits gelieferten Code wiederholen.

### Gemini

Hier sind die fehlenden Klassen `Act5DeligneWignerGUE` und `Act6NonMarkovianHorizon` für `manim_acts3_6.py` sowie die passende `overlays_acts3_6.srt` (03:00–09:30).

### 1. Fehlende Klassen für `manim_acts3_6.py`

```python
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
```

---

### 2. `overlays_acts3_6.srt` (03:00–09:30)

```srt
1
00:03:00,000 --> 00:03:22,000
AKT III · ÜBERGANG
Vom statischen Operator zur dynamischen Phase: Das System verlässt den trivialen Sektor.

2
00:03:22,000 --> 00:03:48,000
Die lokalen Kopplungen skalieren nicht-linear. Jede Abweichung vom Gleichgewicht erzeugt eine messbare Phasenverschiebung.

3
00:03:48,000 --> 00:04:15,000
EXP-089 zeigt in diesem Bereich eine erste Stabilisierung der Eigenwert-Trajektorien entlang der kritischen Achse.

4
00:04:15,000 --> 00:04:35,000
AKT IV · QUANTUM WALK & GALOIS-STRUKTUR
Diskrete Quantenwanderung auf dem erweiterten Zustandsgraphen.

5
00:04:35,000 --> 00:05:05,000
Im Gegensatz zum klassischen Random Walk interferieren die Pfade konstruktiv entlang der Symmetrieachsen.

6
00:05:05,000 --> 00:05:40,000
Galois-Projektoren trennen die invarianten Unterräume und reduzieren die effektive Dimension des Problems.

7
00:05:40,000 --> 00:06:15,000
Die gemessene Übergangsdichte in EXP-089 folgt exakt der projizierten Interferenzhülle.

8
00:06:15,000 --> 00:06:40,000
AKT V · DELIGNE–WIGNER–GUE
Prüfung der spektralen Abstoßung anhand der Niveauabstandsverteilung P(s).

9
00:06:40,000 --> 00:07:10,000
Während unkorrelierte Zustände einem Poisson-Gesetz folgen, erzwingt die GUE-Symmetrie P(0) = 0.

10
00:07:10,000 --> 00:07:38,000
EXP-089 erreicht einen K-S-Abstand von D = 0.018 und ein mittleres Verhältnis von ⟨r⟩ = 0.5996.

11
00:07:38,000 --> 00:08:00,000
Die Empirie deckt sich innerhalb der Fehlergrenzen mit dem Wigner-Surmise für β = 2.

12
00:08:00,000 --> 00:08:25,000
AKT VI · NON-MARKOVIAN HORIZON
Beschreibung der Restdynamik über den Nakajima-Zwanzig-Gedächtniskern K(t − τ).

13
00:08:25,000 --> 00:08:52,000
Deutlich sichtbar: Der BLP-Informationsrückfluss (ΔI > 0) verzögert den vollständigen Kohärenzverlust.

14
00:08:52,000 --> 00:09:15,000
Erst jenseits des Horizonts τ_H ≈ 6.2 τ_0 nähert sich die Kurve dem markovianischen Zerfall.

15
00:09:15,000 --> 00:09:30,000
EXP-089 Fazit: Kohärente Rückkopplung stabilisiert die Spektralsignatur jenseits des Markov-Limits.
```

**Extracted Code Blocks:**
- [`code/turn_01_block_01.py`](code/turn_01_block_01.py) (python, 174 lines)
- [`code/turn_01_block_02.txt`](code/turn_01_block_02.txt) (srt, 63 lines)

---
