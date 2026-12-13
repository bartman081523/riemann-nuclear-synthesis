"""Positivkontrollen fuer EXPERIMENT 074-078: Kann der Apparat ein Signal SEHEN?

Der ganze Block oben endet in vier REFUTED-Verdicts. Ein Refutations-Verdict
ist aber nur so viel wert wie die Sensitivitaet des Messgeraets: ein
Instrument, das nie ein Signal findet, findet auch kein echtes. Diese Datei
injiziert deshalb bekannt-positive Signale in dieselben Funktionen und
verlangt, dass die gefrorene Entscheidungsregel sie als Treffer meldet.

Wenn ein Test hier fehlschlaegt, ist nicht das Experiment widerlegt, sondern
die Messkette unbrauchbar -- und alle REFUTED-Verdicts waeren wertlos.
Das ist der Falsifikator fuer den Falsifikator.
"""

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


# ---------------------------------------------------------------------------
# AUC: erkennt ein echtes Signal, und zwar in beiden Richtungen
# ---------------------------------------------------------------------------

def test_auc_detects_strong_signal():
    rng = np.random.default_rng(1)
    pos = rng.normal(5.0, 1.0, 200)
    neg = rng.normal(0.0, 1.0, 200)
    score = np.r_[pos, neg]
    label = np.r_[np.ones(200), np.zeros(200)]
    assert runner.auc(score, label) > 0.95


def test_auc_detects_inverted_signal_via_orientation_free():
    """Die Auswertung von Arm E nutzt max(auc, 1-auc) — das muss greifen."""
    rng = np.random.default_rng(2)
    pos = rng.normal(0.0, 1.0, 200)
    neg = rng.normal(5.0, 1.0, 200)
    score = np.r_[pos, neg]
    label = np.r_[np.ones(200), np.zeros(200)]
    raw = runner.auc(score, label)
    assert raw < 0.05
    assert max(raw, 1 - raw) > 0.95


def test_bootstrap_ci_excludes_chance_for_strong_signal():
    rng = np.random.default_rng(3)
    pos = rng.normal(2.0, 1.0, 150)
    neg = rng.normal(0.0, 1.0, 150)
    lo, hi = runner.bootstrap_ci(np.r_[pos, neg],
                                 np.r_[np.ones(150), np.zeros(150)],
                                 rng, n_boot=400)
    assert lo > 0.60, f"CI-Untergrenze {lo} sollte deutlich ueber dem Zufall liegen"


# ---------------------------------------------------------------------------
# Spearman: erkennt monotone Struktur, verwirft Unabhaengigkeit
# ---------------------------------------------------------------------------

def test_spearman_detects_monotone_signal():
    x = np.arange(50, dtype=float)
    y = 3.0 * x + 2.0
    rho, p = runner.spearman(x, y)
    assert rho == pytest.approx(1.0)
    assert p < 1e-6


def test_spearman_rejects_independence():
    rng = np.random.default_rng(9)
    x = rng.normal(size=300)
    y = rng.normal(size=300)
    rho, p = runner.spearman(x, y)
    assert abs(rho) < 0.15
    assert p > 0.01


def test_spearman_detects_shuffled_null():
    """Permutation zerstoert die Ordnung: rho muss kippen."""
    x = np.arange(40, dtype=float)
    y = x.copy()
    rng = np.random.default_rng(11)
    rng.shuffle(y)
    rho_clean, _ = runner.spearman(x, x)
    rho_shuf, _ = runner.spearman(x, y)
    assert rho_clean == pytest.approx(1.0)
    assert abs(rho_shuf) < 0.5


# ---------------------------------------------------------------------------
# Fermat: die Identitaet t = (p+q)/2 - ceil(sqrt N) ist die Bruecke von Arm A/B
# ---------------------------------------------------------------------------

def test_fermat_cost_grows_with_factor_gap():
    """Naehe der Faktoren ist der *einzige* Treiber der Fermat-Kosten."""
    base = 1000003
    near = base * 1000033        # Abstand 30
    far = base * 1100009         # Abstand ~1e5
    t_near = pqc.fermat_iterations(near)
    t_far = pqc.fermat_iterations(far)
    assert t_near is not None and t_far is not None
    assert t_far > t_near, "Ferne Faktoren muessen teurer sein"


def test_fermat_cost_is_monotone_in_factor_gap():
    """Positivkontrolle fuer Arm B: hier IST t exakt vorhersagbar.

    Die Kosten sind quadratisch im Faktorabstand: t = (p+q)/2 - ceil(sqrt N)
    ~ (q-p)^2 / (8p). Bei p ~ 1e6 braucht es Abstaende in den Tausenden, um
    ueberhaupt von 0 wegzukommen — bei Abstand 30 ist t exakt 0 fuer alle
    Paare, und die Monotonie ist trivial. Genau diese Nichtlinearitaet ist
    der Grund, warum Arm B eine Rangkorrelation und keine lineare Regression
    benutzt.
    """
    p = 1000003
    qs = []
    for target_gap in (10_000, 30_000, 60_000, 100_000, 150_000):
        qs.append(pqc.next_prime_after(p + target_gap))
    ts = []
    for q in qs:
        t = pqc.fermat_iterations(p * q)
        assert t is not None
        ts.append(t)
    assert all(t > 0 for t in ts), f"Kosten muessen positiv sein: {ts}"
    assert ts == sorted(ts), f"t muss monoton im Abstand wachsen: {ts}"
    assert len(set(ts)) == len(ts), f"t muss die Paare trennen: {ts}"


def test_fermat_cost_vanishes_for_tiny_gaps():
    """Falsifikator zur Monotonie: bei winzigem Abstand ist t exakt 0.

    Wer hier Monotonie erwartet, hat die quadratische Skalierung nicht
    verstanden. Der Test haelt diese Nichtlinearitaet fest.
    """
    p = 1000003
    for q in (1000033, 1000081, 1000121, 1000151):
        assert pqc.fermat_iterations(p * q) == 0, q


# ---------------------------------------------------------------------------
# Gap-Statistik: erkennt einen kuenstlich eingebauten Defekt
# ---------------------------------------------------------------------------

def test_gap_r_stat_detects_injected_defect():
    """Ein absichtlich verfaelschter Gap-Satz muss die r-Statistik bewegen."""
    honest = [2, 4, 2, 4, 6, 2, 6, 4, 2, 4]
    # Defekt: jeder Gap gleich -> r = 1.0 (maximaler Wert)
    constant = [4] * 10
    r_honest = pqc.gap_stats(honest)["r_stat"]
    r_constant = pqc.gap_stats(constant)["r_stat"]
    assert r_constant == pytest.approx(1.0)
    assert r_honest < 0.9
    assert r_constant - r_honest > 0.1, "Instrument muss den Defekt sehen"


def test_gap_stats_immunity_to_scale():
    """r ist skalenfrei: Verdopplung aller Gaps aendert r nicht."""
    gaps = [2, 4, 2, 4, 6, 2, 6, 4]
    assert pqc.gap_stats(gaps)["r_stat"] == pytest.approx(
        pqc.gap_stats([2 * g for g in gaps])["r_stat"])


# ---------------------------------------------------------------------------
# NTT: die volle Struktur muss einen echten Unterschied machen
# ---------------------------------------------------------------------------

def test_ntt_path_actually_differs_from_schoolbook_only_by_speed():
    """Die NTT darf kein anderes Ergebnis liefern — nur einen anderen Weg."""
    rng = np.random.default_rng(13)
    q, n = 12289, 16
    a = rng.integers(0, q, n)
    b = rng.integers(0, q, n)
    assert np.array_equal(pqc.field_ntt_negacyclic(a, b, q),
                          pqc.negacyclic_mul(a, b, q))


def test_missing_ntt_structure_is_a_real_obstruction():
    """Bei ML-KEM-Parametern MUSS der NTT-Pfad verweigern — sonst waere Arm D leer."""
    n = 256
    a = np.ones(n, dtype=np.int64)
    b = np.ones(n, dtype=np.int64)
    assert pqc.admits_complete_negacyclic_ntt(3329, n) is False
    with pytest.raises(ValueError):
        pqc.field_ntt_negacyclic(a, b, 3329)
    # und der Schulpfad funktioniert trotzdem (Ring ist definiert)
    assert pqc.negacyclic_mul(a, b, 3329) is not None


# ---------------------------------------------------------------------------
# Whitening: hier ist das Signal kuenstlich maximal
# ---------------------------------------------------------------------------

def test_whitening_detects_perfectly_sparse_secret():
    """Ein Ein-Punkt-Secret ist die staerkste denkbare Struktur.

    Ohne Rauschen ist S_k = s_hat_k exakt eine komplexe Exponentialfolge,
    also |S| konstant -> Dispersion 0. Das Instrument muss das zeigen.
    """
    rng = np.random.default_rng(17)
    n, q = 64, 12289
    a = rng.integers(0, q, n)
    s = np.zeros(n, dtype=np.int64)
    s[0] = 1                                   # s = 1, also b = a
    b = pqc.negacyclic_mul(a, s, q)
    disp = pqc.whitening_dispersion(a, b, q)
    assert disp == pytest.approx(0.0, abs=1e-9)


def test_whitening_saturates_above_weight_one():
    """Instrumenten-Charakterisierung: warum Arm E scheitern MUSSTE.

    Nur w = 1 (Einzelterm) gibt Dispersion exakt 0. Ab w = 2 saettigt die
    Statistik bei ~0.81-0.85 und ist praktisch unabhaengig vom Gewicht.
    Damit kann sie Gewichtsklassen grundsaetzlich nicht trennen — das
    REFUTED in Arm E ist keine Eigenschaft der Kryptographie, sondern eine
    Grenze dieses Instruments. Das hier festzuhalten verhindert, dass
    spaeter jemand denselben Messaufbau fuer einen neuen Angriff haelt.
    """
    rng = np.random.default_rng(23)
    n, q = 64, 12289
    a = rng.integers(0, q, n)
    means = {}
    for w in (1, 2, 8, 32):
        vals = []
        for _ in range(25):
            b = pqc.negacyclic_mul(a, pqc.sparse_secret(n, w, rng), q)
            vals.append(pqc.whitening_dispersion(a, b, q))
        means[w] = float(np.mean(vals))
    assert means[1] == pytest.approx(0.0, abs=1e-9)
    # Ab w = 2 keine systematische Ordnung mehr -> Saettigung
    assert means[2] > 0.5 and means[32] > 0.5
    assert abs(means[2] - means[32]) < 0.1, means
