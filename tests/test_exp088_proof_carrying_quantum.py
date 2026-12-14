# -*- coding: utf-8 -*-
"""Guards for EXP 088 — Proof-Carrying Quantum Symmetry & Mersenne-31 Dual-QPU Run.

Verifies:
1. `Zeta23/Weil/ProofCarryingQuantumVerified.lean` is import-free, sorry/axiom-free,
   passes both Lean 4 kernels (`lean -t 0` and `leanchecker`), and is picked up by CI.
2. `Zeta23/Weil/QuantumChannelMathlibBridge.lean` is sorry/axiom-free, exposes all
   matrix unitarity/Kraus theorems, and is discovered by `tools/uncovered_modules.py`.
3. `pt_qpu_proof_carrying_088.verify_lean_circuit_equivalences()` proves exact Qiskit
   operator equality for all N=31 single-cycle 4-SWAP powers and N=15 anchor.
4. Frozen prereg SHA-256 and raw-to-results evaluation on `ibm_fez` & `ibm_kingston`
   recompute deterministically without silent alteration.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = REPO_ROOT / "zeta-23-lean-review"
MOD_VERIFIED = LEAN_DIR / "Zeta23" / "Weil" / "ProofCarryingQuantumVerified.lean"
MOD_BRIDGE = LEAN_DIR / "Zeta23" / "Weil" / "QuantumChannelMathlibBridge.lean"
STRIPPER_MOD = REPO_ROOT / "tests" / "test_zeta23_corpus_build.py"
UNCOVERED_TOOL = REPO_ROOT / "tools" / "uncovered_modules.py"

PREREG_FILE = REPO_ROOT / "pt_qpu_proof_carrying_088_prereg.json"
RAW_FEZ_FILE = REPO_ROOT / "pt_qpu_proof_carrying_088_raw_fez.json"
RAW_KINGSTON_FILE = REPO_ROOT / "pt_qpu_proof_carrying_088_raw_kingston.json"
RESULTS_FILE = REPO_ROOT / "pt_qpu_proof_carrying_088_results.json"

STANDARD_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _find_lean_bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    elan = Path.home() / ".elan" / "bin" / name
    return str(elan) if elan.is_file() else None


def test_lean_modules_clean_and_discovered():
    strip_fn = _load_mod("stripper_088", STRIPPER_MOD).strip_comments
    clean_v = strip_fn(MOD_VERIFIED.read_text(encoding="utf-8"))
    assert not re.search(r"^import\s+", clean_v, re.M)
    assert not re.search(r"\bsorry\b", clean_v)
    assert not re.search(r"^\s*axiom\b", clean_v, re.M)

    clean_b = strip_fn(MOD_BRIDGE.read_text(encoding="utf-8"))
    assert not re.search(r"\bsorry\b", clean_b)
    assert not re.search(r"^\s*axiom\b", clean_b, re.M)
    for sym in (
        "matrix_unitary_conj_trace",
        "matrix_starProj_unitary_invariant",
        "matrix_starProj_conj_chain",
        "kraus_conj_selfAdjoint",
        "kraus_cptp_trace_preserve",
        "perm_matrix_mem_unitary",
    ):
        assert sym in clean_b

    uncovered = _load_mod("uncovered_088", UNCOVERED_TOOL).uncovered(LEAN_DIR)
    assert "Zeta23.Weil.QuantumChannelMathlibBridge" in uncovered


def test_verified_module_dual_kernel():
    lean = _find_lean_bin("lean")
    leanchecker = _find_lean_bin("leanchecker")
    if lean is None:
        pytest.skip("lean binary not available")

    r1 = subprocess.run([lean, "-t", "0", str(MOD_VERIFIED)], cwd=LEAN_DIR, capture_output=True, text=True, check=False)
    assert r1.returncode == 0, r1.stdout + r1.stderr
    assert "sorryAx" not in r1.stdout + r1.stderr

    if leanchecker is not None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "Zeta23" / "Weil"
            out_dir.mkdir(parents=True)
            olean = out_dir / "ProofCarryingQuantumVerified.olean"
            ro = subprocess.run([lean, "-o", str(olean), str(MOD_VERIFIED)], cwd=LEAN_DIR, capture_output=True, text=True, check=False)
            assert ro.returncode == 0, ro.stdout + ro.stderr
            env = os.environ.copy()
            env["LEAN_PATH"] = td
            r2 = subprocess.run([leanchecker, "Zeta23.Weil.ProofCarryingQuantumVerified"], cwd=LEAN_DIR, env=env, capture_output=True, text=True, check=False)
            assert r2.returncode == 0, r2.stdout + r2.stderr


def test_qiskit_unitary_circuit_matches_lean():
    import pt_qpu_proof_carrying_088 as exp088

    eq = exp088.verify_lean_circuit_equivalences()
    assert eq["all_n31_exact"] is True
    assert eq["n15_anchor_unitary_exact"] is True


def test_prereg_digest_and_raw_results_recomputation():
    import pt_qpu_proof_carrying_088 as exp088

    prereg = json.loads(PREREG_FILE.read_text(encoding="utf-8"))
    sha_saved = prereg["prereg_sha256"]
    prereg_no_sha = {k: v for k, v in prereg.items() if k != "prereg_sha256"}
    sha_calc = hashlib.sha256(json.dumps(prereg_no_sha, sort_keys=True).encode("utf-8")).hexdigest()
    assert sha_saved == sha_calc

    results = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    assert results["prereg_sha256"] == sha_saved

    for bname, rpath in (("ibm_fez", RAW_FEZ_FILE), ("ibm_kingston", RAW_KINGSTON_FILE)):
        raw = json.loads(rpath.read_text(encoding="utf-8"))
        assert raw["prereg_sha256"] == sha_saved
        recomputed = exp088.evaluate_backend_counts(raw["counts"])
        saved_b = results["backends"][bname]
        assert recomputed["verdicts"] == saved_b["verdicts"]
        assert abs(recomputed["arm0_n31"]["exact5_mass"] - saved_b["arm0_n31"]["exact5_mass"]) < 1e-12
        assert abs(recomputed["arm2_starproj_shallow"]["f0_fidelity"] - saved_b["arm2_starproj_shallow"]["f0_fidelity"]) < 1e-12
        assert abs(recomputed["arm3_starproj_deep"]["f0_fidelity"] - saved_b["arm3_starproj_deep"]["f0_fidelity"]) < 1e-12
        assert abs(recomputed["arm4_n15_anchor"]["peak_mass"] - saved_b["arm4_n15_anchor"]["peak_mass"]) < 1e-12
