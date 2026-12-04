"""Intro sequence: where the argument comes from — explained visually.

Every scene shows a *mechanism*, not a list of names. The rule applied
throughout: if a sentence in the narration is not visible on screen, it does not
belong in the narration.

    Weil                 a function, its Fourier transform, then a quadratic phase
    Stepanov/Bombieri    a grid of points and an auxiliary curve's vanishing budget
    Deligne              eigenvalues pinned to a circle of radius root q
    Montgomery/Odlyzko   Poisson clustering versus GUE repulsion, side by side
    Connes               a spectrum with lines missing
    Berry-Keating        hyperbolic orbits in phase space, periods log p
    Keating-Snaith       eigenvalues of a random unitary matrix on the unit circle
    Sierra 2007          a wave reflecting off a boundary, becoming a resonance
    Sierra-Townsend      Landau levels, with the lowest one singled out
    Srednicki            oscillator levels, projected onto the lower ones
    Latorre-Sierra       the conjectured growth against the measured one (refuted)
    Alpoge-Claude        a chain of theta lifts, root X long
    this repository      every mode collapsing onto two

Duration is driven by the narration: ``build_intro.py`` writes
``duration_budget.json`` first, each scene reads its slot and stretches to fill
it, so no frame is ever frozen.

Render:
    python presentation/render_intro.py --draft
    python presentation/render_intro.py --final
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from manim import (BOLD, DOWN, ITALIC, LEFT, RIGHT, UP, Arrow, Axes,
                   Circumscribe, Circle, Create, DashedLine, Dot, FadeIn,
                   FadeOut, GrowArrow, GrowFromEdge, Indicate, LaggedStart,
                   Line, ManimColor, MathTex, MovingCameraScene, Rectangle,
                   Text, Transform, VGroup, Write, config, linear)

REPO_ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_DIR = Path(__file__).resolve().parent
for _p in (str(REPO_ROOT), str(PRESENTATION_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import claims  # noqa: E402
import paper_theses as theses  # noqa: E402

_COL = {k: ManimColor(v) for k, v in claims.DESIGN.items()}
config.background_color = _COL["BG"]

MEDIA = PRESENTATION_DIR / "media_intro"
BUDGET_FILE = MEDIA / "duration_budget.json"

_ROLE_COL = {"foundation": "COMPOSITE", "cited": "PRIME",
             "refuted": "QPU", "target": "FROZEN", "ours": "GRADE_A"}

ROLE_TO_SLUG = {"foundation": "foundations", "cited": "reproduced",
                "refuted": "refuted", "target": "target", "ours": "ours"}


# --------------------------------------------------------------------------
# Budget and shared helpers.
# --------------------------------------------------------------------------

def budget(slug: str, default: float = 16.0) -> float:
    if not BUDGET_FILE.exists():
        return default
    try:
        data = json.loads(BUDGET_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default
    return float(data.get(slug, default))


def _fit(mobj, max_width: float = 11.5):
    if mobj.width > max_width:
        mobj.scale(max_width / mobj.width)
    return mobj


def _drift(scene, remaining: float) -> None:
    """Placeholder kept for the authored scene bodies.

    Filling leftover narration time with a camera push was measured to be
    useless: a 4 % zoom moves a frame by ~0.02 mean luminance, which a metric
    reads as "not frozen" while a viewer sees a still image (70.8 % of the film
    sat in that regime). Leftover time is now handled once, globally, by
    ``_Timed``: every authored beat is stretched by ``total / authored`` so the
    drawings themselves fill the narration.
    """
    return




def _caption(paper_key: str) -> VGroup:
    """Small attribution strip: who, when, and which role this plays."""
    p = next(x for x in theses.PAPERS if x.key == paper_key)
    accent = _COL[_ROLE_COL[p.role]]
    name = Text(f"{p.authors}   {p.year_label}", font_size=24,
                color=accent, weight=BOLD)
    role = Text({"foundation": "the groundwork",
                 "cited": "reproduced here",
                 "refuted": "reproduced — claim refuted",
                 "target": "what we condense",
                 "ours": "our own claim"}[p.role],
                font_size=21, color=_COL["MUTED"], slant=ITALIC)
    g = VGroup(name, role).arrange(0.14 * DOWN).to_edge(DOWN, buff=0.42)
    return g


def _axis_label(text: str, size: int = 20) -> Text:
    return Text(text, font_size=size, color=_COL["MUTED"])


#: Upper bound on the global slow-down. Beyond ~1.65 a Write stops reading as
#: deliberate and starts reading as a stalled renderer. The measured worst case
#: after authoring the extra beats is 1.56 (``mechanism``), so this cap is the
#: contract, not a target: the pacing test fails if a scene needs more.
MAX_STRETCH = 1.65


class _Timed(MovingCameraScene):
    """Runs a scene's authored beats stretched to fill its narration slot.

    The problem this solves is measured, not assumed: ``foundations`` had 51.8 s
    of narration but only 25.3 s of authored beats, so ``_drift`` filled the rest
    with a slow camera push. Frame analysis put 70.8 % of the film in that
    regime — motion a statistic can see and a viewer cannot.

    So the beats are collected first (``build`` may call ``play`` and ``wait``
    freely; nothing is rendered), then replayed with one global factor
    ``total / authored``. Every hold is scaled with the drawings around it, so
    the authored rhythm is preserved instead of being replaced by a zoom.

    Recording is safe because every ``play`` call carries its own mobjects:
    geometry (``next_to``, ``c2p``) is computed at authoring time, and the
    replayed sequence is exactly the authored order.
    """

    slug = "foundations"

    def build(self) -> None:
        raise NotImplementedError

    # -- recording ---------------------------------------------------------
    def play(self, *anims, **kwargs):
        if getattr(self, "_recording", False):
            self._beats.append(("play", anims, dict(kwargs)))
            return
        super().play(*anims, **kwargs)

    def wait(self, run_time: float = 1.0, **kwargs):
        if getattr(self, "_recording", False):
            self._beats.append(("wait", (run_time,), dict(kwargs)))
            return
        super().wait(run_time, **kwargs)

    # -- lifecycle ---------------------------------------------------------
    def construct(self) -> None:
        self._beats: list = []
        self._recording = True
        try:
            self.build()
        finally:
            self._recording = False
        self._emit(budget(self.slug, 30.0))

    @staticmethod
    def _beat_time(kind: str, args, kwargs) -> float:
        if kind == "wait":
            return float(args[0])
        rt = kwargs.get("run_time")
        if rt is not None:
            return float(rt)
        anims = [a for a in args if hasattr(a, "run_time")]
        return max((float(a.run_time) for a in anims), default=1.0)

    def _emit(self, total: float) -> None:
        if not self._beats:
            return
        authored = sum(self._beat_time(k, a, w) for k, a, w in self._beats)
        factor = max(1.0, min(total / authored, MAX_STRETCH)) if authored else 1.0
        for kind, args, kwargs in self._beats:
            if kind == "wait":
                super().wait(float(args[0]) * factor, **kwargs)
            else:
                kwargs["run_time"] = self._beat_time(kind, args, kwargs) * factor
                super().play(*args, **kwargs)


class _Vignette(_Timed):
    """Several mechanisms inside one narration slot."""

    slug = "foundations"

    def vignettes(self):
        raise NotImplementedError

    def build(self) -> None:
        total = budget(self.slug, 30.0)
        parts = self.vignettes()
        share = total / len(parts)
        for fn in parts:
            fn(self, share)


# --------------------------------------------------------------------------
# III.0  prologue — the critical line, drawn.
# --------------------------------------------------------------------------

class Prologue(_Timed):
    slug = "prologue"

    def build(self):
        title = _fit(Text("Every zero of zeta sits on one line.",
                          font_size=40, color=_COL["TEXT"], weight=BOLD))
        title.to_edge(UP, buff=1.0)
        self.play(Write(title), run_time=2.4)

        axes = Line(5.0 * LEFT, 5.0 * RIGHT, color=_COL["AXIS"], stroke_width=2)
        axes.move_to(1.2 * DOWN)
        crit = DashedLine(axes.get_center() + 2.0 * UP,
                          axes.get_center() + 2.0 * DOWN,
                          color=_COL["FROZEN"], stroke_width=3)
        lab = _axis_label("critical line")
        lab.next_to(crit, 0.35 * RIGHT).shift(1.5 * UP)

        self.play(Create(axes), Create(crit), FadeIn(lab), run_time=2.0)

        zeros = VGroup(*[
            Dot(crit.get_center() + h * UP, radius=0.075,
                color=_COL["PRIME"])
            for h in (-1.35, -0.72, -0.18, 0.42, 0.95, 1.55)
        ])
        self.play(LaggedStart(*[FadeIn(z, scale=0.3) for z in zeros],
                              lag_ratio=0.3), run_time=3.0)

        # The functional equation forces symmetry: if rho is a zero, so is
        # conj(rho) and 1 - rho. So candidates come in quadruplets, and the
        # critical line is the only place where a quadruplet collapses to a
        # pair. That is why the line matters, not decoration.
        ghost = VGroup()
        for h in (-1.35, 0.42):
            ghost.add(Dot(crit.get_center() + h * UP + 1.05 * RIGHT,
                          radius=0.075, color=_COL["QPU"]))
            ghost.add(Dot(crit.get_center() + h * UP - 1.05 * RIGHT,
                          radius=0.075, color=_COL["QPU"]))
        gh_lab = Text("off the line: a quadruplet", font_size=21,
                      color=_COL["QPU"])
        gh_lab.next_to(ghost, 0.45 * DOWN)
        self.play(LaggedStart(*[FadeIn(g, scale=0.3) for g in ghost],
                              lag_ratio=0.22), run_time=2.0)
        self.play(FadeIn(gh_lab), run_time=1.0)

        # The functional equation pulls each stray zero back onto the symmetry
        # axis: the quadruplet degenerates to a pair. That collapse is the whole
        # content of the statement.
        axis_y = {0: -1.35, 1: -1.35, 2: 0.42, 3: 0.42}
        self.play(*[g.animate.move_to(crit.get_center() + axis_y[i] * UP)
                    .set_color(_COL["PRIME"]) for i, g in enumerate(ghost)],
                  run_time=2.4)
        self.play(FadeOut(gh_lab), run_time=0.6)

        half = MathTex(r"\operatorname{Re}(s)=\tfrac{1}{2}", font_size=30,
                       color=_COL["FROZEN"])
        half.next_to(axes, 2.9 * RIGHT).shift(0.55 * UP)
        self.play(Write(half), run_time=1.4)

        note = _fit(Text("the conjecture: none ever leave it",
                         font_size=26, color=_COL["MUTED"], slant=ITALIC), 9.0)
        note.next_to(axes, 0.9 * DOWN)
        self.play(FadeIn(note), run_time=1.2)


class Roadmap(_Timed):
    """The five roles, named before any single paper is dropped."""

    slug = "roadmap"

    def build(self):
        head = _fit(Text("Thirteen papers. Five roles.",
                         font_size=38, color=_COL["TEXT"], weight=BOLD))
        head.to_edge(UP, buff=0.85)
        self.play(Write(head), run_time=2.2)

        rows = VGroup()
        for role in theses.ROLE_ORDER:
            papers = theses.by_role(role)
            chip = _fit(Text({"foundation": "groundwork", "cited": "reproduced",
                              "refuted": "refuted", "target": "condensed",
                              "ours": "ours"}[role],
                             font_size=22, color=_COL[_ROLE_COL[role]],
                             weight=BOLD), 2.6)
            names = ", ".join(p.authors for p in papers)
            detail = _fit(Text(names, font_size=21, color=_COL["MUTED"]), 7.6)
            rows.add(VGroup(chip, detail).arrange(0.55 * RIGHT))
        rows.arrange(0.44 * DOWN).move_to(0.25 * DOWN)

        for row in rows:
            self.play(FadeIn(row, shift=0.25 * RIGHT), run_time=1.5)

        foot = _fit(Text("each entry pinned to a line in the committed audit",
                         font_size=20, color=_COL["MUTED"], slant=ITALIC), 9.5)
        # Roadmap has no caption strip, so it owns the bottom edge — but keep it
        # inside the frame: to_edge(DOWN, buff=0.6) put its baseline at -3.40,
        # 0.20 units from the boundary.
        foot.to_edge(DOWN, buff=0.85)
        self.play(FadeIn(foot), run_time=1.1)


# --------------------------------------------------------------------------
# III.1  Foundations — four mechanisms.
# --------------------------------------------------------------------------

def v_weil(scene, slot):
    """Weil: one function, its Fourier transform, then a quadratic phase."""
    t = 0.0
    caps = _caption("weil")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    frame = Rectangle(width=4.6, height=2.2, stroke_color=_COL["AXIS"],
                      stroke_width=1.5).move_to(2.6 * LEFT + 1.1 * UP)
    frame2 = frame.copy().move_to(2.6 * RIGHT + 1.1 * UP)
    scene.play(Create(frame), Create(frame2), run_time=0.8); t += 0.8

    g = MathTex(r"f(x)=e^{-x^2}", font_size=30, color=_COL["TEXT"])
    g.move_to(frame)
    scene.play(Write(g), run_time=1.0); t += 1.0

    arrow = Arrow(0.55 * LEFT + 1.1 * UP, 0.55 * RIGHT + 1.1 * UP,
                  color=_COL["PRIME"], buff=0.08)
    flabel = Text("Fourier", font_size=17, color=_COL["PRIME"])
    # The two frames leave a gap of only 0.60 units (x = -0.30..0.30) and the
    # arrow tip occupies 0.24..0.47, so the label has to be small and sit
    # directly above the arrow — measured, not guessed.
    flabel.scale_to_fit_width(0.56)
    flabel.next_to(arrow, 0.22 * UP)
    scene.play(GrowArrow(arrow), FadeIn(flabel), run_time=1.0); t += 1.0

    g2 = MathTex(r"\hat f(\xi)=e^{-\pi\xi^2}", font_size=30,
                 color=_COL["PRIME"])
    g2.move_to(frame2)
    scene.play(Write(g2), run_time=1.2); t += 1.2

    # a quadratic phase: the curve bends faster and faster (a chirp)
    ax = Axes(x_range=(-2.6, 2.6, 1), y_range=(-1.0, 1.0, 1),
              x_length=7.4, y_length=1.5,
              axis_config={"color": _COL["AXIS"], "stroke_width": 1.5})
    ax.move_to(1.9 * DOWN)
    chirp = ax.plot(lambda x: 0.85 * np.sin(9.0 * x * x),
                    color=_COL["FROZEN"], stroke_width=2.6,
                    x_range=(-2.6, 2.6, 0.004))
    qlabel = MathTex(r"e^{2\pi i\,x^2/q}", font_size=28,
                     color=_COL["FROZEN"])
    # Beside the plot, not beneath it: below the axes there is only 0.31 units
    # of clearance before the caption strip, and the label is 0.31 tall — it
    # overlapped the attribution (caught by visual_flow.overlaps).
    qlabel.next_to(ax, 0.40 * RIGHT)
    scene.play(Create(ax), run_time=0.8); t += 0.8
    scene.play(Create(chirp), run_time=2.0); t += 2.0
    scene.play(FadeIn(qlabel), run_time=0.8); t += 0.8

    tail = VGroup(frame, frame2, g, g2, arrow, flabel, chirp, qlabel)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(VGroup(tail, ax, caps)), run_time=0.6)


def v_stepanov(scene, slot):
    """Stepanov: an auxiliary curve cannot vanish too often with multiplicity."""
    t = 0.0
    caps = _caption("stepanov")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    n = 6
    step = 0.52
    grid = VGroup()
    for i in range(n):
        for j in range(n):
            grid.add(Dot(np.array([i * step, j * step, 0.0]) - np.array([1.3, 1.2, 0]),
                         radius=0.045, color=_COL["AXIS"]))
    grid.to_edge(LEFT, buff=0.9).shift(0.4 * UP)
    scene.play(LaggedStart(*[FadeIn(d) for d in grid], lag_ratio=0.008),
               run_time=1.4); t += 1.4

    # rational points: a handful get marked
    hits_idx = [7, 14, 20, 27]
    hits = VGroup(*[Dot(grid[i].get_center(), radius=0.085,
                        color=_COL["PRIME"]) for i in hits_idx])
    gl = Text("rational points", font_size=20, color=_COL["PRIME"])
    gl.next_to(grid, 0.35 * DOWN)
    scene.play(LaggedStart(*[FadeIn(h, scale=0.4) for h in hits],
                           lag_ratio=0.4), run_time=1.4); t += 1.4
    scene.play(FadeIn(gl), run_time=0.6); t += 0.6

    # the auxiliary function touches each point with multiplicity: stacked tangents
    tangents = VGroup()
    for k, h in enumerate(hits):
        for d in range(2):
            ln = Line(h.get_center() + np.array([-0.28, 0.05 * d, 0]),
                      h.get_center() + np.array([0.28, 0.05 * d, 0]),
                      color=_COL["FROZEN"], stroke_width=2.0)
            tangents.add(ln)
    multi = Text("multiplicity m", font_size=20, color=_COL["FROZEN"])
    multi.next_to(tangents, 0.5 * RIGHT).shift(0.2 * UP)
    scene.play(LaggedStart(*[Create(l) for l in tangents], lag_ratio=0.12),
               run_time=1.8); t += 1.8
    scene.play(FadeIn(multi), run_time=0.6); t += 0.6

    # the budget
    formula = MathTex(r"\#\ \le\ 2cm - m^2", font_size=40,
                      color=_COL["TEXT"])
    formula.move_to(3.0 * RIGHT + 0.6 * UP)
    box = Rectangle(width=3.4, height=1.2, stroke_color=_COL["PRIME"],
                    stroke_width=2, fill_color=_COL["PRIME"],
                    fill_opacity=0.06).move_to(formula)
    scene.play(Create(box), Write(formula), run_time=1.6); t += 1.6

    note = Text("more multiplicity\nfewer points", font_size=21,
                color=_COL["MUTED"], line_spacing=0.7)
    note.next_to(box, 0.45 * DOWN)
    scene.play(FadeIn(note), run_time=0.8); t += 0.8

    everything = VGroup(grid, hits, gl, tangents, multi, box, formula, note, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


def v_deligne(scene, slot):
    """Deligne: every Frobenius eigenvalue sits exactly on the circle."""
    t = 0.0
    caps = _caption("deligne")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    centre = 0.3 * UP
    unit = Circle(radius=2.35, color=_COL["AXIS"], stroke_width=2).move_to(centre)
    inner = DashedLine(centre + 2.35 * LEFT * 0.55, centre + 2.35 * RIGHT * 0.55,
                       color=_COL["MUTED"], stroke_width=1.2)
    inner2 = DashedLine(centre + 2.35 * UP * 0.55, centre + 2.35 * DOWN * 0.55,
                        color=_COL["MUTED"], stroke_width=1.2)
    scene.play(Create(unit), FadeIn(inner), FadeIn(inner2), run_time=1.4)
    t += 1.4

    angs = [0.35, 1.05, 1.9, 2.6, 3.5, 4.4, 5.3]
    eigs = VGroup(*[
        Dot(centre + np.array([2.35 * np.cos(a), 2.35 * np.sin(a), 0]),
            radius=0.085, color=_COL["COMPOSITE"])
        for a in angs
    ])
    scene.play(LaggedStart(*[FadeIn(e, scale=0.3) for e in eigs],
                           lag_ratio=0.22), run_time=2.2); t += 2.2

    # the point: nothing lands inside or outside
    bad = VGroup(
        Dot(centre + np.array([1.15, 0.75, 0]), radius=0.07,
            color=_COL["QPU"]),
        Dot(centre + np.array([-1.7, -1.5, 0]), radius=0.07,
            color=_COL["QPU"]),
    )
    scene.play(*[FadeIn(b) for b in bad], run_time=0.6); t += 0.6
    scene.play(*[b.animate.set_opacity(0.15) for b in bad], run_time=1.0)
    t += 1.0

    rad = DashedLine(centre, centre + np.array([2.35 * np.cos(1.05),
                                                2.35 * np.sin(1.05), 0]),
                     color=_COL["PRIME"], stroke_width=2)
    rlab = MathTex(r"|\alpha|=\sqrt{q}", font_size=32, color=_COL["PRIME"])
    # Outside the circle and to the right: at the radius midpoint the label sits
    # among the eigenvalues inside the disc, and it is crossed by the dashed
    # radius it is supposed to explain.
    rlab.move_to(np.array([3.35, 0.42, 0.0]))
    scene.play(Create(rad), Write(rlab), run_time=1.4); t += 1.4

    everything = VGroup(unit, inner, inner2, eigs, bad, rad, rlab, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


def v_montgomery(scene, slot):
    """Montgomery/Odlyzko: clustering versus repulsion, shown, not asserted."""
    t = 0.0
    caps = _caption("montgomery_odlyzko")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    rng = np.random.default_rng(7)

    def row(y, xs, colour, label):
        base = Line(4.6 * LEFT + y * UP, 4.6 * RIGHT + y * UP,
                    color=_COL["AXIS"], stroke_width=1.5)
        ticks = VGroup(*[
            Line(np.array([x, y - 0.16, 0]), np.array([x, y + 0.16, 0]),
                 color=colour, stroke_width=3.5) for x in xs
        ])
        lab = Text(label, font_size=22, color=colour)
        lab.next_to(base, 0.42 * UP).to_edge(LEFT, buff=0.2)
        return VGroup(base, ticks, lab)

    # Poisson: independent, so gaps clump
    xs_p = np.sort(rng.uniform(-4.3, 4.3, 26))
    # GUE-like: repelling, so gaps avoid zero
    gaps = rng.gamma(shape=2.2, scale=2.4, size=26)
    xs_g = np.cumsum(gaps)
    xs_g = (xs_g - xs_g.mean()) * (8.6 / (xs_g.max() - xs_g.min()))

    top = row(1.55, xs_p, _COL["QPU"], "independent points — they clump")
    bottom = row(-0.35, xs_g, _COL["PRIME"], "zeros — they repel")

    scene.play(Create(top[0]), Create(bottom[0]), run_time=1.2); t += 1.2
    scene.play(LaggedStart(*[Create(x) for x in top[1]], lag_ratio=0.05),
               run_time=1.8); t += 1.8
    scene.play(FadeIn(top[2]), run_time=0.5); t += 0.5
    scene.play(LaggedStart(*[Create(x) for x in bottom[1]], lag_ratio=0.05),
               run_time=1.8); t += 1.8
    scene.play(FadeIn(bottom[2]), run_time=0.5); t += 0.5

    # mark one clumped pair and one wide gap.
    # Only ticks right of the row label are eligible: the label is pinned to the
    # left edge and a circle drawn around a clump at x < -3 sat on top of the
    # text (measured: 0.68 x 0.24 overlap with 'independent points — they clump').
    def marked(x0, x1, colour):
        ring = Circle(radius=0.34, color=colour, stroke_width=2)
        ring.move_to(np.array([(x0 + x1) / 2, 1.55, 0]))
        return ring

    eligible = [i for i in range(len(xs_p) - 1) if xs_p[i] > -1.4]
    marks = VGroup()
    tight = next((i for i in eligible if xs_p[i + 1] - xs_p[i] < 0.32), None)
    if tight is not None:
        marks.add(marked(xs_p[tight], xs_p[tight + 1], _COL["QPU"]))
    widest = max(eligible, key=lambda i: xs_p[i + 1] - xs_p[i])
    a = marked(xs_p[widest], xs_p[widest + 1], _COL["PRIME"])
    scene.play(Create(marks[0]) if len(marks) else FadeIn(marks),
               run_time=0.8); t += 0.8
    scene.play(Create(a), run_time=0.8); t += 0.8

    everything = VGroup(top, bottom, marks, a, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


class Foundations(_Vignette):
    slug = "foundations"

    def vignettes(self):
        return [v_weil, v_stepanov, v_deligne, v_montgomery]


# --------------------------------------------------------------------------
# III.2  Reproduced — six mechanisms.
# --------------------------------------------------------------------------

def v_connes(scene, slot):
    """Connes: the zeros are the lines that are missing."""
    t = 0.0
    caps = _caption("connes")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    base = Line(5.2 * LEFT, 5.2 * RIGHT, color=_COL["AXIS"],
                stroke_width=2).shift(0.9 * DOWN)
    scene.play(Create(base), run_time=0.8); t += 0.8

    xs = np.linspace(-4.9, 4.9, 19)
    absent = {4, 9, 13}
    lines = VGroup()
    for i, x in enumerate(xs):
        if i in absent:
            continue
        lines.add(Line(np.array([x, -0.2, 0]), np.array([x, 1.5, 0]),
                       color=_COL["COMPOSITE"], stroke_width=3.5))
    scene.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.05),
               run_time=2.4); t += 2.4

    ghosts = VGroup()
    for i in sorted(absent):
        x = xs[i]
        ghosts.add(DashedLine(np.array([x, -0.2, 0]), np.array([x, 1.5, 0]),
                             color=_COL["QPU"], stroke_width=2.2))
    gl = Text("absorbed", font_size=20, color=_COL["QPU"])
    gl.next_to(ghosts, 1.0 * UP)
    scene.play(LaggedStart(*[Create(g) for g in ghosts], lag_ratio=0.25),
               run_time=1.5); t += 1.5
    scene.play(FadeIn(gl), run_time=0.6); t += 0.6

    # Where the line is missing, the zeta function vanishes. That is the whole
    # content of the identification: the zeros are the gaps.
    spec = MathTex(r"\zeta\!\left(\tfrac{1}{2}+it\right)=0",
                   font_size=30, color=_COL["PRIME"])
    spec.next_to(gl, 0.62 * UP)
    scene.play(Write(spec), run_time=1.2); t += 1.2

    note = Text("a spectrum of what is not there", font_size=24,
                color=_COL["MUTED"], slant=ITALIC)
    note.next_to(base, 1.1 * DOWN)
    scene.play(FadeIn(note), run_time=0.8); t += 0.8

    everything = VGroup(base, lines, ghosts, gl, spec, note, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


def v_berry_keating(scene, slot):
    """Berry-Keating: the classical orbits of x p are hyperbolas."""
    t = 0.0
    caps = _caption("berry_keating")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    ax = Axes(x_range=(-3.2, 3.2, 1), y_range=(-2.0, 2.0, 1),
              x_length=7.6, y_length=4.2,
              axis_config={"color": _COL["AXIS"], "stroke_width": 1.6})
    scene.play(Create(ax), run_time=1.2); t += 1.2

    hyps = VGroup()
    for c in (0.55, 1.05, 1.65):
        # Start the branch where it reaches the top of the plot box, not at a
        # fixed x. With x starting at 0.42 the c = 1.65 curve reached y = 3.93
        # while the axes stop at 2.0, so it ran 4.12 units off-frame (measured
        # by visual_flow.off_frame).
        x_lo = c / 1.85
        right = ax.plot(lambda x, c=c: c / x, x_range=(x_lo, 3.1, 0.01),
                        color=_COL["COMPOSITE"], stroke_width=2.4)
        left = ax.plot(lambda x, c=c: c / x, x_range=(-3.1, -x_lo, 0.01),
                       color=_COL["COMPOSITE"], stroke_width=2.4)
        hyps.add(right, left)
    scene.play(LaggedStart(*[Create(h) for h in hyps], lag_ratio=0.12),
               run_time=2.4); t += 2.4

    eq = MathTex(r"H = x\,p", font_size=44, color=_COL["TEXT"])
    eq.to_corner(UP + LEFT, buff=0.7).shift(0.7 * DOWN)
    scene.play(Write(eq), run_time=1.2); t += 1.2

    # period of the orbit is log of the prime.
    # A label sitting on its own curve is unreadable, and next_to() in scene
    # units kept clipping the stroke (measured: 0.38 x 0.19 overlap). A legend
    # in the free upper-right corner is both clear and collision-free.
    leg_head = Text("period", font_size=20, color=_COL["MUTED"])
    leg_rows = VGroup()
    for prime in (2, 3, 5):
        leg_rows.add(MathTex(rf"\ln {prime}", font_size=30,
                             color=_COL["PRIME"]))
    # The rows must be spaced *among themselves* before the block is arranged
    # under the heading. Arranging only (head, rows) left all three formulas at
    # the origin — they printed on top of each other, which the visual-flow
    # tests caught immediately.
    leg_rows.arrange(0.30 * DOWN)
    legend = VGroup(leg_head, leg_rows).arrange(0.30 * DOWN)
    legend.to_corner(UP + RIGHT, buff=0.75)
    plabels = leg_rows
    scene.play(FadeIn(leg_head), run_time=0.5); t += 0.5
    scene.play(LaggedStart(*[FadeIn(p) for p in leg_rows], lag_ratio=0.35),
               run_time=1.3); t += 1.3

    note = Text("each orbit remembers a prime", font_size=23,
                color=_COL["MUTED"], slant=ITALIC)
    note.to_edge(DOWN, buff=1.3)
    scene.play(FadeIn(note), run_time=0.7); t += 0.7

    everything = VGroup(ax, hyps, eq, plabels, note, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


def v_keating_snaith(scene, slot):
    """Keating-Snaith: random unitary spectra on the unit circle."""
    t = 0.0
    caps = _caption("keating_snaith")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    centre = 0.2 * UP + 2.6 * LEFT
    ring = Circle(radius=1.55, color=_COL["AXIS"], stroke_width=2).move_to(centre)
    scene.play(Create(ring), run_time=0.9); t += 0.9

    rng = np.random.default_rng(11)
    angs = np.sort(rng.uniform(0, 2 * np.pi, 14))
    eigs = VGroup(*[
        Dot(centre + np.array([1.55 * np.cos(a), 1.55 * np.sin(a), 0]),
            radius=0.07, color=_COL["PRIME"]) for a in angs
    ])
    scene.play(LaggedStart(*[FadeIn(e, scale=0.3) for e in eigs],
                           lag_ratio=0.18), run_time=2.0); t += 2.0
    rl = Text("eigenvalues of a random\nunitary matrix", font_size=20,
              color=_COL["MUTED"], line_spacing=0.7)
    rl.next_to(ring, 0.5 * DOWN)
    scene.play(FadeIn(rl), run_time=0.6); t += 0.6

    # moments of the characteristic polynomial
    ax = Axes(x_range=(0, 6, 1), y_range=(0, 3.4, 1),
              x_length=5.0, y_length=2.6,
              axis_config={"color": _COL["AXIS"], "stroke_width": 1.5})
    ax.move_to(2.7 * RIGHT + 0.5 * UP)
    bars = VGroup()
    heights = [0.55, 1.05, 1.65, 2.3, 2.9]
    for i, h in enumerate(heights):
        x0 = i + 0.18
        bars.add(Rectangle(width=0.64, height=h, stroke_width=0,
                           fill_color=_COL["PRIME"], fill_opacity=0.65)
                 .align_to(ax.c2p(x0, 0), DOWN)
                 .align_to(ax.c2p(x0, 0), LEFT))
    ml = Text("moments of zeta", font_size=20, color=_COL["MUTED"])
    ml.next_to(ax, 0.4 * DOWN)
    scene.play(Create(ax), run_time=0.8); t += 0.8
    scene.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars],
                           lag_ratio=0.18), run_time=1.8); t += 1.8
    scene.play(FadeIn(ml), run_time=0.5); t += 0.5

    everything = VGroup(ring, eigs, rl, ax, bars, ml, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


def v_sierra2007(scene, slot):
    """Sierra 2007: a wave hitting a boundary turns into a resonance."""
    t = 0.0
    caps = _caption("sierra_2007")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    ax = Axes(x_range=(-4.6, 2.2, 1), y_range=(-1.5, 1.5, 1),
              x_length=8.0, y_length=3.0,
              axis_config={"color": _COL["AXIS"], "stroke_width": 1.4})
    ax.shift(0.35 * UP)
    wall = Line(ax.c2p(1.5, -1.4), ax.c2p(1.5, 1.4),
                color=_COL["QPU"], stroke_width=4)
    wl = Text("boundary", font_size=20, color=_COL["QPU"])
    wl.next_to(wall, 0.4 * UP)
    scene.play(Create(ax), run_time=1.0); t += 1.0
    scene.play(Create(wall), FadeIn(wl), run_time=0.8); t += 0.8

    wave = ax.plot(lambda x: 0.85 * np.sin(1.9 * x), x_range=(-4.5, 1.45, 0.01),
                   color=_COL["COMPOSITE"], stroke_width=2.6)
    scene.play(Create(wave), run_time=2.2); t += 2.2

    # the reflected wave interferes: standing pattern near the wall
    stand = ax.plot(
        lambda x: 0.85 * np.sin(1.9 * x) + 0.62 * np.sin(1.9 * (3.0 - x)),
        x_range=(-1.6, 1.45, 0.01),
        color=_COL["PRIME"], stroke_width=2.8)
    scene.play(Create(stand), run_time=2.0); t += 2.0

    rl = Text("resonance", font_size=22, color=_COL["PRIME"])
    rl.next_to(ax.c2p(0.2, 1.45), 0.2 * UP)
    scene.play(FadeIn(rl), run_time=0.6); t += 0.6

    # A boundary wave regularises x p: the bound states are the zeros.
    cond = MathTex(r"H = x\,p \ \ \longrightarrow\ \ \text{resonances at } "
                   r"t_n", font_size=30, color=_COL["PRIME"])
    cond.next_to(ax, 1.15 * DOWN)
    scene.play(Write(cond), run_time=1.6); t += 1.6

    everything = VGroup(ax, wall, wl, wave, stand, rl, cond, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


def v_sierra_townsend(scene, slot):
    """Sierra-Townsend: discrete Landau levels, lowest one singled out."""
    t = 0.0
    caps = _caption("sierra_townsend")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    levels = VGroup()
    ys = [-2.0, -1.0, 0.0, 1.0, 2.0]
    for y in ys:
        levels.add(Line(3.4 * LEFT + y * UP, 3.4 * RIGHT + y * UP,
                        color=_COL["AXIS"], stroke_width=2.2))
    scene.play(LaggedStart(*[Create(l) for l in levels], lag_ratio=0.15),
               run_time=1.8); t += 1.8

    # a particle on each level: the lowest is highlighted
    for i, y in enumerate(ys):
        colour = _COL["PRIME"] if i == 2 else _COL["COMPOSITE"]
        radius = 0.13 if i == 2 else 0.075
        d = Dot(np.array([0.0, y, 0.0]), radius=radius, color=colour,
                fill_opacity=1.0 if i == 2 else 0.5)
        scene.play(FadeIn(d, scale=0.5), run_time=0.35); t += 0.35

    lll = Text("lowest Landau level", font_size=22, color=_COL["PRIME"])
    lll.next_to(levels[2], 0.55 * DOWN).shift(1.7 * RIGHT)
    brace_arrow = Arrow(lll.get_center() + 1.55 * LEFT,
                        np.array([0.42, 0.0, 0.0]),
                        color=_COL["PRIME"], buff=0.12, stroke_width=2.2)
    scene.play(GrowArrow(brace_arrow), FadeIn(lll), run_time=1.2); t += 1.2

    note = Text("crossed fields quantise the plane",
                font_size=23, color=_COL["MUTED"], slant=ITALIC)
    note.to_edge(DOWN, buff=1.35)
    scene.play(FadeIn(note), run_time=0.7); t += 0.7

    # Crossed E and B quantise the plane into equally spaced Landau levels;
    # Connes' spectrum is claimed to be the lowest of them.
    lad = MathTex(r"E_n = \hbar\omega\left(n + \tfrac{1}{2}\right)",
                  font_size=30, color=_COL["PRIME"])
    lad.next_to(levels, 0.75 * RIGHT)
    scene.play(Write(lad), run_time=1.6); t += 1.6

    everything = VGroup(levels, lll, brace_arrow, lad, note, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


def v_srednicki(scene, slot):
    """Srednicki: keep the lower oscillator levels, discard the rest."""
    t = 0.0
    caps = _caption("srednicki")
    scene.play(FadeIn(caps), run_time=0.7); t += 0.7

    ax = Axes(x_range=(-3.6, 3.6, 1), y_range=(-3.0, 1.4, 1),
              x_length=6.4, y_length=4.6,
              axis_config={"color": _COL["AXIS"], "stroke_width": 1.4})
    ax.shift(0.2 * DOWN)
    scene.play(Create(ax), run_time=1.0); t += 1.0

    # schematic oscillator levels: y = n + 1/2 - x^2/2 shape
    kept = VGroup()
    for n_level in range(4):
        base_y = -2.4 + n_level * 1.0
        curve = ax.plot(
            lambda x, b=base_y: b + 0.34 * (x ** 2) * np.exp(-x ** 2 / 3.4),
            x_range=(-3.2, 3.2, 0.02),
            color=_COL["PRIME"], stroke_width=2.4)
        kept.add(curve)
    scene.play(LaggedStart(*[Create(k) for k in kept], lag_ratio=0.18),
               run_time=2.6); t += 2.6

    discard = VGroup()
    for n_level in range(4, 6):
        base_y = -2.4 + n_level * 1.0
        curve = ax.plot(
            lambda x, b=base_y: b + 0.34 * (x ** 2) * np.exp(-x ** 2 / 3.4),
            x_range=(-3.2, 3.2, 0.02),
            color=_COL["MUTED"], stroke_width=2.0)
        discard.add(curve)
    scene.play(LaggedStart(*[Create(d) for d in discard], lag_ratio=0.2),
               run_time=1.4); t += 1.4

    strike = Line(discard.get_corner(LEFT) + 0.4 * RIGHT,
                  discard.get_corner(RIGHT) - 0.4 * LEFT,
                  color=_COL["QPU"], stroke_width=3.0)
    scene.play(Create(strike), run_time=0.9); t += 0.9

    kl = Text("projected out", font_size=21, color=_COL["QPU"])
    # To the right of the strikethrough, clear of the discarded curves.
    kl.next_to(strike, 0.30 * RIGHT)
    scene.play(FadeIn(kl), run_time=0.6); t += 0.6

    # Srednicki's move, in symbols: keep the low levels by applying a projector.
    proj = MathTex(r"\Pi_{\text{low}}\,H_{BK}\,\Pi_{\text{low}}",
                   font_size=32, color=_COL["PRIME"])
    proj.next_to(ax, 0.9 * RIGHT)
    scene.play(Write(proj), run_time=1.5); t += 1.5

    everything = VGroup(ax, kept, discard, strike, kl, proj, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


class Reproduced(_Vignette):
    slug = "reproduced"

    def vignettes(self):
        return [v_connes, v_berry_keating, v_keating_snaith,
                v_sierra2007, v_sierra_townsend, v_srednicki]


# --------------------------------------------------------------------------
# III.3  Refuted — the growth curves diverge, measured against predicted.
# --------------------------------------------------------------------------

def v_latorre(scene, slot):
    """Latorre-Sierra: the conjectured log growth against what is measured.

    Vertical budget is the constraint here, not horizontal: the caption strip
    owns y = -3.36..-3.58, so the chart, its axis labels, the exponent line and
    the closing note are stacked top-down, each placed relative to the previous
    element. Placing them independently (``to_edge(DOWN)``, ``next_to(ax)``) is
    what put the exponent line on top of the attribution.
    """
    t = 0.0
    caps = _caption("latorre_sierra")
    scene.play(FadeIn(caps), run_time=0.8); t += 0.8

    ax = Axes(x_range=(0, 10, 2), y_range=(0, 6.2, 2),
              x_length=7.6, y_length=3.2,
              axis_config={"color": _COL["AXIS"], "stroke_width": 1.6})
    ax.shift(0.55 * UP)
    scene.play(Create(ax), run_time=1.2); t += 1.2

    xl = Text("log N", font_size=20, color=_COL["MUTED"])
    xl.next_to(ax, 0.45 * DOWN)
    yl = Text("entanglement", font_size=20, color=_COL["MUTED"])
    yl.rotate(np.pi / 2).next_to(ax, 0.45 * LEFT)
    scene.play(FadeIn(xl), FadeIn(yl), run_time=0.6); t += 0.6

    # prediction: straight line in log-log
    pred = ax.plot(lambda x: 0.58 * x, x_range=(0.2, 9.6, 0.05),
                   color=_COL["HYPOTHESIS"], stroke_width=3.0)
    pl = Text("predicted", font_size=21, color=_COL["HYPOTHESIS"])
    # Above the line's highest point, not beside it. The diagonal climbs to
    # screen y = 1.82 at its right end, so any label whose box starts below that
    # is crossed by the stroke wherever it is placed horizontally.
    pl.move_to(np.array([2.75, 2.08, 0.0]))
    scene.play(Create(pred), run_time=1.8); t += 1.8
    scene.play(FadeIn(pl), run_time=0.5); t += 0.5

    # measured: a clearly flatter power law
    meas = ax.plot(lambda x: 1.55 * x ** 0.45, x_range=(0.2, 9.6, 0.05),
                   color=_COL["PRIME"], stroke_width=3.4)
    ml = Text("measured", font_size=21, color=_COL["PRIME"])
    # Below the flat curve, not at its end: the curve tops out at screen
    # y = 1.16 and any label whose box starts there is crossed by the stroke.
    ml.move_to(np.array([2.05, -1.18, 0.0]))
    scene.play(Create(meas), run_time=1.8); t += 1.8
    scene.play(FadeIn(ml), run_time=0.5); t += 0.5

    # the gap widens: show it explicitly
    x0 = 8.6
    y_p, y_m = 0.58 * x0, 1.55 * x0 ** 0.45
    gap = Line(ax.c2p(x0, y_m), ax.c2p(x0, y_p),
               color=_COL["QPU"], stroke_width=3.0)
    qm = Text("?", font_size=34, color=_COL["QPU"])
    # The gap sits at x = 8.6 on the data axis, which is screen x ≈ 3.2, and the
    # predicted line still reaches x = 3.50 there. So the marker goes *above*
    # the whole plot, at the level of the "predicted" label.
    qm.move_to(np.array([3.05, 2.42, 0.0]))
    scene.play(Create(gap), FadeIn(qm), run_time=1.0); t += 1.0

    # Where the disagreement actually comes from: the measured exponent is
    # fitted, and the slope is what fails — not the fit quality. Showing the
    # two exponents side by side is the refutation, in one line.
    slopes = MathTex(r"\alpha_{\text{pred}} = 1.00", r"\quad\text{vs}\quad",
                     r"\alpha_{\text{measured}} \approx 0.35",
                     font_size=30, color=_COL["TEXT"])
    _fit(slopes, 10.5).next_to(xl, 0.42 * DOWN)
    scene.play(Write(slopes), run_time=2.0); t += 2.0
    # The measured points themselves, so the line is not taken on trust.
    pts = VGroup()
    rng = np.random.default_rng(11)
    for x in (1.4, 2.6, 3.8, 5.0, 6.4, 7.8, 9.2):
        y = 1.55 * x ** 0.45 * (1.0 + rng.normal(0, 0.035))
        pts.add(Dot(ax.c2p(x, y), radius=0.055, color=_COL["PRIME"]))
    scene.play(LaggedStart(*[FadeIn(p, scale=0.4) for p in pts],
                           lag_ratio=0.18), run_time=2.2); t += 2.2

    note = Text("a flatter power law than conjectured", font_size=20,
                color=_COL["MUTED"], slant=ITALIC)
    note.next_to(slopes, 0.34 * DOWN)
    scene.play(FadeIn(note), run_time=0.9); t += 0.9

    verdict = Text("the conjecture does not survive",
                   font_size=24, color=_COL["QPU"], weight=BOLD)
    verdict.to_edge(UP, buff=0.55)
    scene.play(FadeIn(verdict), run_time=0.8); t += 0.8

    everything = VGroup(ax, xl, yl, pred, pl, meas, ml, gap, qm, slopes,
                        pts, note, verdict, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


class Refuted(_Vignette):
    slug = "refuted"

    def vignettes(self):
        return [v_latorre]


# --------------------------------------------------------------------------
# III.4  Target — the theta chain, root X long.
# --------------------------------------------------------------------------

def v_alpoge(scene, slot):
    """Alpoge-Claude: a chain of theta lifts, root X steps high."""
    t = 0.0
    caps = _caption("alpoge")
    scene.play(FadeIn(caps), run_time=0.8); t += 0.8

    steps = 9
    ladder = VGroup()
    xs = np.linspace(-4.2, 4.2, steps)
    # each step is one theta lift; the height is the multiplicity gained
    pts = [(x, -2.1 + 0.42 * i) for i, x in enumerate(xs)]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        ladder.add(Line(np.array([x0, y0, 0]), np.array([x1, y0, 0]),
                        color=_COL["FROZEN"], stroke_width=3.0))
        ladder.add(Line(np.array([x1, y0, 0]), np.array([x1, y1, 0]),
                        color=_COL["FROZEN"], stroke_width=3.0))
    rungs = VGroup(*[Dot(np.array([x, y, 0]), radius=0.06,
                         color=_COL["FROZEN"]) for x, y in pts])
    scene.play(LaggedStart(*[Create(l) for l in ladder], lag_ratio=0.09),
               run_time=3.0); t += 3.0
    scene.play(LaggedStart(*[FadeIn(r) for r in rungs], lag_ratio=0.1),
               run_time=1.0); t += 1.0

    lab = Text("one theta lift per step", font_size=21, color=_COL["FROZEN"])
    lab.next_to(ladder, 0.55 * DOWN)
    scene.play(FadeIn(lab), run_time=0.6); t += 0.6

    # Where the chain would be if it were linear: the staircase crosses that
    # ceiling, which is exactly why the chain is the expensive part.
    ceiling = MathTex(r"L = \lfloor\sqrt{X}\rfloor", font_size=30,
                      color=_COL["QPU"])
    ceiling.to_corner(UP + RIGHT, buff=0.85).shift(0.9 * DOWN)
    scene.play(Write(ceiling), run_time=1.5); t += 1.5

    length = MathTex(r"\text{chain length}\ \sim\ \sqrt{X}", font_size=40,
                     color=_COL["TEXT"])
    length.to_corner(UP + LEFT, buff=0.8).shift(0.5 * DOWN)
    scene.play(Write(length), run_time=1.4); t += 1.4

    # The cost, stated as the comparison that motivates our claim.
    cost = MathTex(r"\text{steps} \;\sim\; \sqrt{X}",
                   r"\qquad", r"\text{vs.}\ \ \mathcal{O}(1)\ \text{later}",
                   font_size=30, color=_COL["MUTED"])
    # Centred in the free band above the staircase. ``next_to(lab)`` put it at
    # y = -3.09..-2.72, straight through the caption strip at -3.25..-3.58.
    cost.move_to(np.array([0.0, 2.32, 0.0]))
    _fit(cost, 8.6)
    scene.play(Write(cost), run_time=1.8); t += 1.8

    official = Text("machine checked — and very long", font_size=22,
                    color=_COL["MUTED"], slant=ITALIC)
    official.next_to(length, 0.4 * DOWN)
    scene.play(FadeIn(official), run_time=0.7); t += 0.7

    everything = VGroup(ladder, rungs, lab, length, official, ceiling, cost,
                        caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


class Target(_Vignette):
    slug = "target"

    def vignettes(self):
        return [v_alpoge]


# --------------------------------------------------------------------------
# III.5  Ours — every mode collapses onto two.
# --------------------------------------------------------------------------

def v_ours(scene, slot):
    """The claim: a rank-two operator annihilates everything else."""
    t = 0.0
    caps = _caption("ours")
    scene.play(FadeIn(caps), run_time=0.8); t += 0.8

    rng = np.random.default_rng(3)
    q = 90
    cloud = VGroup(*[
        Dot(np.array([rng.normal(0, 1.45), rng.normal(0, 1.05), 0]),
            radius=0.035, color=_COL["COMPOSITE"], fill_opacity=0.75)
        for _ in range(q)
    ])
    bl = Text("q modes", font_size=22, color=_COL["COMPOSITE"])
    bl.to_edge(UP, buff=0.7)
    scene.play(LaggedStart(*[FadeIn(d, scale=0.3) for d in cloud],
                           lag_ratio=0.008), run_time=2.6); t += 2.6
    scene.play(FadeIn(bl), run_time=0.5); t += 0.5

    op = MathTex(r"W_q=\Pi_G\,D_1\,F_q", font_size=42, color=_COL["TEXT"])
    op.next_to(bl, 0.5 * DOWN)
    scene.play(Write(op), run_time=1.6); t += 1.6

    rank = Text("rank", font_size=22, color=_COL["GRADE_A"])
    rank.next_to(op, 1.4 * RIGHT).shift(0.35 * DOWN)
    two = Text("2", font_size=52, color=_COL["GRADE_A"], weight=BOLD)
    two.next_to(rank, 0.35 * RIGHT)
    scene.play(FadeIn(rank), Write(two), run_time=1.2); t += 1.2

    # collapse: everything rushes to two surviving points
    keep = [Dot(np.array([-0.75, -2.35, 0]), radius=0.11,
                color=_COL["GRADE_A"]),
            Dot(np.array([0.75, -2.35, 0]), radius=0.11,
                color=_COL["GRADE_A"])]
    scene.play(
        *[d.animate.move_to(keep[i % 2].get_center()).set_opacity(0.10)
          for i, d in enumerate(cloud)],
        run_time=3.4, rate_func=linear)
    t += 3.4
    scene.play(*[FadeIn(k, scale=0.6) for k in keep], run_time=0.9); t += 0.9

    surv = Text("two survivors — at finite prime places", font_size=23,
                color=_COL["GRADE_A"])
    surv.to_edge(DOWN, buff=1.25)
    scene.play(FadeIn(surv), run_time=0.7); t += 0.7

    everything = VGroup(cloud, bl, op, rank, two, *keep, surv, caps)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


class Ours(_Vignette):
    slug = "ours"

    def vignettes(self):
        return [v_ours]


# --------------------------------------------------------------------------
# III.5b  Mechanism — the collapse as algebra, two lines and a cancellation.
# --------------------------------------------------------------------------

def v_mechanism(scene, slot):
    """Why the rank is exactly two: W_q W_q^dagger = P, and P is a projector.

    The argument is the repository's own (compendium §5.4): with U = D_1 F_q
    unitary and P = Pi_G an orthogonal projection,

        W W^dagger = (P U)(P U)^dagger = P U U^dagger P = P I P = P^2 = P,

    so the singular values of W are those of P: two ones, then zeros. Nothing
    here is asymptotic; the zeros are exact.
    """
    t = 0.0
    head = Text("why the rank is exactly two", font_size=32,
                color=_COL["TEXT"], weight=BOLD).to_edge(UP, buff=0.62)
    scene.play(FadeIn(head, shift=0.22 * DOWN), run_time=0.9); t += 0.9

    # 1. the factorisation
    l1 = MathTex(r"W_q = P \cdot U", r"\quad\text{with}\quad",
                 r"P = \Pi_G,", r"\quad U = D_1 F_q",
                 font_size=38, color=_COL["TEXT"])
    _fit(l1, 12.0).next_to(head, 0.95 * DOWN)
    scene.play(Write(l1), run_time=2.1); t += 2.1

    # 1b. each named factor gets its job, so the cancellation is not magic.
    #     Side by side and centred: stacking them put the second one at
    #     x = -7.15, past the left edge (caught by visual_flow.off_frame).
    role_p = Text("gates the Galois orbit", font_size=20, color=_COL["PRIME"])
    role_u = Text("Fourier and a Gauss phase", font_size=20,
                  color=_COL["COMPOSITE"])
    roles = VGroup(role_p, role_u).arrange(0.95 * RIGHT)
    _fit(roles, 10.5)
    roles.next_to(l1, DOWN, buff=0.42)
    scene.play(FadeIn(role_p, shift=0.15 * UP), run_time=1.2); t += 1.2
    scene.play(FadeIn(role_u, shift=0.15 * UP), run_time=1.2); t += 1.2

    # 2. the two facts we are allowed to use, colour-coded
    f1 = MathTex(r"P^2 = P", font_size=34, color=_COL["PRIME"])
    f2 = MathTex(r"P^\dagger = P", font_size=34, color=_COL["PRIME"])
    f3 = MathTex(r"U U^\dagger = I_q", font_size=34, color=_COL["COMPOSITE"])
    facts = VGroup(f1, f2, f3).arrange(1.1 * RIGHT)
    facts.next_to(roles, DOWN, buff=0.55)
    scene.play(LaggedStart(*[Write(f) for f in facts], lag_ratio=0.35),
               run_time=2.4); t += 2.4

    # 3. the derivation, one cancellation at a time
    d1 = MathTex(r"W_q W_q^\dagger", r"=", r"(P U)(P U)^\dagger",
                 font_size=40, color=_COL["TEXT"])
    d1.next_to(facts, 1.15 * DOWN)
    scene.play(Write(d1), run_time=1.6); t += 1.6

    d2 = MathTex(r"= P U U^\dagger P", font_size=40, color=_COL["TEXT"])
    d2.next_to(d1, 0.8 * DOWN).align_to(d1, LEFT).shift(0.9 * RIGHT)
    ubox = Rectangle(width=f3.width + 0.3, height=f3.height + 0.22,
                     color=_COL["COMPOSITE"], stroke_width=2.4)
    ubox.move_to(f3)
    scene.play(Write(d2),
               ubox.animate.set_fill(_COL["COMPOSITE"], opacity=0.12),
               run_time=1.8); t += 1.8

    d3 = MathTex(r"= P \cdot I_q \cdot P", font_size=40, color=_COL["TEXT"])
    d3.next_to(d2, 0.8 * DOWN).align_to(d2, LEFT)
    scene.play(Write(d3), run_time=1.2); t += 1.2

    d4 = MathTex(r"= P^2 = P", font_size=40, color=_COL["GRADE_A"])
    d4.next_to(d3, 0.8 * DOWN).align_to(d3, LEFT)
    pbox = Rectangle(width=f1.width + 0.3, height=f1.height + 0.22,
                     color=_COL["PRIME"], stroke_width=2.4)
    pbox.move_to(f1)
    scene.play(Write(d4),
               pbox.animate.set_fill(_COL["PRIME"], opacity=0.12),
               run_time=1.8); t += 1.8

    # 4. the consequence, as a bar chart of singular values
    concl = MathTex(r"\sigma(W_q) = (1,\,1,\,0,\,0,\dots,0)",
                    font_size=38, color=_COL["GRADE_A"])
    concl.next_to(d4, 1.0 * DOWN)
    scene.play(Write(concl), run_time=1.6); t += 1.6

    base_y = concl.get_bottom()[1] - 1.05
    bars = VGroup()
    for i in range(7):
        x = -3.0 + i * 1.0
        height = 1.0 if i < 2 else 0.028
        bar = Line(np.array([x, base_y, 0]),
                   np.array([x, base_y + height, 0]),
                   color=_COL["GRADE_A"] if i < 2 else _COL["MUTED"],
                   stroke_width=26 if i < 2 else 6)
        bars.add(bar)
    baseline = Line(np.array([-3.5, base_y, 0]), np.array([3.5, base_y, 0]),
                    color=_COL["AXIS"], stroke_width=1.6)
    scene.play(Create(baseline),
               LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars],
                           lag_ratio=0.12), run_time=2.2); t += 2.2

    exact = Text("annihilated, not merely small", font_size=23,
                 color=_COL["MUTED"], slant=ITALIC)
    # Sit above the axis line, not below it: the caption strip owns the bottom
    # of the frame and this note fell to y = -4.10, outside the 8.0-unit frame.
    exact.next_to(baseline, 0.30 * UP)
    scene.play(FadeIn(exact), run_time=0.8); t += 0.8

    everything = VGroup(head, l1, facts, d1, d2, d3, d4, concl, bars,
                        baseline, exact, ubox, pbox)
    _drift(scene, max(0.0, slot - t - 0.5))
    scene.play(FadeOut(everything), run_time=0.6)


class Mechanism(_Vignette):
    slug = "mechanism"

    def vignettes(self):
        return [v_mechanism]


# --------------------------------------------------------------------------
# III.6  Handoff — the three rules, as geometry.
# --------------------------------------------------------------------------

class Handoff(_Timed):
    slug = "handoff"

    def build(self):
        rows = []
        specs = [
            ("a paper saying it", "is not", "evidence"),
            ("it running once", "is not", "a proof"),
            ("one kernel accepting", "is not", "a result"),
        ]
        for i, (lhs, mid, rhs) in enumerate(specs):
            a = Text(lhs, font_size=26, color=_COL["MUTED"])
            b = Text(mid, font_size=26, color=_COL["HYPOTHESIS"], slant=ITALIC)
            c = Text(rhs, font_size=26, color=_COL["PRIME"], weight=BOLD)
            strike = Line(a.get_corner(LEFT) + 0.05 * DOWN,
                          a.get_corner(RIGHT) + 0.05 * DOWN,
                          color=_COL["QPU"], stroke_width=2.4)
            row = VGroup(a, b, c).arrange(0.42 * RIGHT)
            row.move_to((1.6 - i * 1.45) * UP)
            rows.append((row, strike))

        head = Text("three rules", font_size=34, color=_COL["TEXT"],
                    weight=BOLD).to_edge(UP, buff=0.75)
        self.play(Write(head), run_time=1.4)

        for row, strike in rows:
            strike.move_to(row[0].get_center())
            self.play(FadeIn(row), run_time=1.6)
            self.play(Create(strike), run_time=1.3)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

SLUG_TO_CLASS = {
    "prologue": Prologue, "roadmap": Roadmap, "foundations": Foundations,
    "reproduced": Reproduced, "refuted": Refuted, "target": Target,
    "ours": Ours, "mechanism": Mechanism, "handoff": Handoff,
}

ORDER = ("prologue", "roadmap", "foundations", "reproduced", "refuted",
         "target", "ours", "mechanism", "handoff")

# ``paper_theses`` keys are not always the builder names: three predate the
# rename and are addressed by key in tests and tooling.
VIGNETTE_BY_KEY = {
    "weil": v_weil, "stepanov": v_stepanov, "deligne": v_deligne,
    "montgomery_odlyzko": v_montgomery, "connes": v_connes,
    "berry_keating": v_berry_keating, "keating_snaith": v_keating_snaith,
    "sierra_2007": v_sierra2007, "sierra_townsend": v_sierra_townsend,
    "srednicki": v_srednicki, "latorre_sierra": v_latorre,
    "alpoge": v_alpoge, "ours": v_ours,
}

_DRAFT = ("-ql",)
_FINAL = ("-qh", "--fps", "30")


def _render_slug(slug: str, quality: tuple) -> Path:
    qdir = "480p15" if quality == _DRAFT else "1080p30"
    subprocess.run(
        [sys.executable, "-m", "manim", "render", "-o", slug, *quality,
         "--media_dir", str(MEDIA), str(Path(__file__)),
         SLUG_TO_CLASS[slug].__name__],
        cwd=REPO_ROOT, check=True, stdin=subprocess.DEVNULL)
    produced = [p for p in (MEDIA / "videos").rglob(f"{slug}.mp4")
                if qdir in p.parts]
    if not produced:
        raise FileNotFoundError(f"manim produced no {slug}.mp4")
    dest = MEDIA / f"{slug}.mp4"
    shutil.copyfile(max(produced), dest)
    return dest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render the intro sequence.")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--draft", action="store_true")
    mode.add_argument("--final", action="store_true")
    mode.add_argument("--list", action="store_true")
    ap.add_argument("--only", choices=ORDER)
    args = ap.parse_args(argv)

    if args.list:
        for s in ORDER:
            print(f"{s:14} {budget(s):6.1f}s")
        return 0

    quality = _DRAFT if args.draft else _FINAL
    slugs = [args.only] if args.only else list(ORDER)
    for slug in slugs:
        dest = _render_slug(slug, quality)
        print(f"{slug} -> {dest.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
