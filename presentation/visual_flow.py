"""Visual-flow analysis: which mobjects are on screen at the same time, and do
their bounding boxes collide?

Why this exists
---------------
Rendering cannot tell you that a caption sits under a curve. A viewer notices in
one frame. So the geometry is inspected directly, and — this is the part that
matters — on a *timeline*. Two labels that never coexist are not a defect; the
same two labels shown simultaneously may well be.

How it works
------------
``_Timed`` records the authored beats instead of drawing them, which means the
whole scene can be walked without a renderer:

1. replay the beats, advancing a clock by each beat's (stretched) run_time;
2. for every animation, find the mobjects it brings in or takes out and record
   the times at which each mobject is present;
3. for each pair present at the same time, test their bounding boxes.

Animation→presence mapping is deliberately evidence-based: ``FadeIn``/``Write``/
``Create`` start presence, ``FadeOut`` ends it. Anything else (``Transform``,
``Indicate``, …) keeps whatever it touched on screen. A mobject that is never
introduced is ignored rather than guessed at.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Iterable

import numpy as np

from manim import MarkupText, MathTex, SingleStringMathTex, Text, Tex

#: Everything manim renders as readable lettering. Groups are expanded to these.
TEXT_CLASSES = (Text, MarkupText, MathTex, Tex, SingleStringMathTex)

# Importing manim pulls in a lot; keep it out of module import time for callers
# that only want the data classes.
logging.getLogger("manim").setLevel(logging.CRITICAL)

#: Default frame for a 16:9 scene at manim's default 8.0 height.
FRAME_HEIGHT = 8.0
FRAME_WIDTH = 14.222

#: Bounding-box overlap (manim units) below which two mobjects are considered
#: merely close, not colliding. Manim font sizes are in points/100, so 0.05 is
#: roughly one pixel at 1080p — below measurement noise.
EPS = 0.05

#: Mobjects whose *longest* dimension is below this are treated as points:
#: dots, ticks and thin lines legitimately sit on top of other shapes. Using the
#: longest side (not the shortest) is what distinguishes a tick — 0.02 wide but
#: 0.04 tall — from a genuinely small label.
POINTLIKE = 0.12


@dataclass
class Presence:
    """One mobject's on-screen lifetime."""

    label: str
    kind: str
    start: float
    end: float = float("inf")
    box: tuple = (0.0, 0.0, 0.0, 0.0)   # left, right, bottom, top
    is_text: bool = False
    is_container: bool = False

    def alive_at(self, t: float, eps: float = 1e-6) -> bool:
        return self.start - eps <= t < self.end - eps

    def width(self) -> float:
        return self.box[1] - self.box[0]

    def height(self) -> float:
        return self.box[3] - self.box[2]


@dataclass
class Collision:
    a: str
    b: str
    t: float
    overlap_x: float
    overlap_y: float
    area: float
    both_text: bool = False

    @property
    def severity(self) -> str:
        """Lettering over lettering is the defect a viewer sees first."""
        return "text" if self.both_text else "graphic"

    def __str__(self) -> str:
        return (f"[{self.severity}] {self.a!r} x {self.b!r} at t={self.t:6.2f}s "
                f"(dx={self.overlap_x:.2f}, dy={self.overlap_y:.2f}, "
                f"area={self.area:.2f})")


def _box(m) -> tuple:
    left = float(m.get_left()[0])
    right = float(m.get_right()[0])
    bottom = float(m.get_bottom()[1])
    top = float(m.get_top()[1])
    return (left, right, bottom, top)


def _label(m) -> str:
    text = getattr(m, "text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()
    tex = getattr(m, "tex_strings", None)
    if tex:
        joined = " ".join(str(t) for t in tex).strip()
        if joined:
            return joined[:60]
    cls = type(m).__name__
    # A VGroup's own name says nothing; its children do.
    kids = getattr(m, "submobjects", None)
    if kids:
        inner = [_label(k) for k in kids]
        inner = [i for i in inner if i and not i.startswith("VGroup")]
        if inner:
            return f"{cls}[{', '.join(inner)[:54]}]"
    return cls


def is_textlike(m) -> bool:
    """True for machine-readable lettering (Text/MathTex/MarkupText…)."""
    if isinstance(m, TEXT_CLASSES):
        return True
    kids = getattr(m, "submobjects", None)
    if kids:
        return any(is_textlike(k) for k in kids)
    return False


def flatten(m, depth: int = 0) -> list:
    """Decompose a mobject into the smallest pieces worth checking.

    A ``VGroup`` spanning half the screen is not a thing that can "overlap" in a
    way a viewer cares about; the *words* inside it are. So groups are expanded
    down to individual text mobjects and to graphics that stand alone. This is
    also what makes collision reports actionable: they name the words.
    """
    kids = getattr(m, "submobjects", None)
    if not kids or depth > 6:
        return [m]
    # A Text/MathTex is atomic even though it has glyph submobjects.
    if isinstance(m, TEXT_CLASSES):
        return [m]
    out = []
    for k in kids:
        out.extend(flatten(k, depth + 1))
    return out or [m]


def iter_animations(anim) -> Iterable:
    """Flatten nested animation groups."""
    kids = getattr(anim, "animations", None)
    if kids is not None:
        for k in kids:
            yield from iter_animations(k)
        return
    yield anim


def _is_container(m) -> bool:
    """True for hollow shapes that are meant to enclose content.

    A ``Rectangle`` used as a frame around a formula is the only case here: it is
    drawn *for* the thing inside it, so the two must not be reported as
    colliding. Solid shapes (a filled bar, a dot) are not containers.
    """
    from manim import Rectangle, RoundedRectangle
    if not isinstance(m, (Rectangle, RoundedRectangle)):
        return False
    # A light tint is still a frame: the repo's formula box uses 0.06, and a
    # 0.05 threshold classified it as a solid shape, so the formula inside it
    # was reported as a collision. Bars sit at 0.65, far above this.
    fill = getattr(m, "fill_opacity", 0.0)
    return fill is None or float(fill) <= 0.15


def _targets(anim) -> list:
    """Mobjects an animation visibly acts on."""
    out = []
    m = getattr(anim, "mobject", None)
    if m is not None:
        out.append(m)
    # _AnimationBuilder (e.g. .animate) holds the mobject differently.
    for attr in ("mobject", "target_mobject"):
        v = getattr(anim, attr, None)
        if v is not None and v is not m:
            out.append(v)
    return out


INTRODUCING = {"FadeIn", "Write", "Create", "GrowFromEdge", "GrowArrow",
               "GrowFromCenter", "DrawBorderThenFill", "ShowPassingFlash",
               "FadeInFrom", "FadeInFromDown", "FadeInFromPoint",
               "GrowFromPoint", "SpinInFromNothing", "Uncreate"}
REMOVING = {"FadeOut", "Uncreate", "ShrinkToCenter", "FadeOutAndShift",
            "FadeOutToPoint", "Unwrite"}


def replay(scene_cls, timeline: float | None = None) -> tuple[list, list]:
    """Replay a scene's beats and return (presence records, animation log).

    ``timeline`` is the stretched total; when omitted the authored sum is used,
    which is enough for collision work because only the *ordering* and the
    simultaneity of animations matter.
    """
    scene = scene_cls.__new__(scene_cls)
    scene._beats = []
    scene._recording = True
    scene.build()

    beats = scene._beats
    authored = sum(scene_cls._beat_time(k, a, w) for k, a, w in beats)
    target = timeline if timeline is not None else authored
    factor = max(1.0, min(target / authored, r_max_stretch())) if authored else 1.0

    clock = 0.0
    presences: list[Presence] = []
    live: dict[int, Presence] = {}
    log = []

    for kind, args, kwargs in beats:
        dur = scene_cls._beat_time(kind, args, kwargs) * factor
        t0, t1 = clock, clock + dur
        log.append((kind, t0, t1))

        for arg in args:
            anims = list(iter_animations(arg)) if hasattr(arg, "animations") \
                else [arg]
            for anim in anims:
                name = type(anim).__name__
                for m in _targets(anim):
                    for leaf in flatten(m):
                        key = id(leaf)
                        if name in INTRODUCING and key not in live:
                            p = Presence(label=_label(leaf), kind=name,
                                         start=t0, box=_box(leaf),
                                         is_text=is_textlike(leaf),
                                         is_container=_is_container(leaf))
                            live[key] = p
                            presences.append(p)
                        if name in REMOVING and key in live:
                            p = live[key]
                            p.end = min(p.end, t1)
                            # refresh the geometry: the exit position is the one
                            # a viewer last saw
                            p.box = _box(leaf)
                            del live[key]
        clock = t1

    return presences, log


def r_max_stretch() -> float:
    import render_intro
    return render_intro.MAX_STRETCH


def overlaps(presences: list[Presence], eps: float = EPS,
             ignore_pointlike: bool = True,
             text_only: bool = False,
             ignore_containment: bool = True) -> list[Collision]:
    """All simultaneous pairs whose boxes intersect by more than ``eps``.

    ``ignore_containment`` skips the case where one mobject's box lies wholly
    inside the other's. That is not a collision but a *container*: a formula
    written inside a framed box is deliberate design, and reporting it buried
    the real defects in noise (10 of 12 remaining hits were this pattern).
    """
    out: list[Collision] = []
    for i, a in enumerate(presences):
        for b in presences[i + 1:]:
            # The text filter runs first: a one-letter label is small but it is
            # still lettering, so "pointlike" must never veto text.
            if text_only and not (a.is_text and b.is_text):
                continue
            # A dot or tick on a shape is not an overlap; a small glyph is.
            if ignore_pointlike and ((_pointlike(a) and not a.is_text)
                                     or (_pointlike(b) and not b.is_text)):
                continue
            lo = max(a.start, b.start)
            hi = min(a.end, b.end)
            if hi <= lo:
                continue
            dx = min(a.box[1], b.box[1]) - max(a.box[0], b.box[0])
            dy = min(a.box[3], b.box[3]) - max(a.box[2], b.box[2])
            if dx <= eps or dy <= eps:
                continue
            if ignore_containment and (_contains(a, b) or _contains(b, a)):
                continue
            out.append(Collision(a=a.label, b=b.label, t=lo,
                                 overlap_x=dx, overlap_y=dy, area=dx * dy,
                                 both_text=a.is_text and b.is_text))
    return out


def _pointlike(p: Presence) -> bool:
    """Small in its longest dimension: a dot, tick or short dash.

    The *longest* side is the criterion, not the shortest: a tick is 0.02 wide
    but 0.32 tall, and judging by its width would call a real mark a point.
    """
    return max(p.width(), p.height()) < POINTLIKE


def _contains(outer: Presence, inner: Presence, slack: float = 0.02) -> bool:
    """True when ``inner`` lies *strictly* inside ``outer``.

    Two guards keep this honest:

    * strictness — identical boxes are a collision, not containment. An earlier
      version accepted equality and silently dropped the worst case: two labels
      printed on top of each other have exactly the same box.
    * container flag — a hollow frame is *meant* to enclose; a filled bar is not.
      A big black rectangle with text on it is a defect, not design.
    """
    if not outer.is_container:
        return False
    if inner.width() > outer.width() - slack \
            or inner.height() > outer.height() - slack:
        return False
    ol, orr, ob, ot = outer.box
    il, ir, ib, it = inner.box
    return (il >= ol - slack and ir <= orr + slack
            and ib >= ob - slack and it <= ot + slack)


def off_frame(presences: list[Presence], margin: float = 0.02) -> list[Presence]:
    """Mobjects whose box leaves the camera frame."""
    bad = []
    hw, hh = FRAME_WIDTH / 2, FRAME_HEIGHT / 2
    for p in presences:
        l, r, bo, to = p.box
        if r > hw + margin or l < -hw - margin or to > hh + margin \
                or bo < -hh - margin:
            bad.append(p)
    return bad


def coverage_ratio(p: Presence) -> float:
    """Fraction of the frame area the mobject covers — a crude 'too big' test."""
    return (p.width() * p.height()) / (FRAME_WIDTH * FRAME_HEIGHT)
