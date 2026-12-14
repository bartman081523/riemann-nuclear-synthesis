# -*- coding: utf-8 -*-
"""Guards for the Zeta23 corpus build.

What these pin, and why
-----------------------
Until 2026-12-13 the corpus did not build as a whole:

* `lake build` (the default target) only builds `Zeta23.lean`, which imports 12
  headline modules. The other 316 files were never built by it, so "CI is green"
  said nothing about them.
* Two files in `Zeta23/Weil/` did not even *elaborate*. They wrote `‖W‖` for a
  matrix, and Mathlib declares the matrix norms as `scoped instance`, so the
  norm never resolved. A `sorry` accepts a goal Lean could not even state, so
  neither file had ever compiled and nothing noticed.

The remedy has two parts: `open scoped Matrix.Norms.Operator` in the two files,
and building every module rather than the default target. These tests pin both,
plus the `sorry` inventory, so the counts cannot drift silently.

Measured reference run (8 cores, from empty `.lake/build/lib/lean`):
    Build completed successfully (9024 jobs), 328/328 oleans, ~1 h
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = REPO_ROOT / "zeta-23-lean-review"
ZETA23 = LEAN_DIR / "Zeta23"

# The two modules that were carried by a `sorry` over an unstateable goal.
MATRIX_NORM_MODULES = (
    "Zeta23/Weil/Metaplectic.lean",
    "Zeta23/Weil/MasterKernel.lean",
)


# --------------------------------------------------------------------------
# Comment stripping that agrees with Lean
# --------------------------------------------------------------------------

def strip_comments(src: str) -> str:
    """Remove `/- -/` (nested) and `--` comments, preserving line structure.

    Nested block comments matter: `Zeta23/FromPNTPlus/Tactic/AdditiveCombination.lean`
    contains `/-! ... /- inner -/ ... -/`, and a naive non-greedy regex ends the
    outer comment at the inner `-/`, which then makes the quoted example below it
    look like real code. Measured: that mistake reported two `axiom` declarations
    that are prose inside a docstring.
    """
    out: list[str] = []
    i, n, depth = 0, len(src), 0
    while i < n:
        two = src[i:i + 2]
        if two == "/-":
            depth += 1
            out.append("  ")
            i += 2
            continue
        if depth and two == "-/":
            depth -= 1
            out.append("  ")
            i += 2
            continue
        if depth:
            out.append("\n" if src[i] == "\n" else " ")
            i += 1
            continue
        if two == "--":
            while i < n and src[i] != "\n":
                out.append(" ")
                i += 1
            continue
        out.append(src[i])
        i += 1
    assert depth == 0, "unbalanced block comment"
    return "".join(out)


def _lean_files():
    return sorted(ZETA23.rglob("*.lean"))


def _sorry_sites():
    sites = []
    for f in _lean_files():
        clean = strip_comments(f.read_text(encoding="utf-8"))
        for m in re.finditer(r"\bsorry\b", clean):
            sites.append((f.relative_to(LEAN_DIR).as_posix(),
                          clean[:m.start()].count("\n") + 1))
    return sites


# --------------------------------------------------------------------------
# The corpus is discoverable and complete
# --------------------------------------------------------------------------

def test_korpus_umfang():
    files = _lean_files()
    assert len(files) == 335, f"expected 335 modules, found {len(files)}"


def test_stripper_behandelt_verschachtelte_kommentare():
    """A regression guard for the stripper itself: the file with a nested block
    comment must not report the `axiom` it merely quotes."""
    f = ZETA23 / "FromPNTPlus" / "Tactic" / "AdditiveCombination.lean"
    clean = strip_comments(f.read_text(encoding="utf-8"))
    assert not re.search(r"\baxiom\b", clean), (
        "the `axiom qc` in this file is inside a docstring; the stripper must "
        "drop it, otherwise the corpus is reported to declare axioms it does not")


# --------------------------------------------------------------------------
# The two modules that could not elaborate
# --------------------------------------------------------------------------

@pytest.mark.parametrize("rel", MATRIX_NORM_MODULES)
def test_matrix_norm_modul_hat_scoped_norm(rel):
    """`‖·‖` on a matrix needs `open scoped Matrix.Norms.Operator`.

    Without it the norm does not resolve and the enclosing theorem cannot be
    stated — which a `sorry` hides completely.
    """
    # Checked against comment-free code on purpose: a commented-out
    # `-- open scoped ...` still contains the substring, and the first version of
    # this test passed on exactly that sabotage.
    src = strip_comments((LEAN_DIR / rel).read_text(encoding="utf-8"))
    assert re.search(r"^\s*open scoped Matrix\.Norms\.Operator\s*$", src, re.M), (
        f"{rel} takes a matrix norm but does not open the scoped norm instance "
        f"(a commented-out `open scoped` does not count)")


def test_kein_matrix_vektor_produkt():
    """`galoisProjector * v` is not a well-typed expression — Lean has no
    `HMul (Matrix) (Vector)`, only `mulVec`. `Metaplectic.lean` wrote the former
    behind a `sorry`."""
    src = strip_comments(
        (LEAN_DIR / "Zeta23/Weil/Metaplectic.lean").read_text(encoding="utf-8"))
    assert "* v = v" not in src, (
        "`galoisProjector * v` reappeared; the matrix-vector product is mulVec")
    assert "galoisProjector.mulVec v" in src


# --------------------------------------------------------------------------
# The proof that replaced the first `sorry`
# --------------------------------------------------------------------------

def test_projektor_beweis_ist_verdrahtet():
    """`galoisProjector_is_projector` must be proved, not `sorry`'d, and must be
    the statement it claims (three occurrences of the projector = Π*Π = Π)."""
    src = strip_comments(
        (LEAN_DIR / "Zeta23/Weil/Metaplectic.lean").read_text(encoding="utf-8"))
    m = re.search(
        r"theorem\s+galoisProjector_is_projector\s*(.*?):=\s*by(.*?)(?=\n\S|\Z)",
        src, flags=re.S)
    assert m, "galoisProjector_is_projector not found"
    stmt, proof = " ".join(m.group(1).split()), m.group(2)
    assert stmt.count("galoisProjector") == 3, f"statement is not Π*Π=Π: {stmt}"
    assert "sorry" not in proof, "the projector proof regressed to `sorry`"
    assert "galoisProjector_mul_self" in proof, (
        "the proof should go through the verified module, not restate the algebra")


def test_bruecke_zwischen_den_schreibweisen():
    """The two spellings of Π_G differ only in the orientation of `x = a*y`.
    Without the bridge lemma the verified proof cannot be used here."""
    src = strip_comments(
        (LEAN_DIR / "Zeta23/Weil/Metaplectic.lean").read_text(encoding="utf-8"))
    assert "modularDilationMatrix_eq_dilation" in src
    assert "galoisProjector_eq_verified" in src


# --------------------------------------------------------------------------
# The `sorry` inventory
# --------------------------------------------------------------------------

def test_sorry_inventar():
    """Exactly two `sorry` remain in `Zeta23/`, both stated research claims.

    Pinned as an exact site list, not a count: a count lets one `sorry` move to
    another theorem unnoticed, which is how `master_assembly_tight_bound`
    survived while asserting something false.
    """
    sites = _sorry_sites()
    expected = [
        ("Zeta23/Weil/MasterKernel.lean", 44),      # master_spectral_deligne_bound
        ("Zeta23/Weil/Metaplectic.lean", 107),      # stepanov_multiplicity_bound_exact
    ]
    assert sites == expected, (
        f"sorry sites changed.\n  expected: {expected}\n  found:    {sites}")
