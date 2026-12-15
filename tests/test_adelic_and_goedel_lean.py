# -*- coding: utf-8 -*-
"""Guards for Phase 2 (AdelicContinuousBridge) and Gödel Rotating Universe formalizations."""

from __future__ import annotations

import importlib.util
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = REPO_ROOT / "zeta-23-lean-review"
EXP086_TOOL = REPO_ROOT / "tools" / "exp086_mathlib_contact.py"
UNCOVERED_TOOL = REPO_ROOT / "tools" / "uncovered_modules.py"

NEW_MODULES = (
    "Zeta23/Weil/AdelicContinuousBridge.lean",
    "Zeta23/Weil/GoedelUniverseVerified.lean",
    "Zeta23/Weil/GoedelUniverseMathlibBridge.lean",
)


def _load_exp086():
    spec = importlib.util.spec_from_file_location("exp086_for_089", EXP086_TOOL)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_modules_exist_zero_sorry_zero_axiom():
    exp086 = _load_exp086()
    for rel in NEW_MODULES:
        p = LEAN_DIR / rel
        assert p.is_file(), f"missing {rel}"
        clean = exp086.strip_comments(p.read_text(encoding="utf-8"))
        assert not exp086.SORRY_RE.search(clean), f"unexpected sorry in {rel}"
        assert not exp086.AXIOM_RE.search(clean), f"unexpected axiom in {rel}"

    # Trust-Level-0 file must remain strictly import-free
    gv_src = (LEAN_DIR / "Zeta23/Weil/GoedelUniverseVerified.lean").read_text(encoding="utf-8")
    assert not any(line.strip().startswith("import ") for line in gv_src.splitlines()), (
        "GoedelUniverseVerified.lean must remain import-free for Trust-Level-0 checking"
    )


def test_documented_symbols_present():
    expected = {
        "Zeta23/Weil/AdelicContinuousBridge.lean": (
            "zetaCanonical",
            "zetaCanonical_isPrimitiveRoot",
            "torsionPoint",
            "continuous_fourier_eq_zetaCanonical_pow",
            "discreteFourierMatrix_eq_sampled_continuous_fourier",
            "sampled_fourier_discrete_l2_isometry",
            "master_sampled_fourier_l2_contraction",
            "continuous_circle_parseval",
            "continuous_fourier_distinct_modes",
            "finite_prime_torus_does_not_saturate_L2",
        ),
        "Zeta23/Weil/GoedelUniverseVerified.lean": (
            "goedelGPhiPhi",
            "goedelBlockDet",
            "goedelBlockDet_eq",
            "goedel_ctc_horizon_int",
            "classical_ctc_not_impossible",
            "classical_odd_ctc_unsolvable",
            "novikov_period_two_consistent",
            "novikov_fixed_point_equiv",
        ),
        "Zeta23/Weil/GoedelUniverseMathlibBridge.lean": (
            "goedelGtt",
            "goedelGtPhi",
            "goedelGPhiPhiReal",
            "goedel_metric_block_det",
            "goedel_metric_lorentzian_nonzero",
            "goedel_ctc_radius_iff",
            "pauliX",
            "plusProj",
            "pauliX_mem_unitary",
            "plusProj_isStarProjection_and_trace",
            "deutsch_ctc_pauliX_pure_fixed_point",
            "deutsch_ctc_maximally_mixed_fixed_point",
        ),
    }
    for rel, syms in expected.items():
        src = (LEAN_DIR / rel).read_text(encoding="utf-8")
        for s in syms:
            assert s in src, f"missing symbol {s!r} in {rel}"


def test_uncovered_modules_discovers_all_three():
    out = subprocess.run(
        [sys.executable, str(UNCOVERED_TOOL), "--lean-dir", str(LEAN_DIR)],
        capture_output=True, text=True, timeout=120,
    )
    assert out.returncode == 0, out.stderr
    mods = set(out.stdout.split())
    for mod in (
        "Zeta23.Weil.AdelicContinuousBridge",
        "Zeta23.Weil.GoedelUniverseVerified",
        "Zeta23.Weil.GoedelUniverseMathlibBridge",
    ):
        assert mod in mods, f"{mod} not discovered by uncovered_modules.py"


@pytest.mark.parametrize("q", [3, 5, 7, 11])
def test_discrete_continuous_fourier_and_operator_norms(q: int):
    # Discrete DFT F_q == (1/sqrt(q)) * continuous character e^{2 pi i k x} at torsion x = j/q
    idx = np.arange(q)
    tor_pts = idx / float(q)
    F_cont = np.exp(2j * math.pi * np.outer(idx, tor_pts)) / math.sqrt(q)
    zeta = np.exp(2j * math.pi / q)
    F_disc = np.array([[zeta ** ((i * j) % q) for j in idx] for i in idx]) / math.sqrt(q)
    assert np.allclose(F_disc, F_cont, atol=1e-13)

    # Diagonal quadratic Gauss phase D_1 and Galois projector Pi_G
    D1 = np.diag([zeta ** ((x * x) % q) for x in idx])
    Pi_G = np.zeros((q, q), dtype=complex)
    Pi_G[0, 0] = 1.0
    Pi_G[1:, 1:] = 1.0 / (q - 1)
    W = Pi_G @ D1 @ F_disc

    # Spectral L2 norm <= 1 (exact contraction), while linfty_opNorm (row sum) == sqrt(q) > 1
    l2_norm = np.linalg.norm(W, ord=2)
    linf_norm = np.linalg.norm(W, ord=np.inf)
    assert l2_norm <= 1.0 + 1e-12
    assert abs(linf_norm - math.sqrt(q)) < 1e-12
    assert linf_norm > 1.0


def test_goedel_metric_horizon_and_deutsch_ctc():
    r_crit = math.asinh(1.0)
    for r in (0.1, 0.5, r_crit, 1.0, 1.5, 2.0):
        s = math.sinh(r)
        c = math.cosh(r)
        g_tt = -1.0
        g_tphi = -math.sqrt(2.0) * (s ** 2)
        g_phiphi = (s ** 2) * (1.0 - s ** 2)
        det = g_tt * g_phiphi - (g_tphi ** 2)
        assert abs(det - (-(s ** 2) * (c ** 2))) < 1e-12
        assert det < 0.0  # Lorentzian non-degeneracy across the chronology horizon
        if r < r_crit - 1e-9:
            assert g_phiphi > 0.0
        elif r > r_crit + 1e-9:
            assert g_phiphi < 0.0
        else:
            assert abs(g_phiphi) < 1e-14

    # Deutsch D-CTC pure projector fixed point |+><+| under Pauli-X
    X = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=complex)
    plus_proj = 0.5 * np.ones((2, 2), dtype=complex)
    assert np.allclose(plus_proj @ plus_proj, plus_proj)
    assert np.allclose(plus_proj.conj().T, plus_proj)
    assert abs(np.trace(plus_proj) - 1.0) < 1e-14
    assert np.allclose(X @ plus_proj @ X.conj().T, plus_proj)
