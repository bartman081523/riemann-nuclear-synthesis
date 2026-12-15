# -*- coding: utf-8 -*-
"""Regression tests for EXP 089 — Non-Markovian Noise Mitigation, q=31 Galois Walk & Deutsch CTC."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

import pt_qpu_nonmarkovian_089 as exp089

REPO_ROOT = Path(__file__).resolve().parents[1]
PREREG_FILE = REPO_ROOT / "pt_qpu_nonmarkovian_089_prereg.json"
RAW_FEZ_FILE = REPO_ROOT / "pt_qpu_nonmarkovian_089_raw_fez.json"
RAW_KINGSTON_FILE = REPO_ROOT / "pt_qpu_nonmarkovian_089_raw_kingston.json"
RESULTS_FILE = REPO_ROOT / "pt_qpu_nonmarkovian_089_results.json"

EXPECTED_PREREG_SHA = "ee3998764a8922d7af39a22d671e9be1c3cc9cae59431e4ee8f0f06d33de05fb"


def test_prereg_canonical_sha256():
    prereg = json.loads(PREREG_FILE.read_text(encoding="utf-8"))
    saved = prereg["prereg_sha256"]
    assert saved == EXPECTED_PREREG_SHA
    no_sha = {k: v for k, v in prereg.items() if k != "prereg_sha256"}
    recomputed = hashlib.sha256(json.dumps(no_sha, sort_keys=True).encode("utf-8")).hexdigest()
    assert recomputed == saved

    results = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    assert results["prereg_sha256"] == saved


def test_exact_galois_sector_and_deutsch_ctc():
    exact = exp089.verify_circuit_exactness()
    assert abs(exact["w5_k0_orbit_overlap"] - 1.0) < 1e-12
    assert exact["w5_k2_invariant_overlap"] < 1e-12
    assert exact["w5_k2_orthogonal_to_PiG"] is True

    ev = exact["ideal_eval"]
    # Period-5 QPE on 5 ancilla qubits has exact spectral leakage around multiples of 32/5 = 6.4 (~0.7835)
    assert 0.75 < ev["arm0_n31"]["exact5_mass"] < 0.85
    assert ev["arm0_n31"]["z_exact5"] > 100.0
    assert ev["arm1_neg_ctrl"]["bin0_mass"] > 0.99
    assert ev["trackB_galois_q31"]["p0_inv"] > 0.99
    assert abs(ev["trackB_galois_q31"]["p0_ortho_k2"] - exp089.GALOIS_ORTHO_IDEAL_P0) < 0.02
    assert ev["trackC_deutsch_ctc"]["p0_quantum_plus"] > 0.99
    assert ev["trackC_deutsch_ctc"]["p0_classical_odd_not"] == 0.0


def test_iterative_bayes_unfolding_sanity():
    marginals = [
        {"q": 0, "p0_given_0": 0.90, "p1_given_1": 0.85},
        {"q": 1, "p0_given_0": 0.92, "p1_given_1": 0.88},
    ]
    # True state = |10> (bit index 0 = 0, bit index 1 = 1 -> integer 2 -> bitstring "10")
    M0 = np.array([[0.90, 0.15], [0.10, 0.85]])
    M1 = np.array([[0.92, 0.12], [0.08, 0.88]])
    M = np.kron(M1, M0)
    true_vec = np.array([0.0, 0.0, 1.0, 0.0])
    noisy_vec = M @ true_vec
    counts = {format(i, "02b"): int(round(noisy_vec[i] * 10000)) for i in range(4)}

    unfolded = exp089.iterative_bayes_unfold(counts, marginals, nbits=2, n_iter=30)
    assert unfolded[2] > 0.97
    assert unfolded[2] > noisy_vec[2] + 0.15


def test_raw_to_results_recomputation_dual_qpu():
    prereg = json.loads(PREREG_FILE.read_text(encoding="utf-8"))
    results = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))

    for bname, rpath in (("ibm_fez", RAW_FEZ_FILE), ("ibm_kingston", RAW_KINGSTON_FILE)):
        raw = json.loads(rpath.read_text(encoding="utf-8"))
        assert raw["status"] == "DONE"
        assert raw["prereg_sha256"] == EXPECTED_PREREG_SHA

        base_counts = raw["raw_counts_baseline"]
        mit_counts = raw["raw_counts_xy4_twirl"]
        for cname in exp089.CIRCUIT_NAMES:
            assert sum(base_counts[cname].values()) == exp089.SHOTS
        for cname in exp089.MITIGATED_ARMS:
            assert sum(mit_counts[cname].values()) == exp089.SHOTS

        marg = exp089.extract_readout_marginals(base_counts["cal_all0_10q"], base_counts["cal_all1_10q"], 10)
        ev_base = exp089.evaluate_counts(base_counts, marginals=marg)
        ev_mit = exp089.evaluate_counts(mit_counts, marginals=marg)

        saved_b = results["backends"][bname]
        assert abs(ev_base["arm0_n31"]["exact5_mass"] - saved_b["baseline_eval"]["arm0_n31"]["exact5_mass"]) < 1e-12
        assert abs(ev_mit["arm0_n31"]["exact5_mass"] - saved_b["xy4_twirl_eval"]["arm0_n31"]["exact5_mass"]) < 1e-12
        assert abs(ev_mit["arm0_n31"]["exact5_ro_mit"] - saved_b["xy4_twirl_eval"]["arm0_n31"]["exact5_ro_mit"]) < 1e-12
        assert abs(ev_mit["trackB_galois_q31"]["separation_inv_minus_ortho"] - saved_b["xy4_twirl_eval"]["trackB_galois_q31"]["separation_inv_minus_ortho"]) < 1e-12
        assert abs(ev_base["trackC_deutsch_ctc"]["p0_quantum_plus"] - saved_b["baseline_eval"]["trackC_deutsch_ctc"]["p0_quantum_plus"]) < 1e-12

        # Verify exact preregistered thresholds
        mk_ex5 = prereg["aer_checks"]["markovian_aer"][bname]["arm0_n31"]["exact5_mass"]
        nm_ex5 = prereg["aer_checks"]["nonmarkovian_unmitigated_aer"][bname]["arm0_n31"]["exact5_mass"]
        assert saved_b["verdicts"]["H_089_nm_sim_closer_to_088"] is ((mk_ex5 - nm_ex5) >= 0.08)
        assert saved_b["verdicts"]["H_089_nm_sim_closer_to_088"] is False
        assert saved_b["verdicts"]["H_089_dd_twirl_beats_baseline_raw"] is True
        assert saved_b["verdicts"]["H_089_dd_twirl_beats_baseline_ro"] is True
        assert saved_b["verdicts"]["H_089_dd_twirl_n31_z_above_3"] is True
        assert saved_b["verdicts"]["H_089_galois_sector_separation"] is True
        assert saved_b["verdicts"]["H_089_deutsch_ctc_fixed_point"] is True
