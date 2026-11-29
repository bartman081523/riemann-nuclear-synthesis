# -*- coding: utf-8 -*-
"""Tests for the StarProjectionConj formalization (Mathlib PR #46738 algebraic core).

These tests pin the claims that the reviewer FAQ makes about
`IsStarProjection.conjugate`. Each test corresponds to one FAQ question, so a
regression in the Lean file fails a test that names the claim it breaks.
"""

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_BIN = Path.home() / ".elan" / "bin" / "lean"
STARCONJ_FILE = REPO_ROOT / "zeta-23-lean-review" / "Zeta23" / "Weil" / "StarProjectionConj.lean"

# Theorems that must be present and axiom-clean. Maps Lean name -> FAQ question.
EXPECTED_THEOREMS = {
    "conj_selfadjoint": "Q4 (self-adjoint half needs no unitarity)",
    "conj_idempotent": "Q3/Q13 (idempotence needs star u * u = 1)",
    "conj_isStarProjection": "the PR statement itself",
    "nonunit_conj_not_idempotent": "Q4 (counterexample without unitarity)",
    "star_eq_inv_of_unitary": "auxiliary: star u = u⁻¹",
    "mirrored_isStarProjection": "Q8 (mirrored form follows for free)",
}


@pytest.fixture(scope="module")
def lean_output() -> str:
    """Run the Lean file once and share stdout across tests."""
    assert STARCONJ_FILE.exists(), f"missing Lean source: {STARCONJ_FILE}"
    res = subprocess.run(
        [str(LEAN_BIN), str(STARCONJ_FILE)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Lean compilation failed:\n{res.stdout}\n{res.stderr}"
    return res.stdout


def test_file_compiles(lean_output):
    """The file must compile and report an axiom status for each theorem.

    Note: `lean` (without `-r`) only elaborates, it does not run `main`, so the
    banner from `def main` is not in stdout. What must be there is one
    `#print axioms` line per theorem.
    """
    axiom_lines = [ln for ln in lean_output.splitlines() if "axioms" in ln]
    assert len(axiom_lines) == len(EXPECTED_THEOREMS), (
        f"expected {len(EXPECTED_THEOREMS)} axiom reports, got {len(axiom_lines)}"
    )


def test_no_sorry(lean_output):
    """No theorem may depend on sorryAx."""
    assert "sorryAx" not in lean_output, (
        "a theorem depends on sorryAx -- an unproven gap was introduced"
    )


@pytest.mark.parametrize("theorem", sorted(EXPECTED_THEOREMS))
def test_theorem_is_axiom_clean(lean_output, theorem):
    """Every expected theorem must be reported, and only with standard axioms."""
    marker = f"'Zeta23.Weil.StarProjectionConj.{theorem}'"
    assert marker in lean_output, f"{theorem} was not printed by #print axioms"

    # Find the line for this theorem and check its axiom list.
    line = next(
        (ln for ln in lean_output.splitlines() if marker in ln),
        None,
    )
    assert line is not None, f"no axiom report for {theorem}"
    assert "does not depend on any axioms" in line or "depends on axioms: [propext" in line, (
        f"{theorem} depends on unexpected axioms: {line}"
    )


def test_all_six_theorems_present(lean_output):
    """Guard against silent deletion of a theorem."""
    for theorem in EXPECTED_THEOREMS:
        assert f"StarProjectionConj.{theorem}'" in lean_output, f"{theorem} missing"


def test_selfadjoint_half_uses_no_axioms_at_all(lean_output):
    """Q4 is the strongest claim: the self-adjoint half is pure definitional algebra.

    If this ever starts needing `propext`, the FAQ statement is no longer accurate.
    """
    line = next(
        ln for ln in lean_output.splitlines()
        if "StarProjectionConj.conj_selfadjoint'" in ln
    )
    assert "does not depend on any axioms" in line, (
        f"conj_selfadjoint should be axiom-free, got: {line}"
    )
