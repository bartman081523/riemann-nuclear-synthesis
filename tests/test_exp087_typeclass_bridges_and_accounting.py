# -*- coding: utf-8 -*-
"""Guards for EXP 087 — Typeclass Bridges, RH Multiplicity Corollaries & 298/298 Accounting.

Verifies:
1. All four new modules (`Kernel7MathlibBridge`, `MasterKernelMathlibBridge`,
   `StarProjectionConjMathlibBridge`, `RHMultiplicity`) exist, are free of
   `sorry` and `axiom`, and expose their documented bridge/corollary symbols.
2. None ends in `Verified.lean`, so `tools/uncovered_modules.py` discovers them
   and CI's `lake build $mods` builds them against both `Mathlib` and `Zeta23.*`.
3. `tools/exp087_assumption_accounting.audit()` accounts for 100% of the
   298 assumed Props across all 58 Prop-carrying structures (49 corpus-discharged
   with 259 Props + 9 frozen Weil structures with 39 Props bridged to Mathlib).
4. `.github/workflows/ci.yml` enforces the `RiemannHypothesis` orphan check
   against the pinned Mathlib checkout in CI.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = REPO_ROOT / "zeta-23-lean-review"
ZETA23 = LEAN_DIR / "Zeta23"
CI_FILE = REPO_ROOT / ".github" / "workflows" / "ci.yml"
EXP086_TOOL = REPO_ROOT / "tools" / "exp086_mathlib_contact.py"
EXP087_TOOL = REPO_ROOT / "tools" / "exp087_assumption_accounting.py"
UNCOVERED_TOOL = REPO_ROOT / "tools" / "uncovered_modules.py"

NEW_MODULES = (
    "Zeta23/Weil/Kernel7MathlibBridge.lean",
    "Zeta23/Weil/MasterKernelMathlibBridge.lean",
    "Zeta23/Weil/StarProjectionConjMathlibBridge.lean",
    "Zeta23/Statement/RHMultiplicity.lean",
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_new_bridge_modules_exist_and_are_clean():
    """All four EXP 087 modules exist, do not masquerade as `*Verified.lean`,
    and contain zero `sorry` and zero `axiom` declarations."""
    exp086 = _load_module("exp086_mathlib_contact_for_087", EXP086_TOOL)
    for rel in NEW_MODULES:
        path = LEAN_DIR / rel
        assert path.is_file(), f"missing new Lean module: {path}"
        assert not rel.endswith("Verified.lean"), (
            f"{rel} imports Zeta23.* and must not end in Verified.lean"
        )
        clean = exp086.strip_comments(path.read_text(encoding="utf-8"))
        assert not exp086.SORRY_RE.search(clean), f"unexpected sorry in {rel}"
        assert not exp086.AXIOM_RE.search(clean), f"unexpected axiom in {rel}"


def test_bridge_symbols_present():
    """Every documented Mathlib bridge and RH corollary exists in source."""
    expected_symbols = {
        "Zeta23/Weil/Kernel7MathlibBridge.lean": (
            "commStarRingOfMathlib",
            "involutiveAlgebraOfMathlib",
            "mathlib_gram_projection",
            "kernel7ParamsComplex",
            "kernel7_complex_gram_eq_P",
            "kernel7_complex_gauss_norm_sq_odd",
            "kernel7_complex_trace_eq_det_odd",
            "permutationCycleTraceCanonical",
            "crtTraceSystemOfProduct",
        ),
        "Zeta23/Weil/MasterKernelMathlibBridge.lean": (
            "involutiveRingOfMathlib",
            "involutiveRingEquivInvolutiveAlgebra",
            "gram_projection_matches_googol",
            "matrix_gram_projection",
            "canonical_master_spectrum_rank_two",
        ),
        "Zeta23/Weil/StarProjectionConjMathlibBridge.lean": (
            "starMonoidOfMathlib",
            "starGroupOfMathlib",
            "isStarProjection_unitary_conj",
            "isStarProjection_unitary_conj'",
            "unitary_star_eq_inv",
        ),
        "Zeta23/Statement/RHMultiplicity.lean": (
            "rh_count_collapse",
            "rh_two_thirds_reduces_to_multiplicity",
            "rh_two_thirds_reduces_to_multiplicity_cumulative",
            "rh_simple_count_collapse",
        ),
    }
    for rel, syms in expected_symbols.items():
        text = (LEAN_DIR / rel).read_text(encoding="utf-8")
        for sym in syms:
            assert sym in text, f"missing expected declaration {sym!r} in {rel}"


def test_uncovered_modules_discovers_all_new_modules():
    """`uncovered_modules.py` must automatically include all four new modules
    so CI compiles them cleanly on every push."""
    uncovered_mod = _load_module("uncovered_modules_for_087", UNCOVERED_TOOL)
    mods = set(uncovered_mod.uncovered(LEAN_DIR))
    expected_mod_names = {
        "Zeta23.Weil.Kernel7MathlibBridge",
        "Zeta23.Weil.MasterKernelMathlibBridge",
        "Zeta23.Weil.StarProjectionConjMathlibBridge",
        "Zeta23.Statement.RHMultiplicity",
    }
    missing = expected_mod_names - mods
    assert not missing, f"uncovered_modules.py missed new modules: {sorted(missing)}"


def test_298_of_298_assumption_accounting():
    """All 58 Prop-carrying structures (298 assumed Props) are 100% accounted for
    with verified on-disk witnesses: 49 corpus-discharged (259) + 9 Weil-bridged (39)."""
    exp087 = _load_module("exp087_assumption_accounting_mod", EXP087_TOOL)
    report = exp087.audit(LEAN_DIR)

    assert report["missing_from_registry"] == [], report["missing_from_registry"]
    assert report["stale_in_registry"] == [], report["stale_in_registry"]
    assert report["witness_check_failures"] == [], report["witness_check_failures"]
    assert report["n_unaccounted_props"] == 0
    assert report["n_assumed_props_total"] == report["n_assumed_props_accounted"] == 298
    assert report["n_structures_observed"] == 58
    assert report["by_category"]["corpus_discharged"] == {
        "structures": 49,
        "assumed_props": 259,
    }
    assert report["by_category"]["mathlib_bridged_weil"] == {
        "structures": 9,
        "assumed_props": 39,
    }


def test_ci_enforces_riemann_hypothesis_orphan_check():
    """CI's `lean-mathlib` job must check the pinned Mathlib checkout for
    `RiemannHypothesis` consumers so EXP 086 PART B cannot drift silently."""
    ci = CI_FILE.read_text(encoding="utf-8")
    assert "Verify Mathlib RiemannHypothesis has no consumers" in ci
    assert "def RiemannHypothesis" in ci
    assert '"$RUNNER_TEMP/mathlib/Mathlib"' in ci
