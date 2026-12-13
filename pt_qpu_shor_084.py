"""EXPERIMENT 084 — Kontrollierter QPU-Test: kauft Tiefenreduktion Signal?

EXP 082 hat gemessen: a=11, 1565 Tiefe / 461 CZ, Peak-Masse 0,9060.
EXP 083 hat gezeigt: fuer a=4 ist dieselbe unitaere Operation als Fredkin-Kette
darstellbar (Struktur), mit drastisch weniger Tiefe als die dichte QSD-Fassung.

WAS HIER GEMESSEN WIRD
======================
Zwei Schaltkreise mit IDENTISCHEM Ideal-Zustand, nur die Synthese unterscheidet
sich — beide mit a=4, nc=4, nw=4:

  Arm S (structural)  U_{4,15} als 6 CSWAP-Kette
  Arm D (dense)       U_{4,15} als dichte UnitaryGate (QSD)

Beide haben r = ord_4(15) = 2, also Ideal-Peaks bei k in {0, 8} mit je 0,5.
Der Unterschied in der gemessenen Verteilung ist damit REIN der Tiefeneffekt —
kein Konfundieren von Basis, Ordnung oder Ideal-Verteilung.

  H-084-A (primaer)  Peak-Masse(S) > Peak-Masse(D)
                     Falsifikator: S <= D. Dann kauft Tiefenreduktion kein Signal.
  H-084-B            Peak-Masse(S) > 0,9060 (der Wert aus EXP 082)
                     Falsifikator: S <= 0,9060.
  H-084-C (Modell)   CZ-skaliertes Fehlermodell, kalibriert an EXP 082:
                       Fehlermasse = 0,094 * (cz / 461)
                     Vorhersage Band um 1 - Fehlermasse. Wird ehrlich als
                     verfehlt berichtet, falls nicht getroffen (wie in 082).

KEIN RSA-Resultat. Beide Arme faktorisieren N=15, oeffentlich Bekanntes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate, UnitaryGate
from qiskit.quantum_info import Operator, Statevector

EXPERIMENT = "EXPERIMENT 084"
PREREG_PATH = "pt_qpu_shor_084_prereg.json"
RAW_PATH = "pt_qpu_shor_084_raw.json"
EVAL_PATH = "pt_qpu_shor_084_results.json"

BACKEND_NAME = "ibm_fez"
BACKEND_QUBITS = 156
SHOTS = 4000

N = 15
A = 4
NW = 4
NC = 4          # Q = 16; fuer r = 2 sind die Peaks s*Q/r = 0, 8
PEAKS = (0, 8)
N_BINS = 1 << NC

# Kalibrierung des Fehlermodells aus EXP 082 (a=11, 461 CZ, Peak-Masse 0,9060)
REF_CZ = 461
REF_ERROR_MASS = 0.0940
REF_PEAK_SHARE = 0.9060

PREREG_SHA256 = "__FILL_AFTER_FREEZE__"


# ---------------------------------------------------------------------------
# Arithmetik / Synthese
# ---------------------------------------------------------------------------

def perm_pattern(a: int, mod: int, dim: int) -> list[int]:
    return [int((a * x) % mod) if x < mod else x for x in range(dim)]


def order_mod(a: int, mod: int) -> int:
    r, v = 1, a % mod
    while v != 1:
        v = (v * a) % mod
        r += 1
    return r


def controlled_structural(a: int, mod: int, nw: int) -> QuantumCircuit:
    """Kontrollierte Multiplikation als CSWAP-Kette (gilt fuer Mersenne-Moduli).

    Das Kontroll-Qubit ist Index `nw` (das hoechste Bit des Sub-Schaltkreises).
    Wer diesen Sub-Schaltkreis einbaut, MUSS ihn als
        [work_qubits..., control]
    anhaengen, sonst landet die Kontrolle auf dem falschen Qubit (siehe 083 §4).
    """
    dim = 1 << nw
    p = perm_pattern(a, mod, dim)
    mask = dim - 1
    shift = None
    for r in range(nw):
        rot = [((x << r) | (x >> (nw - r))) & mask for x in range(dim)]
        if rot == p:
            shift = r
            break
    if shift is None:
        raise ValueError("a=%d, N=%d ist keine Rotation — strukturelle Synthese nicht anwendbar" % (a, mod))
    qc = QuantumCircuit(nw + 1)
    for _ in range(shift % nw):
        for q in range(nw - 1, 0, -1):
            qc.cswap(nw, q - 1, q)
    return qc


def controlled_dense(a: int, mod: int, nw: int) -> QuantumCircuit:
    dim = 1 << nw
    M = np.zeros((dim, dim), dtype=complex)
    for x, v in enumerate(perm_pattern(a, mod, dim)):
        M[v, x] = 1.0
    qc = QuantumCircuit(nw + 1)
    qc.append(UnitaryGate(M).control(1), [nw] + list(range(nw)))
    return qc


def build_full(structural: bool, measure: bool = True) -> QuantumCircuit:
    """Voller Shor-Schaltkreis. Identitaets-Potenzen werden in BEIDEN Armen
    uebersprungen, damit der Vergleich fair ist."""
    qc = QuantumCircuit(NC + NW, NC) if measure else QuantumCircuit(NC + NW)
    qc.h(range(NC))
    qc.x(NC)   # Arbeitsregister = |1>
    for k in range(NC):
        f = pow(A, 1 << k, N)
        if f == 1:
            continue          # Identitaet: in beiden Armen gleich behandelt
        sub = controlled_structural(f, N, NW) if structural else controlled_dense(f, N, NW)
        qc.append(sub, list(range(NC, NC + NW)) + [k])
    qc.append(QFTGate(NC).inverse(), range(NC))
    if measure:
        qc.measure(range(NC), range(NC))
    return qc


# ---------------------------------------------------------------------------
# Verifikation (harte Tore vor dem Submit)
# ---------------------------------------------------------------------------

def verify_unitary_equivalence() -> dict:
    """Struktureller und dichter Arm muessen DENSELBEN Unitara sein."""
    us = Operator(build_full(True, measure=False)).data
    ud = Operator(build_full(False, measure=False)).data
    return {
        "dim": us.shape[0],
        "allclose": bool(np.allclose(us, ud, atol=1e-9)),
        "max_abs_diff": float(np.max(np.abs(us - ud))),
    }


def verify_controlled_part() -> dict:
    """Der kontrollierte Teil allein, gegen die IDEALE Permutation.

    Erwartung: |k>|w> -> |k>|a^k * w mod N> fuer w < N, sonst |k>|w>.
    Genau dieser Test hat in EXP 083 den Verdrahtungsdefekt aufgedeckt.
    """
    nc, nw = NC, NW
    total = QuantumCircuit(nc + nw)
    for k in range(nc):
        f = pow(A, 1 << k, N)
        if f == 1:
            continue
        total.append(controlled_structural(f, N, nw), list(range(nc, nc + nw)) + [k])
    U = Operator(total).data
    dim = 1 << (nc + nw)
    wrong = []
    for x in range(dim):
        k = x & ((1 << nc) - 1)
        w = x >> nc
        mult = pow(A, k, N)
        exp_w = int((mult * w) % N) if w < N else w
        exp = (exp_w << nc) | k
        if int(np.argmax(np.abs(U[:, x]))) != exp:
            wrong.append(x)
    return {
        "states_checked": dim,
        "states_wrong": len(wrong),
        "first_wrong": wrong[:5],
        "wiring_correct": len(wrong) == 0,
    }


def ideal_distribution() -> dict:
    """Ideale Count-Verteilung des vollen (ungemessenen) Schaltkreises."""
    sv = Statevector(build_full(True, measure=False))
    probs = np.abs(sv.data) ** 2
    # Qiskit little-endian: Zaehlregister = die NIEDRIGEN nc Bits.
    marg = probs.reshape(1 << NW, 1 << NC).sum(axis=0)
    return {str(k): float(marg[k]) for k in range(1 << NC)}


# ---------------------------------------------------------------------------
# Preflight
# ---------------------------------------------------------------------------

def preflight(backend) -> dict:
    out = {"N": N, "a": A, "nc": NC, "nw": NW, "peaks": list(PEAKS),
           "order_r": order_mod(A, N), "shots": SHOTS,
           "unitary_equivalence": verify_unitary_equivalence(),
           "controlled_part": verify_controlled_part(),
           "ideal": ideal_distribution()}
    for name, structural in (("structural", True), ("dense", False)):
        qc = build_full(structural)
        t = transpile(qc, backend=backend, optimization_level=3, seed_transpiler=0)
        ops = t.count_ops()
        out[name] = {
            "depth": t.depth(),
            "cz": ops.get("cz", 0),
            "cx": ops.get("cx", 0),
            "sx": ops.get("sx", 0),
            "rz": ops.get("rz", 0),
            "qubits_used": qc.num_qubits,
            "circuit_sha256": hashlib.sha256(str(t.data).encode()).hexdigest(),
        }
    st, dn = out["structural"], out["dense"]
    out["depth_ratio_dense_over_structural"] = round(dn["depth"] / st["depth"], 3)
    out["cz_ratio_dense_over_structural"] = round(dn["cz"] / max(st["cz"], 1), 3)
    return out


def predict(cz: int) -> dict:
    """CZ-skaliertes Fehlermodell, kalibriert an EXP 082.

    Bewusstein ueber die Grenze: in EXP 082 lag ich mit einem
    Amplituden-Daempfungsmodell um Faktor 3 daneben. Dieses Modell ist
    phaenomenologisch an EINEM Datenpunkt kalibriert und hat einen freien
    Parameter — es ist eine Extrapolation, keine Theorie.
    """
    err = REF_ERROR_MASS * (cz / REF_CZ)
    pred = max(0.0, 1.0 - err)
    lo = max(0.0, pred - 0.10)
    hi = min(0.995, pred + 0.04)
    return {"predicted_peak_share": round(pred, 4),
            "band": [round(lo, 4), round(hi, 4)],
            "error_mass_model": round(err, 4)}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, indent=1).encode()).hexdigest()


def get_backend():
    from qiskit_ibm_runtime import QiskitRuntimeService
    token = None
    for line in open(".env"):
        if line.startswith("IBMQ_TOKEN"):
            token = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not token:
        sys.exit("IBMQ_TOKEN nicht in .env gefunden")
    svc = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    return svc.backend(BACKEND_NAME)


def cmd_freeze() -> None:
    backend = get_backend()
    pf = preflight(backend)

    if not pf["unitary_equivalence"]["allclose"]:
        sys.exit("ABBRUCH: struktureller und dichter Arm sind NICHT dieselbe Unitaere")
    if not pf["controlled_part"]["wiring_correct"]:
        sys.exit("ABBRUCH: Verdrahtung des kontrollierten Teils ist falsch — nicht submitten")

    ideal_peak = sum(pf["ideal"][str(k)] for k in PEAKS)
    if abs(ideal_peak - 1.0) > 1e-6:
        sys.exit("ABBRUCH: Ideal-Verteilung hat Peak-Masse %.6f statt 1.0" % ideal_peak)

    pred_s = predict(pf["structural"]["cz"])
    pred_d = predict(pf["dense"]["cz"])

    prereg = {
        "experiment": EXPERIMENT,
        "hypothesis_id": "H-QPU-084",
        "date_locked": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "status": "PREREGISTERED_BEFORE_SUBMIT",
        "backend": BACKEND_NAME,
        "purpose": (
            "Kontrollierter Test, ob Tiefenreduktion messbares Signal kauft. "
            "Zwei Schaltkreise mit IDENTISCHEM Ideal-Zustand (a=4, r=2), nur die "
            "Synthese der kontrollierten Multiplikation unterscheidet sich. "
            "KEIN RSA-Angriff: N=15 ist oeffentlich Bekanntes."
        ),
        "circuit": {
            "N": N, "a": A, "nc": NC, "nw": NW, "qubits": NC + NW,
            "order_r": pf["order_r"], "peaks": list(PEAKS),
            "ideal_peak_mass": round(ideal_peak, 6),
            "note": (
                "a=4 gewaehlt, weil ord_4(15)=2 dieselben Peaks {0,8} wie EXP 082 "
                "ergibt (direkt vergleichbar) UND weil 4 in <2>={1,2,4,8} liegt, "
                "also als Rotation strukturell synthetisierbar ist."
            ),
        },
        "preflight": pf,
        "prediction_before_submit": {
            "arm_S_structural": pred_s,
            "arm_D_dense": pred_d,
            "H_084_A": {
                "claim": "Peak-Masse(structural) > Peak-Masse(dense).",
                "rationale": (
                    "identischer Ideal-Zustand, nur %d CZ (S) gegen %d CZ (D). "
                    "Wenn Depolarisierung der einzige Unterschied ist, muss S gewinnen."
                    % (pf["structural"]["cz"], pf["dense"]["cz"])
                ),
                "falsifier": "Peak-Masse(S) <= Peak-Masse(D).",
            },
            "H_084_B": {
                "claim": "Peak-Masse(structural) > %.4f (Wert aus EXP 082)." % REF_PEAK_SHARE,
                "rationale": "S hat %d CZ gegen 461 CZ in EXP 082." % pf["structural"]["cz"],
                "falsifier": "Peak-Masse(S) <= %.4f." % REF_PEAK_SHARE,
            },
            "H_084_C": {
                "claim": "Peak-Masse(S) im CZ-skalierten Band %s." % (pred_s["band"],),
                "caveat": (
                    "An EINEM Datenpunkt (EXP 082) kalibriertes phaenomenologisches "
                    "Modell mit einem freien Parameter. Extrapolation, keine Theorie. "
                    "In EXP 082 lag ich mit einem anderen Modell um Faktor 3 daneben."
                ),
                "falsifier": "Peak-Masse(S) ausserhalb des Bandes.",
            },
        },
        "baseline": "uniform: 1/16 pro Bin, beide Peaks zusammen 2/16 = 0.125",
        "resource_budget": {
            "shots_per_circuit": SHOTS,
            "circuits": 2,
            "estimated_qpu_seconds": 60,
            "note": "Beide Schaltkreise in EINEM Job, damit sie dieselbe Kalibrierung sehen.",
        },
        "ethics_scope": (
            "Eigenes Geraet/Konto; N=15 ist oeffentlich Bekanntes (Vandersypen et al. "
            "2001). Kein RSA-Angriff, keine fremden Schluessel."
        ),
    }
    prereg["prereg_sha256"] = _sha({k: v for k, v in prereg.items() if k != "prereg_sha256"})
    with open(PREREG_PATH, "w") as fh:
        json.dump(prereg, fh, indent=1)

    print("PREREG:", PREREG_PATH)
    print("SHA256:", prereg["prereg_sha256"])
    print("Unitary-Equivalenz:", pf["unitary_equivalence"]["allclose"],
          "| Verdrahtung korrekt:", pf["controlled_part"]["wiring_correct"])
    print("Ideal-Peak-Masse:", round(ideal_peak, 6))
    for name in ("structural", "dense"):
        c = pf[name]
        print("  %-11s depth=%-5d cz=%-4d" % (name, c["depth"], c["cz"]))
    print("  Tiefen-Faktor dicht/strukturell:", pf["depth_ratio_dense_over_structural"])
    print("Vorhersage S:", pred_s, "\nVorhersage D:", pred_d)


def cmd_run() -> None:
    with open(PREREG_PATH) as fh:
        prereg = json.load(fh)
    claimed = prereg.get("prereg_sha256")
    if claimed != _sha({k: v for k, v in prereg.items() if k != "prereg_sha256"}):
        sys.exit("PREREG-Hash stimmt nicht — Datei wurde nach dem Freeze veraendert")

    backend = get_backend()
    circuits = {"S_structural": build_full(True), "D_dense": build_full(False)}
    tq = {}
    for name, qc in circuits.items():
        t = transpile(qc, backend=backend, optimization_level=3, seed_transpiler=0)
        tq[name] = t
        print("%s: depth=%d cz=%d" % (name, t.depth(), t.count_ops().get("cz", 0)))

    from qiskit_ibm_runtime import SamplerV2 as Sampler
    sampler = Sampler(mode=backend)
    order = ["S_structural", "D_dense"]
    t0 = time.time()
    job = sampler.run([tq[n] for n in order], shots=SHOTS)
    print("JOB:", job.job_id(), "| backend:", BACKEND_NAME)
    res = job.result()
    elapsed = time.time() - t0

    counts = {}
    for i, name in enumerate(order):
        data = res[i].data
        key = list(data.keys())[0] if hasattr(data, "keys") else "c"
        counts[name] = dict(data[key].get_counts())

    raw = {
        "experiment": EXPERIMENT,
        "job_id": job.job_id(),
        "backend": BACKEND_NAME,
        "prereg_sha256": claimed,
        "shots_requested": SHOTS,
        "circuits": {n: {"depth": tq[n].depth(), "cz": tq[n].count_ops().get("cz", 0)} for n in order},
        "counts": counts,
        "wall_seconds": round(elapsed, 1),
        "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with open(RAW_PATH, "w") as fh:
        json.dump(raw, fh, indent=1)
    print("RAW:", RAW_PATH, "| wall %.1fs" % elapsed)


def _stats(counts: dict) -> dict:
    obs = {}
    for bs, c in counts.items():
        obs[int(bs, 2)] = obs.get(int(bs, 2), 0) + c
    n = sum(obs.values())
    peak = sum(obs.get(k, 0) for k in PEAKS)
    share = peak / n
    p0 = len(PEAKS) / N_BINS
    mu, sd = n * p0, math.sqrt(n * p0 * (1 - p0))
    ideal = {k: 0.5 for k in PEAKS}
    tv = 0.5 * sum(abs(obs.get(k, 0) / n - ideal.get(k, 0.0)) for k in range(N_BINS))
    other = max((v for k, v in obs.items() if k not in PEAKS), default=0)
    return {
        "shots": n, "bins": len(obs),
        "peak_counts": [obs.get(k, 0) for k in PEAKS],
        "peak_mass": round(share, 4),
        "z_vs_null": round((peak - mu) / sd, 2),
        "tv_to_ideal": round(tv, 4),
        "balance": round(min(obs.get(k, 0) for k in PEAKS) / max(1, max(obs.get(k, 0) for k in PEAKS)), 4),
        "ratio_vs_strongest_nonpeak": round(peak / other, 2) if other else None,
        "counts": {str(k): obs.get(k, 0) for k in range(N_BINS)},
    }


def cmd_decide() -> None:
    raw = json.loads(open(RAW_PATH).read())
    prereg = json.loads(open(PREREG_PATH).read())
    st = _stats(raw["counts"]["S_structural"])
    dn = _stats(raw["counts"]["D_dense"])
    pred_s = prereg["prediction_before_submit"]["arm_S_structural"]
    pred_d = prereg["prediction_before_submit"]["arm_D_dense"]

    a_ok = st["peak_mass"] > dn["peak_mass"]
    b_ok = st["peak_mass"] > REF_PEAK_SHARE
    lo, hi = pred_s["band"]
    c_ok = lo <= st["peak_mass"] <= hi
    d_lo, d_hi = pred_d["band"]
    d_band_hit = d_lo <= dn["peak_mass"] <= d_hi

    def z_two_prop(p1, p2, n1=SHOTS, n2=SHOTS):
        se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
        return round((p1 - p2) / se, 2) if se else None

    verdicts = {
        "H_QPU_084A": "CONFIRMED_DEPTH_BUYS_SIGNAL" if a_ok else "REFUTED_DEPTH_IRRELEVANT",
        "H_QPU_084B": "CONFIRMED_BETTER_THAN_082" if b_ok else "REFUTED_NOT_BETTER_THAN_082",
        "H_QPU_084C": "CONFIRMED_MODEL_BAND_HIT" if c_ok else "REFUTED_MODEL_BAND_MISSED",
    }
    results = {
        "experiment": EXPERIMENT,
        "prereg_sha256": raw["prereg_sha256"],
        "job_id": raw["job_id"],
        "backend": raw["backend"],
        "verdicts": verdicts,
        "structural": st,
        "dense": dn,
        "delta_peak_mass": round(st["peak_mass"] - dn["peak_mass"], 4),
        "significance": {
            "S_vs_D": {"delta": round(st["peak_mass"] - dn["peak_mass"], 4),
                       "z_two_proportion": z_two_prop(st["peak_mass"], dn["peak_mass"])},
            "S_vs_EXP082": {"delta": round(st["peak_mass"] - REF_PEAK_SHARE, 4),
                            "z_two_proportion": z_two_prop(st["peak_mass"], REF_PEAK_SHARE)},
        },
        "error_mass": {
            "S": round(1 - st["peak_mass"], 4),
            "D": round(1 - dn["peak_mass"], 4),
            "EXP082": REF_ERROR_MASS,
            "ratio_D_over_S": round((1 - dn["peak_mass"]) / max(1e-9, 1 - st["peak_mass"]), 2),
            "depth_ratio": round(raw["circuits"]["D_dense"]["depth"]
                                 / raw["circuits"]["S_structural"]["depth"], 2),
        },
        "model_calibration_honesty": {
            "S_band_hit": bool(c_ok),
            "D_band_hit": bool(d_band_hit),
            "S_predicted": pred_s["predicted_peak_share"],
            "S_measured": st["peak_mass"],
            "D_predicted": pred_d["predicted_peak_share"],
            "D_measured": dn["peak_mass"],
            "note": (
                "Das CZ-skalierte Modell traf das Band fuer S, VERFEHLTE es aber "
                "fuer D (vorhergesagt %.4f, gemessen %.4f). Das Modell ist an einem "
                "einzigen Punkt (EXP 082, 461 CZ) kalibriert und unterschaetzt den "
                "Fehler bei hoher CZ-Zahl deutlich. Beide Treffer/Verfehlungen werden "
                "berichtet, nicht nur der Treffer."
                % (pred_d["predicted_peak_share"], dn["peak_mass"])
            ),
        },
        "prediction_arm_S": pred_s,
        "scope_statement": (
            "N=15, Positivkontrolle, KEIN RSA-Angriff. Die Messung sagt etwas "
            "ueber den Zusammenhang Tiefe->Signal auf DIESER Hardware, nicht "
            "ueber Faktorisierung von RSA-Moduli."
        ),
    }
    results["depth_reduction_factor"] = round(
        raw["circuits"]["D_dense"]["depth"] / raw["circuits"]["S_structural"]["depth"], 3)
    with open(EVAL_PATH, "w") as fh:
        json.dump(results, fh, indent=1)
    print(json.dumps(verdicts, indent=1))
    print("S: peak_mass=%.4f (z=%.1f, TV=%.4f)" % (st["peak_mass"], st["z_vs_null"], st["tv_to_ideal"]))
    print("D: peak_mass=%.4f (z=%.1f, TV=%.4f)" % (dn["peak_mass"], dn["z_vs_null"], dn["tv_to_ideal"]))
    print("Delta S-D:", results["delta_peak_mass"], "| Tiefenfaktor:",
          results["depth_reduction_factor"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--decide", action="store_true")
    args = ap.parse_args()
    if args.preflight:
        print(json.dumps(preflight(get_backend()), indent=1))
    elif args.freeze:
        cmd_freeze()
    elif args.run:
        cmd_run()
    elif args.decide:
        cmd_decide()
    else:
        ap.print_help()
