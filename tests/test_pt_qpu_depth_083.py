"""Tests fuer EXPERIMENT 083 — Tiefenreduktion des Shor-Orakels (N=15).

Zwei Ebenen:

  * Struktur-Tests auf den eingefrorenen Artefakten (Prereg, RAW, Results).
  * Unabhaengige Nachrechnung der Kernbehauptungen OHNE QPU-Zugriff: die
    Rotationsidentitaet, die Mersenne-Grenze und — am wichtigsten — die
    VERDRAHTUNG des kontrollierten Teils.

Der Verdrahtungstest ist der eigentliche Regressionstest: der Erstlauf dieses
Experiments war falsch verdrahtet (Kontroll-Qubit landete auf dem Arbeits- statt
dem Zaehlregister) und lieferte nur 50 % korrekte Basiszustaende. Beide Zahlen
werden hier festgehalten, damit der Defekt nicht unbemerkt zurueckkehren kann.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator

import pt_qpu_depth_083 as exp

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "pt_qpu_depth_083_prereg.json"
RAW = ROOT / "pt_qpu_depth_083_raw.json"
RESULTS = ROOT / "pt_qpu_depth_083_results.json"

N15 = 15
NW15 = 4
UNITS = (2, 4, 7, 8, 11, 13, 14)
ROT_GROUP = (1, 2, 4, 8)
LOCAL_BASIS = ["rz", "sx", "x", "cz"]


# ---------------------------------------------------------------------------
# Eingefrorene Artefakte
# ---------------------------------------------------------------------------

def test_prereg_is_self_consistent_and_locked():
    prereg = json.loads(PREREG.read_text())
    assert prereg["status"] == "PREREGISTERED_BEFORE_MEASUREMENT"
    assert prereg["hypothesis_id"] == "H-QPU-083"
    claimed = prereg.pop("prereg_sha256")
    assert exp._sha(prereg) == claimed


def test_prereg_declares_prior_exposure():
    """Der Rotationsbefund war vor dem Freeze bekannt — das muss dastehen."""
    prereg = json.loads(PREREG.read_text())
    assert "prior_exposure" in prereg
    assert "VOR dem Freeze" in prereg["prior_exposure"]


def test_prereg_every_arm_has_a_falsifier():
    prereg = json.loads(PREREG.read_text())
    for arm in ("arm_a", "arm_b", "arm_c"):
        assert "falsifier" in prereg[arm], arm
        assert len(prereg[arm]["falsifier"]) > 20


def test_raw_has_no_verdict_and_no_qpu_usage():
    raw = json.loads(RAW.read_text())
    assert raw["qpu_seconds_used"] == 0
    blob = json.dumps({k: v for k, v in raw.items() if k != "wiring_note"}).upper()
    for token in ("VERDICT", "CONFIRMED", "REFUTED"):
        assert token not in blob


def test_results_verdicts_match_arms():
    res = json.loads(RESULTS.read_text())
    assert res["verdicts"]["H_QPU_083A"] == "CONFIRMED_ROTATION_IFF_POWER_OF_TWO"
    assert res["verdicts"]["H_QPU_083B"] == "CONFIRMED_UNDER_COHERENCE_BUDGET"
    assert res["verdicts"]["H_QPU_083C"] == "CONFIRMED_MERSENNE_ONLY"


def test_results_state_the_scope_limit_explicitly():
    """Die Reduktion darf nicht als RSA-Angriff gelesen werden."""
    res = json.loads(RESULTS.read_text())
    scope = res["scope_statement"]
    assert "KEIN RSA-Angriff" in scope
    assert "Mersenne" in scope


# ---------------------------------------------------------------------------
# Arm A — Rotationsidentitaet  (unabhaengig nachgerechnet)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("a", UNITS)
def test_rotation_iff_in_the_power_of_two_group(a):
    """x -> a*x mod 15 ist eine Bit-Rotation GENAU DANN, wenn a in <2> = {1,2,4,8}."""
    p = exp.perm_pattern(a, N15, 1 << NW15)
    assert exp.is_rotation(p, NW15) is (a in ROT_GROUP)


def test_rotation_shifts_are_the_discrete_logarithms():
    """Der Shift ist log_2(a) mod 4 — die Rotationen bilden eine Gruppe der Ordnung 4."""
    expected = {2: 1, 4: 2, 8: 3}
    for a, shift in expected.items():
        p = exp.perm_pattern(a, N15, 1 << NW15)
        assert exp.rotation_shift(p, NW15) == shift


def test_multiplication_by_two_is_the_left_rotation():
    """Der Kernbefund, aus dem alles folgt — elementar nachpruefbar."""
    p = exp.perm_pattern(2, N15, 16)
    assert p == [((x << 1) | (x >> 3)) & 0xF for x in range(16)]
    # Konkret: 1 -> 2 -> 4 -> 8 -> 1 (Ordnung 4), 15 ist Fixpunkt.
    assert p[1] == 2 and p[2] == 4 and p[4] == 8 and p[8] == 1
    assert p[15] == 15


def test_aperiodic_bases_are_not_rotations():
    """a=11 ist die Basis aus EXP 082 — sie ist ausdruecklich KEINE Rotation."""
    p = exp.perm_pattern(11, N15, 16)
    assert not exp.is_rotation(p, NW15)
    assert exp.controlled_structural(11, N15, NW15) is None


# ---------------------------------------------------------------------------
# Arm C — Mersenne-Grenze
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("N", [21, 35, 39])
def test_non_mersenne_moduli_have_no_rotational_base(N):
    """Die Grenze der Methode: ohne Mersenne-Struktur gibt es keine Rotation."""
    nw = max(1, (N - 1).bit_length())
    dim = 1 << nw
    found = [a for a in range(2, N) if np.gcd(a, N) == 1
             and exp.is_rotation(exp.perm_pattern(a, N, dim), nw)]
    assert found == []


def test_scope_rows_in_raw_agree_with_direct_computation():
    raw = json.loads(RAW.read_text())
    for row in raw["arm_c_scope"]["rows"]:
        assert row["agreement"] is True, row
        assert (len(row["rotational_bases"]) > 0) is row["is_mersenne"], row


# ---------------------------------------------------------------------------
# Verdrahtung — der Regressionstest
# ---------------------------------------------------------------------------

def test_wiring_is_fully_correct_in_the_current_build():
    check = exp.verify_wiring_operator()
    assert check["wiring_correct"] is True
    assert check["states_wrong"] == 0
    assert check["fraction_correct"] == 1.0


def test_the_original_wiring_defect_is_reproducible():
    """Der Defekt war real: alte Reihenfolge [k]+work ergibt EXAKT 50 %.

    Ein halb falsch verdrahteter Schaltkreis ist die gefaehrlichste Sorte Fehler:
    die Haelfte der Basiszustaende stimmt, ein Statevector-Test auf einem
    einzelnen Zustand kann ihn uebersehen. Deshalb wird er hier konserviert.
    """
    nc, nw, a, N = 4, 4, 4, 15

    def build(wiring):
        tot = QuantumCircuit(nc + nw)
        for k in range(nc):
            tot.append(exp.controlled_structural(pow(a, 1 << k, N), N, nw), wiring(k))
        return Operator(tot).data

    def wrong_count(U):
        dim = 1 << (nc + nw)
        wrong = 0
        for x in range(dim):
            k = x & ((1 << nc) - 1)
            w = x >> nc
            mult = pow(a, k, N)
            exp_w = int((mult * w) % N) if w < N else w
            if int(np.argmax(np.abs(U[:, (x)]))) != (exp_w << nc) | k:
                wrong += 1
        return wrong

    good = build(lambda k: list(range(nc, nc + nw)) + [k])
    bad = build(lambda k: [k] + list(range(nc, nc + nw)))
    assert wrong_count(good) == 0
    assert wrong_count(bad) == (1 << (nc + nw)) // 2


def test_controlled_structural_semantics():
    """Kontrolle auf dem MSB: ctrl=0 Identitaet, ctrl=1 Multiplikation."""
    for a in (2, 4, 8):
        qc = exp.controlled_structural(a, N15, NW15)
        U = Operator(qc).data
        target = exp.perm_pattern(a, N15, 16)
        assert exp.controlled_block(U, NW15, 0) == list(range(16))
        assert exp.controlled_block(U, NW15, 1) == target


# ---------------------------------------------------------------------------
# Arm B — Tiefe (lokal nachgerechnet, ohne QPU)
# ---------------------------------------------------------------------------

def _full_shor(a, structural: bool):
    nw, N = NW15, N15
    nc = 2 * nw
    qc = QuantumCircuit(nc + nw, nc)
    qc.h(range(nc))
    qc.x(nc)
    for k in range(nc):
        f = pow(a, 1 << k, N)
        from qiskit.circuit.library import QFT
        sub = exp.controlled_structural(f, N, nw) if structural else exp.controlled_dense(f, N, nw)
        qc.append(sub, list(range(nc, nc + nw)) + [k])
    from qiskit.circuit.library import QFT
    qc.append(QFT(nc, inverse=True, do_swaps=True), range(nc))
    qc.measure(range(nc), range(nc))
    return qc


@pytest.mark.parametrize("a", [2, 4, 8])
def test_structural_is_strictly_shallower_than_dense(a):
    ts = transpile(_full_shor(a, True), basis_gates=LOCAL_BASIS, optimization_level=3, seed_transpiler=0)
    td = transpile(_full_shor(a, False), basis_gates=LOCAL_BASIS, optimization_level=3, seed_transpiler=0)
    assert ts.depth() < td.depth()
    assert ts.count_ops().get("cz", 0) < td.count_ops().get("cz", 0)


def test_structural_circuit_fits_the_coherence_budget():
    """Budget aus EXP 082: 83 us T2 / 68 ns CZ = 1221 Layer.

    WICHTIG: hier wird gegen die im RAW eingefrorenen BACKEND-Transpilationen
    geprueft, nicht gegen eine lokale `basis_gates`-Transpilation. Die beiden
    sind NICHT gleich: die Backend-Transpilation beruecksichtigt die
    Coupling-Map von ibm_fez und routet zusaetzlich, was die Tiefe erhoeht.
    Lokal (ohne Routing) misst man fuer a=4 nur 177 Tiefe strukturell bzw.
    1056 dicht — die dichte Fassung liegt lokal UNTER dem Budget, obwohl sie es
    auf dem Backend mit 1534 deutlich verfehlt. Wer nur lokal misst,
    unterschaetzt das Problem, deshalb ist hier das RAW die Referenz.
    """
    raw = json.loads(RAW.read_text())
    budget = raw["arm_b_depth"]["budget_cz_layers"]
    assert budget == exp.BUDGET_CZ_LAYERS == 1221

    cases = raw["arm_b_depth"]["cases"]
    for key, case in cases.items():
        assert case["struct_depth"] <= budget, key
        # Die dichte Fassung verfehlt das Budget auf dem Backend klar.
        assert case["dense_depth"] > budget, key

    # Die Verbesserung ist groessteordnungsmaessig, nicht kosmetisch.
    best = min(cases.values(), key=lambda c: c["struct_depth"])
    assert best["dense_depth"] / best["struct_depth"] > 4


def test_local_transpile_is_optimistic_compared_to_backend():
    """Der gemessene Unterschied lokale vs. Backend-Transpilation, festgehalten."""
    raw = json.loads(RAW.read_text())
    case = raw["arm_b_depth"]["cases"]["4"]
    ts = transpile(_full_shor(4, True), basis_gates=LOCAL_BASIS, optimization_level=3, seed_transpiler=0)
    td = transpile(_full_shor(4, False), basis_gates=LOCAL_BASIS, optimization_level=3, seed_transpiler=0)
    # Lokal ist beides flacher als auf dem Backend (kein Routing).
    assert ts.depth() < case["struct_depth"]
    assert td.depth() < case["dense_depth"]
    # Die Rangfolge bleibt aber erhalten.
    assert ts.depth() < td.depth()


def test_raw_arm_b_reports_all_three_bases_within_budget():
    raw = json.loads(RAW.read_text())
    cases = raw["arm_b_depth"]["cases"]
    assert set(cases) == {"2", "4", "8"}
    for key, case in cases.items():
        assert case["structural_available"] is True, key
        assert case["within_budget"] is True, key


# ---------------------------------------------------------------------------
# Abgrenzung
# ---------------------------------------------------------------------------

def test_experiment_never_claims_an_rsa_result():
    """Kein Artefakt dieses Experiments darf einen RSA-Erfolg behaupten."""
    for path in (PREREG, RAW, RESULTS):
        text = path.read_text().upper()
        for forbidden in ("RSA_GEBROCHEN", "RSA BROKEN", "FAKTORISIERT", "RSA-2048 GEBROCHEN"):
            assert forbidden not in text, path
