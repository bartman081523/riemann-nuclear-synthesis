# -*- coding: utf-8 -*-
"""Test suite for scoped Lean 4 multi-kernel and discrete matrix verification."""

import pytest
from verify_lean4_multi_kernel import (
    LEAN4EXPORT_BIN,
    NANODA_BIN,
    _verify_sympy_universal_kernel7,
    verify_kernel_1_lean4_trust0,
    verify_kernel_2_leanchecker,
    verify_kernel_3_nanoda,
    verify_kernel_4_comparator_theorems,
    verify_kernel_5_exact_metaplectic,
    verify_kernel_6_metaplectic_sweep,
    verify_kernel_7_fft_gram_metaplectic,
)


def test_kernel_1_lean4_trust0():
    res = verify_kernel_1_lean4_trust0()
    assert res["status"] == "PASS"
    assert res["has_sorry"] is False
    assert res["total_theorems_checked"] >= 80
    assert res["master_theorems_checked"] >= 7
    assert res["shor_theorems_checked"] >= 12
    assert res["googol_theorems_checked"] >= 10
    assert res["langlands_theorems_checked"] >= 8
    assert res["bsd_theorems_checked"] >= 12
    assert res["kernel7_univ_theorems_checked"] == 25


def test_kernel_2_leanchecker():
    res = verify_kernel_2_leanchecker()
    assert res["status"] == "PASS"
    assert res["master_returncode"] == 0
    assert res["shor_returncode"] == 0
    assert res["googol_returncode"] == 0
    assert res["langlands_returncode"] == 0
    assert res["bsd_returncode"] == 0
    assert res["kernel7_univ_returncode"] == 0


def test_kernel_3_nanoda():
    # nanoda_bin and lean4export are not part of the Lean toolchain and neither
    # project publishes a Linux binary release (nanoda_lib v0.2.0 is the last
    # with assets, and it predates the exporter protocol used here). Building
    # them from source in CI would take longer than the whole suite, so the
    # kernel is skipped with a reason rather than silently downgraded: a skip
    # says "not measured here", which is true; a pass would not be.
    if not NANODA_BIN.exists() or not LEAN4EXPORT_BIN.exists():
        pytest.skip("nanoda_bin / lean4export not installed "
                    "(no reproducible Linux release)")
    res = verify_kernel_3_nanoda()
    assert res["status"] == "PASS"
    assert res["declarations_checked"] >= 59000
    assert res["returncode"] == 0
    assert res["kernel7_univ_declarations_checked"] >= 59000
    assert res["kernel7_univ_returncode"] == 0


def test_kernel_4_comparator_theorems():
    res = verify_kernel_4_comparator_theorems()
    assert res["status"] == "PASS"
    assert res["matched_in_solution"] == res["headline_theorems_total"]
    assert res["headline_theorems_total"] >= 12


def test_kernel_5_exact_metaplectic_svd():
    res = verify_kernel_5_exact_metaplectic()
    assert res["status"] == "PASS"
    assert res["prime_count"] == 94
    assert res["max_prime_evaluated"] == 499
    assert len(res["primes_evaluated"]) == 94
    for q_str, d in res["details"].items():
        assert d["rank"] == 2
        assert d["tail_max"] < 1e-10
        assert d["projector_idempotent"] is True
        assert d["fluctuation_annihilated"] is True


def test_kernel_5_rejects_composite():
    with pytest.raises(ValueError, match="odd prime"):
        verify_kernel_5_exact_metaplectic(primes=[9])


def test_kernel_6_metaplectic_sweep_asymptotic():
    res = verify_kernel_6_metaplectic_sweep(1_000_000_000)
    assert res["status"] == "PASS"
    assert res["total_primes"] == 50847534
    assert res["violations"] == 0
    assert res["max_prime"] == 999999937
    assert res["max_stepanov_depth"] == 31622


def test_kernel_7_fft_gram_metaplectic():
    res = verify_kernel_7_fft_gram_metaplectic(
        max_prime=10_000,
        extra_primes=(100_003, 999_983, 1_000_003),
        cross_check_max_q=97,
    )
    assert res["status"] == "PASS"
    assert res["sympy_universal"]["passed"] is True
    assert res["sieve_primes_count"] == 1228
    assert res["primes_evaluated_count"] == 1231
    assert res["cross_checked_against_dense_svd"] == 24
    assert res["max_svd_vs_fft_err"] < 1e-11
    assert res["max_sv_err"] < 1e-10
    assert res["max_gauss_err"] < 1e-10
    assert res["max_trace_err"] < 1e-10


def test_kernel_7_sympy_universal_and_cyclotomic():
    sym = _verify_sympy_universal_kernel7()
    assert sym["passed"] is True
    assert all(sym["symbolic_identities"].values())
    cyc = sym["cyclotomic_checks"]
    for n in (3, 5, 7, 9, 11, 13, 15):
        assert cyc[n]["norm_sq"] == n
        assert cyc[n]["ok"] is True
    for n in (4, 8):
        assert cyc[n]["norm_sq"] == 2 * n
        assert cyc[n]["ok"] is True
    assert cyc[6]["norm_sq"] == 0
    assert cyc[6]["ok"] is True


def test_kernel_7_rejects_composite():
    with pytest.raises(ValueError, match="odd prime"):
        verify_kernel_7_fft_gram_metaplectic(max_prime=100, extra_primes=(15,))
