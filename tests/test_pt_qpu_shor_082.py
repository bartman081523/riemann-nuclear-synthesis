"""Tests fuer EXPERIMENT 082 — erster echter QPU-Lauf des Shor-Orakels (N=15, a=11).

Diese Tests sind bewusst *Struktur*-Tests auf den persistierten Artefakten, keine
Nachmessung: die QPU-Daten sind ein einmaliges, nicht wiederholbares Ereignis.
Was sie sichern:

  1. Der Prereg existiert und enthaelt eine Vorhersage, die VOR dem Submit
     festgeschrieben wurde (date_locked < Messung, Status PREREGISTERED).
  2. Die Vorhersage ist falsifizierbar formuliert (Band + Falsifier + Baseline).
  3. Rohdaten enthalten keine Verdicts (Trennung Messung/Bewertung).
  4. Die Rohdaten sind vollstaendig (4000 Shots, 16 Bins, 4 Count-Bits).
  5. Die berichteten Kennzahlen sind aus den Rohdaten reproduzierbar —
     insbesondere, dass das vorab registrierte Band [0.20, 0.60] VERFEHLT
     wurde und der Falsifier NICHT ausgeloest hat.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "pt_qpu_shor_082_prereg.json"
RAW = ROOT / "pt_qpu_shor_082_raw.json"
JOB = ROOT / "pt_qpu_shor_082_job.json"

SHOTS = 4000
N_BINS = 16
# Peaks fuer a=11, r=2: s*Q/r mit Q=16, r=2 -> k in {0, 8}
PEAKS = (0, 8)


@pytest.fixture(scope="module")
def prereg():
    return json.loads(PREREG.read_text())


@pytest.fixture(scope="module")
def raw():
    return json.loads(RAW.read_text())


@pytest.fixture(scope="module")
def job():
    return json.loads(JOB.read_text())


@pytest.fixture(scope="module")
def counts(raw):
    """Bitstring -> k, als Int. Qiskit liefert little-endian-Bitstrings."""
    return {int(k, 2): v for k, v in raw.items()}


# ---------------------------------------------------------------------------
# 1-2. Prereg-Disziplin
# ---------------------------------------------------------------------------

def test_prereg_exists_and_is_locked_before_submit(prereg):
    assert prereg["experiment"] == "EXPERIMENT 082"
    assert prereg["hypothesis_id"] == "H-QPU-082"
    assert prereg["status"] == "PREREGISTERED_BEFORE_SUBMIT"
    assert prereg["date_locked"]
    assert prereg["backend"] == "ibm_fez"


def test_prereg_prediction_is_falsifiable(prereg):
    pred = prereg["prediction_before_submit"]
    lo, hi = pred["expected_peak_share_band"]
    assert 0.0 <= lo < hi <= 1.0
    # Der Falsifier muss ausdruecklich formuliert sein, nicht implizit.
    assert "falsifier" in pred and len(pred["falsifier"]) > 20
    assert "baseline" in pred
    # Die Baseline muss der uniformen Verteilung ueber 16 Bins entsprechen.
    assert "0.125" in pred["baseline"]


def test_prereg_declares_scope_as_not_an_rsa_attack(prereg):
    """Ein positives Ergebnis darf NIEMALS als RSA-Break gelesen werden."""
    purpose = prereg["purpose"].lower()
    assert "kein rsa" in purpose or "kein rsa-angriff" in purpose
    assert prereg["circuit"]["N"] == 15
    assert prereg["circuit"]["order_r"] == 2


def test_prereg_records_the_preflight_over_budget(prereg):
    """Das Budget-Verhaeltnis war bekannt, bevor gemessen wurde."""
    pf = prereg["preflight"]
    assert pf["hw_depth_best"] == 1565
    assert pf["cz_count"] == 461
    assert pf["budget_cz_layers"] == 1221
    assert pf["over_budget_factor"] == pytest.approx(1.28, abs=0.01)


# ---------------------------------------------------------------------------
# 3. Rohdaten frei von Bewertung
# ---------------------------------------------------------------------------

def test_raw_contains_no_verdict_strings(raw):
    """RAW ist Messung, nicht Deutung (Einstufung statt Re-Decide)."""
    blob = json.dumps(raw).upper()
    for token in ("VERDICT", "CONFIRMED", "REFUTED", "HYPOTHESIS", "P-VALUE"):
        assert token not in blob


def test_raw_values_are_plain_ints(raw):
    for k, v in raw.items():
        assert isinstance(k, str) and set(k) <= {"0", "1"}
        assert isinstance(v, int) and not isinstance(v, bool)
        assert v >= 0


# ---------------------------------------------------------------------------
# 4. Vollstaendigkeit der Messung
# ---------------------------------------------------------------------------

def test_raw_has_all_bins_and_full_shot_count(raw):
    assert len(raw) == N_BINS
    assert sum(raw.values()) == SHOTS
    assert all(len(k) == 4 for k in raw)


def test_job_metadata_matches_prereg_and_raw(job, prereg):
    assert job["job_id"] == "dc9te6i47qes73bk779g"
    assert job["backend"] == prereg["backend"]
    assert job["depth"] == prereg["preflight"]["hw_depth_best"]
    assert job["cz"] == prereg["preflight"]["cz_count"]
    assert job["shots"] == SHOTS


def test_peaks_are_the_registered_bins(counts):
    """k=0 und k=8 sind die einzigen Bins, die die Vorhersage als Peaks nennt."""
    assert set(PEAKS).issubset(counts)
    assert list(PEAKS) == [0, 8]


# ---------------------------------------------------------------------------
# 5. Reproduzierbare Kennzahlen aus den Rohdaten
# ---------------------------------------------------------------------------

def test_peak_share_is_reproducible_and_beats_baseline(counts):
    n = sum(counts.values())
    share = sum(counts[k] for k in PEAKS) / n
    assert share == pytest.approx(0.906, abs=5e-4)
    # Baseline: beide Peak-Bins zusammen unter uniformer Verteilung = 2/16
    assert share > 2 / N_BINS


def test_registered_band_was_missed_in_the_optimistic_direction(prereg, counts):
    """DOCUMENTED DEVIATION: das Signal war STAERKER als vorab geschaetzt.

    Das Band war [0.20, 0.60]; gemessen 0.906. Der Falsifier (Peaks nicht ueber
    der Baseline) wurde nicht ausgeloest. Das Verfehlen des Bands ist damit
    keine Widerlegung, sondern eine zu pessimistische a-priori-Schaetzung.
    """
    lo, hi = prereg["prediction_before_submit"]["expected_peak_share_band"]
    share = sum(counts[k] for k in PEAKS) / sum(counts.values())
    assert share > hi  # Band nach oben verfehlt
    assert share > 2 / N_BINS  # Falsifier NICHT ausgeloest
    # Beides muss gleichzeitig gelten, sonst ist die Einstufung unklar.
    assert not (lo <= share <= hi)


def test_signal_is_far_beyond_statistical_noise(counts):
    n = sum(counts.values())
    p_null = 2 / N_BINS
    mu = n * p_null
    sd = math.sqrt(n * p_null * (1 - p_null))
    z = (sum(counts[k] for k in PEAKS) - mu) / sd
    assert z > 100  # berichtet: 149.4


def test_single_peak_ratio_is_reported_correctly(counts):
    """Drei verschiedene Verhaeltnisse, die nicht verwechselt werden duerfen.

    a) ein Peak gegen ein Uniform-Bin     : 1812/250  = 7.25x
    b) beide Peaks zusammen gegen ein Bin : 3624/83   = 43.7x
    Die Zahl 43.7x bezieht sich also auf die *Summe* beider Peaks gegen das
    staerkste *Nicht-Peak*-Bin, nicht auf einen einzelnen Peak. Dieser Test
    haelt die Unterscheidung fest, damit der Ledger nicht fehlgelesen wird.
    """
    n = sum(counts.values())
    per_bin_uniform = n / N_BINS
    peak_mean = sum(counts[k] for k in PEAKS) / len(PEAKS)
    assert peak_mean / per_bin_uniform == pytest.approx(7.25, abs=0.05)

    strongest_other = max(v for k, v in counts.items() if k not in PEAKS)
    assert strongest_other == 83
    assert sum(counts[k] for k in PEAKS) / strongest_other == pytest.approx(43.7, abs=0.2)


def test_peaks_are_balanced(counts):
    a, b = counts[PEAKS[0]], counts[PEAKS[1]]
    assert min(a, b) / max(a, b) == pytest.approx(0.9912, abs=1e-3)


def test_total_variation_to_ideal_is_small(counts):
    n = sum(counts.values())
    ideal = {PEAKS[0]: 0.5, PEAKS[1]: 0.5}
    tv = 0.5 * sum(abs(counts.get(k, 0) / n - ideal.get(k, 0.0)) for k in range(N_BINS))
    assert tv == pytest.approx(0.094, abs=1e-3)
    assert tv < 0.15
