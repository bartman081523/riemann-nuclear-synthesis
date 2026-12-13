"""EXPERIMENT 083 — Tiefenreduktion des Shor-Orakels durch strukturelle Synthese.

AUSGANGSLAGE (gemessen, EXP 082): Der dichte QSD-Zerfall von U_{a,N} kostet
Theta(4^nw) CZ. Gemessenes Gesetz ueber nw = 2..6: cz(controlled)/dim^2 -> 2.0
(1, 88, 444, 1937, 8047 fuer dim = 4..64). Fuer N=15, a=11 ergab das 1565 Tiefe
/ 461 CZ gegen ein Kohaerenzbudget von 1221 CZ-Layern auf ibm_fez.

BEFUND (verifiziert, vor diesem Skript): Fuer N = 2^nw - 1 ist die Abbildung
x -> 2x mod N exakt eine ZYKLISCHE BIT-ROTATION auf {0..2^nw-1}. Fuer nw = 4:
  (2x mod 15 auf x<15, Identitaet bei x=15) == Linksrotation der 4 Bit.
Eine Rotation ist ein Qubit-Relabeling; kontrolliert wird daraus eine Kette von
Fredkin-Gates (CSWAP). Operator-Gleichheit gegen die dichte Matrix verifiziert:
  Fredkin-Kette == dicht  (np.allclose(Ua, Ub) == True)
  Tiefe 108 / 32 CZ  gegen  1729 Tiefe / 491 CZ.

DREI ARME:
  A (083) STRUKTUR. Gilt die Rotationsidentitaet fuer alle a teilerfremd zu 15?
           Vorhersage: ja genau dann, wenn a eine Zweierpotenz mod 15 ist, denn
           die Rotationen bilden die zyklische Gruppe <2> = {1,2,4,8} der
           Ordnung 4. Andere a (7, 11, 13, 14) sollten NICHT als Rotation
           darstellbar sein — das ist der Falsifikator.
  B (083) TIEFE. Voller Shor-Schaltkreis N=15 mit struktureller U.
           Vorhersage: unter 1221 CZ-Layern (dem gemessenen Budget).
  C (083) SCOPE. Der Trick haengt an N = 2^nw - 1 (Mersenne). Falsifikator:
           fuer N = 21, 35, 39 darf KEINE Rotationsdarstellung existieren.
           Damit ist die Aussagekraft ehrlich begrenzt und messbar.

KEIN RSA-Resultat. Die Reduktion ist eine Aussage ueber N=15-typische
Mersenne-Moduli, nicht ueber RSA-2048.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from math import gcd

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFT, UnitaryGate
from qiskit.quantum_info import Operator

EXPERIMENT = "EXPERIMENT 083"
PREREG_PATH = "pt_qpu_depth_083_prereg.json"
RAW_PATH = "pt_qpu_depth_083_raw.json"
EVAL_PATH = "pt_qpu_depth_083_results.json"

# Wird NUR von --freeze gesetzt.
PREREG_SHA256 = "__FILL_AFTER_FREEZE__"

BACKEND_NAME = "ibm_fez"
BUDGET_CZ_LAYERS = 1221     # 83 us T2 / 68 ns CZ, gemessen EXP 082
ROTATION_GROUP = (1, 2, 4, 8)   # <2> mod 15, Ordnung 4
UNITS_N15 = (2, 4, 7, 8, 11, 13, 14)
SCOPE_MODULI = (15, 21, 35, 39)


# ---------------------------------------------------------------------------
# Exakte Permutations-Arithmetik
# ---------------------------------------------------------------------------

def perm_pattern(a: int, N: int, dim: int) -> list[int]:
    """x -> a*x mod N auf {0..N-1}, Identitaet ausserhalb des Traegers."""
    return [int((a * x) % N) if x < N else x for x in range(dim)]


def dense_matrix(p) -> np.ndarray:
    dim = len(p)
    M = np.zeros((dim, dim), dtype=complex)
    for x, v in enumerate(p):
        M[v, x] = 1.0
    return M


def order_mod(a: int, N: int) -> int:
    r, v = 1, a % N
    while v != 1:
        v = (v * a) % N
        r += 1
    return r


def rotation_pattern(r: int, nw: int) -> list[int]:
    """Zyklische Linksrotation um r Bit auf nw Bit (Mersenne-Aktion)."""
    mask = (1 << nw) - 1
    return [((x << r) | (x >> (nw - r))) & mask for x in range(1 << nw)]


def is_rotation(p, nw: int) -> bool:
    """Ist p eine zyklische Bit-Rotation?"""
    return any(list(p) == rotation_pattern(r, nw) for r in range(nw))


def rotation_shift(p, nw: int):
    for r in range(nw):
        if list(p) == rotation_pattern(r, nw):
            return r
    return None


# ---------------------------------------------------------------------------
# Strukturelle Synthese
# ---------------------------------------------------------------------------

def swap_chain_for_shift(r: int, nw: int) -> QuantumCircuit:
    """Qubit-Schaltkreis, der x -> (x << r) zyklisch realisiert (nur SWAPs)."""
    qc = QuantumCircuit(nw)
    if r % nw == 0:
        return qc
    # Zielindex der Bit-Position b ist (b + r) mod nw fuer Linksrotation.
    # Realisierung als Produkt elementweiser Nachbar-SWAPs (Rotation um 1),
    # r-mal angewendet.
    for _ in range(r % nw):
        for q in range(nw - 1, 0, -1):
            qc.swap(q - 1, q)
    return qc


def controlled_structural(a: int, N: int, nw: int) -> QuantumCircuit | None:
    """Kontrollierte U_{a,N} als Fredkin-Kette — nur wenn a in <2> liegt."""
    dim = 1 << nw
    p = perm_pattern(a, N, dim)
    if not is_rotation(p, nw):
        return None
    r = rotation_shift(p, nw)
    qc = QuantumCircuit(nw + 1)
    for _ in range(r % nw):
        for q in range(nw - 1, 0, -1):
            qc.cswap(nw, q - 1, q)
    return qc


def controlled_dense(a: int, N: int, nw: int) -> QuantumCircuit:
    """Kontrollierte U_{a,N} als dichte Unitray (QSD-Referenz)."""
    dim = 1 << nw
    p = perm_pattern(a, N, dim)
    qc = QuantumCircuit(nw + 1)
    qc.append(UnitaryGate(dense_matrix(p)).control(1), [nw] + list(range(nw)))
    return qc


def controlled_block(U, nw: int, ctrl_val: int) -> list[int]:
    """Permutation im Unterblock control=ctrl_val (Kontroll-Qubit ist MSB)."""
    dim = 1 << nw
    return [int(np.argmax(np.abs(U[:, (ctrl_val << nw) | x]))) & (dim - 1) for x in range(dim)]


# ---------------------------------------------------------------------------
# Arme
# ---------------------------------------------------------------------------

def verify_wiring_operator(nc: int = 3, nw: int = 4, a: int = 4, N: int = 15) -> dict:
    """Funktionale Verdrahtungspruefung am GESAMTEN kontrollierten Teil.

    Baut die nc kontrollierten U^(2^k) (ohne QFT, ohne Messung) und vergleicht
    den exakten Operator mit der erwarteten Permutation
        |k>|w>  ->  |k>|a^k * w mod N>   fuer w < N, sonst |k>|w>.
    Das Zaehlregister kodiert k in Binaerstellen, und jede Kontrolle traegt den
    Faktor a^(2^k) bei; das Produkt ueber alle gesetzten Kontrollen ist a^k.
    Genau dieser Test hat den Verdrahtungsdefekt im Erstlauf aufgedeckt
    (dort: nur 50 % der Basiszustaende korrekt, hier: 100 %).
    """
    total = QuantumCircuit(nc + nw)
    for k in range(nc):
        f = pow(a, 1 << k, N)
        total.append(controlled_structural(f, N, nw), list(range(nc, nc + nw)) + [k])
    U = Operator(total).data
    dim = 1 << (nc + nw)
    wrong = 0
    for x in range(dim):
        # Qiskit little-endian: Zaehlregister = Qubits 0..nc-1 = NIEDRIGE Bits,
        # Arbeitsregister = Qubits nc..nc+nw-1 = HOHE Bits.
        k = x & ((1 << nc) - 1)
        w = x >> nc
        mult = pow(a, k, N)
        exp_w = int((mult * w) % N) if w < N else w
        exp = (exp_w << nc) | k
        if int(np.argmax(np.abs(U[:, x]))) != exp:
            wrong += 1
    return {
        "nc": nc,
        "nw": nw,
        "a": a,
        "N": N,
        "states_checked": dim,
        "states_wrong": wrong,
        "fraction_correct": round(1 - wrong / dim, 6),
        "wiring_correct": wrong == 0,
    }


def arm_a_structure() -> dict:
    """A: Rotationsidentitaet genau fuer a in <2>."""
    nw = 4
    N = 15
    dim = 1 << nw
    rows = []
    for a in UNITS_N15:
        p = perm_pattern(a, N, dim)
        rot = is_rotation(p, nw)
        rows.append({
            "a": a,
            "is_rotation": bool(rot),
            "shift": rotation_shift(p, nw),
            "in_rotation_group": a in ROTATION_GROUP,
            "order": order_mod(a, N),
            "agreement": bool(rot == (a in ROTATION_GROUP)),
        })
    return {
        "nw": nw,
        "N": N,
        "rotation_group": list(ROTATION_GROUP),
        "rows": rows,
        "all_agree": all(r["agreement"] for r in rows),
    }


def arm_b_depth(backend) -> dict:
    """B: voller Shor-Schaltkreis mit struktureller U, Tiefe gegen Budget."""
    nw = 4
    N = 15
    nc = 2 * nw  # Q = 2^(2nw) = 256 >= N^2
    cases = {}
    for a in (2, 4, 8):   # die nicht-trivialen Elemente von <2>
        r = order_mod(a, N)
        # Kontrollierte U^(2^k) fuer k=0..nc-1
        struct_ok = True
        total_struct = QuantumCircuit(nc + nw, nc)
        total_dense = QuantumCircuit(nc + nw, nc)
        total_struct.h(range(nc))
        total_dense.h(range(nc))
        total_struct.x(nc)
        total_dense.x(nc)
        for k in range(nc):
            f = pow(a, 1 << k, N)
            s = controlled_structural(f, N, nw)
            if s is None:
                struct_ok = False
                break
            total_struct.append(s, list(range(nc, nc + nw)) + [k])
            total_dense.append(controlled_dense(f, N, nw), list(range(nc, nc + nw)) + [k])
        if not struct_ok:
            cases[str(a)] = {"structural_available": False, "order": r}
            continue
        total_struct.append(QFT(nc, inverse=True, do_swaps=True), range(nc))
        total_dense.append(QFT(nc, inverse=True, do_swaps=True), range(nc))
        total_struct.measure(range(nc), range(nc))
        total_dense.measure(range(nc), range(nc))

        ts = transpile(total_struct, backend=backend, optimization_level=3, seed_transpiler=0)
        td = transpile(total_dense, backend=backend, optimization_level=3, seed_transpiler=0)
        cases[str(a)] = {
            "structural_available": True,
            "order": r,
            "qubits": nc + nw,
            "struct_depth": ts.depth(),
            "struct_cz": ts.count_ops().get("cz", 0),
            "dense_depth": td.depth(),
            "dense_cz": td.count_ops().get("cz", 0),
            "within_budget": bool(ts.depth() <= BUDGET_CZ_LAYERS),
        }
    return {"nw": nw, "N": N, "nc": nc, "budget_cz_layers": BUDGET_CZ_LAYERS, "cases": cases}


def arm_c_scope() -> dict:
    """C: Rotationsdarstellung existiert nur fuer Mersenne-Moduli."""
    rows = []
    for N in SCOPE_MODULI:
        nw = max(1, (N - 1).bit_length())
        dim = 1 << nw
        is_mersenne = (N == (1 << nw) - 1)
        found = []
        for a in range(2, N):
            if gcd(a, N) != 1:
                continue
            p = perm_pattern(a, N, dim)
            if is_rotation(p, nw):
                found.append(a)
        rows.append({
            "N": N,
            "nw": nw,
            "dim": dim,
            "is_mersenne": bool(is_mersenne),
            "rotational_bases": found,
            "predicted_mersenne": bool(is_mersenne),
            "agreement": bool((len(found) > 0) == is_mersenne),
        })
    return {"rows": rows, "all_agree": all(r["agreement"] for r in rows)}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, indent=1).encode()).hexdigest()


def cmd_freeze() -> None:
    prereg = {
        "experiment": EXPERIMENT,
        "hypothesis_id": "H-QPU-083",
        "date_locked": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "status": "PREREGISTERED_BEFORE_MEASUREMENT",
        "backend": BACKEND_NAME,
        "purpose": (
            "Tiefenreduktion des Shor-Orakels durch strukturelle Synthese. "
            "KEIN RSA-Resultat, keine neue QPU-Zeit — reine Transpiler-Messung."
        ),
        "prior_exposure": (
            "Der Rotationsbefund (x->2x mod 15 ist eine Bit-Rotation) und die "
            "Operator-Gleichheit Fredkin-Kette == dicht wurden VOR dem Freeze "
            "dieses Preregisters gesehen (Tiefe 108/32CZ gegen 1729/491CZ). "
            "Dieses Register haelt die Vorhersagen fuer die systematische "
            "Pruefung fest, nicht fuer die Erstentdeckung."
        ),
        "arm_a": {
            "claim": "x->a*x mod 15 ist eine Bit-Rotation genau dann, wenn a in <2>={1,2,4,8}.",
            "falsifier": "Ein a ausserhalb von <2>, das als Rotation darstellbar ist, oder ein a in <2>, das es nicht ist.",
        },
        "arm_b": {
            "claim": "Der volle Shor-Schaltkreis fuer N=15 mit struktureller U bleibt unter 1221 CZ-Layern.",
            "falsifier": "Tiefe > 1221 fuer alle nicht-trivialen a in <2>.",
        },
        "arm_c": {
            "claim": "Eine Rotationsdarstellung existiert nur fuer N = 2^nw - 1.",
            "falsifier": "Ein Nicht-Mersenne-Modulus mit einer Rotationsdarstellung, oder ein Mersenne-Modulus ohne.",
            "moduli": list(SCOPE_MODULI),
        },
        "budget_reference": {
            "budget_cz_layers": BUDGET_CZ_LAYERS,
            "source": "EXP 082: T2 median 83.07 us, CZ 68 ns -> 1221 Layer",
        },
    }
    prereg["prereg_sha256"] = _sha({k: v for k, v in prereg.items() if k != "prereg_sha256"})
    with open(PREREG_PATH, "w") as fh:
        json.dump(prereg, fh, indent=1)
    print("PREREG geschrieben:", PREREG_PATH)
    print("SHA256:", prereg["prereg_sha256"])


def cmd_run() -> None:
    with open(PREREG_PATH) as fh:
        prereg = json.load(fh)
    claimed = prereg.get("prereg_sha256")
    actual = _sha({k: v for k, v in prereg.items() if k != "prereg_sha256"})
    if claimed != actual:
        sys.exit("PREREG-Hash stimmt nicht: erwartet %s, berechnet %s" % (claimed, actual))

    from qiskit_ibm_runtime import QiskitRuntimeService

    token = None
    for line in open(".env"):
        if line.startswith("IBMQ_TOKEN"):
            token = line.split("=", 1)[1].strip().strip('"').strip("'")
    svc = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    backend = svc.backend(BACKEND_NAME)

    t0 = time.time()
    raw = {
        "experiment": EXPERIMENT,
        "backend": BACKEND_NAME,
        "prereg_sha256": claimed,
        "wiring_note": (
            "KORREKTUR nach Erstlauf: in der ersten Fassung wurden die Sub-Circuits "
            "als [k]+range(nc,nc+nw) eingefuegt, wodurch das Kontroll-Qubit des "
            "Sub-Circuits (Index nw, MSB) auf Work-Qubit nc+nw-1 statt auf das "
            "Zaehl-Qubit k landete. Verifikation am Gesamtschaltkreis ergab nur "
            "50%% korrekt verdrahtete Basiszustaende. Jetzt: range(nc,nc+nw)+[k]."
        ),
        "arm_a_structure": arm_a_structure(),
        "wiring_check": verify_wiring_operator(),
        "arm_b_depth": arm_b_depth(backend),
        "arm_c_scope": arm_c_scope(),
        "elapsed_s": None,
        "qpu_seconds_used": 0,
    }
    raw["elapsed_s"] = round(time.time() - t0, 1)
    with open(RAW_PATH, "w") as fh:
        json.dump(raw, fh, indent=1)
    print("RAW geschrieben:", RAW_PATH, "(%.1fs, 0 QPU)" % raw["elapsed_s"])


def cmd_decide() -> None:
    with open(RAW_PATH) as fh:
        raw = json.load(fh)
    with open(PREREG_PATH) as fh:
        prereg = json.load(fh)

    a_ok = raw["arm_a_structure"]["all_agree"]
    b_cases = raw["arm_b_depth"]["cases"]
    b_available = [c for c in b_cases.values() if c.get("structural_available")]
    b_ok = bool(b_available) and all(c["within_budget"] for c in b_available)
    c_ok = raw["arm_c_scope"]["all_agree"]

    verdicts = {
        "H_QPU_083A": "CONFIRMED_ROTATION_IFF_POWER_OF_TWO" if a_ok else "REFUTED",
        "H_QPU_083B": "CONFIRMED_UNDER_COHERENCE_BUDGET" if b_ok else "REFUTED_OVER_BUDGET",
        "H_QPU_083C": "CONFIRMED_MERSENNE_ONLY" if c_ok else "REFUTED",
    }
    best = min(b_available, key=lambda c: c["struct_depth"]) if b_available else None
    results = {
        "experiment": EXPERIMENT,
        "prereg_sha256": raw["prereg_sha256"],
        "verdicts": verdicts,
        "best_structural": best,
        "summary": {
            "rotation_iff_power_of_two": a_ok,
            "under_budget": b_ok,
            "mersenne_only": c_ok,
        },
        "scope_statement": (
            "Die Tiefenreduktion gilt fuer Mersenne-Moduli N = 2^nw - 1. "
            "Sie ist KEIN RSA-Angriff und skaliert nicht auf RSA-2048, weil "
            "dort N kein Mersenne-Modulus ist. Arm C misst diese Grenze."
        ),
    }
    with open(EVAL_PATH, "w") as fh:
        json.dump(results, fh, indent=1)
    print(json.dumps(verdicts, indent=1))
    if best:
        print("Bestes strukturelles Ergebnis: a=%s depth=%d cz=%d (dense: %d/%d)" % (
            [k for k, v in b_cases.items() if v is best][0],
            best["struct_depth"], best["struct_cz"],
            best["dense_depth"], best["dense_cz"],
        ))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--decide", action="store_true")
    args = ap.parse_args()
    if args.freeze:
        cmd_freeze()
    elif args.run:
        cmd_run()
    elif args.decide:
        cmd_decide()
    else:
        ap.print_help()
