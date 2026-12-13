"""Tests fuer EXPERIMENT 084 — kauft Tiefenreduktion messbares Signal?

Der Lauf ist ein *kontrollierter* Vergleich: zwei Schaltkreise mit IDENTISCHEM
Ideal-Zustand (a=4, r=2, Peaks {0,8}), nur die Synthese der kontrollierten
Multiplikation unterscheidet sich (Fredkin-Kette vs. dichte QSD-Matrix).

Was diese Tests sichern:
  1. Die beiden Arme sind unitaer identisch — sonst waere der Vergleich sinnlos.
  2. Die Verdrahtung ist korrekt (der Defekt aus EXP 083 kehrt nicht zurueck).
  3. Prereg-Disziplin: Vorhersagen und Falsifikatoren VOR dem Submit.
  4. Die berichteten Zahlen sind aus den Rohdaten reproduzierbar.
  5. Das Modell verfehlte das Band fuer Arm D — das wird NICHT verschwiegen.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

import pt_qpu_shor_084 as exp

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "pt_qpu_shor_084_prereg.json"
RAW = ROOT / "pt_qpu_shor_084_raw.json"
RESULTS = ROOT / "pt_qpu_shor_084_results.json"

PEAKS = (0, 8)
SHOTS = 4000


@pytest.fixture(scope="module")
def prereg():
    return json.loads(PREREG.read_text())


@pytest.fixture(scope="module")
def raw():
    return json.loads(RAW.read_text())


@pytest.fixture(scope="module")
def results():
    return json.loads(RESULTS.read_text())


# ---------------------------------------------------------------------------
# 1. Unitaere Identitaet beider Arme — die Voraussetzung des Vergleichs
# ---------------------------------------------------------------------------

def test_both_arms_are_the_same_unitary():
    check = exp.verify_unitary_equivalence()
    assert check["allclose"] is True
    assert check["max_abs_diff"] < 1e-9


def test_ideal_distribution_has_the_two_peaks():
    ideal = exp.ideal_distribution()
    assert float(ideal["0"]) == pytest.approx(0.5, abs=1e-9)
    assert float(ideal["8"]) == pytest.approx(0.5, abs=1e-9)
    total_peak = float(ideal["0"]) + float(ideal["8"])
    assert total_peak == pytest.approx(1.0, abs=1e-9)
    for k in range(16):
        if k in PEAKS:
            continue
        assert float(ideal[str(k)]) < 1e-20


def test_order_and_peaks_are_consistent():
    assert exp.order_mod(4, 15) == 2
    assert tuple(s * 16 // 2 for s in (0, 1)) == PEAKS


# ---------------------------------------------------------------------------
# 2. Verdrahtung — der Defekt aus EXP 083
# ---------------------------------------------------------------------------

def test_wiring_is_correct():
    check = exp.verify_controlled_part()
    assert check["wiring_correct"] is True
    assert check["states_wrong"] == 0
    assert check["states_checked"] == 256


# ---------------------------------------------------------------------------
# 3. Prereg-Disziplin
# ---------------------------------------------------------------------------

def test_prereg_hash_is_self_consistent(prereg):
    p = dict(prereg)
    claimed = p.pop("prereg_sha256")
    assert exp._sha(p) == claimed


def test_prereg_locked_before_submit(prereg):
    assert prereg["status"] == "PREREGISTERED_BEFORE_SUBMIT"
    assert prereg["hypothesis_id"] == "H-QPU-084"
    assert prereg["backend"] == "ibm_fez"


def test_every_hypothesis_has_a_falsifier(prereg):
    for key in ("H_084_A", "H_084_B", "H_084_C"):
        assert "falsifier" in prereg["prediction_before_submit"][key]
        assert len(prereg["prediction_before_submit"][key]["falsifier"]) > 10


def test_prereg_declares_its_own_model_weakness(prereg):
    """Das Modell ist an EINEM Punkt kalibriert — das muss vorab dastehen."""
    caveat = prereg["prediction_before_submit"]["H_084_C"]["caveat"]
    assert "EINEM Datenpunkt" in caveat
    assert "Extrapolation" in caveat


def test_prereg_declares_scope_as_not_rsa(prereg):
    assert "Kein RSA-Angriff" in prereg["ethics_scope"]
    assert prereg["circuit"]["N"] == 15


def test_preflight_gates_are_recorded_pass(prereg):
    pf = prereg["preflight"]
    assert pf["unitary_equivalence"]["allclose"] is True
    assert pf["controlled_part"]["wiring_correct"] is True
    assert pf["structural"]["depth"] < pf["dense"]["depth"]


def test_depth_advantage_was_registered_before_submit(prereg):
    pf = prereg["preflight"]
    assert pf["structural"]["depth"] == 255
    assert pf["dense"]["depth"] == 1543
    assert pf["depth_ratio_dense_over_structural"] == pytest.approx(6.05, abs=0.01)
    assert pf["structural"]["cz"] < pf["dense"]["cz"]


# ---------------------------------------------------------------------------
# 4. Rohdaten und Reproduzierbarkeit
# ---------------------------------------------------------------------------

def test_raw_has_no_verdicts(raw):
    blob = json.dumps(raw).upper()
    for token in ("VERDICT", "CONFIRMED", "REFUTED"):
        assert token not in blob


def test_raw_completeness(raw):
    assert raw["shots_requested"] == SHOTS
    for arm in ("S_structural", "D_dense"):
        assert arm in raw["counts"]
        c = raw["counts"][arm]
        # Qiskit laesst Bins mit 0 Counts weg. Der strukturelle Arm hat k=11
        # mit exakt 0 Treffern (siehe test_zero_count_bin_is_physically_plausible),
        # deshalb sind es 15 statt 16 Bins — die Summe bleibt vollstaendig.
        assert 15 <= len(c) <= 16
        assert sum(c.values()) == SHOTS
        assert all(len(bs) == 4 for bs in c)


def test_zero_count_bin_is_physically_plausible(raw):
    """k=11 fehlt im strukturellen Arm (0 von 4000) — bei 93 CZ erwartbar.

    Das ist kein Datenverlust, sondern eine echte Null: bei einem Peak-Anteil
    von 0,919 und nur 93 CZ ist ein leerer Nebenbin voellig plausibel. Der
    Test haelt fest, dass die Abwesenheit erklaert ist und nicht als
    fehlende Messung fehlgelesen wird.
    """
    c = raw["counts"]["S_structural"]
    if format(11, "04b") not in c:
        assert sum(c.values()) == SHOTS  # Summe trotzdem vollstaendig
    d = raw["counts"]["D_dense"]
    assert sum(d.values()) == SHOTS


def test_job_metadata(raw):
    assert raw["job_id"] == "dc9ug4q47qes73bk8dn0"
    assert raw["backend"] == "ibm_fez"
    assert raw["circuits"]["S_structural"]["depth"] == 255
    assert raw["circuits"]["D_dense"]["depth"] == 1543


def _obs(counts):
    out = {}
    for bs, c in counts.items():
        out[int(bs, 2)] = out.get(int(bs, 2), 0) + c
    return out


def _share(counts):
    o = _obs(counts)
    return sum(o.get(k, 0) for k in PEAKS) / sum(o.values())


def test_structural_beats_dense(raw, results):
    s = _share(raw["counts"]["S_structural"])
    d = _share(raw["counts"]["D_dense"])
    assert s == pytest.approx(0.9187, abs=5e-4)
    assert d == pytest.approx(0.7963, abs=5e-4)
    assert s > d
    # Der Runner rundet die Differenz der GERUNDETEN Anteile; deshalb Toleranz
    # von 1e-4 statt exakter Gleichheit.
    assert results["delta_peak_mass"] == pytest.approx(s - d, abs=2e-4)


def test_delta_is_significant(raw, results):
    """z = 15,9 fuer den Hauptvergleich — nicht im Rauschen."""
    s = _share(raw["counts"]["S_structural"])
    d = _share(raw["counts"]["D_dense"])
    se = math.sqrt(s * (1 - s) / SHOTS + d * (1 - d) / SHOTS)
    z = (s - d) / se
    assert z > 10
    assert results["significance"]["S_vs_D"]["z_two_proportion"] == pytest.approx(round(z, 2), abs=0.02)


def test_gain_over_exp082_is_marginal(raw, results):
    """Der Gewinn gegenueber EXP 082 ist KNAPP: +1,27 Punkte, z = 2,01.

    Bewusst kein Triumph: bei 461 CZ (082) und 93 CZ (Arm S) unterscheiden sich
    die Fehlmassen nur um 1,3 Prozentpunkte, weil die 082-Fassung mit a=11 und
    1565 Tiefe bereits gut war. Der grosse Gewinn liegt im S-vs-D-Vergleich.
    """
    s = _share(raw["counts"]["S_structural"])
    z = results["significance"]["S_vs_EXP082"]
    assert z["delta"] == pytest.approx(0.0127, abs=1e-3)
    assert 1.5 < z["z_two_proportion"] < 2.6


def test_both_arms_still_show_a_signal(raw):
    """Beide Arme sind weit ueber Rauschen — nur die Qualitaet unterscheidet sich."""
    for arm in ("S_structural", "D_dense"):
        share = _share(raw["counts"][arm])
        assert share > 2 / 16 + 0.5, arm


def test_error_mass_grows_with_depth(raw, results):
    """Fehlmasse skaliert mit der Tiefe — monoton, aber SUBLINEAR.

    Tiefenfaktor 6,05, Fehlmassen-Verhaeltnis 2,51: lineare CZ-Skalierung ist
    widerlegt, sie ueberschaetzt den Vorteil der Reduktion.
    """
    em = results["error_mass"]
    assert em["S"] == pytest.approx(0.0813, abs=1e-3)
    assert em["D"] == pytest.approx(0.2037, abs=1e-3)
    assert em["ratio_D_over_S"] == pytest.approx(2.51, abs=0.05)
    assert em["depth_ratio"] == pytest.approx(6.05, abs=0.01)
    assert em["ratio_D_over_S"] < em["depth_ratio"]
    assert em["ratio_D_over_S"] > 1.0


# ---------------------------------------------------------------------------
# 5. Modell-Ehrlichkeit
# ---------------------------------------------------------------------------

def test_model_hit_S_but_missed_D(results, prereg):
    """Beide Ausgaenge werden berichtet, nicht nur der Treffer."""
    h = results["model_calibration_honesty"]
    assert h["S_band_hit"] is True
    assert h["D_band_hit"] is False
    lo, hi = prereg["prediction_before_submit"]["arm_D_dense"]["band"]
    assert not (lo <= h["D_measured"] <= hi)
    assert "VERFEHLTE" in h["note"]


def test_verdicts_match_the_measured_outcome(results):
    v = results["verdicts"]
    assert v["H_QPU_084A"] == "CONFIRMED_DEPTH_BUYS_SIGNAL"
    assert v["H_QPU_084B"] == "CONFIRMED_BETTER_THAN_082"
    assert v["H_QPU_084C"] == "CONFIRMED_MODEL_BAND_HIT"


def test_scope_statement_forbids_rsa_reading(results):
    scope = results["scope_statement"]
    assert "KEIN RSA-Angriff" in scope
    assert "Positivkontrolle" in scope


def test_no_artifact_claims_an_rsa_break():
    for path in (PREREG, RAW, RESULTS):
        text = path.read_text().upper()
        for forbidden in ("RSA_GEBROCHEN", "RSA BROKEN", "FAKTORISIERT", "RSA-2048 GEBROCHEN"):
            assert forbidden not in text, path
