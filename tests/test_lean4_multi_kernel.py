# -*- coding: utf-8 -*-
"""Test suite for Lean 4 multi-kernel verification (Alpöge-Grade 6-Kernel Suite)."""

import pytest
from verify_lean4_multi_kernel import (
    verify_kernel_1_lean4_trust0,
    verify_kernel_2_leanchecker,
    verify_kernel_3_nanoda,
    verify_kernel_4_comparator_theorems,
    verify_kernel_5_exact_metaplectic,
    verify_kernel_6_metaplectic_sweep,
)


def test_kernel_1_lean4_trust0():
    res = verify_kernel_1_lean4_trust0()
    assert res["status"] == "PASS"
    assert res["has_sorry"] is False
    assert res["total_theorems_checked"] >= 49
    assert res["master_theorems_checked"] >= 7
    assert res["shor_theorems_checked"] >= 12
    assert res["googol_theorems_checked"] >= 10
    assert res["langlands_theorems_checked"] >= 8
    assert res["bsd_theorems_checked"] >= 12


def test_kernel_2_leanchecker():
    res = verify_kernel_2_leanchecker()
    assert res["status"] == "PASS"
    assert res["master_returncode"] == 0
    assert res["shor_returncode"] == 0
    assert res["googol_returncode"] == 0
    assert res["langlands_returncode"] == 0
    assert res["bsd_returncode"] == 0


def test_kernel_3_nanoda():
    res = verify_kernel_3_nanoda()
    assert res["status"] == "PASS"
    assert res["declarations_checked"] >= 59000
    assert res["returncode"] == 0


def test_kernel_4_comparator_theorems():
    res = verify_kernel_4_comparator_theorems()
    assert res["status"] == "PASS"
    assert res["matched_in_solution"] == res["headline_theorems_total"]
    assert res["headline_theorems_total"] >= 12


def test_kernel_5_exact_metaplectic_svd():
    res = verify_kernel_5_exact_metaplectic()
    assert res["status"] == "PASS"
    assert len(res["primes_evaluated"]) >= 5
    for q_str, d in res["details"].items():
        assert d["rank"] == 2
        assert d["tail_max"] < 1e-10
        assert d["projector_idempotent"] is True
        assert d["fluctuation_annihilated"] is True


def test_kernel_6_metaplectic_sweep_asymptotic():
    res = verify_kernel_6_metaplectic_sweep(1_000_000_000)
    assert res["status"] == "PASS"
    assert res["total_primes"] == 50847534
    assert res["violations"] == 0
    assert res["max_prime"] == 999999937
    assert res["max_stepanov_depth"] == 31622
