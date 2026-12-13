# -*- coding: utf-8 -*-
"""Tests for `Zeta23/PairCeiling/PairCeilingLawVerified.lean`.

What these guard
----------------
`Zeta23/PairCeiling/LawN256.lean` recorded the law's simple-point fraction only
in a docstring:

    p₀ = 1 − a_N = 10909258999421303588095230195816054408197 /
                   16000000000000000000000000000000000000000   (= 0.68182868746…)

`p₀` was never a Lean definition, so it was never kernel-checked — while
everything downstream of it (`LawN256_check`, `RowCert`, the ceiling
arithmetic) is kernel-checked *given* that number. `CeilingLaw256.lean` has the
same shape: `1/(6·256²) + τ/512 < 2.5431316·10⁻⁶` appears in prose only.

The verified module makes both numbers real. These tests guard it.

Why the statements are *parsed* and not restated
------------------------------------------------
The first version of this file recomputed each claim in Python from its own
copies of the constants. That looks like a check but is not one: mutating
`below_five_sixths` from `6 * p0Num < 5 * p0Den` to `6 * p0Num < 6 * p0Den`
(which is trivially true) left all 19 tests green, because the Python copy was
untouched. Measured, not assumed.

So the tests now read the Lean source, extract each theorem's statement, and
evaluate *that statement* in Python. A weakened or vacuous Lean statement then
fails here even though it still compiles — which is exactly the failure mode
this module exists to prevent.
"""

from __future__ import annotations

import re
import subprocess
from fractions import Fraction
from math import gcd
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_BIN = Path.home() / ".elan" / "bin" / "lean"
MODULE = (REPO_ROOT / "zeta-23-lean-review" / "Zeta23" / "PairCeiling"
          / "PairCeilingLawVerified.lean")

EXPECTED_THEOREMS = (
    "num_lt_den", "compl_add", "coprime",
    "band_11", "band_8", "below_five_sixths", "above_two_thirds",
    "p0_pos", "p0_lt_one", "p0_gt_two_thirds", "p0_lt_five_sixths",
    "p0_band_11", "compl_lt_num", "compl_pos",
    "ceiling_cross", "ceiling_lt_25431316", "ceiling_pos",
    "six_256_sq", "ceiling_gt_bare",
)

STANDARD_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}

# The constants exactly as the upstream docstrings state them. These are the
# *reference* values: if the Lean module's `def`s drift from them, that is a
# finding, and `test_defs_stimmen_mit_upstream` reports it.
P0_NUM = 10909258999421303588095230195816054408197
P0_DEN = 16000000000000000000000000000000000000000
P0_COMPL = 5090741000578696411904769804183945591803
TAU = Fraction(3, 10 ** 40)


def _lean_available() -> bool:
    return LEAN_BIN.exists()


needs_lean = pytest.mark.skipif(not _lean_available(),
                                reason="elan/lean not installed")


# --------------------------------------------------------------------------
# Parsing the Lean source
# --------------------------------------------------------------------------

def _strip_comments(src: str) -> str:
    src = re.sub(r"/-.*?-/", "", src, flags=re.S)
    return re.sub(r"--[^\n]*", "", src)


def _source() -> str:
    return _strip_comments(MODULE.read_text(encoding="utf-8"))


def _defs() -> dict[str, str]:
    """`def name : T := body` -> {name: body}, comments already stripped.

    Bodies may span lines (the `p0` definition does, to keep the numerator and
    denominator readable), so the pattern runs up to the next `def`/`theorem`
    or namespace close rather than to the end of the line.
    """
    out = {}
    pat = r"def\s+(\w+)\s*:\s*[^:=]*:=\s*(.*?)(?=\n(?:def|theorem|end)\b|\Z)"
    for m in re.finditer(pat, _source(), flags=re.S):
        out[m.group(1)] = " ".join(m.group(2).split())
    return out


def _statements() -> dict[str, str]:
    """`theorem name : stmt := by decide` -> {name: stmt}."""
    out = {}
    pat = r"theorem\s+(\w+)\s*:\s*(.*?)\s*:=\s*by\s*decide"
    for m in re.finditer(pat, _source(), flags=re.S):
        out[m.group(1)] = " ".join(m.group(2).split())
    return out


class Env(dict):
    """Namespace that refuses unknown names instead of silently passing."""

    def __missing__(self, key):
        raise KeyError(f"statement refers to unknown name {key!r}")


def _eval_lean(stmt: str, env: dict) -> bool:
    """Evaluate a Lean statement as Python.

    Lean's surface syntax for the constructs used here is close enough to
    Python's that a namespace of the module's `def`s plus a few translations
    suffices. `^` is power in Lean and XOR in Python, so it is rewritten first.
    """
    py = stmt.replace("^", "**")
    # Order matters: `=` must become `==` *before* the unicode relations are
    # expanded, otherwise `≤` → `<=` would be rewritten again into `<==`.
    # `≤`, `≥` and `≠` are distinct codepoints, so a plain `=` rewrite leaves
    # them untouched.
    py = py.replace("=", "==")
    py = py.replace("≤", "<=").replace("≥", ">=").replace("∧", " and ")
    py = py.replace("∨", " or ").replace("≠", "!=")
    py = py.replace("¬", " not ")
    # `Nat.Coprime a b` is `gcd a b == 1`; the only such statement here.
    py = re.sub(r"Nat\.Coprime\s+(\w+)\s+(\w+)", r"_coprime(\1, \2)", py)
    # `Rat.divInt a b` is the rational a/b. Applied after the `=` rewrite so the
    # replacement cannot be mangled by it.
    py = re.sub(r"Rat\.divInt\s+(\d+)\s+(\d+)", r"Fraction(\1, \2)", py)
    try:
        return bool(eval(py, {"__builtins__": {}, "_coprime": _coprime,
                             "Fraction": Fraction}, Env(env)))
    except ZeroDivisionError:
        # A `Rat.divInt a 0` is Lean's junk value; treat the comparison as false
        # rather than crashing, so the failure message stays readable.
        return False


def _env() -> dict:
    """Numeric environment: the module's own `def` bodies, evaluated.

    `Rat.divInt a b` becomes `Fraction(a, b)`, which is Lean's semantics for a
    non-zero `b` and what we need everywhere here.
    """
    env: dict = {}
    for name, body in _defs().items():
        body = body.replace("^", "**")
        m = re.fullmatch(r"Rat\.divInt\s+(\d+)\s+(\d+)", body.strip())
        if m:
            env[name] = Fraction(int(m.group(1)), int(m.group(2)))
        else:
            try:
                env[name] = int(body)
            except ValueError:
                env[name] = body
    return env


def _statement(name: str) -> str:
    stmts = _statements()
    assert name in stmts, f"theorem {name!r} not found in the module"
    return stmts[name]


def _coprime(a, b) -> bool:
    """Lean's `Nat.Coprime a b` is `Nat.gcd a b = 1`."""
    return gcd(a, b) == 1


# The statements as they are *meant* to read. Two independent checks below use
# these: the multiset of integer literals, and agreement under perturbation of
# the environment. Together they catch weakening, which mere truth-checking
# cannot — `6 * p0Num < 6 * p0Den` is trivially true and would sail through a
# truth check, which is exactly how the first version of this file failed.
CANONICAL = {
    "num_lt_den": "p0Num < p0Den",
    "compl_add": "p0Num + p0Compl = p0Den",
    "coprime": "Nat.Coprime p0Num p0Den",
    "band_11": "68182868746 * p0Den ≤ 10 ^ 11 * p0Num ∧ "
               "10 ^ 11 * p0Num < 68182868747 * p0Den",
    "band_8": "68182865 * p0Den ≤ 10 ^ 8 * p0Num ∧ "
              "10 ^ 8 * p0Num < 68182875 * p0Den",
    "below_five_sixths": "6 * p0Num < 5 * p0Den",
    "above_two_thirds": "2 * p0Den < 3 * p0Num",
    "p0_pos": "Rat.divInt 0 1 < p0",
    "p0_lt_one": "p0 < Rat.divInt 1 1",
    "p0_gt_two_thirds": "Rat.divInt 2 3 < p0",
    "p0_lt_five_sixths": "p0 < Rat.divInt 5 6",
    "p0_band_11": "Rat.divInt 68182868746 100000000000 ≤ p0 ∧ "
                  "p0 < Rat.divInt 68182868747 100000000000",
    "compl_lt_num": "p0Compl < p0Num",
    "compl_pos": "0 < p0Compl",
    "ceiling_cross": "ceilingDen * (512 * 10 ^ 40) + 3 * ceilingDen * 393216 = "
                     "ceilingNum * 393216 * (512 * 10 ^ 40)",
    "ceiling_lt_25431316": "ceilingNum * 10 ^ 13 < 25431316 * ceilingDen",
    "ceiling_pos": "0 < ceilingNum",
    "six_256_sq": "6 * 256 ^ 2 = 393216",
    "ceiling_gt_bare": "ceilingDen < ceilingNum * 393216",
}


def _literals(stmt: str) -> list[int]:
    """Integer literals appearing in a statement, order-insensitive.

    This is the weakening detector for statements that mention no `def`: it
    notices `25431316` becoming `25431317`, `5` becoming `6`, or a band edge
    being nudged. It is insensitive to formatting, unlike a text comparison.
    """
    return sorted(int(x) for x in re.findall(r"\d+", stmt))


def _perturbations(env: dict):
    """Environments that differ from `env` in exactly one entry.

    Used to compare two statements behaviourally: two *equivalent* statements
    agree on every perturbation; a weakened one starts disagreeing as soon as a
    constant is moved off its real value.
    """
    for key, val in env.items():
        for factor in (2, 3):
            for cand in (val + 1, val - 1, val * factor):
                if isinstance(val, Fraction) and cand <= 0:
                    continue
                if isinstance(val, int) and cand <= 0:
                    continue
                alt = dict(env)
                alt[key] = cand
                yield f"{key}={cand}", alt


# --------------------------------------------------------------------------
# The module's shape
# --------------------------------------------------------------------------

def test_modul_existiert():
    assert MODULE.is_file(), f"missing {MODULE}"


def test_alle_theoreme_vorhanden():
    stmts = _statements()
    missing = [t for t in EXPECTED_THEOREMS if t not in stmts]
    assert not missing, f"theorems missing from the module: {missing}"


def test_importfrei():
    """Import-free is the whole point: it is what makes three-kernel checking
    take seconds instead of a Mathlib build."""
    src = MODULE.read_text(encoding="utf-8")
    imports = [ln for ln in src.splitlines() if ln.strip().startswith("import ")]
    assert not imports, f"module must be import-free, found: {imports}"


def test_kein_sorry_im_rumpf():
    body = _source().split("namespace")[-1]
    assert "sorry" not in body, "the module body must contain no `sorry`"


def test_defs_stimmen_mit_upstream():
    """The `def`s must reproduce the integers the upstream docstrings state."""
    env = _env()
    assert env["p0Num"] == P0_NUM
    assert env["p0Den"] == P0_DEN
    assert env["p0Compl"] == P0_COMPL
    assert env["p0"] == Fraction(P0_NUM, P0_DEN)


# --------------------------------------------------------------------------
# Every theorem's *own statement*, evaluated
# --------------------------------------------------------------------------

@pytest.mark.parametrize("name", EXPECTED_THEOREMS)
def test_aussage_gilt(name):
    """Evaluate the Lean statement itself. If someone weakens it — widens a
    band, flips a comparison, changes a constant — this fails even when the
    file still compiles."""
    assert _eval_lean(_statement(name), _env()), (
        f"Lean statement of {name!r} is false in Python:\n  {_statement(name)}")


def test_band_11_ist_scharf():
    """A vacuous band would satisfy `band_11` and prove nothing. Pin that the
    11-decimal band is one digit wide: p₀ sits inside it, and the neighbouring
    bands exclude it."""
    p0 = _env()["p0"]
    lo, hi = Fraction(68182868746, 10 ** 11), Fraction(68182868747, 10 ** 11)
    assert lo <= p0 < hi
    # Tightness: the next band up and the next band down both exclude p₀.
    assert not (hi <= p0 < Fraction(68182868748, 10 ** 11))
    assert not (Fraction(68182868745, 10 ** 11) <= p0 < lo)
    # And p₀ is not on an edge, where a one-sided band would be suspicious.
    assert p0 != lo and p0 != hi


def test_bande_liegt_echt_zwischen_den_schwellen():
    """The whole point of PairCeiling: `p₀ < 5/6` strictly, and `p₀ > 2/3`.
    Both margins must be substantial, not last-digit artefacts."""
    p0 = _env()["p0"]
    assert Fraction(2, 3) < p0 < Fraction(5, 6)
    assert p0 - Fraction(2, 3) > Fraction(1, 100)
    assert Fraction(5, 6) - p0 > Fraction(1, 10)


def test_ceiling_konstante_ist_die_summe():
    """`CeilingLaw256.lean` writes the constant as `1/(6·256²) + τ/512`; the
    module uses its single-fraction value. This pins that they are equal — the
    step that would catch a transcription slip in numerator or denominator."""
    env = _env()
    expected = Fraction(1, 6 * 256 ** 2) + TAU / 512
    actual = Fraction(env["ceilingNum"], env["ceilingDen"])
    assert actual == expected


def test_ceiling_marge_ist_duenn():
    """The margin to 2.5431316e-6 is ~9e-14. Pin that it is thin: a slack
    bound would make `ceiling_lt_25431316` uninformative."""
    env = _env()
    c = Fraction(env["ceilingNum"], env["ceilingDen"])
    margin = Fraction(25431316, 10 ** 13) - c
    assert 0 < margin < Fraction(1, 10 ** 12)


def test_beide_brucche_sind_gekuerzt():
    env = _env()
    assert gcd(env["p0Num"], env["p0Den"]) == 1
    assert gcd(env["ceilingNum"], env["ceilingDen"]) == 1


# --------------------------------------------------------------------------
# Anti-weakening: the statements must not merely be true, but *as stated*
# --------------------------------------------------------------------------

@pytest.mark.parametrize("name", EXPECTED_THEOREMS)
def test_literale_unveraendert(name):
    """The multiset of integer literals must match the canonical statement.

    A truth check alone cannot see weakening: `6 * p0Num < 6 * p0Den` is true
    for every positive pair, so flipping `5` to `6` passes a truth check. The
    literal multiset notices it. This is the check that the first version of
    this file lacked — measured by mutation, not assumed.
    """
    actual = _literals(_statement(name))
    expected = _literals(CANONICAL[name])
    assert actual == expected, (
        f"{name}: integer literals changed.\n"
        f"  module:    {actual}\n  canonical: {expected}")


@pytest.mark.parametrize("name", EXPECTED_THEOREMS)
def test_perturbation_aquivalenz(name):
    """Two equivalent statements agree on every perturbation of the
    environment; a weakened one does not.

    Example: `ceilingNum * 10^13 < 25431316 * ceilingDen` and the loosened
    `... < 25431317 * ceilingDen` both hold at the real values, but they
    disagree as soon as `ceilingNum` is nudged — so the perturbation profile
    separates them where a truth check cannot.
    """
    stmt, canon = _statement(name), CANONICAL[name]
    env = _env()
    mismatches = []
    for label, alt in _perturbations(env):
        got = _eval_lean(stmt, alt)
        want = _eval_lean(canon, alt)
        if got != want:
            mismatches.append((label, got, want))
    assert not mismatches, (
        f"{name}: differs from its canonical form under perturbation, so the "
        f"statement was weakened.\n  first disagreements: {mismatches[:3]}")


# --------------------------------------------------------------------------
# The kernels
# --------------------------------------------------------------------------

@needs_lean
def test_kernel1_lean_trust0():
    """`lean -t 0`: trust level 0, no compiler shortcuts, no sorryAx."""
    proc = subprocess.run(
        [str(LEAN_BIN), "-t", "0", str(MODULE)],
        cwd=str(REPO_ROOT / "zeta-23-lean-review"),
        capture_output=True, text=True, timeout=600)
    combined = proc.stdout + proc.stderr
    assert proc.returncode == 0, f"lean failed:\n{combined}"
    assert "sorryAx" not in combined
    assert "error" not in combined.lower(), f"lean reported errors:\n{combined}"
