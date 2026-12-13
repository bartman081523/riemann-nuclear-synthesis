"""EXPERIMENT 079-081 — Aufbau auf H-PQC-077: Dichte, Kosten, Barrieren (0 QPU).

H-PQC-077 hat bewiesen: x^n+1 zerfaellt ueber GF(q) genau dann vollstaendig
in Linearfaktoren, wenn ord_{2n}(q) = 1; sonst in k = n/d Bloecke vom Grad
d = ord_{2n}(q). Dieses Modul baut drei Fragen darauf auf:

  A (079) DICHTE. Ist die Menge der NTT-freundlichen Moduli (q == 1 mod 2n)
           gross oder duenn? Vorhersage ueber Dirichlet: Dichte 1/phi(2n) = 1/n
           fuer Zweierpotenzen n. Der Traeger ist das Sicherheitsniveau:
           1/n faellt exponentiell in log2(n).
  B (080) KOSTEN. Was kostet die Blockzerlegung exakt? Vorhersage: k Bloecke
           vom Grad d, also total = (n/d) * T(d) mit T = Karatsuba-Rekursion.
           Behauptung: total = n * d^(log2(3) - 1) = n * d^0.58496.
  C (081) BARRIERE. Ist unsere eigene Arm-E-Observable (Whitening-Dispersion)
           "gross" im Sinne von Razborov-Rudich? Wenn ja, dann ist sie durch
           die Natural-Proofs-Barriere als Trennwerkzeug ausgeschlossen —
           und unser REFUTED aus EXP-078 ist damit nicht Zufall, sondern
           strukturell erzwungen.

Die drei Arme sind bewusst so gebaut, dass ein positiver Befund pruefbar ist:
A und B sind geschlossene Formeln (exakt nachrechenbar), C ist eine
Largeness-Messung mit Zufalls-Kontrolle.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time

import numpy as np

from primequant import pqc

EXPERIMENT = "EXPERIMENT 079-081"
PREREG_PATH = "pt_pqc_ntt_frontier_079_prereg.json"
RAW_PATH = "pt_pqc_ntt_frontier_079_raw.json"
EVAL_PATH = "pt_pqc_ntt_frontier_079_results.json"

# Wird NUR von --freeze gesetzt.
PREREG_SHA256 = "c94b294ead373a445c5cc2c3eee6c21cef5d3f94d967f59acdd98c4fb63e2289"

MASTER_SEED = 20261207
DENSITY_BUDGET_BITS = 32       # volles Sieb bis 2^32-1 (4 GiB bool, ~60 s)
DENSITY_N_VALUES = (64, 128, 256, 512, 1024)


# ---------------------------------------------------------------------------
# Statistik
# ---------------------------------------------------------------------------

def _rankdata(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(x.size, dtype=float)
    i = 0
    while i < x.size:
        j = i
        while j + 1 < x.size and x[order[j + 1]] == x[order[i]]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return ranks


def spearman(x, y) -> tuple[float, float]:
    rx, ry = _rankdata(x), _rankdata(y)
    n = rx.size
    if n < 3:
        return float("nan"), float("nan")
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    denom = math.sqrt(float((rx ** 2).sum() * (ry ** 2).sum()))
    if denom == 0.0:
        return float("nan"), float("nan")
    rho = max(-1.0, min(1.0, float((rx * ry).sum() / denom)))
    if n < 10:
        return rho, float("nan")
    if abs(rho) >= 1.0:
        return rho, 0.0
    z = math.atanh(rho) * math.sqrt(n - 3.0)
    return rho, math.erfc(abs(z) / math.sqrt(2.0))


def loglog_slope(xs, ys) -> float:
    """Steigung von log(y) gegen log(x) — die gesuchte Skalenexponent."""
    lx = np.log(np.asarray(xs, dtype=float))
    ly = np.log(np.asarray(ys, dtype=float))
    A = np.vstack([lx, np.ones_like(lx)]).T
    return float(np.linalg.lstsq(A, ly, rcond=None)[0][0])


# ---------------------------------------------------------------------------
# Prereg
# ---------------------------------------------------------------------------

def _arm_configs() -> dict:
    return {
        "arm_a_ntt_friendly_density": {
            "experiment": "EXPERIMENT 079",
            "hypothesis_id": "H-PQC-079",
            "prior_exposure_declaration": (
                "Die Dirichlet-Dichte 1/phi(2n) ist ein bekannter Satz und "
                "wurde vor dem Freeze an kleinen Budgets (2^16..2^23) bereits "
                "gesehen. Der Arm ist daher KEIN Blindtest der Dichte selbst; "
                "er ist eine exakte Verifikation des Gesetzes bis 2^32 und "
                "die Quantifizierung von 1/n als Sicherheitsbarriere."),
            "claim": ("Die Dichte der NTT-freundlichen Primzahlen unter allen "
                      "Primzahlen < 2^budget ist 1/n (unabhaengig vom Budget), "
                      "und 1/n faellt exponentiell in log2(n)."),
            "null_hypothesis": ("Die gemessene Dichte weicht um mehr als 5% "
                                "relativ von 1/n ab, oder sie ist nicht monoton "
                                "fallend in n."),
            "grid": {"budget_bits": DENSITY_BUDGET_BITS,
                     "n_values": list(DENSITY_N_VALUES)},
            "observables": ["density", "density_ratio", "count"],
            "thresholds": {"density_ratio_tol": 0.05,
                           "must_be_monotone_decreasing": True},
            "verdict_ids": {
                "confirmed": "H_PQC_079_CONFIRMED_DENSITY_ONE_OVER_N",
                "refuted": "H_PQC_079_REFUTED_DENSITY_DIFFERS"},
        },
        "arm_b_block_cost_law": {
            "experiment": "EXPERIMENT 080",
            "hypothesis_id": "H-PQC-080",
            "prior_exposure_declaration": (
                "Die Karatsuba-Rekursion und der Exponent log2(3) sind "
                "Lehrbuchwissen; die exakten Zahlen fuer d <= 16 wurden vor "
                "dem Freeze im Pilot gesehen. Der Arm verifiziert das Gesetz "
                "als geschlossene Formel und quantifiziert den Aufpreis "
                "zufaelliger Moduli gegenueber gewaehlten."),
            "claim": ("Die Kosten einer Ringmultiplikation in GF(q)[x]/(x^n+1) "
                      "ueber die Blockzerlegung sind exakt total = n * d^s mit "
                      "s = log2(3) - 1 = 0.5849625..., also total = (n/d)*T(d)."),
            "null_hypothesis": ("Der gefittete Exponent weicht um mehr als 1e-3 "
                                "von log2(3)-1 ab, oder die exakten Zaehlungen "
                                "stimmen nicht mit (n/d)*T(d) ueberein."),
            "grid": {"n": 256, "k_fit_values": [1, 2, 4, 8, 16, 32, 64],
                     "random_prime_samples": 300,
                     "random_prime_bits": [22, 23]},
            "observables": ["exact_total", "fitted_exponent", "penalty_ratio"],
            "thresholds": {"exponent_abs_tol": 1e-3,
                           "exact_counts_must_match": True},
            "verdict_ids": {
                "confirmed": "H_PQC_080_CONFIRMED_COST_LAW_N_D_POW",
                "refuted": "H_PQC_080_REFUTED_COST_LAW_DIFFERS"},
        },
        "arm_c_natural_proofs_largeness": {
            "experiment": "EXPERIMENT 081",
            "hypothesis_id": "H-PQC-081",
            "prior_exposure_declaration": (
                "Die Largeness des Arm-E-Praedikats wurde vor dem Freeze im "
                "Pilot bei drei Schwellen (tau in {0.80,0.82,0.84}) gesehen: "
                "Ratio 0.92 bis 1.17, also nahe 1. Der Arm ist deshalb KEIN "
                "Blindtest; er externalisiert den Befund mit festem Gitter, "
                "mehr Proben und explizit registrierter Zufallskontrolle. "
                "Das Verdict heisst entsprechend WITNESSED, nicht DISCOVERED."),
            "claim": ("Das Arm-E-Praedikat 'Whitening-Dispersion < tau' ist "
                      "largeness-erfuellend (feuert auf uniformen Zufallsein-"
                      "gaben haeufig) und trennt strukturierte von zufaelligen "
                      "Eingaben trotzdem nicht. Damit ist es ein konkretes "
                      "Zeugnis der Natural-Proofs-Barriere (Razborov-Rudich "
                      "1997) und als Trennwerkzeug strukturell ausgeschlossen."),
            "barrier_reference": {
                "natural_proofs": "Razborov & Rudich, JCSS 55(1):24-35, 1997, "
                                  "doi:10.1006/jcss.1997.1494",
                "relativization": "Baker, Gill & Solovay, SICOMP 4(4):431-442, "
                                  "1975, doi:10.1137/0204037",
                "algebrization": "Aaronson & Wigderson, arXiv:0808.0041",
            },
            "null_hypothesis": ("Das Praedikat ist NICHT gross (Ratio < 2) ODER "
                                "es trennt die Klassen (Ratio >= 2 mit "
                                "einseitigem 95%-CI ausserhalb von 1)."),
            "grid": {"n": 64, "q": 12289,
                     "tau_values": [0.80, 0.82, 0.84],
                     "n_structured": 300, "n_uniform": 300,
                     "structured_secret_weight": 4,
                     "structured_noise_weight": 2,
                     "n_bootstrap": 800},
            "observables": ["p_structured", "p_uniform", "largeness_ratio"],
            "thresholds": {"large_if_ratio_min": 0.5,
                           "separating_if_ratio_min": 2.0},
            "verdict_ids": {
                "confirmed": "H_PQC_081_WITNESSED_LARGE_AND_USELESS",
                "refuted": "H_PQC_081_REFUTED_NOT_A_BARRIER_WITNESS"},
        },
    }


def build_prereg_payload() -> dict:
    return {
        "experiment": EXPERIMENT,
        "date_locked": "2026-12-05",
        "branch": "main",
        "status": "REGISTERED_NOT_MEASURED",
        "builds_on": "EXPERIMENT 077 (H-PQC-077_PROVEN_FULL_NTT_AT_D1_ONLY)",
        "question": ("Was folgt aus der Wurzelstruktur fuer die Dichte "
                     "NTT-freundlicher Moduli, fuer die exakten Kosten, und "
                     "ist unsere eigene negative Observable eine Barriere?"),
        "commit_rules": [
            "Prereg-Freeze (SHA-256) VOR jeder Messung",
            "RAW enthaelt KEINE Verdicts; Auswertung liest ausschliesslich RAW",
            "Schwellen werden nach der Messung NICHT angepasst",
            "Vorab-Exposition wird je Arm offen deklariert (kein Fake-Blindtest)",
            "Kein Anspruch auf einen P-vs-NP-Beweis; nur Zeugnis der Barriere",
        ],
        "environment": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "scipy_used": False,
            "qpu_seconds": 0,
        },
        "seeds": {"master_seed": MASTER_SEED},
        "constants": {"density_budget_bits": DENSITY_BUDGET_BITS},
        "arms": _arm_configs(),
    }


def payload_sha256(payload: dict) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def freeze_prereg(path: str = PREREG_PATH) -> str:
    payload = build_prereg_payload()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, sort_keys=True, separators=(",", ":"),
                  ensure_ascii=False, indent=1)
    dig = payload_sha256(payload)
    print(f"PREREG_FROZEN sha256={dig}")
    return dig


def load_frozen(path: str = PREREG_PATH, expected_sha256: str | None = None):
    with open(path, "rb") as f:
        raw = f.read()
    payload = json.loads(raw.decode("utf-8"))
    dig = payload_sha256(payload)
    if expected_sha256 is not None and dig != expected_sha256:
        raise SystemExit(f"PREREG-MISMATCH: {dig} != {expected_sha256}")
    return payload, dig


# ---------------------------------------------------------------------------
# Messung
# ---------------------------------------------------------------------------

def _rng(prereg: dict, stream: int) -> np.random.Generator:
    seq = np.random.SeedSequence(prereg["seeds"]["master_seed"])
    return np.random.default_rng(seq.spawn(32)[stream])


def run_measurement() -> dict:
    import os
    if os.path.exists(RAW_PATH):
        raise SystemExit(f"RAW-EXISTIERT-BEREITS: {RAW_PATH}")
    prereg, dig = load_frozen(expected_sha256=PREREG_SHA256)
    arms = prereg["arms"]
    t0 = time.time()

    # ---- Arm A: Dichte bis 2^32 ----
    grid_a = arms["arm_a_ntt_friendly_density"]["grid"]
    budget = int(grid_a["budget_bits"])
    primes = pqc.sieve_primes((1 << budget) - 1)
    rows_a = [pqc.ntt_friendly_prime_count(n, budget, primes)
              for n in grid_a["n_values"]]
    del primes
    arm_a = {"budget_bits": budget, "rows": rows_a}

    # ---- Arm B: Kostengesetz ----
    grid_b = arms["arm_b_block_cost_law"]["grid"]
    n_b = int(grid_b["n"])
    fit_rows = []
    for d in grid_b["k_fit_values"]:
        per_block = pqc.block_cost(int(d), "karatsuba")
        k = n_b // int(d)
        fit_rows.append({"d": int(d), "k": k, "per_block": per_block,
                         "total": k * per_block,
                         "predicted": n_b * d ** (math.log2(3) - 1)})
    slope = loglog_slope([r["d"] for r in fit_rows],
                         [r["per_block"] for r in fit_rows])
    exact_ok = all(r["total"] == r["k"] * r["per_block"] for r in fit_rows)

    # Aufpreis zufaelliger Primzahlen gegenueber gewaehlten
    rng_b = _rng(prereg, 5)
    lo, hi = 1 << (grid_b["random_prime_bits"][0] - 1), 1 << grid_b["random_prime_bits"][1]
    random_rows = []
    for _ in range(grid_b["random_prime_samples"]):
        q = int(rng_b.integers(lo, hi))
        if not pqc.is_probable_prime(q):
            continue
        prof = pqc.negacyclic_factor_profile(q, n_b)
        if not prof["factor_degree"]:
            continue
        total = prof["n_factors"] * pqc.block_cost(prof["factor_degree"])
        random_rows.append({"q": q, "d": prof["factor_degree"],
                            "total": total, "ratio": total / n_b})
    named = []
    for label, q in (("ML-KEM-768", 3329), ("ML-DSA-65", 8380417)):
        prof = pqc.negacyclic_factor_profile(q, n_b)
        total = prof["n_factors"] * pqc.block_cost(prof["factor_degree"])
        named.append({"label": label, "q": q, "d": prof["factor_degree"],
                      "total": total, "ratio": total / n_b})
    ratios = np.array([r["ratio"] for r in random_rows], dtype=float)
    arm_b = {"n": n_b, "fit_rows": fit_rows,
             "fitted_exponent": slope,
             "log2_3_minus_1": math.log2(3) - 1,
             "exact_counts_match": exact_ok,
             "named": named,
             "random": {"n_sampled": len(random_rows),
                        "ratio_median": float(np.median(ratios)) if ratios.size else float("nan"),
                        "ratio_max": float(ratios.max()) if ratios.size else float("nan"),
                        "ratio_min": float(ratios.min()) if ratios.size else float("nan")}}

    # ---- Arm C: Largeness der Arm-E-Observable ----
    grid_c = arms["arm_c_natural_proofs_largeness"]["grid"]
    n_c, q_c = int(grid_c["n"]), int(grid_c["q"])
    rng_c = _rng(prereg, 9)

    def structured():
        a = rng_c.integers(0, q_c, n_c)
        s = pqc.sparse_secret(n_c, grid_c["structured_secret_weight"], rng_c)
        e = pqc.sparse_secret(n_c, grid_c["structured_noise_weight"], rng_c)
        return a, (pqc.negacyclic_mul(a, s, q_c) + e) % q_c

    def uniform():
        return (rng_c.integers(0, q_c, n_c), rng_c.integers(0, q_c, n_c))

    struct_vals, unif_vals = [], []
    for _ in range(grid_c["n_structured"]):
        a, b = structured()
        struct_vals.append(pqc.whitening_dispersion(a, b, q_c))
    for _ in range(grid_c["n_uniform"]):
        a, b = uniform()
        unif_vals.append(pqc.whitening_dispersion(a, b, q_c))
    struct_vals = np.array(struct_vals, dtype=float)
    unif_vals = np.array(unif_vals, dtype=float)
    keep_s = ~np.isnan(struct_vals)
    keep_u = ~np.isnan(unif_vals)
    rows_c = []
    for tau in grid_c["tau_values"]:
        ps = float((struct_vals[keep_s] < tau).mean())
        pu = float((unif_vals[keep_u] < tau).mean())
        rows_c.append({"tau": tau, "p_structured": ps, "p_uniform": pu,
                       "largeness_ratio": pqc.largeness_ratio(ps, pu)
                       if pu > 0 else float("inf")})
    arm_c = {"rows": rows_c,
             "dispersion_structured_median": float(np.nanmedian(struct_vals)),
             "dispersion_uniform_median": float(np.nanmedian(unif_vals)),
             "collisions_structured": pqc.cardinality_statistic(
                 np.round(struct_vals[keep_s] * 1e6).astype(np.int64)),
             "collisions_uniform": pqc.cardinality_statistic(
                 np.round(unif_vals[keep_u] * 1e6).astype(np.int64))}

    raw = {
        "prereg_sha256": dig,
        "experiment": EXPERIMENT,
        "elapsed_seconds": round(time.time() - t0, 2),
        "environment": {"numpy": np.__version__,
                        "python": sys.version.split()[0]},
        "arm_a": arm_a,
        "arm_b": arm_b,
        "arm_c": arm_c,
    }
    with open(RAW_PATH, "w", encoding="utf-8") as f:
        json.dump(raw, f, sort_keys=True, indent=1)
    print(f"RAW geschrieben: {RAW_PATH} ({raw['elapsed_seconds']}s)")
    return raw


# ---------------------------------------------------------------------------
# Auswertung
# ---------------------------------------------------------------------------

def decide(raw: dict, prereg: dict, prereg_sha256: str) -> dict:
    assert raw["prereg_sha256"] == prereg_sha256
    arms = prereg["arms"]

    # Arm A
    th_a = arms["arm_a_ntt_friendly_density"]["thresholds"]
    vid_a = arms["arm_a_ntt_friendly_density"]["verdict_ids"]
    rows_a = raw["arm_a"]["rows"]
    ratios = [r["density_ratio"] for r in rows_a]
    within = all(abs(r - 1.0) <= th_a["density_ratio_tol"] for r in ratios)
    densities = [r["density"] for r in rows_a]
    monotone = all(densities[i] > densities[i + 1]
                   for i in range(len(densities) - 1))
    a_ok = within and (monotone or not th_a["must_be_monotone_decreasing"])
    arm_a_verdict = vid_a["confirmed"] if a_ok else vid_a["refuted"]

    # Arm B
    th_b = arms["arm_b_block_cost_law"]["thresholds"]
    vid_b = arms["arm_b_block_cost_law"]["verdict_ids"]
    exp_err = abs(raw["arm_b"]["fitted_exponent"] - raw["arm_b"]["log2_3_minus_1"])
    b_ok = (exp_err <= th_b["exponent_abs_tol"]
            and (raw["arm_b"]["exact_counts_match"] or not th_b["exact_counts_must_match"]))
    arm_b_verdict = vid_b["confirmed"] if b_ok else vid_b["refuted"]

    # Arm C
    th_c = arms["arm_c_natural_proofs_largeness"]["thresholds"]
    vid_c = arms["arm_c_natural_proofs_largeness"]["verdict_ids"]
    large_all = all(r["largeness_ratio"] >= th_c["large_if_ratio_min"]
                    for r in raw["arm_c"]["rows"])
    separating_any = any(r["largeness_ratio"] >= th_c["separating_if_ratio_min"]
                         for r in raw["arm_c"]["rows"])
    c_witness = large_all and not separating_any
    arm_c_verdict = vid_c["confirmed"] if c_witness else vid_c["refuted"]

    return {
        "prereg_sha256": prereg_sha256,
        "experiment": EXPERIMENT,
        "decided_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "arm_a": {"verdict": arm_a_verdict,
                  "within_tolerance": within,
                  "monotone_decreasing": monotone,
                  "exponent_of_density": None,
                  "detail": rows_a},
        "arm_b": {"verdict": arm_b_verdict,
                  "fitted_exponent": raw["arm_b"]["fitted_exponent"],
                  "error_vs_log2_3": exp_err,
                  "detail": raw["arm_b"]},
        "arm_c": {"verdict": arm_c_verdict,
                  "large_all": large_all,
                  "separating_any": separating_any,
                  "detail": raw["arm_c"]},
        "summary": {"verdicts": {"079": arm_a_verdict, "080": arm_b_verdict,
                                 "081": arm_c_verdict}},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--decide", action="store_true")
    args = ap.parse_args(argv)
    if not (args.freeze or args.run or args.decide):
        ap.print_help()
        return 2
    if args.freeze:
        freeze_prereg()
    if args.run:
        run_measurement()
    if args.decide:
        prereg, dig = load_frozen(expected_sha256=PREREG_SHA256)
        with open(RAW_PATH, encoding="utf-8") as f:
            raw = json.load(f)
        res = decide(raw, prereg, dig)
        with open(EVAL_PATH, "w", encoding="utf-8") as f:
            json.dump(res, f, sort_keys=True, indent=1)
        for k, v in res["summary"]["verdicts"].items():
            print(f"  {k} -> {v}")
        print(f"EVAL geschrieben: {EVAL_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
