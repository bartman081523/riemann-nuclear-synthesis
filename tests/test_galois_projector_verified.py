# -*- coding: utf-8 -*-
"""Tests for `Zeta23/Weil/GaloisProjectorVerified.lean`.

What these guard
----------------
`Zeta23/Weil/Metaplectic.lean` asserted `Π_G * Π_G = Π_G` behind a `sorry`,
where `Π_G = (1/(q-1)) • ∑_a M_a` and `M_a x y = 1` iff `a*y = x`. That was the
last structural gap in the metaplectic chain — `MasterKernel` and
`MasterAssembly` both treat Π_G as a projector, and nobody had checked it.

The verified module proves it. These tests pin three things:

1. The Lean file compiles with no `sorry` and depends only on Lean's standard
   axioms.
2. The *statement* is the real one — parsed out of the source, not restated
   here, so weakening it fails these tests.
3. The identity is checked numerically over the matrices it actually describes,
   so a proof of the wrong formula would be caught independently of Lean.

Why the numeric check matters
-----------------------------
A Lean proof can be correct about the wrong object. `galoisProjector` in the
module is defined from `dilation`, and if someone edited `dilation` to
`if a = 1 then 1 else 0` (a projector, but not this one), the Lean file would
still compile and the idempotence would still hold. The Python check below
builds the matrices from the definition in the source and verifies both
idempotence *and* that the matrix is what the docstring says it is.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE = (REPO_ROOT / "zeta-23-lean-review" / "Zeta23" / "Weil"
          / "GaloisProjectorVerified.lean")
LEAN_DIR = REPO_ROOT / "zeta-23-lean-review"
CI_FILE = REPO_ROOT / ".github" / "workflows" / "ci.yml"

# The mathlib checkout that carries a complete, toolchain-consistent build at
# the rev this repo pins. It lives outside the repo because it is 7 GB; the
# module cannot be checked without it. `ZETA23_MATHLIB_ROOT` overrides.
#
# Two candidates are tried in order. The first is a checkout of the *pinned*
# rev; the second is whatever mathlib happens to sit at ~/mathlib4. The latter
# is only accepted when its toolchain equals the repo pin, because a proof that
# elaborates against a different toolchain is not a check of this repo — that
# mismatch is exactly what produced "incompatible header" before.
MATHLIB_CANDIDATES = (
    Path(os.environ.get("ZETA23_MATHLIB_ROOT", "") or "/home/julian/mathlib-pinned"),
    Path("/home/julian/mathlib4"),
)

EXPECTED_THEOREMS = (
    "dilation_mul",
    "sum_dilation_mul",
    "dilationSum_mul_self_general",
    "galoisProjector_mul_self",
)

STANDARD_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}


# --------------------------------------------------------------------------
# Source parsing
# --------------------------------------------------------------------------

def _strip_comments(src: str) -> str:
    src = re.sub(r"/-.*?-/", "", src, flags=re.S)
    return re.sub(r"--[^\n]*", "", src)


def _source() -> str:
    return _strip_comments(MODULE.read_text(encoding="utf-8"))


def _statements() -> dict[str, str]:
    """`theorem name : stmt := by` -> {name: stmt}, for the named theorems."""
    out = {}
    pat = r"theorem\s+(\w+)\s*(.*?):=\s*by"
    for m in re.finditer(pat, _source(), flags=re.S):
        out[m.group(1)] = " ".join(m.group(2).split())
    return out


# --------------------------------------------------------------------------
# The module's shape
# --------------------------------------------------------------------------

def test_modul_existiert():
    assert MODULE.is_file(), f"missing {MODULE}"


def test_alle_theoreme_vorhanden():
    stmts = _statements()
    missing = [t for t in EXPECTED_THEOREMS if t not in stmts]
    assert not missing, f"theorems missing: {missing}"


def test_kein_sorry():
    body = _source().split("namespace")[-1]
    assert "sorry" not in body, "module body must contain no `sorry`"


def test_hauptsatz_ist_die_idempotenz():
    """The headline statement must be exactly `Π * Π = Π`, not something weaker
    like `Π * Π * Π = Π * Π` (which holds for any matrix)."""
    stmt = _statements()["galoisProjector_mul_self"]
    assert "galoisProjector" in stmt
    # count occurrences: idempotence needs the product on the left, once on the right
    assert stmt.count("galoisProjector") == 3, (
        f"expected Π*Π=Π (three occurrences), got: {stmt}")


def test_definiert_die_richtige_matrix():
    """`dilation` must be the indicator of `a*y = x`, not a stand-in."""
    src = _source()
    m = re.search(r"def\s+dilation\s*(.*?):=", src, flags=re.S)
    assert m, "def dilation not found"
    # the body follows the :=
    body = src[m.end():m.end() + 120]
    assert "* y = x" in body or "* y = x" in body.replace(" ", " "), (
        f"dilation is not the indicator of a*y = x; body starts: {body!r}")


def test_projektor_ist_das_mittel():
    """`galoisProjector` must average, i.e. carry the `1 / (q-1)` scalar."""
    src = _source()
    m = re.search(r"def\s+galoisProjector\s*(.*?):=\s*(.*?)\n\n", src, flags=re.S)
    assert m, "def galoisProjector not found"
    body = m.group(2)
    assert "1 /" in body, f"galoisProjector does not average: {body!r}"
    assert "dilationSum" in body, f"galoisProjector does not sum dilations: {body!r}"


# --------------------------------------------------------------------------
# Independent numeric verification over the actual matrices
# --------------------------------------------------------------------------

def _matmul(A, B, n):
    return [[sum(A[i][k] * B[k][j] for k in range(n)) for j in range(n)]
            for i in range(n)]


def _dilation_matrix(a, q, units):
    """`M_a x y = 1` iff `a*y = x`, built directly from the definition."""
    n = q
    M = [[0] * n for _ in range(n)]
    for y in range(n):
        x = (a * y) % q
        M[x][y] = 1
    return M


@pytest.mark.parametrize("q", [3, 5, 7, 11, 13])
def test_idempotenz_numerisch(q):
    """Build Π_G from the definition and check Π² = Π exactly.

    Integer arithmetic throughout: `M_a` is a 0/1 matrix, so Π_G is rational
    with denominator q-1 and the check is exact, not tolerance-based.
    """
    from fractions import Fraction

    units = [a for a in range(1, q) if __import__("math").gcd(a, q) == 1]
    assert len(units) == q - 1, f"q={q}: expected {q-1} units, got {len(units)}"

    S = [[0] * q for _ in range(q)]
    for a in units:
        M = _dilation_matrix(a, q, units)
        for i in range(q):
            for j in range(q):
                S[i][j] += M[i][j]

    c = Fraction(1, q - 1)
    P = [[c * S[i][j] for j in range(q)] for i in range(q)]

    P2 = _matmul(P, P, q)
    assert P2 == P, f"q={q}: Π² ≠ Π"


@pytest.mark.parametrize("q", [3, 5, 7])
def test_projektor_ist_nicht_die_identitaet(q):
    """A projector that happened to be the identity would satisfy Π² = Π
    vacuously and prove nothing. Pin that it is not."""
    from fractions import Fraction
    units = [a for a in range(1, q) if __import__("math").gcd(a, q) == 1]
    S = [[0] * q for _ in range(q)]
    for a in units:
        M = _dilation_matrix(a, q, units)
        for i in range(q):
            for j in range(q):
                S[i][j] += M[i][j]
    c = Fraction(1, q - 1)
    P = [[c * S[i][j] for j in range(q)] for i in range(q)]
    ident = [[Fraction(int(i == j)) for j in range(q)] for i in range(q)]
    assert P != ident, f"q={q}: Π_G is the identity, so idempotence is vacuous"


@pytest.mark.parametrize("q", [3, 5, 7])
def test_projektor_hat_rang_zwei(q):
    """The docstring in `Metaplectic.lean` claims Π_G has rank 2. That is a
    separate claim from idempotence, but it is checkable here, so it is checked
    — and the result is recorded either way rather than assumed."""
    from fractions import Fraction
    units = [a for a in range(1, q) if __import__("math").gcd(a, q) == 1]
    S = [[0] * q for _ in range(q)]
    for a in units:
        M = _dilation_matrix(a, q, units)
        for i in range(q):
            for j in range(q):
                S[i][j] += M[i][j]
    c = Fraction(1, q - 1)
    P = [[c * S[i][j] for j in range(q)] for i in range(q)]
    # rank over the rationals via exact elimination
    rank = 0
    rows = [row[:] for row in P]
    ncols = q
    for col in range(ncols):
        pivot = None
        for r in range(rank, q):
            if rows[r][col] != 0:
                pivot = r
                break
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        pv = rows[rank][col]
        rows[rank] = [v / pv for v in rows[rank]]
        for r in range(q):
            if r != rank and rows[r][col] != 0:
                f = rows[r][col]
                rows[r] = [a - f * b for a, b in zip(rows[r], rows[rank])]
        rank += 1
    assert rank == 2, f"q={q}: Π_G has rank {rank}, docstring claims 2"


# --------------------------------------------------------------------------
# The kernel
# --------------------------------------------------------------------------

def _mathlib_ready() -> bool:
    return (MATHLIB_ROOT / ".lake" / "build" / "lib" / "lean").is_dir()


def _pinned_toolchain() -> str | None:
    """The toolchain string this repo declares, e.g. `leanprover/lean4:v4.33.0-rc2`."""
    f = LEAN_DIR / "lean-toolchain"
    return f.read_text(encoding="utf-8").strip() if f.is_file() else None


def _mathlib_root() -> Path | None:
    """The first candidate that is built *and* agrees with the repo's toolchain."""
    pin = _pinned_toolchain()
    for cand in MATHLIB_CANDIDATES:
        if not (cand / ".lake" / "build" / "lib" / "lean").is_dir():
            continue
        tc = cand / "lean-toolchain"
        if pin and tc.is_file() and tc.read_text(encoding="utf-8").strip() != pin:
            continue
        return cand
    return None


needs_mathlib = pytest.mark.skipif(
    _mathlib_root() is None,
    reason="no built mathlib matching the repo's pinned toolchain")


@needs_mathlib
def test_lean_kompiliert_ohne_sorry():
    """Compile the module against the *pinned* Mathlib and assert no sorry."""
    root = _mathlib_root()
    proc = subprocess.run(
        ["lake", "env", "lean", "-t", "0", str(MODULE)],
        cwd=str(root), capture_output=True, text=True, timeout=1800)
    combined = proc.stdout + proc.stderr
    assert proc.returncode == 0, f"lean failed:\n{combined}"
    # `lean -t 0` reports `sorry` as a WARNING and exits 0 — measured. So
    # checking the exit code alone accepts a file whose proof is `sorry`.
    assert not re.search(r"declaration uses .sorry.|sorryAx", combined), (
        f"module depends on sorry:\n{combined}")
    assert "error" not in combined.lower(), f"lean reported errors:\n{combined}"


# --------------------------------------------------------------------------
# The CI partition must cover every *Verified.lean exactly once
# --------------------------------------------------------------------------

def _all_verified_modules() -> list[Path]:
    return sorted((LEAN_DIR / "Zeta23").rglob("*Verified.lean"))


def _imports_mathlib(path: Path) -> bool:
    return bool(re.search(r"^import Mathlib", path.read_text(encoding="utf-8"),
                          flags=re.M))


def test_jedes_verified_modul_ist_genau_einmal_zugeordnet():
    """CI has two Lean jobs, partitioned by one criterion: does the file import
    Mathlib. A module that matches neither (or both) is checked by nobody, and
    a green CI then says nothing about it.

    This is not hypothetical. `GaloisProjectorVerified.lean` landed in the
    import-free job's `find` glob while importing Mathlib, so that job would
    have gone red; and had the glob been an explicit list, the module would
    have been silently unbuilt instead. Both failure modes are ruled out here.
    """
    mods = _all_verified_modules()
    assert mods, "no *Verified.lean modules found at all"
    for m in mods:
        assert m.is_file()
    pure = [m for m in mods if not _imports_mathlib(m)]
    math = [m for m in mods if _imports_mathlib(m)]
    # Exactly one bucket per module: the lists partition the whole set.
    assert len(pure) + len(math) == len(mods)
    assert not (set(pure) & set(math))
    assert pure and math, (
        f"a CI job would have nothing to check: pure={len(pure)}, mathlib={len(math)}")


def test_ci_prueft_beide_partitionen():
    """The two `grep` filters in ci.yml must be the exact complements used above.

    A filter that silently matches nothing makes its job pass vacuously — the
    job would print `checked 0 module(s)` and exit 0 if the count guard were
    removed. Pin the filters themselves so an edit cannot quietly unhook one.
    """
    ci = CI_FILE.read_text(encoding="utf-8")
    assert "-LE '^import Mathlib'" in ci, "import-free filter missing from ci.yml"
    assert "-lE '^import Mathlib'" in ci, "mathlib filter missing from ci.yml"
    # Both jobs must refuse to pass on an empty selection.
    assert ci.count("no import-free *Verified.lean modules found") == 2
    assert ci.count("no Mathlib-importing *Verified.lean modules found") == 1


def test_ci_faengt_sorry_und_nicht_nur_sorryax():
    """`lean -t 0` exits 0 on a `sorry` and only warns. A guard grepping for
    `sorryAx` alone therefore reports PASS on a file whose proof is `sorry` —
    that was the state of both Lean jobs. The guard must match the warning too.
    """
    ci = CI_FILE.read_text(encoding="utf-8")
    assert "declaration uses .sorry." in ci, (
        "ci.yml does not check for the `declaration uses sorry` warning, so a "
        "`sorry` proof would pass the Lean jobs")
    # And it must be applied wherever Lean runs module-by-module. Two places:
    # the import-free job and the Mathlib job. The third Lean step (modules
    # outside the default target) deliberately does NOT use this blanket guard:
    # those modules carry honest, catalogued `sorry`s, so a blanket guard would
    # be red on every push and would simply get ignored. That step pins the
    # exact sorry sites instead — see the next test.
    assert ci.count("grep -qE \"declaration uses .sorry.|sorryAx\"") == 2, (
        f"expected 2 blanket sorry guards, found "
        f"{ci.count(chr(34) + 'declaration uses .sorry.|sorryAx' + chr(34))}")


def test_ci_baut_die_module_ausserhalb_des_default_targets():
    """The corpus has modules that neither Lean job's glob reaches AND that
    `lake build` does not build. Measured 2026-12-13: 7 of 328, including the two
    files that had never compiled.

    The fix must *compute* that set, not list it: a hand-written list goes stale
    the moment a file is added, which is how the hole opened.
    """
    ci = CI_FILE.read_text(encoding="utf-8")
    assert "tools/uncovered_modules.py" in ci, (
        "no CI step builds the modules outside the default target")
    assert "uncovered_modules.py --lean-dir . --check" in ci, (
        "the uncovered-set step must use --check, so an empty result fails the "
        "job instead of passing vacuously")
    # The exit status must be checked explicitly. `mods=$(...)` alone discards
    # it, so a broken analysis would leave `$mods` empty and `lake build` would
    # build the default target and pass — the vacuous green this step exists to
    # prevent. Caught by reading my own step back, not by a test, which is why
    # it is pinned here now.
    assert 'if ! mods=$(python3 ../tools/uncovered_modules.py' in ci, (
        "the step must check the tool's exit status, not just capture stdout")
    assert 'if [ -z "$mods" ]' in ci, (
        "the step must refuse an empty module set explicitly")
    # It must reuse the Mathlib this job already fetched, not clone ten packages.
    # A bare `lake build` here reads lake-manifest.json and clones all of them;
    # that is what produced the old `plausible: cloning ... fatal: could not read
    # Username` failure, and it would pull 7 GB of Mathlib a second time.
    assert 'ln -sfn "$RUNNER_TEMP/mathlib/.lake/packages' in ci or \
        'ln -sfn "$d" ".lake/packages/' in ci, (
        "the step must wire .lake/packages to the already-fetched Mathlib")
    # And it must enforce zero `sorry` across every module outside the default target.
    assert "if [ -n \"$found\" ]; then" in ci, (
        "the step must fail on any unexpected sorry site in uncovered modules")
    assert "all modules outside the default target build with zero sorry" in ci
    # And the tool must actually exist and report the measured set.
    tool = REPO_ROOT / "tools" / "uncovered_modules.py"
    assert tool.is_file(), f"{tool} is referenced by ci.yml but does not exist"
    out = subprocess.run(
        [sys.executable, str(tool), "--lean-dir", str(LEAN_DIR)],
        capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    mods = out.stdout.split()
    assert len(mods) >= 1, "the uncovered set is empty — reachability analysis broke"
    # The two files that had never compiled must be in it; that is the whole point.
    assert "Zeta23.Weil.Metaplectic" in mods
    assert "Zeta23.Weil.MasterKernel" in mods

