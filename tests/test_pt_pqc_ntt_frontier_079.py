"""EXPERIMENT 079-081 — Aufbau auf 077: Dichte, Kosten, Barrieren. Tests.

Zwei Ebenen:

1. Exakte Primitive gegen geschlossene Referenzen (Dirichlet-Dichte,
   Karatsuba-Rekursion, Blockzerlegung, Kollisionsstatistik).
2. Prereg-Kanonik und die *Korrektur-Disziplin*: das committete Verdict fuer
   Arm B ist REFUTED, und dieser Test haelt fest, dass der REFUTED ein
   Registrierungsdefekt im Prereg ist (nicht ein Datenbefund) — der korrekte
   Exponent wird aus den committeten RAW-Daten nachgerechnet, das Verdict
   aber NICHT still umgeschrieben.
"""

import json
import math
import os
import sys

import numpy as np
import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from primequant import pqc  # noqa: E402

import pt_pqc_ntt_frontier_079 as runner  # noqa: E402


def _load(path):
    with open(os.path.join(REPO_ROOT, path), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Primitive: Dichte
# ---------------------------------------------------------------------------

def test_ntt_friendly_count_matches_bruteforce():
    primes = pqc.sieve_primes(20_000)
    for n in (8, 16, 32):
        res = pqc.ntt_friendly_prime_count(n, 15, primes)
        brute = int(sum(1 for q in primes
                        if q > 2 * n and (int(q) - 1) % (2 * n) == 0))
        assert res["count"] == brute, n


def test_ntt_friendly_density_is_one_over_n():
    """Dirichlet: Dichte = 1/phi(2n) = 1/n fuer Zweierpotenzen n."""
    primes = pqc.sieve_primes(2_000_000)
    for n in (64, 128, 256):
        res = pqc.ntt_friendly_prime_count(n, 21, primes)
        assert res["predicted_density"] == pytest.approx(1.0 / n)
        # bei pi(2e6) ~ 148k Primzahlen ist 3% Toleranz realistisch
        assert abs(res["density_ratio"] - 1.0) < 0.05, (n, res["density_ratio"])


def test_ntt_friendly_count_is_positive_for_all_n():
    """Positivkontrolle: die Menge ist NICHT leer — sonst waere 079 trivial."""
    primes = pqc.sieve_primes(1_000_000)
    for n in (64, 128, 256, 512):
        assert pqc.ntt_friendly_prime_count(n, 20, primes)["count"] > 10


def test_density_decreases_by_factor_two():
    """1/n halbiert sich pro Verdopplung von n — das ist die Barriere."""
    primes = pqc.sieve_primes(2_000_000)
    d64 = pqc.ntt_friendly_prime_count(64, 21, primes)["density"]
    d128 = pqc.ntt_friendly_prime_count(128, 21, primes)["density"]
    assert d64 / d128 == pytest.approx(2.0, rel=0.1)


# ---------------------------------------------------------------------------
# Primitive: Kosten
# ---------------------------------------------------------------------------

def test_karatsuba_exact_values():
    assert [pqc.karatsuba_mult_count(d) for d in (1, 2, 4, 8, 16)] == \
        [1, 3, 9, 27, 81]


def test_karatsuba_is_power_of_three():
    for k in range(0, 8):
        assert pqc.karatsuba_mult_count(2 ** k) == 3 ** k


def test_block_cost_schoolbook_is_square():
    for d in (1, 2, 4, 8, 16):
        assert pqc.block_cost(d, "schoolbook") == d * d


def test_block_cost_rejects_unknown_algorithm():
    with pytest.raises(ValueError):
        pqc.block_cost(4, "fourier")


def test_block_decomposition_matches_077_profile():
    """Konsistenz mit dem bewiesenen 077-Profil."""
    c = pqc.block_decomposition_costs(3329, 256)
    assert (c["d"], c["k"]) == (2, 128)
    assert c["costs"]["karatsuba"]["total"] == 128 * 3
    c2 = pqc.block_decomposition_costs(8380417, 256)
    assert (c2["d"], c2["k"]) == (1, 256)
    assert c2["costs"]["karatsuba"]["total"] == 256


def test_total_cost_law_exponent_is_log2_3_minus_1():
    """total = n * d^(log2 3 - 1): der Exponent des GESAMTpreises."""
    ds = np.array([1, 2, 4, 8, 16, 32], dtype=float)
    totals = np.array([(256 // int(d)) * pqc.block_cost(int(d)) for d in ds],
                      dtype=float)
    slope = runner.loglog_slope(ds, totals)
    assert slope == pytest.approx(math.log2(3) - 1, abs=1e-9)


def test_per_block_cost_law_exponent_is_log2_3():
    """per_block = T(d) = d^(log2 3): der Exponent des BLOCKpreises."""
    ds = np.array([1, 2, 4, 8, 16, 32], dtype=float)
    per = np.array([pqc.block_cost(int(d)) for d in ds], dtype=float)
    assert runner.loglog_slope(ds, per) == pytest.approx(math.log2(3), abs=1e-9)


def test_mlkem_is_cheaper_than_random_modulus():
    """Der eigentliche Befund: q=3329 ist extrem NTT-freundlich gewaehlt.

    65537 ist als Fermat-Primzahl ein Sonderfall (ord_512 = 1) und taugt
    NICHT als Zufallskontrolle; 65543 und 99991 sind dagegen typisch.
    """
    kem = pqc.block_decomposition_costs(3329, 256)["costs"]["karatsuba"]["total"]
    assert kem == 384                       # 1.5x statt ~11x bei Zufallsmodulus
    for q in (65543, 99991):
        assert pqc.is_probable_prime(q), q
        prof = pqc.negacyclic_factor_profile(q, 256)
        total = prof["n_factors"] * pqc.block_cost(prof["factor_degree"])
        assert total / 256 >= 4.0, (q, total / 256)
        assert total > kem, "ML-KEM muss billiger sein als ein Zufallsmodulus"


# ---------------------------------------------------------------------------
# Primitive: Kollisionen / Largeness
# ---------------------------------------------------------------------------

def test_cardinality_statistic_uniform_expectation():
    rng = np.random.default_rng(1)
    res = pqc.cardinality_statistic(rng.integers(0, 50, 200))
    assert res["pairs"] == 200 * 199 // 2
    assert res["collisions"] > 0


def test_cardinality_statistic_constant_input():
    res = pqc.cardinality_statistic([7] * 10)
    assert res["collisions"] == res["pairs"] == 45
    assert res["rate"] == 1.0


def test_cardinality_statistic_all_distinct():
    res = pqc.cardinality_statistic(range(100))
    assert res["collisions"] == 0
    assert res["rate"] == 0.0


def test_largeness_ratio_identity():
    assert pqc.largeness_ratio(0.5, 0.5) == pytest.approx(1.0)
    assert pqc.largeness_ratio(1.0, 0.25) == pytest.approx(4.0)
    assert pqc.largeness_ratio(0.5, 0.0) == float("inf")


# ---------------------------------------------------------------------------
# Prereg-Kanonik
# ---------------------------------------------------------------------------

def test_prereg_pin_matches():
    assert runner.payload_sha256(_load(runner.PREREG_PATH)) == runner.PREREG_SHA256


def test_prereg_rebuild_is_bit_identical():
    rebuilt = runner.build_prereg_payload()
    committed = _load(runner.PREREG_PATH)
    # Tolerate Python patch-level bumps (e.g. 3.14.10 -> 3.14.11 in CI) while
    # keeping major.minor and every other prereg field bit-identical.
    assert rebuilt["environment"]["python"].split(".")[:2] == committed["environment"]["python"].split(".")[:2]
    rebuilt["environment"]["python"] = committed["environment"]["python"]
    assert rebuilt == committed


def test_prereg_declares_prior_exposure_per_arm():
    arms = _load(runner.PREREG_PATH)["arms"]
    for key, arm in arms.items():
        assert "prior_exposure_declaration" in arm, key
        assert "VOR dem Freeze" in arm["prior_exposure_declaration"] or \
               "vor dem Freeze" in arm["prior_exposure_declaration"], key


def test_prereg_carries_barrier_references():
    refs = _load(runner.PREREG_PATH)["arms"]["arm_c_natural_proofs_largeness"][
        "barrier_reference"]
    assert "Razborov" in refs["natural_proofs"]
    assert "1997" in refs["natural_proofs"]
    assert "arXiv:0808.0041" == refs["algebrization"].split()[-1]


def test_prereg_claims_no_p_vs_np_proof():
    blob = json.dumps(_load(runner.PREREG_PATH))
    assert "Kein Anspruch auf einen P-vs-NP-Beweis" in blob


def test_raw_has_no_verdicts_and_matches_pin():
    raw = _load(runner.RAW_PATH)
    assert raw["prereg_sha256"] == runner.PREREG_SHA256
    assert "verdict" not in json.dumps(raw).lower()


def test_decide_is_deterministic():
    prereg, raw = _load(runner.PREREG_PATH), _load(runner.RAW_PATH)
    a = runner.decide(raw, prereg, runner.PREREG_SHA256)
    b = runner.decide(raw, prereg, runner.PREREG_SHA256)
    assert a["summary"]["verdicts"] == b["summary"]["verdicts"]


def test_results_match_recomputation():
    fresh = runner.decide(_load(runner.RAW_PATH), _load(runner.PREREG_PATH),
                          runner.PREREG_SHA256)
    assert _load(runner.EVAL_PATH)["summary"]["verdicts"] == \
        fresh["summary"]["verdicts"]


def test_decide_rejects_wrong_prereg_hash():
    with pytest.raises(AssertionError):
        runner.decide(_load(runner.RAW_PATH), _load(runner.PREREG_PATH), "0" * 64)


# ---------------------------------------------------------------------------
# Die Verdicts
# ---------------------------------------------------------------------------

def test_arm_a_confirmed_density_law():
    ev = _load(runner.EVAL_PATH)
    assert ev["summary"]["verdicts"]["079"] == \
        "H_PQC_079_CONFIRMED_DENSITY_ONE_OVER_N"
    assert ev["arm_a"]["within_tolerance"] is True
    assert ev["arm_a"]["monotone_decreasing"] is True
    for row in ev["arm_a"]["detail"]:
        assert abs(row["density_ratio"] - 1.0) < 0.05


def test_arm_a_reaches_full_32_bit_budget():
    raw = _load(runner.RAW_PATH)
    assert raw["arm_a"]["budget_bits"] == 32
    # pi(2^32-1) ist ein bekannter Wert: 203280221
    assert raw["arm_a"]["rows"][0]["pi_budget"] == 203_280_221


def test_arm_c_witnessed_large_and_useless():
    ev = _load(runner.EVAL_PATH)
    assert ev["summary"]["verdicts"]["081"] == \
        "H_PQC_081_WITNESSED_LARGE_AND_USELESS"
    assert ev["arm_c"]["large_all"] is True
    assert ev["arm_c"]["separating_any"] is False
    for row in ev["arm_c"]["detail"]["rows"]:
        assert 0.5 <= row["largeness_ratio"] < 2.0, row


# ---------------------------------------------------------------------------
# KORREKTUR-DISZIPLIN: Arm B
# ---------------------------------------------------------------------------

def test_arm_b_verdict_stays_refuted():
    """Das gefrorene Verdict ist REFUTED — es wird NICHT still umgeschrieben."""
    ev = _load(runner.EVAL_PATH)
    assert ev["summary"]["verdicts"]["080"] == \
        "H_PQC_080_REFUTED_COST_LAW_DIFFERS"


def test_arm_b_refuted_is_a_registration_defect_not_a_data_finding():
    """Der registrierte Vergleich war per-block-Exponent gegen total-Vorhersage.

    Aus den committeten RAW-Daten laesst sich beides nachrechnen: der
    per-block-Fit ergibt log2(3), der total-Fit ergibt log2(3)-1. Die
    Hypothese bezog sich auf TOTAL — also bestaetigen die Daten das Gesetz,
    waehrend der mechanische Vergleich scheitert. Genau deshalb bleibt das
    Verdict REFUTED (Einstufung statt Re-Decide) und der Defekt wird
    dokumentiert statt wegdefiniert.
    """
    raw = _load(runner.RAW_PATH)
    ds = np.array([r["d"] for r in raw["arm_b"]["fit_rows"]], dtype=float)
    per = np.array([r["per_block"] for r in raw["arm_b"]["fit_rows"]], dtype=float)
    tot = np.array([r["total"] for r in raw["arm_b"]["fit_rows"]], dtype=float)

    slope_per = runner.loglog_slope(ds, per)
    slope_total = runner.loglog_slope(ds, tot)

    # was der Runner registriert und verglichen hat:
    assert raw["arm_b"]["fitted_exponent"] == pytest.approx(slope_per)
    assert abs(slope_per - raw["arm_b"]["log2_3_minus_1"]) > 1e-3

    # was die Hypothese gemeint hat:
    assert slope_total == pytest.approx(math.log2(3) - 1, abs=1e-12)


def test_arm_b_exact_counts_are_consistent():
    raw = _load(runner.RAW_PATH)
    assert raw["arm_b"]["exact_counts_match"] is True
    for row in raw["arm_b"]["fit_rows"]:
        assert row["total"] == row["k"] * row["per_block"]


def test_arm_b_prediction_column_matches_formula():
    raw = _load(runner.RAW_PATH)
    for row in raw["arm_b"]["fit_rows"]:
        expect = 256 * row["d"] ** (math.log2(3) - 1)
        assert row["predicted"] == pytest.approx(expect, rel=1e-12)


def test_arm_b_random_sample_size_is_what_was_drawn_not_promised():
    """Ehrlichkeit ueber die Stichprobe: 300 Ziehungen, davon ~18 Primzahlen."""
    raw = _load(runner.RAW_PATH)
    sampled = raw["arm_b"]["random"]["n_sampled"]
    assert 0 < sampled < 300, "nicht 300 Primzahlen — 300 waren Ziehungen"
    assert raw["arm_b"]["random"]["ratio_median"] > 2.0


def test_ledger_documents_the_correction():
    ledger = os.path.join(REPO_ROOT, "docs",
                          "pqc_ntt_frontier_ledger.md")
    assert os.path.exists(ledger)
    with open(ledger, encoding="utf-8") as f:
        text = f.read()
    assert runner.PREREG_SHA256 in text
    assert "KORREKTUR" in text
    assert "H_PQC_080_REFUTED_COST_LAW_DIFFERS" in text
    assert "H_PQC_079_CONFIRMED_DENSITY_ONE_OVER_N" in text
    assert "H_PQC_081_WITNESSED_LARGE_AND_USELESS" in text
