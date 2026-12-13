"""Tests fuer die nachgezogene Auswertung von EXPERIMENT 082.

Hintergrund: beim QPU-Lauf am 2026-12-05 wurde das Verdikt nur als Prosa im
Ledger festgehalten, ohne maschinenlesbare Results-Datei. Diese wurde am
2026-12-13 aus den Rohdaten nachgezogen.

Die Tests sichern zwei Dinge:
  1. Die nachgezogene Datei stimmt mit den Rohdaten UND mit dem Ledger ueberein.
  2. Die Bewertung wurde nicht neu verhandelt — Schwellen stammen unveraendert
     aus dem eingefrorenen Prereg (Einstufung statt Re-Decide).
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pytest

import pt_qpu_shor_082_evaluate as ev

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "pt_qpu_shor_082_prereg.json"
JOB = ROOT / "pt_qpu_shor_082_job.json"
RAW = ROOT / "pt_qpu_shor_082_raw.json"
RESULTS = ROOT / "pt_qpu_shor_082_results.json"
LEDGER = ROOT / "docs" / "qpu_shor_082_ledger.md"

PEAKS = (0, 8)


@pytest.fixture(scope="module")
def results():
    return json.loads(RESULTS.read_text())


@pytest.fixture(scope="module")
def raw():
    return json.loads(RAW.read_text())


def test_results_file_now_exists():
    """Vorher fehlte sie — das war der Anlass fuer diese Arbeit."""
    assert RESULTS.exists()
    assert RESULTS.stat().st_size > 500


def test_recomputation_is_deterministic():
    """Das Skript ist reproduzierbar: zweimal auswerten = gleiches Ergebnis."""
    a = ev.analyse()
    b = ev.analyse()
    a.pop("provenance")
    b.pop("provenance")
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_results_match_a_fresh_recomputation(results):
    fresh = ev.analyse()
    for key in ("shots", "peaks", "statistics", "verdict"):
        assert results[key] == fresh[key], key


def test_provenance_records_that_it_was_late(results):
    """Die Datei darf nicht so tun, als sei sie beim Lauf entstanden."""
    prov = results["provenance"]
    assert "NACH dem Lauf" in prov["note"]
    assert "2026-12-05" in results["derived_at"]
    assert prov["prereg_status"] == "PREREGISTERED_BEFORE_SUBMIT"


def test_provenance_hashes_are_current(results):
    assert results["provenance"]["raw_sha256_file"] == ev.sha_of(str(RAW))
    assert results["provenance"]["prereg_sha256_file"] == ev.sha_of(str(PREREG))


def test_thresholds_come_from_the_frozen_prereg(results):
    """Die Band-Grenzen muessen identisch mit dem Prereg sein, nicht neu gewaehlt."""
    prereg = json.loads(PREREG.read_text())
    assert results["registered_prediction"]["band"] == \
        prereg["prediction_before_submit"]["expected_peak_share_band"]


def test_peak_mass_reproduces_from_raw(raw, results):
    obs = {int(k, 2): v for k, v in raw.items()}
    n = sum(obs.values())
    share = sum(obs[k] for k in PEAKS) / n
    assert results["peaks"]["mass"] == pytest.approx(round(share, 4), abs=1e-4)
    assert results["peaks"]["mass"] == pytest.approx(0.906, abs=5e-4)


def test_z_value_reproduces(raw, results):
    obs = {int(k, 2): v for k, v in raw.items()}
    n = sum(obs.values())
    p = len(PEAKS) / 16
    mu = n * p
    sd = math.sqrt(n * p * (1 - p))
    z = (sum(obs[k] for k in PEAKS) - mu) / sd
    assert results["statistics"]["z_vs_null"] == pytest.approx(round(z, 2), abs=0.01)
    assert results["statistics"]["z_vs_null"] > 100


def test_band_was_missed_and_falsifier_was_not(results):
    """Der zentrale ehrliche Punkt: Vorhersage verfehlt, Falsifier nicht ausgeloest."""
    rp = results["registered_prediction"]
    assert rp["band_hit"] is False
    assert rp["falsifier_triggered"] is False
    # Beides gleichzeitig ist der Grund, warum das Verdikt weder Treffer noch
    # Widerlegung ist, sondern 'Signal da, Vorhersage daneben'.
    assert results["peaks"]["mass"] > 2 / 16


def test_deviation_is_described_as_optimistic(results):
    note = results["registered_prediction"]["deviation_note"]
    assert "NACH OBEN" in note
    assert "pessimistisch" in note
    assert "keine Bestaetigung" in note or "keine\nBestaetigung" in note


def test_verdict_matches_the_ledger(results):
    """Die Einstufung wurde beim Nachziehen NICHT geaendert."""
    assert results["verdict"] == "H-QPU-082_SIGNAL_PRESENT_BAND_MISSED"
    assert results["verdict"] in LEDGER.read_text()


def test_scope_statement_forbids_rsa_reading(results):
    scope = results["scope_statement"]
    assert "POSITIVKONTROLLE" in scope
    assert "kein RSA-Angriff" in scope


def test_rsa_gap_is_recorded_with_source(results):
    gap = results["rsa_gap"]
    assert gap["available_physical_qubits"] == 156
    assert gap["needed_for_rsa2048"] == 20_000_000
    assert gap["shortfall_factor"] == 128_205
    assert "Gidney" in gap["source"]


def test_job_metadata_matches(results):
    job = json.loads(JOB.read_text())
    assert results["job_id"] == job["job_id"] == "dc9te6i47qes73bk779g"
    assert results["backend"] == job["backend"] == "ibm_fez"


def test_counts_cover_all_bins(raw, results):
    obs = {int(k, 2): v for k, v in raw.items()}
    assert results["bins_observed"] == len(obs) == 16
    assert results["shots"] == sum(obs.values()) == 4000
    for k in range(16):
        assert results["counts_by_k"][str(k)] == obs.get(k, 0)


def test_single_peak_vs_uniform_is_7_25(results):
    """Die drei Verhaeltnisse duerfen nicht verwechselt werden."""
    assert results["statistics"]["single_peak_vs_uniform_bin"] == pytest.approx(7.25, abs=0.05)
    assert results["statistics"]["both_peaks_vs_strongest_nonpeak"] == pytest.approx(43.7, abs=0.2)
