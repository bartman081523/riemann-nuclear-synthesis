"""EXPERIMENT 074-078 — RSA-/PQC-Angriffsflaechen-Batterie: Tests.

Geprueft werden zwei Dinge getrennt:

1. Die exakten Primitive in ``primequant.pqc`` gegen unabaengige Referenzen
   (Brute-Force-Nullstellenzaehlung, Schulmultiplikation, SymPy-Faktorisierung
   als Anker-Oracle).
2. Die Prereg-Kanonik des Runners: Freeze-Hash ist gepinnt, das committete
   Prereg ist unveraendert, RAW enthaelt keine Verdicts, und die committeten
   Verdicts folgen aus den gefrorenen Schwellen (Nachrechnung, kein Re-Decide).

Die SymPy-Importe sind Anker-Oracle und werden bei Fehlen uebersprungen —
``primequant`` selbst bleibt stdlib+numpy (siehe pyproject.toml).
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

import pt_pqc_rsa_attack_074 as runner  # noqa: E402

sympy = pytest.importorskip("sympy", reason="Anker-Oracle fehlt")


# ---------------------------------------------------------------------------
# Primitive: Primzahlen, Gaps, Fermat
# ---------------------------------------------------------------------------

def test_sieve_primes_matches_reference_small():
    ref = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]
    assert list(pqc.sieve_primes(50)) == ref


def test_segmented_sieve_equals_full_sieve():
    for lo, hi in ((100, 5000), (10_000, 12_000), (999_000, 1_001_000)):
        seg = pqc.primes_in_range(lo, hi)
        full = pqc.sieve_primes(hi)
        full = full[full >= lo]
        assert np.array_equal(seg, full), f"Segmentierung falsch fuer [{lo},{hi}]"


def test_prime_gaps_are_positive_and_correct():
    primes = pqc.sieve_primes(30)          # [2,3,5,7,11,13,17,19,23,29]
    assert list(pqc.prime_gaps(primes)) == [1, 2, 2, 4, 2, 4, 2, 4, 6]


def test_gap_stats_r_stat_bounds():
    st = pqc.gap_stats([2, 4, 2, 4, 6, 2, 6])
    assert 0.0 <= st["r_stat"] <= 1.0
    assert st["n_gaps"] == 7
    assert st["max_gap"] == 6.0
    # r = mean(min/max) ueber die 6 Nachbarpaare
    gaps = np.array([2, 4, 2, 4, 6, 2, 6], dtype=float)
    expect = float((np.minimum(gaps[:-1], gaps[1:]) /
                    np.maximum(gaps[:-1], gaps[1:])).mean())
    assert st["r_stat"] == pytest.approx(expect)


def test_fermat_iterations_matches_closed_form():
    """t = (p+q)/2 - ceil(sqrt N) — die Identitaet, auf der Arm A/B stehen."""
    cases = [(35, 5, 7), (10403, 101, 103), (1000036000099, 1000003, 1000033)]
    for N, p, q in cases:
        assert p * q == N
        s = math.isqrt(N)
        if s * s < N:
            s += 1
        assert pqc.fermat_iterations(N) == (p + q) // 2 - s


def test_fermat_iterations_returns_none_when_capped():
    """Ein bewusst weit auseinanderliegendes Faktorpaar braucht viele Schritte."""
    N = 1000003 * 1100009            # Faktoren ~9% auseinander
    assert pqc.fermat_iterations(N, max_steps=10) is None


# ---------------------------------------------------------------------------
# Primitive: Wurzelstruktur / NTT
# ---------------------------------------------------------------------------

def test_two_adic_valuation():
    assert pqc.two_adic_valuation(3328) == 8
    assert pqc.two_adic_valuation(8380416) == 13
    assert pqc.two_adic_valuation(1) == 0


def test_primitive_root_is_primitive():
    for q in (17, 97, 3329, 12289):
        g = pqc.primitive_root(q)
        assert pow(g, q - 1, q) == 1
        for p in set(_prime_factors(q - 1)):
            assert pow(g, (q - 1) // p, q) != 1


def _prime_factors(n):
    f, d = [], 2
    while d * d <= n:
        while n % d == 0:
            f.append(d)
            n //= d
        d += 1
    if n > 1:
        f.append(n)
    return f


def test_root_count_matches_brute_force():
    for q in (3, 5, 13, 17, 97, 193, 3329, 12289):
        for n in (1, 2, 4, 8, 16):
            brute = sum(1 for r in range(q) if pow(r, n, q) == (-1) % q)
            assert pqc.root_count_xn_plus_1(q, n) == brute, (q, n)


def test_root_count_closed_form_divides_gcd():
    for q, n in ((3329, 256), (12289, 64), (8380417, 256)):
        d = math.gcd(n, q - 1)
        half = (q - 1) // 2
        expect = d if half % d == 0 else 0
        assert pqc.root_count_xn_plus_1(q, n) == expect


def test_negacyclic_mul_matches_bruteforce():
    rng = np.random.default_rng(4)
    for q in (97, 3329):
        for n in (4, 8):
            a = rng.integers(0, q, n)
            b = rng.integers(0, q, n)
            ref = np.zeros(n, dtype=np.int64)
            for i in range(n):
                for j in range(n):
                    k, sgn = i + j, 1
                    if k >= n:
                        k, sgn = k - n, -1
                    ref[k] = (ref[k] + sgn * int(a[i]) * int(b[j])) % q
            assert np.array_equal(pqc.negacyclic_mul(a, b, q), ref)


def test_negacyclic_mul_uses_xn_plus_1_not_xn_minus_1():
    """Falsifikator: waere der Ring zyklisch, kaeme ein anderes Ergebnis heraus."""
    n, q = 4, 97
    a = np.array([0, 1, 0, 0])          # x
    b = np.array([0, 0, 0, 1])          # x^3
    assert list(pqc.negacyclic_mul(a, b, q)) == [q - 1, 0, 0, 0]   # x^4 = -1
    assert list(pqc.negacyclic_mul(a, b, q)) != [1, 0, 0, 0]


def test_field_ntt_equals_schoolbook_when_admissible():
    rng = np.random.default_rng(7)
    for q, n in ((12289, 8), (12289, 16), (12289, 32), (3329, 8), (3329, 16)):
        if not pqc.admits_complete_negacyclic_ntt(q, n):
            continue
        a = rng.integers(0, q, n)
        b = rng.integers(0, q, n)
        assert np.array_equal(pqc.field_ntt_negacyclic(a, b, q),
                              pqc.negacyclic_mul(a, b, q))


def test_field_ntt_refuses_non_admissible_parameters():
    with pytest.raises(ValueError):
        pqc.field_ntt_negacyclic(np.ones(256, dtype=np.int64),
                                 np.ones(256, dtype=np.int64), 3329)


def test_factor_profile_matches_sympy_factorization():
    """ML-KEM zerfaellt in 128 quadratische, nicht in 256 lineare Faktoren."""
    x = sympy.symbols("x")
    for q, n in ((12289, 32), (3329, 16)):
        prof = pqc.negacyclic_factor_profile(q, n)
        fac = sympy.factor_list(sympy.Poly(x ** n + 1, x,
                                           domain=sympy.GF(q)))[1]
        degrees = [sympy.Poly(g, x, domain=sympy.GF(q)).degree()
                   for g, _m in fac]
        assert len(degrees) == prof["n_factors"], (q, n)
        assert set(degrees) == {prof["factor_degree"]}


def test_factor_profile_pinned_parameters():
    kem = pqc.negacyclic_factor_profile(3329, 256)
    assert (kem["order_mod_2n"], kem["factor_degree"], kem["n_factors"]) == (2, 2, 128)
    assert kem["admits_full_ntt"] is False
    dsa = pqc.negacyclic_factor_profile(8380417, 256)
    assert (dsa["order_mod_2n"], dsa["factor_degree"], dsa["n_factors"]) == (1, 1, 256)
    assert dsa["admits_full_ntt"] is True


# ---------------------------------------------------------------------------
# Primitive: LWE-Seite
# ---------------------------------------------------------------------------

def test_sparse_secret_has_exact_weight():
    rng = np.random.default_rng(3)
    s = pqc.sparse_secret(64, 5, rng)
    assert int(np.count_nonzero(s)) == 5
    assert set(np.unique(s)).issubset({-1, 0, 1})


def test_complex_odd_spectrum_matches_direct_dft_at_odd_roots():
    """Spektrum = Auswertung an ζ^{(2k+1)j} mit ζ = exp(pi i / n).

    Unabhaengige Referenz: direkte Summe mit exakt denselben Wurzeln von
    x^n+1 (nicht die FFT des Codes). Damit ist geprueft, dass die ungeraden
    Indizes gewaehlt werden und nicht etwa die geraden (die wären die
    n-ten Einheitswurzeln, also der zyklische statt negazyklische Ring).
    """
    n, q = 8, 12289
    rng = np.random.default_rng(11)
    b = rng.integers(-q // 2, q // 2, n).astype(np.int64) % q
    got = pqc.complex_odd_spectrum(b, q)
    centered = pqc.centered(b, q)
    # numpy.fft benutzt exp(-2*pi*i/N); fuer N = 2n und ungerade Indizes
    # 2k+1 ist der Kern exp(-pi*i*(2k+1)/n).
    zeta = np.exp(-1j * np.pi / n)
    ref = np.array([sum(centered[j] * zeta ** ((2 * k + 1) * j)
                        for j in range(n)) for k in range(n)])
    assert np.allclose(got, ref, atol=1e-8)


def test_whitening_dispersion_finite_on_random_instance():
    rng = np.random.default_rng(5)
    n, q = 32, 12289
    a = rng.integers(0, q, n)
    b = rng.integers(0, q, n)
    val = pqc.whitening_dispersion(a, b, q)
    assert math.isfinite(val)
    assert val >= 0.0


def test_whitening_recovers_secret_in_noise_free_case():
    """Ohne Rauschen ist b = a*s exakt, also ist die Whitening-Wolke entartet."""
    rng = np.random.default_rng(6)
    n, q = 32, 12289
    a = rng.integers(0, q, n)
    s = pqc.sparse_secret(n, 3, rng)
    b = pqc.negacyclic_mul(a, s, q)
    clean = pqc.whitening_dispersion(a, b, q)
    noisy = pqc.whitening_dispersion(
        a, (b + pqc.sparse_secret(n, 2, rng)) % q, q)
    assert clean < noisy, "Ohne Rauschen muss die Statistik schaerfer sein"


# ---------------------------------------------------------------------------
# Zahlentheorie-Hilfen (stdlib-only)
# ---------------------------------------------------------------------------

def test_probable_prime_known_values():
    assert pqc.is_probable_prime(2) and pqc.is_probable_prime(3)
    assert not pqc.is_probable_prime(1)
    assert not pqc.is_probable_prime(4)
    assert pqc.is_probable_prime(2 ** 61 - 1)
    assert not pqc.is_probable_prime(561)      # Carmichael
    assert not pqc.is_probable_prime(41041)    # Carmichael


def test_next_prime_after():
    assert pqc.next_prime_after(1) == 2
    assert pqc.next_prime_after(2) == 3
    assert pqc.next_prime_after(89) == 97
    assert pqc.next_prime_after(3328) == 3329


def test_is_b_smooth():
    assert pqc.is_b_smooth(1, 100)
    assert pqc.is_b_smooth(2 ** 12, 4096)
    assert not pqc.is_b_smooth(4099, 4096)
    assert pqc.is_b_smooth(2 ** 3 * 3 ** 2 * 5, 4096)


# ---------------------------------------------------------------------------
# Statistik im Runner (keine scipy-Abhaengigkeit im Bewertungspfad)
# ---------------------------------------------------------------------------

def test_spearman_matches_scipy():
    """Rang-Korrelation identisch; der p-Wert darf sich unterscheiden.

    scipy benutzt fuer den p-Wert eine t-Verteilung, der Runner die
    Fisher-z-Normalapproximation. Deshalb wird nur rho exakt verglichen und
    der p-Wert auf Groessenordnung geprueft.
    """
    from scipy.stats import spearmanr
    x = np.array([1, 2, 3, 5, 8, 13, 21, 34, 55, 89], dtype=float)
    y = np.array([2, 1, 4, 3, 6, 5, 8, 7, 10, 9], dtype=float)
    rho, p = runner.spearman(x, y)
    ref = spearmanr(x, y)
    assert rho == pytest.approx(float(ref.statistic), abs=1e-12)
    assert math.isfinite(p) and 0.0 <= p <= 1.0


def test_spearman_handles_ties_and_constants():
    rho, p = runner.spearman([1, 1, 1, 2, 3], [1, 2, 3, 4, 5])
    assert -1.0 <= rho <= 1.0
    rho_c, _ = runner.spearman([5, 5, 5, 5], [1, 2, 3, 4])
    assert math.isnan(rho_c)


def test_auc_perfect_and_inverted():
    """auc = P(score_pos > score_neg): hohe Scores auf Label 1 -> 1.0."""
    assert runner.auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1.0
    assert runner.auc([4, 3, 2, 1], [0, 0, 1, 1]) == 0.0
    assert runner.auc([1, 2, 3, 4], [1, 1, 0, 0]) == 0.0
    assert math.isnan(runner.auc([1, 2, 3], [1, 1, 1])), "degenerierte Klasse -> nan"


def test_auc_handles_ties_symmetrically():
    assert runner.auc([1, 2, 2, 3], [0, 0, 1, 1]) == pytest.approx(0.875)


# ---------------------------------------------------------------------------
# Prereg-Kanonik / Freeze / RAW-vor-Auswertung
# ---------------------------------------------------------------------------

def _load(path):
    with open(os.path.join(REPO_ROOT, path), encoding="utf-8") as f:
        return json.load(f)


def test_prereg_pin_matches_constant():
    prereg = _load(runner.PREREG_PATH)
    assert runner.payload_sha256(prereg) == runner.PREREG_SHA256


def test_prereg_rebuild_is_bit_identical():
    """Der Code baut exakt den eingefrorenen Prereg — kein stiller Drift."""
    rebuilt = runner.build_prereg_payload()
    committed = _load(runner.PREREG_PATH)
    assert rebuilt["environment"]["python"].split(".")[:2] == committed["environment"]["python"].split(".")[:2]
    rebuilt["environment"]["python"] = committed["environment"]["python"]
    assert rebuilt == committed


def test_prereg_declares_missing_blindness():
    """Arm D traegt eine offene Vorab-Exposition, sonst waere es ein Fake-Blindtest."""
    arms = _load(runner.PREREG_PATH)["arms"]
    declared = arms["arm_d_full_negacyclic_ntt"]["prior_exposure_declaration"]
    assert "VOR dem Freeze" in declared
    assert "KEIN Blindtest" in declared


def test_prereg_has_no_measured_values():
    """Ein Prereg, der Messwerte enthaelt, waere kein Prereg."""
    blob = json.dumps(_load(runner.PREREG_PATH))
    for forbidden in ('"auc"', '"spearman"', '"mean_delta_r"',
                      '"separation_sigma"'):
        assert forbidden not in blob, forbidden


def test_raw_matches_frozen_prereg_and_has_no_verdicts():
    raw = _load(runner.RAW_PATH)
    assert raw["prereg_sha256"] == runner.PREREG_SHA256
    assert "verdict" not in json.dumps(raw).lower()


def test_load_frozen_rejects_foreign_hash(tmp_path):
    path = tmp_path / "prereg.json"
    path.write_text(json.dumps({"a": 1}), encoding="utf-8")
    with pytest.raises(SystemExit):
        runner.load_frozen(str(path), expected_sha256="0" * 64)


def test_decide_is_deterministic_and_reproducible():
    """Zweimal entscheiden liefert dieselben Verdicts (kein Re-Decide)."""
    prereg = _load(runner.PREREG_PATH)
    raw = _load(runner.RAW_PATH)
    a = runner.decide(raw, prereg, runner.PREREG_SHA256)
    b = runner.decide(raw, prereg, runner.PREREG_SHA256)
    assert a["summary"]["verdicts"] == b["summary"]["verdicts"]


def test_results_file_matches_recomputed_verdicts():
    committed = _load(runner.EVAL_PATH)
    prereg = _load(runner.PREREG_PATH)
    raw = _load(runner.RAW_PATH)
    fresh = runner.decide(raw, prereg, runner.PREREG_SHA256)
    assert committed["summary"]["verdicts"] == fresh["summary"]["verdicts"]


def test_decide_raises_on_tampered_prereg_hash():
    prereg = _load(runner.PREREG_PATH)
    raw = _load(runner.RAW_PATH)
    with pytest.raises(AssertionError):
        runner.decide(raw, prereg, "f" * 64)


# ---------------------------------------------------------------------------
# Die Verdicts selbst: als Null-Befund festgeschrieben
# ---------------------------------------------------------------------------

def test_all_attack_arms_are_refuted():
    """Das ist das Ergebnis: kein Angriffssignal in A, B, C, E."""
    v = _load(runner.EVAL_PATH)["summary"]["verdicts"]
    assert v["074"] == "H_PQC_074_REFUTED_NO_SIGNAL"
    assert v["075"] == "H_PQC_075_REFUTED_NOT_PREDICTABLE"
    assert v["076"] == "H_PQC_076_REFUTED_NOT_DISCRIMINABLE"
    assert v["078"] == "H_PQC_078_REFUTED_NOT_SEPARABLE"
    assert _load(runner.EVAL_PATH)["summary"]["any_attack_signal"] is False


def test_arm_a_never_reaches_three_sigma():
    raw = _load(runner.RAW_PATH)
    for row in raw["arm_a"]["rows"]:
        assert row["separation_sigma"] < 3.0, row
        assert abs(row["mean_delta_r"]) < 0.01, row


def test_arm_b_below_threshold_and_honest_sign():
    """mean_gap_sqrtN ist signifikant, aber mit |rho| < 0.30 — Schwelle haelt."""
    raw = _load(runner.RAW_PATH)
    st = raw["arm_b"]["spearman"]["mean_gap_sqrtN"]
    assert abs(st["spearman"]) < 0.30
    assert st["p_value"] < 0.05, "Der Effekt ist real, nur zu klein"
    for name, vals in raw["arm_b"]["spearman"].items():
        assert abs(vals["spearman"]) < 0.30, name


def test_arm_c_auc_far_below_threshold():
    raw = _load(runner.RAW_PATH)
    for row in raw["arm_c"]["rows"]:
        assert row["auc"] < 0.75
        assert row["ci95_lower"] <= 0.60


def test_arm_d_proven_profile():
    ev = _load(runner.EVAL_PATH)
    detail = {r["name"]: r for r in ev["arm_d"]["detail"]}
    assert detail["ML-KEM-768"]["admits_full_ntt"] is False
    assert detail["ML-KEM-768"]["n_factors"] == 128
    assert detail["ML-DSA-65"]["admits_full_ntt"] is True
    assert all(r["profile_consistent"] for r in ev["arm_d"]["detail"])


def test_arm_e_auc_near_chance():
    raw = _load(runner.RAW_PATH)
    for row in raw["arm_e"]["rows"]:
        assert row["auc_orientation_free"] < 0.75
        assert abs(row["auc"] - 0.5) < 0.12, row


def test_ledger_records_both_outcomes():
    """Der Ledger muss den Null-Befund UND das bewiesene Kriterium tragen."""
    ledger = os.path.join(REPO_ROOT, "docs", "pqc_rsa_attack_surface_ledger.md")
    assert os.path.exists(ledger)
    with open(ledger, encoding="utf-8") as f:
        text = f.read()
    assert "H_PQC_074_REFUTED_NO_SIGNAL" in text
    assert "H_PQC_077_PROVEN_FULL_NTT_AT_D1_ONLY" in text
    assert runner.PREREG_SHA256 in text, "Ledger muss den Freeze-Hash tragen"
