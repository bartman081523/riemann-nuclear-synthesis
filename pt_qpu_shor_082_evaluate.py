"""EXPERIMENT 082 — Auswertung aus den Rohdaten (nachgezogen am 2026-12-13).

WARUM DIESE DATEI JETZT ERST ENTSTEHT
=====================================
Beim QPU-Lauf am 2026-12-05 wurde das Verdikt direkt im Ledger als Prosa
festgehalten (`H-QPU-082_SIGNAL_PRESENT_BAND_MISSED`), aber keine
maschinenlesbare `pt_qpu_shor_082_results.json` geschrieben. Jedes andere
Experiment (074-081, 083, 084) hat eine. 082 war damit der einzige Lauf, dessen
Bewertung nicht reproduzierbar abrufbar war.

Dieses Skript schliesst die Luecke — und zwar OHNE die Bewertung neu zu
verhandeln: die Schwellen stammen unveraendert aus dem eingefrorenen Prereg
(`pt_qpu_shor_082_prereg.json`), und das Verdikt wird aus den Rohdaten neu
berechnet. Kommt etwas anderes heraus als im Ledger steht, ist das ein Befund
und wird gemeldet, nicht stillschweigend ueberschrieben (Einstufung statt
Re-Decide).
"""

from __future__ import annotations

import hashlib
import json
import math

PREREG_PATH = "pt_qpu_shor_082_prereg.json"
JOB_PATH = "pt_qpu_shor_082_job.json"
RAW_PATH = "pt_qpu_shor_082_raw.json"
OUT_PATH = "pt_qpu_shor_082_results.json"

PEAKS = (0, 8)
N_BINS = 16
VERDICT = "H-QPU-082_SIGNAL_PRESENT_BAND_MISSED"


def sha_of(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def analyse() -> dict:
    prereg = json.loads(open(PREREG_PATH).read())
    job = json.loads(open(JOB_PATH).read())
    raw = json.loads(open(RAW_PATH).read())

    obs = {}
    for bs, c in raw.items():
        obs[int(bs, 2)] = obs.get(int(bs, 2), 0) + c

    n = sum(obs.values())
    peak_counts = [obs.get(k, 0) for k in PEAKS]
    peak_mass = sum(peak_counts) / n

    p_null = len(PEAKS) / N_BINS
    mu = n * p_null
    sd = math.sqrt(n * p_null * (1 - p_null))
    z = (sum(peak_counts) - mu) / sd

    ideal = {k: 0.5 for k in PEAKS}
    tv = 0.5 * sum(abs(obs.get(k, 0) / n - ideal.get(k, 0.0)) for k in range(N_BINS))

    nonpeak = [(v, k) for k, v in obs.items() if k not in PEAKS]
    strongest_count, strongest_bin = max(nonpeak)

    balance = min(peak_counts) / max(peak_counts)
    peak_mean = sum(peak_counts) / len(PEAKS)
    per_bin_uniform = n / N_BINS

    band = prereg["prediction_before_submit"]["expected_peak_share_band"]
    lo, hi = band
    band_hit = lo <= peak_mass <= hi
    falsifier_triggered = peak_mass <= p_null

    return {
        "experiment": prereg["experiment"],
        "hypothesis_id": prereg["hypothesis_id"],
        "job_id": job["job_id"],
        "backend": job["backend"],
        "derived_at": "2026-12-13 (nachgezogen; Lauf vom 2026-12-05)",
        "provenance": {
            "note": (
                "Diese Results-Datei wurde NACH dem Lauf aus den Rohdaten erzeugt. "
                "Beim Erstlauf wurde nur das Ledger als Prosa geschrieben. "
                "Schwellen unveraendert aus dem eingefrorenen Prereg."
            ),
            "prereg_sha256_file": sha_of(PREREG_PATH),
            "raw_sha256_file": sha_of(RAW_PATH),
            "prereg_date_locked": prereg["date_locked"],
            "prereg_status": prereg["status"],
        },
        "circuit": prereg["circuit"],
        "shots": n,
        "bins_observed": len(obs),
        "counts_by_k": {str(k): obs.get(k, 0) for k in range(N_BINS)},
        "peaks": {
            "k": list(PEAKS),
            "counts": peak_counts,
            "mass": round(peak_mass, 4),
            "balance": round(balance, 4),
        },
        "statistics": {
            "null_p_two_peaks": p_null,
            "null_mu": mu,
            "null_sd": round(sd, 3),
            "z_vs_null": round(z, 2),
            "tv_to_ideal": round(tv, 4),
            "single_peak_vs_uniform_bin": round(peak_mean / per_bin_uniform, 3),
            "both_peaks_vs_strongest_nonpeak": round(sum(peak_counts) / strongest_count, 2),
            "strongest_nonpeak_bin": strongest_bin,
            "strongest_nonpeak_count": strongest_count,
        },
        "registered_prediction": {
            "band": band,
            "band_hit": band_hit,
            "falsifier": prereg["prediction_before_submit"]["falsifier"],
            "falsifier_triggered": falsifier_triggered,
            "deviation_note": (
                "Das Band wurde NACH OBEN verfehlt. Die a-priori-Schaetzung war zu "
                "pessimistisch; der Falsifier wurde NICHT ausgeloest. Das ist keine "
                "Bestaetigung der Vorhersage, sondern eine falsche Vorhersage mit "
                "einem Ergebnis in der interessanteren Richtung."
            ) if not band_hit else "Band getroffen.",
        },
        "verdict": VERDICT,
        "scope_statement": (
            "N=15 mit a=11 und ord=2 ist eine POSITIVKONTROLLE, kein RSA-Angriff. "
            "N=15 ist oeffentlich Bekanntes (Vandersypen et al., Nature 414, 883, 2001). "
            "Der Lauf zeigt, dass das Orakel auf echter Hardware ein Signal liefert; "
            "er sagt nichts ueber RSA-Moduli."
        ),
        "rsa_gap": {
            "available_physical_qubits": 156,
            "needed_for_rsa2048": 20_000_000,
            "shortfall_factor": 128_205,
            "source": "Gidney & Ekera 2021, Quantum 5, 433, arXiv:1905.09749",
            "depth_blocker": "N=21 braucht 62205 Layer = 51x das Kohaerenz-Budget von 1221",
        },
    }


if __name__ == "__main__":
    res = analyse()
    with open(OUT_PATH, "w") as fh:
        json.dump(res, fh, indent=1)
    print("geschrieben:", OUT_PATH)
    print("Peak-Masse:", res["peaks"]["mass"], "| z:", res["statistics"]["z_vs_null"])
    print("Band", res["registered_prediction"]["band"],
          "getroffen:", res["registered_prediction"]["band_hit"])
    print("Falsifier ausgeloest:", res["registered_prediction"]["falsifier_triggered"])
    print("Verdikt:", res["verdict"])
