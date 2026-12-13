"""EXPERIMENT 074-078 — RSA/PQC-Angriffsflaechen-Batterie (Prereg-Freeze + RAW + Auswertung, 0 QPU).

Frage des Auftrags: Laesst sich aus dem Methodenbestand dieses Repos
(Consecutive-Ratio-/Gap-Statistik, Fermat-Nachbarschaftsgeometrie,
zyklotomische/2-adische Wurzelstruktur, Whitening-Spektroskopie) ein
Angriff auf RSA bzw. auf PQC-Kandidaten bauen — und welche PQC-Designs
sind gegen genau diese Observablen *stabil*?

Aufbau nach der Repo-Konvention (vgl. pt_zqz_goe.py, pt_hshor1.py):

  --freeze   Prereg kanonisch schreiben + SHA-256-Pin (REGISTERED_NOT_MEASURED)
  --run      Messung; schreibt RAW ohne jedes Verdict-Feld
  --decide   Auswertung AUSSCHLIESSLICH gegen die gefrorenen Schwellen

Die fuenf Arme sind bewusst so gebaut, dass ein *Angriffs*-Erfolg die
starke Behauptung ist und der Null-Befund der billige Ausgang:

  A (074)  Gap-Statistik im Fermat-Fenster um sqrt(N) gegen eine
           groessenangepasste Kontrolle (gleiche Bitlaenge, zufaelliges
           Zentrum). Angriff waere: Delta_r != 0 mit >= 3 sigma.
  B (075)  Monotone Vorhersagbarkeit der Fermat-Kosten t aus
           Gap-Observablen. Angriff waere: |Spearman| >= 0.30, p < 0.01.
  C (076)  p-1-Glaettheit (P-1-Methode) aus Gap-Observablen, AUC >= 0.75
           mit Bootstrap-Untergrenze > 0.60.
  D (077)  Vollstaendige negazyklische NTT ueber 2n-te Einheitswurzeln
           fuer ML-KEM- (q=3329, n=256), ML-DSA- (q=8380417, n=256) und
           Toy-Parameter (q=12289, n=64). Das ist eine arithmetische
           Aussage: x^n+1 zerfaellt in GF(q) gdw. v2(q-1) >= log2(2n).
  E (078)  Whitening-Dispersion trennt duenn besetzte von dichten
           Ring-LWE-Secrets (n=64, q=12289), AUC >= 0.75.

Alle Schwellen, Gitter und Seeds stehen im Prereg und werden VOR der
ersten Messung per SHA-256 eingefroren. Der Runner importiert nur
``primequant`` (stdlib + numpy); Statistik (Rang-Korrelation, AUC,
Bootstrap) ist hier lokal implementiert, damit kein Bewertungspfad an
einer optionalen Abhaengigkeit haengt.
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

EXPERIMENT = "EXPERIMENT 074-078"
PREREG_PATH = "pt_pqc_rsa_attack_074_prereg.json"
RAW_PATH = "pt_pqc_rsa_attack_074_raw.json"
EVAL_PATH = "pt_pqc_rsa_attack_074_results.json"

# Wird NUR von --freeze gesetzt (danach hier eintragen und committen).
PREREG_SHA256 = "b35dbdc0b18332bc77da17904dc778feef875c27a84f441554d4ee98f5b37591"

MASTER_SEED = 20261205
GAP_BASE_LIMIT = 300_000


# ---------------------------------------------------------------------------
# Statistik (numpy-only, keine optionale Abhaengigkeit im Bewertungspfad)
# ---------------------------------------------------------------------------

def _rankdata(x: np.ndarray) -> np.ndarray:
    """Rang mit Mittelwert-Bindung (wie scipy.stats.rankdata 'average')."""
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
    """Spearman-Rho + zweiseitiger p-Wert (Normalapproximation, n >= 10)."""
    rx, ry = _rankdata(x), _rankdata(y)
    n = rx.size
    if n < 3:
        return float("nan"), float("nan")
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    denom = math.sqrt(float((rx ** 2).sum() * (ry ** 2).sum()))
    if denom == 0.0:
        return float("nan"), float("nan")
    rho = float((rx * ry).sum() / denom)
    rho = max(-1.0, min(1.0, rho))
    if n < 10:
        return rho, float("nan")
    # atanh(+-1) ist unendlich; bei perfekter Rangkorrelation ist p = 0.
    if abs(rho) >= 1.0:
        return rho, 0.0
    z = math.atanh(rho) * math.sqrt(n - 3.0)
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return rho, float(p)


def auc(score, label) -> float:
    """Mann-Whitney-AUC mit Bindungs-Mittelrang; nan bei degenerierter Klasse."""
    s = np.asarray(score, dtype=float)
    y = np.asarray(label, dtype=int)
    pos, neg = y == 1, y == 0
    n1, n0 = int(pos.sum()), int(neg.sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    ranks = _rankdata(s)
    return float((ranks[pos].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def bootstrap_ci(score, label, rng, n_boot: int = 800, level: float = 0.95):
    """Perzentil-Bootstrap der AUC (resampling der Indizes)."""
    s = np.asarray(score, dtype=float)
    y = np.asarray(label, dtype=int)
    idx = np.arange(s.size)
    vals = []
    for _ in range(n_boot):
        pick = rng.integers(0, s.size, s.size)
        if y[pick].sum() in (0, s.size):
            continue
        vals.append(auc(s[pick], y[pick]))
    if not vals:
        return float("nan"), float("nan")
    lo = float(np.percentile(vals, 100 * (1 - level) / 2))
    hi = float(np.percentile(vals, 100 * (1 + level) / 2))
    return lo, hi


# ---------------------------------------------------------------------------
# Prereg
# ---------------------------------------------------------------------------

def _arm_configs() -> dict:
    return {
        "arm_a_gap_vs_matched_control": {
            "experiment": "EXPERIMENT 074",
            "hypothesis_id": "H-PQC-074",
            "claim": ("Die Gap-Statistik (r-Statistik, mean_gap) in einem Fenster "
                      "um sqrt(N) traegt Information ueber die Fermat-Kosten, die "
                      "eine groessenangepasste Kontrolle nicht traegt."),
            "null_hypothesis": ("r_stat(sqrt(N)-Fenster) - r_stat(Kontrollfenster "
                                "gleicher Bitlaenge) = 0."),
            "grid": {"bits": [32, 40, 48], "n_semiprimes_per_bits": 40,
                     "window_halfwidth": 1200, "fermat_max_steps": 10_000_000},
            "observable": "delta_r = r_stat(sqrtN) - r_stat(matched_control)",
            "thresholds": {"abs_delta_min": 0.01, "separation_sigma_min": 3.0},
            "verdict_ids": {"confirmed": "H_PQC_074_CONFIRMED_ATTACK_SIGNAL",
                            "refuted": "H_PQC_074_REFUTED_NO_SIGNAL"},
        },
        "arm_b_fermat_cost_predictability": {
            "experiment": "EXPERIMENT 075",
            "hypothesis_id": "H-PQC-075",
            "claim": ("Die Fermat-Schrittzahl t ist aus Gap-Observablen in der "
                      "Nachbarschaft von sqrt(N) monoton vorhersagbar."),
            "null_hypothesis": "Spearman(|rho|) < 0.30 fuer alle drei Observablen.",
            "grid": {"bits": 40, "n_semiprimes": 200,
                     "window_halfwidth": 1500, "fermat_max_steps": 10_000_000},
            "observables": ["r_stat_sqrtN", "mean_gap_sqrtN", "r_stat_p"],
            "thresholds": {"abs_spearman_min": 0.30, "p_max": 0.01},
            "verdict_ids": {"confirmed": "H_PQC_075_CONFIRMED_PREDICTABLE",
                            "refuted": "H_PQC_075_REFUTED_NOT_PREDICTABLE"},
        },
        "arm_c_smoothness_discrimination": {
            "experiment": "EXPERIMENT 076",
            "hypothesis_id": "H-PQC-076",
            "claim": ("p-1-Glaettheit (Angriffsbedingung der P-1-Methode) ist aus "
                      "Gap-Observablen unterscheidbar."),
            "null_hypothesis": "AUC <= 0.75 (Untergrenze des 95%-CI <= 0.60).",
            "grid": {"bits": [32, 40], "n_primes": 150, "smoothness_bound": 4096,
                     "window_halfwidth": 600, "n_bootstrap": 800},
            "observable": "mean_gap im Fenster um p",
            "thresholds": {"auc_min": 0.75, "ci_lower_min": 0.60},
            "verdict_ids": {"confirmed": "H_PQC_076_CONFIRMED_DISCRIMINABLE",
                            "refuted": "H_PQC_076_REFUTED_NOT_DISCRIMINABLE",
                            "degenerate": "H_PQC_076_UNDETERMINED_DEGENERATE_CLASS"},
        },
        "arm_d_full_negacyclic_ntt": {
            "experiment": "EXPERIMENT 077",
            "hypothesis_id": "H-PQC-077",
            "prior_exposure_declaration": (
                "OFFEN DEKLARIERT: Das Zerlegungsprofil von x^n+1 fuer diese drei "
                "Parameter-Saetze wurde VOR dem Freeze an n=64 mit sympy "
                "factor_list geprueft (Toy-Satz: 64 lineare Faktoren) und die "
                "2-adische Bedingung v2(q-1) >= log2(2n) war vorher bekannt."
                "Dieser Arm ist daher KEIN Blindtest; er ist eine "
                "Re-Externalisierung bekannten Wissens mit exakter Zaehlung. "
                "Das Verdict wird trotzdem gegen die gefrorene Schwelle "
                "vergeben, und der Verdict-Name sagt 'PROVEN', nicht 'DISCOVERED'."),
            "claim": ("Kernaussage: eine vollstaendige negazyklische NTT ueber "
                      "2n-te Einheitswurzeln existiert genau dann, wenn "
                      "ord_{2n}(q) == 1; sonst zerfaellt x^n+1 nur in n/d "
                      "Komponenten vom Grad d."),
            "attack_relevance": (
                "Wo die Wurzelstruktur fehlt, ist die Koeffizientendarstellung "
                "nicht vollstaendig in die NTT-Basis waschbar — das ist die "
                "strukturelle Barriere, die den Whitening-Angriff aus Arm E "
                "traegt oder bricht."),
            "parameter_sets": [
                {"name": "ML-KEM-768", "q": 3329, "n": 256,
                 "expected_order_2n": 2},
                {"name": "ML-DSA-65", "q": 8380417, "n": 256,
                 "expected_order_2n": 1},
                {"name": "toy-negative-cyclic", "q": 12289, "n": 64,
                 "expected_order_2n": 1},
            ],
            "observable": "ord_{2n}(q), n // ord, root_count_xn_plus_1(q,n)",
            "thresholds": {
                "full_ntt_iff": "ord_{2n}(q) == 1",
                "factor_count_rule": "n_factors == n // ord_{2n}(q)",
                "expected_profile_must_match": True,
            },
            "verdict_ids": {
                "confirmed": "H_PQC_077_PROVEN_FULL_NTT_AT_D1_ONLY",
                "refuted": "H_PQC_077_REFUTED_PROFILE_CONTRADICTS_CLAIM"},
        },
        "arm_e_whitening_dispersion": {
            "experiment": "EXPERIMENT 078",
            "hypothesis_id": "H-PQC-078",
            "claim": ("Die Whitening-Dispersion trennt duenn besetzte von dichten "
                      "Ring-LWE-Secrets bei vollstaendiger NTT-Struktur."),
            "null_hypothesis": "AUC <= 0.75 fuer alle Test-Gewichte w.",
            "grid": {"n": 64, "q": 12289, "weights": [2, 8, 32],
                     "n_trials_per_class": 60, "dense_weight": 32,
                     "noise_weight": 2},
            "observable": "whitening_dispersion(a, b, q) mit b = a*s + e",
            "thresholds": {"auc_min": 0.75},
            "verdict_ids": {"confirmed": "H_PQC_078_CONFIRMED_SEPARABLE",
                            "refuted": "H_PQC_078_REFUTED_NOT_SEPARABLE"},
        },
        "arm_f_stability_ledger": {
            "experiment": "EXPERIMENT 078-META",
            "hypothesis_id": "H-PQC-078-META",
            "claim": ("Ein Angriffs-Observable ist gegen den Wechsel RSA -> PQC "
                      "genau dann stabil, wenn es eine arithmetische Invariante des "
                      "Traegers ist (Wurzelstruktur), nicht eine Verteilungseigenschaft "
                      "der Koeffizienten."),
            "decision_rule": ("Ein Arm, dessen Verdict CONFIRMED ist, gilt als "
                              "'stabil'; REFUTED gilt als 'nicht uebertragbar'. "
                              "Die Aussage ist metrisch, nicht statistisch."),
            "thresholds": {"requires_at_least_one_arithmetic_arm": True},
            "verdict_ids": {"confirmed": "H_PQC_078_META_STABILITY_CRITERION_HELD",
                            "refuted": "H_PQC_078_META_STABILITY_CRITERION_FAILED"},
        },
    }


def build_prereg_payload() -> dict:
    """Kanonischer Prereg (ohne sha256-Feld); Messwerte sind NICHT enthalten."""
    return {
        "experiment": EXPERIMENT,
        "date_locked": "2026-12-05",
        "branch": "main",
        "status": "REGISTERED_NOT_MEASURED",
        "question": ("Kann der Methodenbestand des Repos RSA oder PQC-Kandidaten "
                     "angreifen, und welche PQC-Designs sind gegen genau diese "
                     "Observablen stabil?"),
        "commit_rules": [
            "Prereg-Freeze (SHA-256) VOR jeder Messung",
            "RAW enthaelt KEINE Verdicts; Auswertung liest ausschliesslich RAW",
            "Schwellen werden nach der Messung NICHT angepasst (Einstufung statt Re-Decide)",
            "Der Null-Befund ist der billige Ausgang; ein Angriff muss die starke Behauptung erfuellen",
        ],
        "environment": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "scipy_used": False,
            "qpu_seconds": 0,
        },
        "seeds": {"master_seed": MASTER_SEED,
                  "derivation": "SeedSequence(master_seed).spawn(64) je Arm/Grid-Punkt"},
        "constants": {"gap_sieve_base_limit": GAP_BASE_LIMIT},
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
        raw_bytes = f.read()
    payload = json.loads(raw_bytes.decode("utf-8"))
    dig = payload_sha256(payload)
    if expected_sha256 is not None and dig != expected_sha256:
        raise SystemExit(
            f"PREREG-MISMATCH: {path} sha256 {dig} != {expected_sha256} "
            "- Freeze gebrochen, Abbruch.")
    return payload, dig


# ---------------------------------------------------------------------------
# Messung (RAW: keine Verdicts)
# ---------------------------------------------------------------------------

def _rng(prereg: dict, stream: int) -> np.random.Generator:
    seq = np.random.SeedSequence(prereg["seeds"]["master_seed"])
    children = seq.spawn(64)
    return np.random.default_rng(children[stream])


def _semiprime(bits: int, rng: np.random.Generator) -> tuple[int, int, int]:
    """Balanced semiprime mit EXAKT ``bits`` Bits (Erzeugung, nicht Bewertung)."""
    lo, hi = 1 << (bits // 2 - 1), 1 << (bits // 2)
    for _ in range(10_000):
        p = pqc.next_prime_after(int(rng.integers(lo, hi)))
        q = pqc.next_prime_after(int(rng.integers(lo, hi)))
        if p == q:
            continue
        N = p * q
        if N.bit_length() == bits:
            return N, p, q
    raise RuntimeError(f"kein {bits}-bit-Semiprime im Gitter gefunden")


def _window_rstat(center: int, halfwidth: int, base: np.ndarray) -> float:
    primes = pqc.primes_in_range(center - halfwidth, center + halfwidth, base)
    return pqc.gap_stats(pqc.prime_gaps(primes))["r_stat"]


def run_measurement() -> dict:
    import os
    if os.path.exists(RAW_PATH):
        raise SystemExit(
            f"RAW-EXISTIERT-BEREITS: {RAW_PATH} — kein stiller Re-Run "
            "(Raw-Commit-Disziplin). Loeschen ist ein expliziter Akt.")

    prereg, dig = load_frozen(expected_sha256=PREREG_SHA256)
    arms = prereg["arms"]
    base = pqc.sieve_primes(prereg["constants"]["gap_sieve_base_limit"])
    t0 = time.time()

    # ---- Arm A: sqrt(N)-Fenster vs. groessenangepasste Kontrolle ----
    cfg_a = arms["arm_a_gap_vs_matched_control"]["grid"]
    rows_a = []
    for k, bits in enumerate(cfg_a["bits"]):
        rng = _rng(prereg, 8 + k)
        deltas = []
        for _ in range(cfg_a["n_semiprimes_per_bits"]):
            N, p, q = _semiprime(bits, rng)
            s = math.isqrt(N)
            r_near = _window_rstat(s, cfg_a["window_halfwidth"], base)
            c = int(rng.integers(1 << (s.bit_length() - 1), 1 << s.bit_length()))
            r_ctrl = _window_rstat(c, cfg_a["window_halfwidth"], base)
            if math.isnan(r_near) or math.isnan(r_ctrl):
                continue
            deltas.append({"N_bits": int(N).bit_length(),
                           "r_sqrtN": r_near, "r_control": r_ctrl,
                           "delta_r": r_near - r_ctrl,
                           "fermat_t": pqc.fermat_iterations(
                               N, cfg_a["fermat_max_steps"])})
        d = np.array([x["delta_r"] for x in deltas], dtype=float)
        se = float(d.std(ddof=1) / math.sqrt(d.size)) if d.size > 1 else float("nan")
        rows_a.append({"bits": bits, "n": int(d.size),
                       "mean_delta_r": float(d.mean()) if d.size else float("nan"),
                       "sd_delta_r": float(d.std(ddof=1)) if d.size > 1 else float("nan"),
                       "se": se,
                       "separation_sigma": (abs(float(d.mean())) / se) if se and se > 0 else float("nan"),
                       "rows": deltas})

    # ---- Arm B: Vorhersagbarkeit der Fermat-Kosten ----
    cfg_b = arms["arm_b_fermat_cost_predictability"]["grid"]
    rng_b = _rng(prereg, 20)
    obs = {"r_stat_sqrtN": [], "mean_gap_sqrtN": [], "r_stat_p": []}
    costs = []
    for _ in range(cfg_b["n_semiprimes"]):
        N, p, q = _semiprime(cfg_b["bits"], rng_b)
        t = pqc.fermat_iterations(N, cfg_b["fermat_max_steps"])
        if t is None:
            continue
        s = math.isqrt(N)
        gs = pqc.gap_stats(pqc.prime_gaps(
            pqc.primes_in_range(s - cfg_b["window_halfwidth"],
                                s + cfg_b["window_halfwidth"], base)))
        gp = pqc.gap_stats(pqc.prime_gaps(
            pqc.primes_in_range(p - cfg_b["window_halfwidth"] // 2,
                                p + cfg_b["window_halfwidth"] // 2, base)))
        if math.isnan(gs["r_stat"]) or math.isnan(gp["r_stat"]):
            continue
        costs.append(t)
        obs["r_stat_sqrtN"].append(gs["r_stat"])
        obs["mean_gap_sqrtN"].append(gs["mean_gap"])
        obs["r_stat_p"].append(gp["r_stat"])
    rows_b = {}
    for name, values in obs.items():
        rho, pv = spearman(np.array(values, dtype=float),
                           np.array(costs, dtype=float))
        rows_b[name] = {"spearman": rho, "p_value": pv,
                        "abs_spearman": abs(rho) if not math.isnan(rho) else float("nan")}
    arm_b = {"n": len(costs),
             "fermat_t_median": float(np.median(costs)) if costs else float("nan"),
             "spearman": rows_b}

    # ---- Arm C: p-1-Glaettheit ----
    cfg_c = arms["arm_c_smoothness_discrimination"]["grid"]
    rows_c = []
    for k, bits in enumerate(cfg_c["bits"]):
        rng = _rng(prereg, 30 + k)
        scores, labels = [], []
        for _ in range(cfg_c["n_primes"]):
            p = pqc.next_prime_after(int(rng.integers(1 << (bits - 1), 1 << bits)))
            smooth = int(pqc.is_b_smooth(p - 1, cfg_c["smoothness_bound"]))
            st = pqc.gap_stats(pqc.prime_gaps(
                pqc.primes_in_range(p - cfg_c["window_halfwidth"],
                                    p + cfg_c["window_halfwidth"], base)))
            if math.isnan(st["mean_gap"]):
                continue
            scores.append(st["mean_gap"])
            labels.append(smooth)
        a = auc(scores, labels)
        lo, hi = bootstrap_ci(scores, labels, rng,
                              n_boot=cfg_c["n_bootstrap"])
        rows_c.append({"bits": bits, "n": len(scores),
                       "n_pos_smooth": int(sum(labels)),
                       "auc": a, "ci95_lower": lo, "ci95_upper": hi})

    # ---- Arm D: Zerlegungsprofil von x^n+1 / vollstaendige NTT ----
    rows_d = []
    for ps in arms["arm_d_full_negacyclic_ntt"]["parameter_sets"]:
        q, n = int(ps["q"]), int(ps["n"])
        prof = pqc.negacyclic_factor_profile(q, n)
        rows_d.append({"name": ps["name"], "q": q, "n": n,
                       "q_minus_1": q - 1,
                       "v2_q_minus_1": pqc.two_adic_valuation(q - 1),
                       "log2_2n": int(math.log2(2 * n)),
                       "expected_order_2n": ps["expected_order_2n"],
                       "order_mod_2n": prof["order_mod_2n"],
                       "factor_degree": prof["factor_degree"],
                       "n_factors": prof["n_factors"],
                       "roots_of_xn_plus_1": prof["linear_roots"],
                       "roots_required": n,
                       "admits_full_ntt": prof["admits_full_ntt"]})

    # ---- Arm E: Whitening-Dispersion ----
    cfg_e = arms["arm_e_whitening_dispersion"]["grid"]
    rng_e = _rng(prereg, 40)
    arm_e = {"full_ntt_available": pqc.admits_complete_negacyclic_ntt(
        cfg_e["q"], cfg_e["n"]), "rows": []}
    for w in cfg_e["weights"]:
        sparse_scores, dense_scores = [], []
        for _ in range(cfg_e["n_trials_per_class"]):
            a = rng_e.integers(0, cfg_e["q"], cfg_e["n"])
            e = pqc.sparse_secret(cfg_e["n"], cfg_e["noise_weight"], rng_e)
            s_sparse = pqc.sparse_secret(cfg_e["n"], w, rng_e)
            b = (pqc.negacyclic_mul(a, s_sparse, cfg_e["q"]) + e) % cfg_e["q"]
            sparse_scores.append(pqc.whitening_dispersion(a, b, cfg_e["q"]))
            s_dense = pqc.sparse_secret(cfg_e["n"], cfg_e["dense_weight"], rng_e)
            b2 = (pqc.negacyclic_mul(a, s_dense, cfg_e["q"]) + e) % cfg_e["q"]
            dense_scores.append(pqc.whitening_dispersion(a, b2, cfg_e["q"]))
        sc = np.array(sparse_scores + dense_scores, dtype=float)
        lab = np.r_[np.ones(len(sparse_scores)), np.zeros(len(dense_scores))]
        keep = ~np.isnan(sc)
        a_ = auc(sc[keep], lab[keep])
        arm_e["rows"].append({
            "sparse_weight": w, "n": int(keep.sum()),
            "mean_stat_sparse": float(np.nanmean(sparse_scores)),
            "mean_stat_dense": float(np.nanmean(dense_scores)),
            "auc": a_, "auc_orientation_free": max(a_, 1 - a_) if not math.isnan(a_) else float("nan"),
        })

    raw = {
        "prereg_sha256": dig,
        "experiment": EXPERIMENT,
        "elapsed_seconds": round(time.time() - t0, 2),
        "environment": {"numpy": np.__version__,
                        "python": sys.version.split()[0]},
        "arm_a": {"rows": rows_a},
        "arm_b": arm_b,
        "arm_c": {"rows": rows_c},
        "arm_d": {"rows": rows_d},
        "arm_e": arm_e,
    }
    with open(RAW_PATH, "w", encoding="utf-8") as f:
        json.dump(raw, f, sort_keys=True, indent=1)
    print(f"RAW geschrieben: {RAW_PATH} ({raw['elapsed_seconds']}s)")
    return raw


# ---------------------------------------------------------------------------
# Auswertung (decide ex ante gegen die gefrorenen Schwellen)
# ---------------------------------------------------------------------------

def decide(raw: dict, prereg: dict, prereg_sha256: str) -> dict:
    assert raw["prereg_sha256"] == prereg_sha256, (
        f"RAW-PREREG-MISMATCH: {raw['prereg_sha256']} != {prereg_sha256}")
    arms = prereg["arms"]

    # Arm A
    th_a = arms["arm_a_gap_vs_matched_control"]["thresholds"]
    vid_a = arms["arm_a_gap_vs_matched_control"]["verdict_ids"]
    a_signal = False
    a_detail = []
    for row in raw["arm_a"]["rows"]:
        hit = (not math.isnan(row["separation_sigma"])
               and abs(row["mean_delta_r"]) >= th_a["abs_delta_min"]
               and row["separation_sigma"] >= th_a["separation_sigma_min"])
        a_signal = a_signal or hit
        a_detail.append({"bits": row["bits"], "mean_delta_r": row["mean_delta_r"],
                         "separation_sigma": row["separation_sigma"],
                         "hit": hit})
    arm_a_verdict = vid_a["confirmed"] if a_signal else vid_a["refuted"]

    # Arm B
    th_b = arms["arm_b_fermat_cost_predictability"]["thresholds"]
    vid_b = arms["arm_b_fermat_cost_predictability"]["verdict_ids"]
    b_signal = False
    b_detail = []
    for name, st in raw["arm_b"]["spearman"].items():
        pv = st["p_value"]
        hit = (not math.isnan(st["abs_spearman"])
               and st["abs_spearman"] >= th_b["abs_spearman_min"]
               and not math.isnan(pv) and pv < th_b["p_max"])
        b_signal = b_signal or hit
        b_detail.append({"observable": name, "spearman": st["spearman"],
                         "p_value": pv, "hit": hit})
    arm_b_verdict = vid_b["confirmed"] if b_signal else vid_b["refuted"]

    # Arm C
    th_c = arms["arm_c_smoothness_discrimination"]["thresholds"]
    vid_c = arms["arm_c_smoothness_discrimination"]["verdict_ids"]
    c_signal = False
    c_degenerate = True
    c_detail = []
    for row in raw["arm_c"]["rows"]:
        degenerate = row["n_pos_smooth"] == 0 or row["n_pos_smooth"] == row["n"]
        if not degenerate:
            c_degenerate = False
        hit = (not degenerate and not math.isnan(row["auc"])
               and row["auc"] >= th_c["auc_min"]
               and row["ci95_lower"] > th_c["ci_lower_min"])
        c_signal = c_signal or hit
        c_detail.append({"bits": row["bits"], "n": row["n"],
                         "n_pos_smooth": row["n_pos_smooth"],
                         "auc": row["auc"], "ci95": [row["ci95_lower"],
                                                      row["ci95_upper"]],
                         "degenerate": degenerate, "hit": hit})
    if c_signal:
        arm_c_verdict = vid_c["confirmed"]
    elif c_degenerate:
        arm_c_verdict = vid_c["degenerate"]
    else:
        arm_c_verdict = vid_c["refuted"]

    # Arm D: Profil-Konsistenz + Verdict gegen die gefrorene Schwelle
    vid_d = arms["arm_d_full_negacyclic_ntt"]["verdict_ids"]
    th_d = arms["arm_d_full_negacyclic_ntt"]["thresholds"]
    d_detail = []
    d_consistent = True
    for r in raw["arm_d"]["rows"]:
        expected_full = r["order_mod_2n"] == 1
        factor_ok = r["n_factors"] == r["n"] // r["order_mod_2n"] \
            if r["order_mod_2n"] else False
        profile_ok = (r["order_mod_2n"] == r["expected_order_2n"]
                      and factor_ok
                      and r["admits_full_ntt"] == expected_full)
        d_consistent = d_consistent and profile_ok
        d_detail.append({"name": r["name"], "q": r["q"], "n": r["n"],
                         "v2_q_minus_1": r["v2_q_minus_1"],
                         "log2_2n": r["log2_2n"],
                         "order_mod_2n": r["order_mod_2n"],
                         "factor_degree": r["factor_degree"],
                         "n_factors": r["n_factors"],
                         "roots_of_xn_plus_1": r["roots_of_xn_plus_1"],
                         "admits_full_ntt": r["admits_full_ntt"],
                         "profile_consistent": profile_ok})
    arm_d_verdict = vid_d["confirmed"] if d_consistent else vid_d["refuted"]

    # Arm E
    th_e = arms["arm_e_whitening_dispersion"]["thresholds"]
    vid_e = arms["arm_e_whitening_dispersion"]["verdict_ids"]
    e_signal = any((not math.isnan(r["auc_orientation_free"])
                    and r["auc_orientation_free"] >= th_e["auc_min"])
                   for r in raw["arm_e"]["rows"])
    arm_e_verdict = vid_e["confirmed"] if e_signal else vid_e["refuted"]

    # Arm F (meta): Stabilitaetskriterium — reine Ableitung aus den Arm-Verdicts
    vid_f = arms["arm_f_stability_ledger"]["verdict_ids"]
    meta_rule_ok = (arms["arm_f_stability_ledger"]["thresholds"]
                    ["requires_at_least_one_arithmetic_arm"]
                    and d_consistent)
    arm_f_verdict = vid_f["confirmed"] if meta_rule_ok else vid_f["refuted"]

    return {
        "prereg_sha256": prereg_sha256,
        "experiment": EXPERIMENT,
        "decided_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "arm_a": {"verdict": arm_a_verdict, "detail": a_detail},
        "arm_b": {"verdict": arm_b_verdict, "detail": b_detail},
        "arm_c": {"verdict": arm_c_verdict, "detail": c_detail},
        "arm_d": {"verdict": arm_d_verdict, "detail": d_detail},
        "arm_e": {"verdict": arm_e_verdict, "detail": raw["arm_e"]["rows"]},
        "arm_f": {"verdict": arm_f_verdict,
                  "meta_rule_ok": bool(meta_rule_ok)},
        "summary": {
            "any_attack_signal": bool(a_signal or b_signal or c_signal or e_signal),
            "verdicts": {"074": arm_a_verdict, "075": arm_b_verdict,
                         "076": arm_c_verdict, "077": arm_d_verdict,
                         "078": arm_e_verdict, "078-meta": arm_f_verdict},
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--freeze", action="store_true",
                    help="Prereg kanonisch + SHA-256-Pin VOR jeder Messung")
    ap.add_argument("--run", action="store_true", help="Messung, schreibt RAW")
    ap.add_argument("--decide", action="store_true",
                    help="Auswertung gegen die gefrorenen Schwellen")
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
        for arm, vid in res["summary"]["verdicts"].items():
            print(f"  {arm:9s} -> {vid}")
        print(f"EVAL geschrieben: {EVAL_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
