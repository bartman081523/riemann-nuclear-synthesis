# -*- coding: utf-8 -*-
"""Guards for EXP 086 — the corpus-wide Mathlib contact measurement.

What these pin, and why
-----------------------
EXP 085 (``docs/lean_corpus_audit_085_ledger.md``) measured a **hardcoded list of
7 files** and concluded "0 Mathlib imports, ratio 0.336". That verdict was
quoted as if it described the corpus. It describes seven deliberately
standalone ``*Verified.lean`` modules.

``tools/exp086_mathlib_contact.py`` walks all 328 ``.lean`` files instead. The
numbers below are the measured result of that walk. They are pinned here so a
future edit cannot silently move them — the same discipline as
``test_zeta23_corpus_build.py``.

If one of these assertions fails, the corpus *changed*, and the audit document
``exp086_mathlib_audit.md`` is stale. Re-measure before adjusting the numbers.
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL = REPO_ROOT / "tools" / "exp086_mathlib_contact.py"
LEAN_DIR = REPO_ROOT / "zeta-23-lean-review"
ZETA23 = LEAN_DIR / "Zeta23"


def _load_tool():
    """Import the measurement tool as a module without executing its CLI."""
    spec = importlib.util.spec_from_file_location("exp086_mathlib_contact", TOOL)
    assert spec is not None and spec.loader is not None, f"cannot load {TOOL}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def measured():
    """Run the scanner once per module on the real corpus."""
    if not ZETA23.is_dir():
        pytest.skip(f"corpus not present at {ZETA23}")
    return _load_tool().scan(LEAN_DIR)


def test_tool_exists():
    assert TOOL.is_file(), f"missing measurement tool: {TOOL}"


def test_file_count(measured):
    """All 333 Lean files are visited — not a hardcoded subset (EXP 085's defect)."""
    assert measured["n_files"] == 333


def test_mathlib_contact_exists(measured):
    """308 Mathlib imports across 117 files. EXP 085's 'zero contact' is superseded."""
    assert measured["n_mathlib_imports"] == 308
    assert measured["n_files_with_mathlib"] == 117
    assert measured["distinct_mathlib_modules"] == 161


def test_no_axioms_and_exactly_two_sorries(measured):
    """Zero ``axiom``; two ``sorry`` (MasterKernel.lean:44, Metaplectic.lean:107)."""
    assert measured["n_axioms"] == 0
    assert measured["n_sorries"] == 2


def test_assumption_ratio(measured):
    """298 assumed Props / 4775 theorems = 0.0624.

    NOTE: this is BELOW EXP 085's 0.1 threshold, but the absolute number of
    assumed Props rose from 50 to 298 (see EXP 087 for complete 298/298 accounting).
    Do not read this as a raw denominator reduction; see the audit document.
    """
    assert measured["n_assumed_props"] == 298
    assert measured["n_theorems"] == 4775
    assert abs(measured["ratio_assumed_per_theorem"] - 0.0624) < 5e-4


def test_every_file_has_an_olean(measured):
    """The corpus is fully built; a file without an ``.olean`` was never compiled.

    The ``.olean`` artefacts live in an out-of-tree build directory
    (``/home/julian/zeta23-lake``) that only exists on the measurement machine.
    In CI ``scan()`` reports ``None`` rather than 0 — absent is not the same as
    empty — so this assertion is only meaningful where the build is present.
    Skip with a reason instead of failing: a CI red must mean a real defect.
    """
    if measured["olean_count"] is None:
        pytest.skip("no out-of-tree build present; .olean count is not measurable here")
    assert measured["olean_count"] == measured["n_files"] == 333


def test_no_circularity_in_traces(measured):
    """PART A's decisive question, pinned as a regression guard.

    ``TracesBounds`` must NOT mention ``N0star``/``N0simple``/``Ndist``. If it
    ever does, the 2/3-theorem becomes circular and the whole Part A verdict
    (``H_086_CHAIN_NOT_CIRCULAR``) is void.
    """
    src = (ZETA23 / "PrimeSideTemp.lean").read_text(encoding="utf-8")
    for forbidden in ("N0star", "N0simple", "Ndist", "N0s "):
        assert forbidden not in src, (
            f"{forbidden!r} appears in PrimeSideTemp.lean — TracesBounds may have "
            "become circular. Re-run the Part A audit."
        )


def test_mathlib_riemann_hypothesis_is_orphan():
    """PART B's strongest finding, pinned.

    Mathlib defines ``RiemannHypothesis`` in ``RiemannZeta.lean`` and has zero
    downstream consumers anywhere in ``Mathlib/``. If upstream adds a consumer,
    ``total_hits > 1`` fires immediately so §B.1 of the audit is re-scoped.
    """
    pinned = Path(os.environ.get("MATHLIB_CHECKOUT", "/home/julian/mathlib-pinned"))
    mathlib_root = pinned / "Mathlib"
    if not mathlib_root.is_dir():
        pytest.skip("pinned Mathlib checkout not available")
    target = mathlib_root / "NumberTheory" / "LSeries" / "RiemannZeta.lean"
    if not target.is_file():
        pytest.skip(f"pinned Mathlib rev predates {target}")

    rh_pat = re.compile(r"\bRiemannHypothesis\b")
    zeta23_pat = re.compile(r"\b(?:Ncount|N0star|zerosIn)\b")
    rh_hits: list[str] = []
    for lean_file in sorted(mathlib_root.rglob("*.lean")):
        text = lean_file.read_text(encoding="utf-8", errors="ignore")
        if zeta23_pat.search(text):
            pytest.fail(f"unexpected Zeta23 counting symbol in {lean_file}")
        for idx, line in enumerate(text.splitlines(), 1):
            if rh_pat.search(line):
                rh_hits.append(f"{lean_file.relative_to(mathlib_root)}:{idx}:{line}")

    assert len(rh_hits) == 1, f"expected sole definition hit, got: {rh_hits}"
    assert "def RiemannHypothesis" in rh_hits[0]
