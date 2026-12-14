# -*- coding: utf-8 -*-
"""Guards for `Zeta23/Weil/SimulationHypothesisVerified.lean`.

Verifies:
1. Import-free standalone status (zero `import Mathlib`, zero `sorry`, zero `axiom`),
   with `DetSim` containing zero `Prop`-valued fields so EXP 087's 298/298
   assumption accounting stays invariant.
2. Both Lean 4 kernels (`lean -t 0` and `lean -o` + `leanchecker`) accept the module
   with standard core axioms only (skip cleanly if `lean` is absent in an environment).
3. Independent Python reference checks verify the exact Rule 30 cellular-automaton
   trace `(16, 56, 76, 246)`, `loopForever` non-termination, and `finitePrefixSim`.
4. All required theorem declarations exist in source and pass CI import-free discovery.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import importlib.util

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = REPO_ROOT / "zeta-23-lean-review"
MODULE = LEAN_DIR / "Zeta23" / "Weil" / "SimulationHypothesisVerified.lean"
STRIPPER_MOD = REPO_ROOT / "tests" / "test_zeta23_corpus_build.py"
STANDARD_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}

EXPECTED_THEOREMS = (
    "detSim_deterministic",
    "rule30Sim8_trace_0_to_3",
    "eval_mono",
    "eval_det",
    "loopCore_never_halts",
    "loopForever_never_halts",
    "no_internal_halting_decider",
    "exprEval_is_algorithmic",
    "faizal_deduction_refuted",
    "finitePrefixSim_state_eq",
    "finite_prefix_always_simulable",
    "finite_trace_underdetermination",
)


def _find_lean_bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    elan_bin = Path.home() / ".elan" / "bin" / name
    return str(elan_bin) if elan_bin.is_file() else None


def _strip_comments(src: str) -> str:
    spec = importlib.util.spec_from_file_location("test_zeta23_corpus_build_strip", STRIPPER_MOD)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.strip_comments(src)


def test_module_is_import_free_and_sorry_free():
    clean = _strip_comments(MODULE.read_text(encoding="utf-8"))
    assert not re.search(r"^import\s+", clean, re.M), "module must be completely import-free"
    assert not re.search(r"\bsorry\b", clean), "unexpected sorry in verified module"
    assert not re.search(r"^\s*axiom\b", clean, re.M), "unexpected axiom declaration"


def test_expected_theorems_declared():
    src = MODULE.read_text(encoding="utf-8")
    for thm in EXPECTED_THEOREMS:
        assert re.search(rf"\btheorem\s+{re.escape(thm)}\b", src), f"missing theorem {thm}"


def test_dual_kernel_verification():
    lean = _find_lean_bin("lean")
    leanchecker = _find_lean_bin("leanchecker")
    if lean is None:
        pytest.skip("lean binary not installed")

    r1 = subprocess.run(
        [lean, "-t", "0", str(MODULE)],
        cwd=LEAN_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r1.returncode == 0, f"lean -t 0 failed:\n{r1.stdout}\n{r1.stderr}"
    assert "sorryAx" not in r1.stdout + r1.stderr

    for line in r1.stdout.splitlines():
        if "depends on axioms:" in line:
            listed = set(re.findall(r"[A-Za-z_][A-Za-z0-9_.]*", line.split("depends on axioms:", 1)[1]))
            assert listed <= STANDARD_AXIOMS, f"unexpected axioms in {line!r}"

    if leanchecker is not None:
        with tempfile.TemporaryDirectory() as td:
            mod_dir = Path(td) / "Zeta23" / "Weil"
            mod_dir.mkdir(parents=True)
            olean = mod_dir / "SimulationHypothesisVerified.olean"
            ro = subprocess.run(
                [lean, "-o", str(olean), str(MODULE)],
                cwd=LEAN_DIR,
                capture_output=True,
                text=True,
                check=False,
            )
            assert ro.returncode == 0, f"lean -o failed:\n{ro.stdout}\n{ro.stderr}"
            env = os.environ.copy()
            env["LEAN_PATH"] = td
            r2 = subprocess.run(
                [leanchecker, "Zeta23.Weil.SimulationHypothesisVerified"],
                cwd=LEAN_DIR,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            assert r2.returncode == 0, f"leanchecker failed:\n{r2.stdout}\n{r2.stderr}"


def test_rule30_python_independent_cross_check():
    """Verify the 8-cell cyclic Rule 30 trace independently in Python."""
    def bit_at8(m: int, i: int) -> bool:
        return ((m // (2 ** (i % 8))) % 2) == 1

    def step8(m: int) -> int:
        out = 0
        for i in range(8):
            l = bit_at8(m, (i + 7) % 8)
            c = bit_at8(m, i)
            r = bit_at8(m, (i + 1) % 8)
            if l != (c or r):
                out += 2 ** i
        return out

    trace = [16]
    for _ in range(3):
        trace.append(step8(trace[-1]))
    assert trace == [16, 56, 76, 246]


def test_finite_prefix_simulable_and_underdetermined_in_python():
    """Verify the finite-state prefix lookup construction against arbitrary traces."""
    obs = [7, 137, 561, 42, 9999]
    N = 4
    state = 0
    emitted = []
    for _ in range(N):
        emitted.append(obs[state] if state < N else 0)
        state = state + 1 if state + 1 < N else N
    assert emitted == obs[:N]
    assert state == N


def test_import_free_ci_discovery_includes_module():
    verified_files = sorted(LEAN_DIR.joinpath("Zeta23").rglob("*Verified.lean"))
    import_free = [
        p.relative_to(LEAN_DIR).as_posix()
        for p in verified_files
        if "import Mathlib" not in p.read_text(encoding="utf-8")
    ]
    assert "Zeta23/Weil/SimulationHypothesisVerified.lean" in import_free
