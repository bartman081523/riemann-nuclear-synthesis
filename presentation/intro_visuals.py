"""One visual explanation per paper.

Each builder draws the *mechanism* the paper is about, not a summary of it:

    weil                Fourier transform and a quadratic phase, as generators
    stepanov            a curve over a grid, high-multiplicity vanishing
    deligne             Frobenius eigenvalues constrained to a circle of radius sqrt q
    montgomery_odlyzko  level repulsion against a flat (Poisson) baseline
    connes              a spectrum with lines missing (absorption)
    berry_keating       hyperbolic flow of x*p, an orbit whose period is log p
    keating_snaith      moments of zeta tracking a random-matrix characteristic polynomial
    sierra_2007         a well whose resonances are the zeros
    sierra_townsend     Landau levels, the lowest one singled out
    srednicki           projection onto the lower oscillator levels
    latorre_sierra      the refuted scaling: predicted log N against measured sub-linear
    alpoge              a staircase of root-X theta lifts
    ours                a huge operator collapsing to rank two

Builders are pure animation: they receive a scene, the paper record and the
time slot their narration allows, and return how many seconds they consumed.
The caller spends the remainder on camera drift, so no frame is ever static.

Math is drawn with MathTex; the numbers that appear are the paper's own, and
their provenance is the audit document (see paper_theses.py).
"""

from __future__ import annotations

import math

from manim import (BOLD, DOWN, LEFT, RIGHT, UP, Angle, Arrow, Axes, Brace,
                   Circle, Create, DashedLine, Dot, FadeIn, FadeOut, GrowArrow,
                   LaggedStart, Line, ManimColor, MathTex, Polygon, Rectangle,
                   Text, VGroup, Write, linear)

import claims

_COL = {k: ManimColor(v) for k, v in claims.DESIGN.items()}

ROLE_COL = {
    "foundation": "COMPOSITE",
    "cited": "PRIME",
    "refuted": "QPU",
    "target": "FROZEN",
    "ours": "GRADE_A",
}


def _c(role: str):
    return _COL[ROLE_COL[role]]


def _caption(text: str, color, width: float = 11.0) -> Text:
    t = Text(text, font_size=26, color=color)
    if t.width > width:
        t.scale(width / t.width)
    return t


def _drift(scene, total: float) -> None:
    if total > 0.08:
        scene.play(scene.camera.frame.animate.scale(1.035).shift(0.08 * UP),
                   run_time=total, rate_func=linear)


# --------------------------------------------------------------------------
# Foundation
# --------------------------------------------------------------------------

def vis_weil(scene, paper, slot: float) -> float:
    """A Gaussian, its Fourier transform, and a quadratic phase."""
    col = _c(paper.role)
    head = _caption("Fourier transform + quadratic phase", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head, shift=0.2 * DOWN), run_time=1.0)

    ax_l = Axes(x_range=[0, 6, 1], y_range=[0, 1.2, 0.5], x_length=4.0,
                y_length=2.0, axis_config={"color": _COL["AXIS"]})
    ax_r = Axes(x_range=[0, 6, 1], y_range=[0, 1.2, 0.5], x_length=4.0,
                y_length=2.0, axis_config={"color": _COL["AXIS"]})
    ax_l.move_to(3.4 * LEFT + 0.9 * DOWN)
    ax_r.move_to(3.4 * RIGHT + 0.9 * DOWN)

    g_l = ax_l.plot(lambda x: math.exp(-((x - 3) ** 2) / 0.7), color=col,
                    stroke_width=4)
    g_r = ax_r.plot(lambda x: math.exp(-((x - 3) ** 2) / 0.7), color=col,
                    stroke_width=4)

    scene.play(Create(ax_l), Create(g_l), run_time=1.6)
    f_arrow = Arrow(1.1 * LEFT + 1.2 * DOWN, 1.1 * RIGHT + 1.2 * DOWN,
                    color=_COL["MUTED"], buff=0.1)
    f_lab = MathTex(r"\mathcal{F}", font_size=40,
                    color=_COL["TEXT"]).next_to(f_arrow, 0.28 * UP)
    scene.play(GrowArrow(f_arrow), Write(f_lab), run_time=1.2)
    scene.play(Create(ax_r), Create(g_r), run_time=1.6)

    # A quadratic phase: the parabola is the shear that makes the lift.
    parab = ax_l.plot(lambda x: 0.10 * (x - 3) ** 2, color=_COL["FROZEN"],
                      stroke_width=3)
    d_lab = MathTex(r"D_1:\ x \mapsto e^{2\pi i x^2/q}", font_size=32,
                    color=_COL["FROZEN"]).move_to(0.6 * DOWN)
    scene.play(Create(parab), Write(d_lab), run_time=1.8)

    gen = MathTex(r"W_q = \Pi_G \cdot D_1 \cdot F_q", font_size=40,
                  color=col).move_to(2.9 * DOWN)
    scene.play(Write(gen), run_time=1.4)
    used = 1.0 + 1.6 + 1.2 + 1.6 + 1.8 + 1.4
    scene.play(FadeOut(VGroup(head, ax_l, ax_r, g_l, g_r, f_arrow, f_lab,
                              parab, d_lab, gen)), run_time=0.8)
    return used + 0.8


def vis_stepanov(scene, paper, slot: float) -> float:
    """Points on a curve, and a function vanishing there with multiplicity."""
    col = _c(paper.role)
    head = _caption("vanishing with multiplicity", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    # a grid of field elements, with the curve's points lit
    n = 7
    step = 0.62
    origin = 3.6 * LEFT + 0.4 * DOWN
    grid = VGroup()
    on_curve = {(1, 0), (2, 1), (3, 1), (4, 0), (5, 2), (6, 1)}
    for i in range(n):
        for j in range(n):
            p = origin + i * step * RIGHT + j * step * UP
            if (i, j) in on_curve:
                grid.add(Dot(p, radius=0.085, color=col))
            else:
                grid.add(Dot(p, radius=0.028, color=_COL["AXIS"], fill_opacity=0.5))
    scene.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in grid],
                           lag_ratio=0.02), run_time=2.2)

    # multiplicity shown as stacked rings
    stacks = VGroup()
    heights = [1, 2, 3, 1, 2, 1]
    for (i, j), h in zip(sorted(on_curve), heights):
        base = origin + i * step * RIGHT + j * step * UP
        for k in range(1, h):
            stacks.add(Circle(radius=0.11 + 0.075 * k, color=_COL["FROZEN"],
                              stroke_width=2).move_to(base))
    scene.play(Create(stacks), run_time=2.0)

    brace = Brace(VGroup(grid, stacks), DOWN, color=_COL["MUTED"])
    count = MathTex(r"\#\{f = 0\} \le 2cm - m^2", font_size=38,
                    color=col).next_to(brace, 0.35 * DOWN)
    scene.play(GrowArrow(Arrow(brace.get_top(), brace.get_bottom() + 0.05 * DOWN,
                              color=_COL["MUTED"], buff=0.02)), run_time=0.3)
    scene.play(Write(count), run_time=1.6)

    used = 0.9 + 2.2 + 2.0 + 0.3 + 1.6
    scene.play(FadeOut(VGroup(head, grid, stacks, brace, count)), run_time=0.8)
    return used + 0.8


def vis_deligne(scene, paper, slot: float) -> float:
    """Frobenius eigenvalues pinned to a circle of radius sqrt q."""
    col = _c(paper.role)
    head = _caption("every eigenvalue on one circle", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    centre = 1.6 * LEFT + 0.3 * DOWN
    R = 2.15
    ring = Circle(radius=R, color=col, stroke_width=3).move_to(centre)
    scene.play(Create(ring), run_time=1.6)

    angles = [20, 75, 130, 190, 240, 300, 340]
    dots = VGroup(*[
        Dot(centre + R * (math.cos(math.radians(a)) * RIGHT
                          + math.sin(math.radians(a)) * UP),
            radius=0.075, color=col)
        for a in angles
    ])
    scene.play(LaggedStart(*[FadeIn(d, scale=0.4) for d in dots],
                           lag_ratio=0.15), run_time=2.0)

    radius = Line(centre, centre + R * (math.cos(math.radians(20)) * RIGHT
                                        + math.sin(math.radians(20)) * UP),
                  color=_COL["MUTED"], stroke_width=2)
    r_lab = MathTex(r"\sqrt{q}", font_size=36, color=_COL["MUTED"])
    r_lab.next_to(radius.get_center(), 0.3 * UP)
    scene.play(Create(radius), Write(r_lab), run_time=1.2)

    claim_tex = MathTex(r"|\alpha_i| = \sqrt{q}\ \ \forall i", font_size=40,
                        color=col).move_to(3.2 * RIGHT + 0.6 * UP)
    scene.play(Write(claim_tex), run_time=1.6)

    # nothing escapes: the dots pulse against the ring
    scene.play(ring.animate.set_stroke(width=6), run_time=1.0,
               rate_func=linear)
    used = 0.9 + 1.6 + 2.0 + 1.2 + 1.6 + 1.0
    scene.play(FadeOut(VGroup(head, ring, dots, radius, r_lab, claim_tex)),
               run_time=0.8)
    return used + 0.8


def vis_montgomery(scene, paper, slot: float) -> float:
    """Level repulsion: nothing sits near zero, unlike a Poisson process."""
    col = _c(paper.role)
    head = _caption("the gaps are not random", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    ax_p = Axes(x_range=[0, 2, 0.5], y_range=[0, 1.1, 0.5], x_length=4.4,
                y_length=2.4, axis_config={"color": _COL["AXIS"]})
    ax_g = Axes(x_range=[0, 2, 0.5], y_range=[0, 1.1, 0.5], x_length=4.4,
                y_length=2.4, axis_config={"color": _COL["AXIS"]})
    ax_p.move_to(3.3 * LEFT + 0.5 * DOWN)
    ax_g.move_to(3.3 * RIGHT + 0.5 * DOWN)

    lab_p = _caption("Poisson (independent)", _COL["MUTED"], 4.0)
    lab_p.next_to(ax_p, DOWN, buff=0.45)
    lab_g = _caption("measured zeros", col, 4.0)
    lab_g.next_to(ax_g, DOWN, buff=0.45)

    # Poisson is flat; GUE rises from zero as s^2.
    bars_p = VGroup()
    bars_g = VGroup()
    for i in range(8):
        s = 0.125 + i * 0.25
        h = 0.85
        bars_p.add(Rectangle(width=0.14, height=h, fill_opacity=0.65,
                             stroke_width=0, color=_COL["MUTED"])
                   .move_to(ax_p.c2p(s, h / 2)))
        hg = min(1.05, 0.95 * (s ** 2))
        bars_g.add(Rectangle(width=0.14, height=max(0.02, hg),
                             fill_opacity=0.85, stroke_width=0, color=col)
                   .move_to(ax_g.c2p(s, max(0.02, hg) / 2)))

    scene.play(Create(ax_p), Create(ax_g), FadeIn(lab_p), FadeIn(lab_g),
               run_time=1.6)
    scene.play(LaggedStart(*[FadeIn(b) for b in bars_p], lag_ratio=0.08),
               run_time=1.4)
    scene.play(LaggedStart(*[FadeIn(b) for b in bars_g], lag_ratio=0.12),
               run_time=1.8)

    gap = MathTex(r"P(s \to 0) \to 0", font_size=38, color=col)
    gap.move_to(3.3 * RIGHT + 2.0 * UP)
    scene.play(Write(gap), run_time=1.4)

    used = 0.9 + 1.6 + 1.4 + 1.8 + 1.4
    scene.play(FadeOut(VGroup(head, ax_p, ax_g, lab_p, lab_g, bars_p, bars_g,
                              gap)), run_time=0.8)
    return used + 0.8


# --------------------------------------------------------------------------
# Cited
# --------------------------------------------------------------------------

def vis_connes(scene, paper, slot: float) -> float:
    """A spectrum with lines missing: absorption, not emission."""
    col = _c(paper.role)
    head = _caption("the zeros are absent lines", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    base = Line(5.6 * LEFT + 1.4 * DOWN, 5.6 * RIGHT + 1.4 * DOWN,
                color=_COL["AXIS"], stroke_width=2)
    scene.play(Create(base), run_time=0.8)

    positions = [-4.6, -3.6, -2.4, -1.7, -0.5, 0.6, 1.9, 3.0, 4.2, 5.0]
    present = [0, 1, 3, 4, 6, 8, 9]
    absent = [2, 5, 7]

    for i in positions:
        if i in [positions[k] for k in present]:
            scene.add(Line([i, 1.4 - 0.55, 0], [i, 1.4, 0], color=col,
                           stroke_width=6))
        else:
            scene.add(DashedLine([i, 1.4 - 0.55, 0], [i, 1.4, 0],
                                 color=_COL["MUTED"], stroke_width=2,
                                 dash_length=0.08))
    scene.play(FadeIn(VGroup(*scene.mobjects[2:])), run_time=1.2)

    marks = VGroup()
    for k in absent:
        i = positions[k]
        marks.add(Arrow([i, 1.4 + 0.9, 0], [i, 1.4 + 0.1, 0], color=_COL["QPU"],
                        buff=0.02, stroke_width=3))
    scene.play(LaggedStart(*[GrowArrow(m) for m in marks], lag_ratio=0.25),
               run_time=1.8)

    lab = _caption("the missing lines are the zeros", _COL["QPU"], 11.0)
    lab.move_to(0.3 * DOWN)
    scene.play(Write(lab), run_time=1.4)

    used = 0.9 + 0.8 + 1.2 + 1.8 + 1.4
    scene.play(FadeOut(VGroup(head, base, lab, marks, *scene.mobjects[2:])),
               run_time=0.8)
    return used + 0.8


def vis_berry_keating(scene, paper, slot: float) -> float:
    """Hyperbolic flow of x*p; a closed orbit whose period is log p."""
    col = _c(paper.role)
    head = _caption("periodic orbits of x\u00b7p", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    ax = Axes(x_range=[-3, 3, 1], y_range=[-2.2, 2.2, 1], x_length=6.2,
              y_length=3.4, axis_config={"color": _COL["AXIS"]})
    ax.move_to(0.2 * DOWN)
    scene.play(Create(ax), run_time=1.0)

    # level sets of x*p = const are hyperbolas
    curves = VGroup()
    for E in (0.6, 1.2, 1.8):
        for sign in (1, -1):
            curves.add(ax.plot(lambda t, E=E: E / t, x_range=[0.22, 2.9],
                               color=_COL["MUTED"], stroke_width=2))
            curves.add(ax.plot(lambda t, E=E: -E / t, x_range=[-2.9, -0.22],
                               color=_COL["MUTED"], stroke_width=2))
            curves.add(ax.plot(lambda t, E=E: E / t, x_range=[-2.9, -0.22],
                               color=_COL["AXIS"], stroke_width=1))
            curves.add(ax.plot(lambda t, E=E: -E / t, x_range=[0.22, 2.9],
                               color=_COL["AXIS"], stroke_width=1))
    scene.play(LaggedStart(*[Create(c) for c in curves], lag_ratio=0.05),
               run_time=2.2)

    # one orbit, marked, with its period
    orb = ax.plot(lambda t: 1.2 / t, x_range=[0.45, 2.7], color=col,
                  stroke_width=5)
    p0 = Dot(ax.c2p(0.8, 1.5), radius=0.09, color=col)
    scene.play(Create(orb), FadeIn(p0), run_time=1.6)
    scene.play(p0.animate.move_to(ax.c2p(2.2, 0.55)), run_time=1.6,
               rate_func=linear)

    per = MathTex(r"T_p = \ln p", font_size=40, color=col)
    per.move_to(3.0 * UP + 3.2 * RIGHT)
    scene.play(Write(per), run_time=1.4)

    used = 0.9 + 1.0 + 2.2 + 1.6 + 1.6 + 1.4
    scene.play(FadeOut(VGroup(head, ax, curves, orb, p0, per)), run_time=0.8)
    return used + 0.8


def vis_keating_snaith(scene, paper, slot: float) -> float:
    """Zeta moments tracking a random-matrix characteristic polynomial."""
    col = _c(paper.role)
    head = _caption("moments that match a random matrix", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    ax = Axes(x_range=[0, 5, 1], y_range=[0, 5, 1], x_length=6.0, y_length=3.2,
              axis_config={"color": _COL["AXIS"]})
    ax.move_to(0.3 * DOWN)
    scene.play(Create(ax), run_time=0.9)

    zeta = ax.plot(lambda x: 0.9 * x ** 1.55, x_range=[0.1, 4.6], color=col,
                   stroke_width=4)
    rmt = ax.plot(lambda x: 0.93 * x ** 1.55, x_range=[0.1, 4.6],
                  color=_COL["FROZEN"], stroke_width=3)
    scene.play(Create(zeta), run_time=1.8)
    scene.play(Create(rmt), run_time=1.8)

    m1 = _caption("moments of zeta", col, 3.6).next_to(ax, UP, buff=0.25).shift(1.6 * LEFT)
    m2 = _caption("random unitary matrix", _COL["FROZEN"], 4.2)
    m2.next_to(ax, UP, buff=0.25).shift(1.4 * RIGHT)
    scene.play(FadeIn(m1), FadeIn(m2), run_time=1.2)

    used = 0.9 + 0.9 + 1.8 + 1.8 + 1.2
    scene.play(FadeOut(VGroup(head, ax, zeta, rmt, m1, m2)), run_time=0.8)
    return used + 0.8


def vis_sierra_2007(scene, paper, slot: float) -> float:
    """A well whose resonances sit where the zeros are."""
    col = _c(paper.role)
    head = _caption("resonances of a bounded well", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    ax = Axes(x_range=[-3, 3, 1], y_range=[-1.4, 1.6, 1], x_length=6.4,
              y_length=3.2, axis_config={"color": _COL["AXIS"]})
    ax.move_to(0.2 * DOWN)
    well = Polygon(ax.c2p(-2.4, 1.3), ax.c2p(-2.4, -1.2), ax.c2p(-1.2, -1.2),
                   ax.c2p(0, 0.2), ax.c2p(1.2, -1.2), ax.c2p(2.4, -1.2),
                   ax.c2p(2.4, 1.3), color=_COL["AXIS"], stroke_width=3)
    scene.play(Create(ax), Create(well), run_time=1.6)

    waves = VGroup()
    for k, (amp, freq) in enumerate([(0.55, 2.1), (0.78, 3.4), (0.95, 4.7)]):
        waves.add(ax.plot(
            lambda x, a=amp, f=freq: a * math.sin(f * x) * math.exp(-0.35 * x * x),
            x_range=[-2.1, 2.1], color=col, stroke_width=3))
    scene.play(LaggedStart(*[Create(w) for w in waves], lag_ratio=0.3),
               run_time=2.4)

    peaks = VGroup(*[Dot(ax.c2p(-0.55 + 0.55 * i, 1.12), radius=0.07,
                         color=_COL["QPU"]) for i in range(4)])
    scene.play(LaggedStart(*[FadeIn(p, scale=0.4) for p in peaks],
                           lag_ratio=0.2), run_time=1.6)
    lab = _caption("resonances", _COL["QPU"], 4.0).move_to(3.4 * UP)
    scene.play(FadeIn(lab), run_time=0.9)

    used = 0.9 + 1.6 + 2.4 + 1.6 + 0.9
    scene.play(FadeOut(VGroup(head, ax, well, waves, peaks, lab)), run_time=0.8)
    return used + 0.8


def vis_sierra_townsend(scene, paper, slot: float) -> float:
    """Landau levels; the lowest one is the spectrum Connes saw."""
    col = _c(paper.role)
    head = _caption("crossed fields, one surviving level", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    levels = VGroup()
    ys = [-1.6, -0.75, 0.1, 0.95, 1.8]
    for i, y in enumerate(ys):
        levels.add(Line(5.2 * LEFT + y * UP, 5.2 * RIGHT + y * UP,
                        color=_COL["AXIS"] if i else col,
                        stroke_width=2 if i else 6))
    scene.play(LaggedStart(*[Create(l) for l in levels], lag_ratio=0.15),
               run_time=2.0)

    lowest = levels[0]
    brace = Brace(lowest, DOWN, color=col)
    lab = _caption("lowest Landau level", col, 5.0).next_to(brace, 0.3 * DOWN)
    scene.play(GrowArrow(Arrow(brace.get_top(), brace.get_bottom(),
                              color=col, buff=0.02)), FadeIn(brace))
    scene.play(Write(lab), run_time=1.2)

    # the confining parabola pushes everything else far away
    ax_like_curve = VGroup(Dot(4.6 * LEFT + 1.9 * UP, radius=0.08, color=col),
                           Dot(4.6 * RIGHT + 1.9 * UP, radius=0.08, color=col))
    scene.play(FadeIn(ax_like_curve), run_time=0.9)

    used = 0.9 + 2.0 + 1.2 + 1.2 + 0.9
    scene.play(FadeOut(VGroup(head, levels, brace, lab, ax_like_curve)),
               run_time=0.8)
    return used + 0.8


def vis_srednicki(scene, paper, slot: float) -> float:
    """Projecting the Hamiltonian onto the lower oscillator levels."""
    col = _c(paper.role)
    head = _caption("project onto the lower levels", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    ladder = VGroup()
    for i in range(5):
        y = -1.5 + 0.75 * i
        ladder.add(Line(3.6 * LEFT + y * UP, 0.6 * RIGHT + y * UP,
                        color=_COL["AXIS"], stroke_width=2))
    scene.play(LaggedStart(*[Create(l) for l in ladder], lag_ratio=0.12),
               run_time=1.8)

    keep = VGroup(*ladder[:3])
    drop = VGroup(*ladder[3:])
    scene.play(keep.animate.set_color(col).set_stroke(width=5),
               drop.animate.set_opacity(0.25), run_time=1.8)

    arrow = Arrow(1.2 * RIGHT + 0.9 * UP, 1.2 * RIGHT + -1.2 * UP,
                  color=col, stroke_width=4)
    proj = MathTex(r"\Pi_{\text{low}} H_{BK}", font_size=36, color=col)
    proj.next_to(arrow, 0.5 * RIGHT)
    scene.play(GrowArrow(arrow), Write(proj), run_time=1.6)

    used = 0.9 + 1.8 + 1.8 + 1.6
    scene.play(FadeOut(VGroup(head, ladder, arrow, proj)), run_time=0.8)
    return used + 0.8


# --------------------------------------------------------------------------
# Refuted
# --------------------------------------------------------------------------

def vis_latorre_sierra(scene, paper, slot: float) -> float:
    """The refutation, shown as two curves separating."""
    col = _c(paper.role)
    head = _caption("a scaling that does not hold", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    # left: the prime state as a register with prime positions lit
    n = 16
    bits = VGroup()
    for i in range(n):
        x = -5.2 + i * 0.42
        primes = {2, 3, 5, 7, 11, 13}
        fill = col if (i + 1) in primes else _COL["AXIS"]
        bits.add(Rectangle(width=0.34, height=0.34, stroke_width=1,
                           color=_COL["AXIS"], fill_color=fill,
                           fill_opacity=0.9 if (i + 1) in primes else 0.25)
                  .move_to([x, 1.5, 0]))
    scene.play(LaggedStart(*[FadeIn(b) for b in bits], lag_ratio=0.05),
               run_time=1.6)
    bits_lab = _caption("the prime state", col, 4.0).next_to(bits, DOWN, buff=0.3)
    scene.play(FadeIn(bits_lab), run_time=0.7)

    # right: predicted log N against measured sub-linear growth
    ax = Axes(x_range=[0, 6, 1], y_range=[0, 4, 1], x_length=5.4, y_length=2.8,
              axis_config={"color": _COL["AXIS"]})
    ax.move_to(2.6 * RIGHT + 0.2 * DOWN)
    scene.play(Create(ax), run_time=0.9)

    predicted = ax.plot(lambda x: 0.62 * math.log(1 + x), x_range=[0.1, 5.8],
                        color=_COL["MUTED"], stroke_width=3)
    pred_dash = DashedLine(ax.c2p(0.1, 0.62 * math.log(1.1)),
                           ax.c2p(5.8, 0.62 * math.log(6.8)),
                           color=_COL["MUTED"], stroke_width=3, dash_length=0.1)
    measured = ax.plot(lambda x: 0.62 * (x ** 0.22), x_range=[0.1, 5.8],
                       color=_COL["QPU"], stroke_width=4)
    scene.play(Create(pred_dash), run_time=1.4)
    scene.play(Create(measured), run_time=1.6)

    l1 = _caption("predicted: log N", _COL["MUTED"], 3.4)
    l1.move_to(ax.c2p(1.2, 3.4))
    l2 = _caption("measured: N^0.22", _COL["QPU"], 3.4)
    l2.move_to(ax.c2p(3.4, 0.9))
    scene.play(FadeIn(l1), FadeIn(l2), run_time=1.2)

    stamp = Text("REFUTED", font_size=34, color=_COL["QPU"], weight=BOLD)
    stamp.move_to(ax.c2p(4.4, 2.6)).rotate(-0.12)
    scene.play(Write(stamp), run_time=1.2)

    used = 0.9 + 1.6 + 0.7 + 0.9 + 1.4 + 1.6 + 1.2 + 1.2
    scene.play(FadeOut(VGroup(head, bits, bits_lab, ax, pred_dash, predicted,
                              measured, l1, l2, stamp)), run_time=0.8)
    return used + 0.8


# --------------------------------------------------------------------------
# Target
# --------------------------------------------------------------------------

def vis_alpoge(scene, paper, slot: float) -> float:
    """A staircase of root-X theta lifts."""
    col = _c(paper.role)
    head = _caption("a chain of theta lifts", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    base = Line(5.4 * LEFT + 1.9 * DOWN, 5.4 * RIGHT + 1.9 * DOWN,
                color=_COL["AXIS"], stroke_width=2)
    scene.play(Create(base), run_time=0.7)

    steps = VGroup()
    n = 9
    x = -5.0
    y = -1.9
    for i in range(n):
        w = 0.52
        h = 0.28 + 0.05 * i
        steps.add(Line([x, y, 0], [x, y + h, 0], color=col, stroke_width=3))
        steps.add(Line([x, y + h, 0], [x + w, y + h, 0], color=col,
                       stroke_width=3))
        y += h
        x += w
    scene.play(LaggedStart(*[Create(s) for s in steps], lag_ratio=0.07),
               run_time=2.8)

    ticks = VGroup(*[Dot([-5.0 + 0.52 * i, -1.9, 0], radius=0.045,
                         color=_COL["MUTED"]) for i in range(n)])
    scene.play(FadeIn(ticks), run_time=0.7)

    lab = MathTex(r"L = \lfloor \sqrt{X} \rfloor\ \text{steps}", font_size=38,
                  color=col).move_to(0.9 * DOWN)
    scene.play(Write(lab), run_time=1.5)

    size = _caption("and it is enormous", _COL["MUTED"], 6.0)
    size.move_to(2.3 * DOWN)
    scene.play(FadeIn(size), run_time=1.0)

    used = 0.9 + 0.7 + 2.8 + 0.7 + 1.5 + 1.0
    scene.play(FadeOut(VGroup(head, base, steps, ticks, lab, size)),
               run_time=0.8)
    return used + 0.8


# --------------------------------------------------------------------------
# Ours
# --------------------------------------------------------------------------

def vis_ours(scene, paper, slot: float) -> float:
    """A huge operator, and the two dimensions that survive."""
    col = _c(paper.role)
    head = _caption("everything collapses to rank two", col).to_edge(UP, buff=0.7)
    scene.play(FadeIn(head), run_time=0.9)

    # a dense q x q grid, then the non-trivial modes are struck out
    side = 7
    cell = 0.42
    origin = 5.0 * LEFT + 1.1 * UP
    cells = VGroup()
    for i in range(side):
        for j in range(side):
            cells.add(Rectangle(
                width=cell * 0.9, height=cell * 0.9, stroke_width=1,
                color=_COL["AXIS"], fill_color=col, fill_opacity=0.55)
                .move_to(origin + i * cell * RIGHT + j * cell * DOWN))
    scene.play(LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.012),
               run_time=2.6)

    dim_lab = _caption("dimension q", _COL["MUTED"], 4.0)
    dim_lab.next_to(cells, DOWN, buff=0.35)
    scene.play(FadeIn(dim_lab), run_time=0.7)

    # annihilate all but two
    keep = {cells[0], cells[1]}
    rest = [c for c in cells if c not in keep]
    scene.play(*[c.animate.set_opacity(0.06).set_stroke(color=_COL["AXIS"])
                 for c in rest], run_time=2.2)
    scene.play(*[c.animate.set_color(col).set_fill(opacity=0.95)
                 for c in keep], run_time=1.0)

    strike = MathTex(r"q - 2\ \text{modes annihilated}", font_size=34,
                     color=_COL["QPU"])
    strike.move_to(1.2 * UP + 2.4 * RIGHT)
    scene.play(Write(strike), run_time=1.4)

    rank = MathTex(r"\operatorname{rank} W_q = 2", font_size=44, color=col)
    rank.move_to(2.6 * DOWN)
    scene.play(Write(rank), run_time=1.5)

    used = 0.9 + 2.6 + 0.7 + 2.2 + 1.0 + 1.4 + 1.5
    scene.play(FadeOut(VGroup(head, cells, dim_lab, strike, rank)), run_time=0.8)
    return used + 0.8


VISUALS = {
    "weil": vis_weil,
    "stepanov": vis_stepanov,
    "deligne": vis_deligne,
    "montgomery_odlyzko": vis_montgomery,
    "connes": vis_connes,
    "berry_keating": vis_berry_keating,
    "keating_snaith": vis_keating_snaith,
    "sierra_2007": vis_sierra_2007,
    "sierra_townsend": vis_sierra_townsend,
    "srednicki": vis_srednicki,
    "latorre_sierra": vis_latorre_sierra,
    "alpoge": vis_alpoge,
    "ours": vis_ours,
}


def play(scene, paper, slot: float) -> float:
    """Draw this paper's mechanism, then drift for the remaining time."""
    builder = VISUALS[paper.key]
    used = builder(scene, paper, slot)
    _drift(scene, max(0.0, slot - used))
    return used
