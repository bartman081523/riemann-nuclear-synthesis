"""Regression test for the pacing defect that made the film look frozen.

Measured history:

    40 %   fixed ``wait()`` calls shorter than the narration
    16.9 % a ``_drift`` camera push filling the difference
    70.8 % of the film ended up in "drift-only" territory — frames differ, but
           only by ~0.02 mean luminance, because a 4 % zoom moves nothing a
           viewer can see. The metric said "not frozen"; the eye said "still".

The fix is structural: ``render_intro._Timed`` records the authored beats and
replays them with one global factor ``narration / authored``. So the invariant
that actually matters is not "frames differ" but:

    every scene's authored beats, stretched by at most MAX_STRETCH,
    must cover its narration slot.

If a scene is authored too thin, this fails and the film would fall back on
zoom-to-fill — which is exactly the defect this test exists to prevent.
"""

from __future__ import annotations

import json
import logging
import shutil
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_DIR = REPO_ROOT / "presentation"
for _p in (str(REPO_ROOT), str(PRESENTATION_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import render_intro  # noqa: E402

MEDIA = PRESENTATION_DIR / "media_intro"
BUDGET = MEDIA / "duration_budget.json"


def _authored(cls) -> float:
    """Sum of the scene's authored beat times, without rendering anything."""
    logging.disable(logging.CRITICAL)
    try:
        scene = cls.__new__(cls)
        scene._beats = []
        scene._recording = True
        scene.build()
        return sum(cls._beat_time(k, a, w) for k, a, w in scene._beats)
    finally:
        logging.disable(logging.NOTSET)


def _budget() -> dict:
    if not BUDGET.exists():
        pytest.skip("duration_budget.json not built yet")
    return json.loads(BUDGET.read_text(encoding="utf-8"))


needs_latex = pytest.mark.skipif(
    shutil.which("latex") is None,
    reason="MathTex needs a LaTeX installation to measure authored beats")


needs_budget = pytest.mark.skipif(
    not BUDGET.exists(), reason="duration_budget.json not built yet")


@needs_latex
@needs_budget
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_authored_beats_can_cover_the_narration(slug):
    """A scene must not need more stretch than the pacing cap allows."""
    slot = _budget().get(slug)
    if slot is None:
        pytest.fail(f"{slug} is in ORDER but has no narration budget")
    authored = _authored(render_intro.SLUG_TO_CLASS[slug])
    assert authored > 0.0, f"{slug} authored no beats at all"
    factor = slot / authored
    assert factor <= render_intro.MAX_STRETCH + 0.01, (
        f"{slug}: {authored:.1f}s of authored animation for {slot:.1f}s of "
        f"narration needs a {factor:.2f}x stretch, above the "
        f"{render_intro.MAX_STRETCH}x cap — author more beats instead of "
        f"stretching, and never fill the gap with a camera zoom")


@needs_latex
@needs_budget
@pytest.mark.parametrize("slug", render_intro.ORDER)
def test_no_scene_relies_on_the_drift_placeholder(slug):
    """``_drift`` must stay a no-op; anything else reintroduces the defect."""
    import ast

    tree = ast.parse((PRESENTATION_DIR / "render_intro.py").read_text(
        encoding="utf-8"))
    fn = next((n for n in ast.walk(tree)
               if isinstance(n, ast.FunctionDef) and n.name == "_drift"), None)
    assert fn is not None, "_drift was removed; update this test"

    body = list(fn.body)
    # Drop the docstring; it may explain the history at any length.
    if (body and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        body = body[1:]

    effective = [n for n in body
                 if not isinstance(n, (ast.Pass, ast.Return))]
    assert not effective, (
        "_drift is doing work again — leftover narration time belongs to the "
        f"global stretch in _Timed, not to a camera zoom (found: "
        f"{[type(n).__name__ for n in effective]})")


@needs_latex
@needs_budget
def test_every_scene_uses_the_timed_base():
    """All scenes must inherit the paced base, except the ones that opt out."""
    upcoming = {"Prologue", "Roadmap", "Handoff"}
    for slug, cls in render_intro.SLUG_TO_CLASS.items():
        assert isinstance(cls, type)
        assert (issubclass(cls, render_intro._Timed)
                or cls.__name__ in upcoming), (
            f"{slug} -> {cls.__name__} does not inherit _Timed, so its beats "
            f"are never stretched to the narration")
