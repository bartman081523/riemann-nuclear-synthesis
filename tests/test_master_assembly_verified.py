# -*- coding: utf-8 -*-
"""Tests for `Zeta23/Weil/MasterAssemblyVerified.lean`.

What these guard
----------------
`Zeta23/Weil/MasterKernel.lean` used to carry a `sorry` at
`master_assembly_tight_bound`, whose statement was *false*:

    2 * c * r - (r + c^2 * b) = (∑ j, if m j = 1 then 3 else 4) + c^2 * b

It dropped the pair blocks' trace contribution and it priced every
multiplicity `≥ 2` as a double zero. A `sorry` hides both defects, so the file
looked complete while asserting something untrue.

The replacement module proves the identity that was actually meant and, just as
importantly, *refutes* the old form inside Lean. These tests pin all three
things: that the file still compiles with zero `sorry`, that the proofs depend
on nothing beyond Lean's standard axioms, and that the refutations are real.

They also pin the arithmetic independently in Python, so a future edit that
"simplifies" the Lean statement into the old, false one fails here even if it
still compiles.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_BIN = Path.home() / ".elan" / "bin" / "lean"
MODULE = (REPO_ROOT / "zeta-23-lean-review" / "Zeta23" / "Weil"
          / "MasterAssemblyVerified.lean")

# Theorems that must be present. `cert_eq_penalties` is the corrected identity;
# the two `old_form_refuted_*` are the counterexamples that kill the version
# which used to sit behind a `sorry`.
EXPECTED_THEOREMS = (
    "cert_eq_penalties",
    "cert_two_of_simple_and_double",
    "kc_two_one",
    "kc_two_two",
    "kc_three_three",
    "old_form_refuted_no_pairs",
    "old_form_refuted_double_zero",
    "kc_nonneg_of_le",
)

# The only axioms a proof may rest on. `sorryAx` in this list would be a lie, so
# it is checked separately below.
STANDARD_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}


def _lean_available() -> bool:
    return LEAN_BIN.exists()


needs_lean = pytest.mark.skipif(
    not _lean_available(), reason="elan/lean not installed")


@pytest.fixture(scope="module")
def lean_output() -> str:
    """Compile the module once and share stdout."""
    assert MODULE.exists(), f"missing Lean source: {MODULE}"
    res = subprocess.run(
        [str(LEAN_BIN), str(MODULE)], capture_output=True, text=True)
    assert res.returncode == 0, (
        f"Lean compilation failed:\n{res.stdout}\n{res.stderr}")
    return res.stdout


# ---------------------------------------------------------------------------
# The file itself.
# ---------------------------------------------------------------------------

def test_module_exists():
    assert MODULE.exists(), f"missing {MODULE}"


def test_no_real_sorry():
    """No `sorry` may appear outside comments.

    The docstring deliberately *mentions* `sorry` when explaining the history,
    so a naive substring search would fail on an honest file. Nested Lean
    comments `/- ... -/` are stripped first.
    """
    text = MODULE.read_text(encoding="utf-8")
    # Strip nested block comments. Lean's comments nest, so count depth.
    out, depth, i = [], 0, 0
    while i < len(text):
        two = text[i:i + 2]
        if two == "/-":
            depth += 1
            i += 2
            continue
        if two == "-/" and depth:
            depth -= 1
            i += 2
            continue
        if depth == 0:
            out.append(text[i])
        i += 1
    code = "".join(out)
    assert "sorry" not in code, "real `sorry` found in code (not in a comment)"


def test_import_free():
    """The whole point is that it needs no Mathlib.

    An import-free file is what lets `lean`, `leanchecker` and `nanoda_bin` all
    check it in seconds; adding `import Mathlib` would make the cheap kernel
    checks impossible.
    """
    text = MODULE.read_text(encoding="utf-8")
    imports = [ln for ln in text.splitlines()
               if re.match(r"^\s*import\s+", ln)]
    assert imports == [], f"expected no imports, found {imports}"


# ---------------------------------------------------------------------------
# Kernel checks.
# ---------------------------------------------------------------------------

@needs_lean
def test_compiles(lean_output):
    """A successful compile is the first kernel check."""
    assert "error" not in lean_output.lower(), lean_output


@needs_lean
def test_all_expected_theorems_present(lean_output):
    for name in EXPECTED_THEOREMS:
        assert name in lean_output, f"{name} missing from #print axioms output"


@needs_lean
@pytest.mark.parametrize("name", EXPECTED_THEOREMS)
def test_theorem_is_axiom_clean(lean_output, name):
    """Every theorem must rest on standard axioms only — never `sorryAx`."""
    pattern = (r"'[^']*\." + re.escape(name)
               + r"' (?:depends on axioms: \[([^\]]*)\]"
                 r"|does not depend on any axioms)")
    m = re.search(pattern, lean_output)
    assert m, f"no #print axioms line for {name}"
    used = {a.strip() for a in (m.group(1) or "").split(",") if a.strip()}
    assert "sorryAx" not in used, f"{name} depends on sorryAx"
    assert used <= STANDARD_AXIOMS, f"{name} uses non-standard axioms: {used}"


# ---------------------------------------------------------------------------
# The mathematics, pinned independently in Python.
# ---------------------------------------------------------------------------

def _kc(c: int, m: int) -> int:
    return 2 * c * m - m * m


def _cert(c: int, b: int, ms) -> int:
    """The corrected certificate: `2c·tr − ‖·‖²` with the pair blocks counted."""
    return 2 * c * (sum(ms) + c * b) - (sum(m * m for m in ms) + c * (c * b))


def _penalties(c: int, ms) -> int:
    return sum(_kc(c, m) for m in ms)


@pytest.mark.parametrize("c", [1, 2, 3, 5])
@pytest.mark.parametrize("b", [0, 1, 2, 4])
def test_identity_holds_for_the_corrected_form(c, b):
    """`cert = ∑ k_c(m_j) + c²·b` for a spread of multiplicities."""
    for ms in ([], [1], [2], [1, 1], [1, 2], [2, 2], [1, 2, 2], [1, 1, 1]):
        assert _cert(c, b, ms) == _penalties(c, ms) + c * (c * b)


def test_old_form_fails_without_pair_blocks():
    """Refutation 1: `r = 0`, `b = 1` — the old left side went negative."""
    c, r, b = 2, 0, 1
    old_lhs = 2 * c * r - (r + c * c * b)
    old_rhs = 0 + c * c * b
    assert old_lhs != old_rhs
    assert (old_lhs, old_rhs) == (-4, 4)


def test_old_form_fails_for_double_zero():
    """Refutation 2: one on-line zero of multiplicity 2 — priced as 3, not 4."""
    c, r, b = 2, 1, 0
    old_lhs = 2 * c * r - (r + c * c * b)
    assert old_lhs == 3
    assert _kc(c, 2) == 4
    assert old_lhs != _kc(c, 2)


@pytest.mark.parametrize("m,expected", [(1, 3), (2, 4)])
def test_c_two_penalties(m, expected):
    """`k_2(1) = 3` and `k_2(2) = 4` — the extremal values the architecture uses."""
    assert _kc(2, m) == expected


def test_c_three_triple_zero():
    assert _kc(3, 3) == 9


def test_certificate_is_non_negative_within_the_rank_bound():
    """`k_c(m) ≥ 0` for `0 ≤ m ≤ c`, which is Lemma R's hypothesis."""
    for c in range(1, 8):
        for m in range(0, c + 1):
            assert _kc(c, m) >= 0, (c, m)
