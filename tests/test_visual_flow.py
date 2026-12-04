"""Visual-flow tests: lettering must not sit on lettering, nothing off-frame.

Why these exist
---------------
A rendered frame cannot tell you that a caption is buried under a formula, and
reviewing 240 s of video by eye does not scale. So the check is geometric and
happens on a timeline: ``presentation.visual_flow`` replays each scene's authored
beats without a renderer, records when every mobject is on screen, and compares
bounding boxes of the mobjects that coexist.

The engine is tested too (``TestEngine``) — otherwise a bug in the checker would
look like a clean film. Synthetic cases pin the positive and negative branches.

What is allowed
---------------
Two overlap patterns are deliberate and are listed in ``ALLOWED``:

* an arrow tip touching the thing it points at — an arrow that does not touch
  its target is not pointing;
* a dot inside a circle — a marker drawn on a unit circle sits, by definition,
  on the circle's stroke.

Every entry needs a reason. A new collision fails the suite, which is the point:
the allowlist is the record of what was consciously accepted.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_DIR = REPO_ROOT / "presentation"
for _p in (str(REPO_ROOT), str(PRESENTATION_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import render_intro  # noqa: E402
from presentation import visual_flow as vf  # noqa: E402

# Deliberate overlaps. Key: (scene, sorted label pair) -> reason.
#
# Only shapes whose overlap carries meaning belong here. A curve crossing another
# curve inside one plot is unavoidable (a predicted and a measured power law must
# meet); an arrow head must touch its target; a marker dot lies on the circle it
# marks. Lettering never appears: text on text or text on graphics is the defect
# this suite exists to catch.
ALLOWED = {
    ("foundations", ("ArrowTriangleFilledTip", "ParametricFunction")):
        "an arrow head touches the curve it indicates",
    ("foundations", ("ArrowTriangleFilledTip", "Rectangle")):
        "an arrow head touches the box it points into",
    ("foundations", ("Circle", "Dot")):
        "a marker dot drawn on a unit circle lies on its stroke",
    ("reproduced", ("ParametricFunction", "ParametricFunction")):
        "the c/x branches of one Hamiltonian cross in phase space",
    ("reproduced", ("Circle", "Dot")):
        "eigenvalues of a random unitary matrix lie on the unit circle",
    ("reproduced", ("Dot", "Dot")):
        "eigenvalues near each other on the unit circle",
    ("reproduced", ("ArrowTriangleFilledTip", "Dot")):
        "the axis arrow tip reaches the outermost eigenvalue",
    ("refuted", ("ParametricFunction", "ParametricFunction")):
        "predicted and measured power laws necessarily meet",
}

needs_latex = pytest.mark.skipif(
    __import__("shutil").which("latex") is None,
    reason="MathTex needs LaTeX to build the mobjects")


def _presences(slug: str):
    return vf.replay(render_intro.SLUG_TO_CLASS[slug])[0]


def _key(slug: str, a: str, b: str) -> tuple:
    return (slug, tuple(sorted((a, b))))


# --------------------------------------------------------------------------
# The engine itself — synthetic, so a checker bug cannot masquerade as a pass.
# --------------------------------------------------------------------------

class TestEngine:
    def _p(self, label, box, start=0.0, end=10.0, text=False, container=False):
        return vf.Presence(label=label, kind="FadeIn", start=start, end=end,
                           box=box, is_text=text, is_container=container)

    def test_identical_boxes_collide(self):
        """Two labels printed on the same spot have identical boxes — and that
        is the worst case, so equality must never be read as containment."""
        a = self._p("A", (0, 1, 0, 1), text=True)
        b = self._p("B", (0, 1, 0, 1), text=True)
        assert len(vf.overlaps([a, b])) == 1

    def test_disjoint_boxes_do_not_collide(self):
        a = self._p("A", (0, 1, 0, 1))
        b = self._p("B", (2, 3, 0, 1))
        assert vf.overlaps([a, b]) == []

    def test_sequential_lifetimes_do_not_collide(self):
        """Two labels at the same spot, one after the other, are fine."""
        a = self._p("A", (0, 1, 0, 1), start=0.0, end=5.0)
        b = self._p("B", (0, 1, 0, 1), start=5.0, end=10.0)
        assert vf.overlaps([a, b]) == []

    def test_touching_edges_do_not_collide(self):
        """Boxes that merely share an edge are adjacent, not overlapping."""
        a = self._p("A", (0, 1, 0, 1))
        b = self._p("B", (1, 2, 0, 1))
        assert vf.overlaps([a, b]) == []

    def test_containment_in_a_frame_is_not_a_collision(self):
        """A formula inside a framed box is design, not a defect."""
        outer = self._p("Frame", (-2, 2, -1, 1), container=True)
        inner = self._p("f(x)", (-0.5, 0.5, -0.2, 0.2), text=True)
        assert vf.overlaps([outer, inner]) == []
        assert len(vf.overlaps([outer, inner],
                               ignore_containment=False)) == 1

    def test_a_solid_shape_is_not_a_container(self):
        """Text buried in a filled bar is a defect, not containment."""
        solid = self._p("Bar", (-2, 2, -1, 1))        # container=False
        inner = self._p("label", (-0.3, 0.3, -0.1, 0.1), text=True)
        assert len(vf.overlaps([solid, inner])) == 1

    def test_pointlike_is_ignored_by_default(self):
        """A dot sitting on a shape is not an overlap.

        A dot of radius 0.05 measures 0.10 across, below the 0.12 threshold; a
        tick of 0.32 across does not, and should still be reported when it
        covers something substantial.
        """
        area = self._p("Shape", (-5, 5, -2, 2))
        # 0.08 across: above EPS (0.05), so the pair really does intersect, yet
        # below POINTLIKE (0.12) so the point filter applies. A 0.05 dot would
        # land exactly on EPS and test nothing.
        dot = self._p("Dot", (0, 0.08, 0, 0.08))
        assert max(dot.width(), dot.height()) < vf.POINTLIKE
        assert vf.overlaps([area, dot]) == []
        assert len(vf.overlaps([area, dot], ignore_pointlike=False)) == 1

    def test_text_only_filters_graphics(self):
        """A one-letter label is small but it is still lettering."""
        t = self._p("word", (0, 1, 0, 1), text=True)
        g = self._p("Curve", (0, 1, 0, 1))
        assert vf.overlaps([t, g], text_only=True) == []
        assert len(vf.overlaps([t, g], text_only=False)) == 1

    def test_small_text_still_counts(self):
        """``text_only`` must not let the pointlike filter veto lettering.

        A one-character label is smaller than the pointlike threshold but it is
        still something a viewer must read, so it is reported.
        """
        tiny = self._p("?", (0, 0.09, 0, 0.09), text=True)
        other = self._p("Label", (0, 1, 0, 1), text=True)
        assert max(tiny.width(), tiny.height()) < vf.POINTLIKE
        assert len(vf.overlaps([tiny, other], text_only=True)) == 1

    def test_off_frame_detects_each_edge(self):
        hw, hh = vf.FRAME_WIDTH / 2, vf.FRAME_HEIGHT / 2
        for box in ((hw, hw + 1, 0, 1), (-hw - 1, -hw, 0, 1),
                    (0, 1, hh, hh + 1), (0, 1, -hh - 1, -hh)):
            assert len(vf.off_frame([self._p("X", box)])) == 1, box

    def test_inside_frame_passes(self):
        assert vf.off_frame([self._p("X", (-3, 3, -3, 3))]) == []

    def test_containment_helper_edges(self):
        outer = self._p("O", (-1, 1, -1, 1), container=True)
        same = self._p("S", (-1, 1, -1, 1))
        bigger = self._p("B", (-2, 2, -2, 2))
        assert vf._contains(outer, same) is False, "equal boxes are a collision"
        assert vf._contains(outer, bigger) is False, "inner bigger than outer"
        assert vf._contains(outer, self._p("i", (-0.5, 0.5, -0.5, 0.5)))


# --------------------------------------------------------------------------
# Real scenes.
# --------------------------------------------------------------------------

@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_every_scene_yields_presences(slug):
    """Sanity: the engine must actually see the scene's content."""
    pres = _presences(slug)
    assert pres, f"{slug}: replay produced no mobjects at all"
    assert any(p.is_text for p in pres), f"{slug}: no lettering detected"


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_no_two_texts_overlap(slug):
    """Lettering on lettering is the defect a viewer notices first."""
    bad = vf.overlaps(_presences(slug), text_only=True)
    assert not bad, (f"{slug}: {len(bad)} overlapping text pairs, e.g. "
                     + "; ".join(str(c) for c in bad[:4]))


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_no_lettering_sits_on_graphics(slug):
    """Text must not be crossed by a curve, axis or box either."""
    bad = [c for c in vf.overlaps(_presences(slug))
           if c.a != c.b and _key(slug, c.a, c.b) not in ALLOWED
           and (c.both_text or _is_lettered(c))]
    assert not bad, (f"{slug}: lettering overlaps graphics: "
                     + "; ".join(str(c) for c in bad[:4]))


def _is_lettered(collision) -> bool:
    """True when exactly one side is a text label (heuristic on the label)."""
    def looks_text(label: str) -> bool:
        if label.startswith(("Text", "MathTex", "Markup", "SingleString")):
            return True
        # Camel-case identifiers are class names; the rest are words or TeX.
        if label[:1].isupper() and " " not in label and "\\" not in label \
                and label.isalnum():
            return False
        return any(ch.isalpha() for ch in label) and not label.endswith("Tip")

    return looks_text(collision.a) ^ looks_text(collision.b)


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_nothing_leaves_the_frame(slug):
    """Content outside the camera is content the viewer never sees."""
    bad = vf.off_frame(_presences(slug))
    assert not bad, (f"{slug}: {len(bad)} mobjects outside the frame: "
                     + "; ".join(f"{p.label[:28]!r} box={tuple(round(v, 2) for v in p.box)}"
                                 for p in bad[:4]))


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_graphic_overlaps_are_all_accounted_for(slug):
    """Any intersection not on the allowlist is a new, unreviewed collision."""
    bad = [c for c in vf.overlaps(_presences(slug))
           if _key(slug, c.a, c.b) not in ALLOWED]
    assert not bad, (
        f"{slug}: {len(bad)} unreviewed overlaps — fix the layout, or add the "
        f"pair to ALLOWED with a reason: "
        + "; ".join(str(c) for c in bad[:4]))


def test_allowlist_has_no_stale_entries():
    """A reason for a collision that no longer happens is dead weight."""
    seen = set()
    for slug in render_intro.ORDER:
        for c in vf.overlaps(_presences(slug)):
            seen.add(_key(slug, c.a, c.b))
    stale = [k for k in ALLOWED if k not in seen]
    assert not stale, f"stale allowlist entries: {stale}"


# --------------------------------------------------------------------------
# Composition: the frame must breathe, and text must be readable.
# --------------------------------------------------------------------------

@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_no_text_collides_with_the_caption_strip(slug):
    """The attribution line must stay readable.

    This is *not* a "nothing below y = -3.2" rule — a scene without a caption
    (roadmap) legitimately owns the bottom edge, and text may sit low as long as
    it stays inside the frame. What must never happen is lettering printed on
    the citation itself, so the check looks for real box overlap with a caption
    presence rather than at a fixed y.
    """
    pres = _presences(slug)
    caps = [p for p in pres if p.is_text and _looks_like_caption(p.label)]
    if not caps:
        pytest.skip(f"{slug}: no caption strip in this scene")
    hits = [c for c in vf.overlaps(pres, text_only=True)
            if any(c.a == k.label or c.b == k.label for k in caps)]
    assert not hits, (f"{slug}: lettering over the citation: "
                      + "; ".join(str(c) for c in hits[:4]))


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_low_text_stays_inside_the_frame(slug):
    """Text near the bottom edge is fine; text past it is not."""
    hh = vf.FRAME_HEIGHT / 2
    clipped = [p for p in _presences(slug) if p.is_text and p.box[2] < -hh]
    assert not clipped, (
        f"{slug}: text below the frame: "
        + "; ".join(f"{p.label[:30]!r} bottom={p.box[2]:.2f}" for p in clipped[:4]))


def _looks_like_caption(label: str) -> bool:
    words = ("the groundwork", "reproduced", "refuted", "what we condense",
             "our own claim", "groundwork")
    flat = label.replace(" ", "").lower()
    return any(w.replace(" ", "") in flat for w in words) \
        or any(ch.isdigit() for ch in label)


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_frame_is_not_overfull(slug):
    """No single mobject may eat the frame — the camera needs room to breathe."""
    worst = max((vf.coverage_ratio(p) for p in _presences(slug)), default=0.0)
    assert worst < 0.75, f"{slug}: one mobject covers {worst:.0%} of the frame"


def _reading_units(label: str) -> int:
    """How many things must be read: words for prose, groups for formulas.

    Splitting a TeX formula on whitespace counts every ``\\,`` and ``\\quad`` as
    a word, so ``H = x\\,p \\longrightarrow \\text{resonances at } t_n`` looked
    like eleven words needing three seconds and was flagged as unreadable. A
    formula is read as a handful of groups instead.
    """
    flat = label.strip()
    if "\\" in flat or flat.startswith("$"):
        groups = [g for g in flat.replace("\\quad", " ").replace("\\,", " ").split()
                  if g.strip() and g.strip() not in {"=", "+", "-", "\\"}]
        return max(1, min(5, len(groups) // 2 + 1))
    return max(1, len(flat.split()))


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_lettering_stays_long_enough_to_read(slug):
    """Brief text is unreadable however correct its position.

    0.28 s per reading unit is a conservative lower bound; below it a label
    flickers past and the narration refers to something already gone.
    """
    too_brief = []
    for p in _presences(slug):
        if not p.is_text or not p.label.strip():
            continue
        if _looks_like_caption(p.label):
            continue
        units = _reading_units(p.label)
        shown = p.end - p.start
        if np.isfinite(shown) and shown < 0.28 * units:
            too_brief.append((p.label[:28], round(shown, 2), units))
    assert not too_brief, (
        f"{slug}: lettering shown too briefly (label, seconds, units): "
        f"{too_brief[:5]}")


@needs_latex
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_something_changes_regularly(slug):
    """Visual flow: no long stretch where nothing new enters or leaves.

    Measured on the presence timeline rather than on pixels, because a slow
    camera zoom changes pixels without adding information.
    """
    pres = _presences(slug)
    events = sorted([p.start for p in pres] + [p.end for p in pres
                                               if np.isfinite(p.end)])
    if len(events) < 2:
        pytest.skip(f"{slug}: too little activity to judge")
    gaps = np.diff(events)
    longest = float(gaps.max()) if len(gaps) else 0.0
    assert longest <= 7.0, (
        f"{slug}: {longest:.1f}s with nothing entering or leaving the frame")
