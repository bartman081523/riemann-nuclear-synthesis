# -*- coding: utf-8 -*-
"""Tests für EXPERIMENT 090 — GTW-/Zitat-Transferdisziplin & geerbte Phänomene.

Was diese Tests sichern:
  * das Prereg ist unverändert (SHA-256) und deklariert alle fünf Arme,
  * Rohdaten und Ergebnisse sind konsistent; Schwellen stammen ausschließlich
    aus dem Prereg (Einstufung statt Re-Decide),
  * die GTW-Rohmessungen (Lexikon-Kollaps, 0 Quanten-/Zeta-Token, 8D-Layout-
    Artefakt, gemischte Log-Evidenz, 0 Psychomotorik-Treffer) sind gepinnt,
  * die zwei neuen Lean-4-Module sind `transfer`-import-frei bzw. Mathlib-
    basiert, enthalten 0 `sorry`/0 `axiom`, deklarieren alle dokumentierten
    Theoreme und bestehen die passenden Kernel (import-frei: `lean -t 0` +
    `leanchecker`; Mathlib: `lake env lean -t 0` gegen den gepinnten Stand),
  * unabhängige Python-Referenzrechnungen bestätigen die formalen Aussagen
    (Wick-Boltzmann, Schrödinger-Modul, Schatten-Kräfte via Finite Differenzen,
    Swift-Hohenberg-Dispersion, Transfer-Gates, Präfix-Decoy, Inquiry-23-
    Schwelle) unabhängig von Lean.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
PREREG = REPO / "pt_gtw_transfer_090_prereg.json"
PREREG_SHA = REPO / "pt_gtw_transfer_090_prereg.sha256"
RAW = REPO / "pt_gtw_transfer_090_raw.json"
RESULTS = REPO / "pt_gtw_transfer_090_results.json"
SCRIPT = REPO / "pt_gtw_transfer_090.py"
EVAL_SCRIPT = REPO / "pt_gtw_transfer_090_evaluate.py"

LEAN_DIR = REPO / "zeta-23-lean-review"
TRANSFER_MODULE = LEAN_DIR / "Zeta23" / "Weil" / "TransferDisciplineVerified.lean"
INHERITED_MODULE = LEAN_DIR / "Zeta23" / "Weil" / "InheritedPhenomenaVerified.lean"
EXP086_TOOL = REPO / "tools" / "exp086_mathlib_contact.py"
STRIPPER_MOD = REPO / "tests" / "test_zeta23_corpus_build.py"

STANDARD_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}

TRANSFER_THEOREMS = (
    "certified_implies_all_gates",
    "quote_token_never_kernel_certified",
    "lookup_token_never_kernel_certified",
    "missing_kernel_never_certified",
    "sorry_never_certified",
    "custom_axiom_never_certified",
    "nonumeric_never_certified",
    "ungrounded_never_certified",
    "certify_eq_quoteHeuristic_of_usesQuote",
    "certify_eq_quoteHeuristic_of_usesLookup",
    "witness_clean_certified",
    "witness_quote_downgraded",
    "witness_lookup_downgraded",
    "witness_missing_kernel_formal",
    "prefixObs_eq_of_symm",
    "prefixObs_eq_of_agree",
    "prefixDecoy_agrees",
    "prefixDecoy_diverges",
    "finite_prefix_heuristic_blind",
    "hereticWins_iff_lt",
    "hereticWins_iff_linear",
    "hereticWins_monotone_tolerance",
    "heretic_wins_full_tolerance",
    "heretic_loses_if_enforcement_saturates",
    "inquiry23_phase1_tol0_heretic_loses",
    "inquiry23_phase1_full_tolerance_heretic_loses",
    "inquiry23_phase2_tol0_heretic_loses",
    "inquiry23_phase2_tol15_heretic_loses",
    "inquiry23_phase2_tol50_heretic_loses",
    "inquiry23_phase2_full_tolerance_heretic_wins",
    "inquiry23_phase2_threshold_iff",
    "inquiry23_threshold_15_wins",
    "inquiry23_threshold_16_loses",
)

INHERITED_THEOREMS = (
    "wick_boltzmann_identity",
    "schrodinger_unit_modulus",
    "wick_rotation_to_boost_det",
    "shadow_suppression_force",
    "shadow_resonance_force",
    "shadow_repression_force",
    "shadow_attention_force",
    "shadow_attention_factor_bounded",
    "shadow_attention_factor_at_calm",
    "shadow_resonance_force_bounded",
    "shSymbol_le_r",
    "shSymbol_symm",
    "shSymbol_eq_r_iff",
    "shSymbol_max_at_k1",
    "sh_unstable_band",
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _strip_comments(src: str) -> str:
    return _load_module("test_zeta23_strip_for_090", STRIPPER_MOD).strip_comments(src)


def _load(path: pathlib.Path) -> dict:
    assert path.is_file(), f"missing artefact: {path.name}"
    return json.loads(path.read_text(encoding="utf-8"))


def _find_bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    elan = Path.home() / ".elan" / "bin" / name
    return str(elan) if elan.is_file() else None


def _mathlib_root() -> Path | None:
    cand = Path(os.environ.get("ZETA23_MATHLIB_ROOT", "") or "/home/julian/mathlib-pinned")
    if not cand.is_dir():
        cand = Path("/home/julian/mathlib4")
    if not cand.is_dir():
        return None
    lib = cand / ".lake" / "build" / "lib" / "lean"
    if not lib.is_dir():
        return None
    pin = (LEAN_DIR / "lean-toolchain").read_text(encoding="utf-8").strip()
    tc = cand / "lean-toolchain"
    if tc.is_file() and tc.read_text(encoding="utf-8").strip() != pin:
        return None
    return cand


# --------------------------------------------------------------------- provenance
def test_prereg_is_frozen() -> None:
    expected = PREREG_SHA.read_text().split()[0]
    actual = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    assert actual == expected, "prereg was modified after freezing"


def test_prereg_declares_five_arms_and_verdict_ids() -> None:
    prereg = _load(PREREG)
    assert set(prereg["arms"]) == {
        "arm_a_gtw_lexicon_collapse",
        "arm_b_gtw_no_quantum_or_zeta_channel",
        "arm_c_dimresonance_artifact",
        "arm_d_inherited_evidence_status",
        "arm_e_lean_transfer_discipline",
    }
    for name, arm in prereg["arms"].items():
        assert arm["verdict_ids"]["confirmed"].startswith("H_090_")
        assert arm["verdict_ids"]["refuted"].startswith("H_090_")
        assert arm["null_hypothesis"], f"{name} has no null hypothesis"
        assert arm["thresholds"], f"{name} has no thresholds"


def test_results_cover_every_arm_with_prereg_thresholds() -> None:
    prereg = _load(PREREG)["arms"]
    results = _load(RESULTS)
    assert len(results["verdicts"]) == len(prereg)
    for v in results["verdicts"]:
        assert v["verdict"] != "UNMEASURED", f"{v['arm']} unmeasured"
        assert v["thresholds"] == prereg[v["arm"]]["thresholds"]
        assert v["verdict"] in prereg[v["arm"]]["verdict_ids"].values()


def test_evaluate_function_reproduces_results_json() -> None:
    mod = _load_module("pt_gtw_transfer_090_eval", EVAL_SCRIPT)
    prereg = _load(PREREG)
    raw = _load(RAW)
    recomputed = mod.evaluate(prereg, raw)
    recorded = _load(RESULTS)
    assert [v["verdict"] for v in recomputed["verdicts"]] == [
        v["verdict"] for v in recorded["verdicts"]
    ]
    assert [v["measurements"] for v in recomputed["verdicts"]] == [
        v["measurements"] for v in recorded["verdicts"]
    ]


def test_summary_is_consistent_and_all_confirmed() -> None:
    results = _load(RESULTS)
    verdicts = [v["verdict"] for v in results["verdicts"]]
    assert results["summary"]["n_arms"] == len(verdicts)
    assert results["summary"]["confirmed"] == sum("_CONFIRMED" in x for x in verdicts)
    assert results["summary"]["refuted"] == sum("_REFUTED" in x for x in verdicts)
    assert results["summary"]["confirmed"] == 5
    assert results["summary"]["unmeasured"] == 0


# --------------------------------------------------------------------- arm A
def test_arm_a_lexicon_collapse_pinned() -> None:
    a = _load(RAW)["arm_a_gtw_lexicon_collapse"]
    assert a["uni_272"]["entries"] == 2081
    assert a["uni_272"]["perspective_pairs"] == 8324
    assert a["uni_272"]["unique_sentences"] == 243
    assert a["uni_272"]["quote_unique_ratio_per_entry"] < 0.2
    assert a["uni_277"]["entries"] == 5000
    assert a["uni_277"]["unique_definitions"] == 31
    assert a["uni_277"]["top_definition_count"] == 1853
    assert a["uni_267"]["word_entries"] == 31
    assert a["uni_267"]["construct_entries"] == 2085
    assert a["uni_267"]["promoted_zero_formula_words"] == 5


def test_arm_a_verdict_confirmed() -> None:
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_a_gtw_lexicon_collapse"]["verdict"] == "H_090_GTW_LEXICON_COLLAPSE_CONFIRMED"


# --------------------------------------------------------------------- arm B
def test_arm_b_zeroy_quantum_and_zeta_tokens_pinned() -> None:
    b = _load(RAW)["arm_b_gtw_no_quantum_or_zeta_channel"]
    assert len(b["audited_scripts"]) == 24
    assert set(b["per_file"]) == set(b["audited_scripts"])
    for name, rec in b["per_file"].items():
        assert len(rec["sha256"]) == 64, f"{name}: source hash missing"
        assert rec["qiskit_import_lines"] == 0
        assert rec["quantum_token_hits"] == 0
        assert rec["zeta_token_hits"] == 0


# --------------------------------------------------------------------- arm C
def _dim_scores(data):
    data = np.asarray(data, dtype=float)
    out = {}
    for dim in (4, 6, 8):
        if len(data) < dim:
            out[dim] = 0.0
            continue
        n_chunks = len(data) // dim
        if n_chunks == 0:
            out[dim] = 0.0
            continue
        projected = data[: n_chunks * dim].reshape(n_chunks, dim)
        variance = float(np.mean(np.var(projected, axis=0)))
        corrs = [
            np.corrcoef(projected[:, i], projected[:, j])[0, 1]
            for i in range(dim)
            for j in range(i + 1, dim)
        ]
        corrs = [c for c in corrs if not np.isnan(c)]
        coherence = float(abs(np.mean(corrs))) if (n_chunks > 1 and corrs) else 0.0
        out[dim] = float(1.0 / (variance + 1e-6) + 10.0 * coherence)
    return out


def test_arm_c_dimresonance_raw_pinned() -> None:
    c = _load(RAW)["arm_c_dimresonance_artifact"]
    assert c["baseline_n_seeds"] == 400
    assert c["iid_winners"] == {"4": 184, "6": 132, "8": 84}
    assert c["permuted_winners"] == {"4": 160, "6": 124, "8": 116}
    assert c["row8_history_winners"] == {"4": 17, "8": 383}
    assert c["logged_dim_fitness"] == {"4": 12.796, "6": 3.9284, "8": 1274.8592}
    assert c["hardcoded_synthesis_rule"]["occurrences"] == 1
    assert c["measurements"]["max_iid_8d_win_fraction"] <= 0.35
    assert c["measurements"]["max_permuted_8d_win_fraction"] <= 0.35
    assert c["measurements"]["min_row8_history_8d_win_fraction"] >= 0.90


def test_arm_c_seed_recomputation_matches_independent_python() -> None:
    """Recompute the first 20 seeds independently and verify 8D never dominates on iid."""
    iid_wins = {4: 0, 6: 0, 8: 0}
    for seed in range(20):
        rng = np.random.default_rng(seed)
        sc = _dim_scores(rng.standard_normal(800))
        iid_wins[max(sc, key=sc.get)] += 1
    assert iid_wins[8] < 15, f"iid seed slice unexpectedly 8D-dominated: {iid_wins}"
    # An explicit row-aligned 8D trace strongly favors 8D
    rng = np.random.default_rng(123)
    state = rng.standard_normal(8)
    hist = [state.copy()]
    for _ in range(50):
        state = np.tanh(0.9 * state + 0.3 * np.sin(state) + 0.05 * np.roll(state, 1)
                        + 0.02 * rng.standard_normal(8) + 0.2 * rng.standard_normal(8) * 0.1)
        hist.append(state.copy())
    sc = _dim_scores(np.array(hist).flatten())
    assert max(sc, key=sc.get) == 8


def test_arm_c_verdict_confirmed() -> None:
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_c_dimresonance_artifact"]["verdict"] == "H_090_8D_LAYOUT_ARTIFACT_CONFIRMED"


# --------------------------------------------------------------------- arm D
def test_arm_d_inherited_logs_pinned() -> None:
    d = _load(RAW)["arm_d_inherited_evidence_status"]
    inq = d["inquiry23"]
    assert inq["result_token"] == "FALSIFIED"
    assert inq["final_innovation_inquisition"] == 0.01
    assert inq["final_innovation_liberalism"] == 0.01
    assert inq["instability_phase1_permissive"] == 0.01
    logs = d["logs"]
    assert logs["galileo_13"]["conclusion"] == "CORROBORATED"
    assert logs["ego_125"]["conclusion"] == "FALSIFIED"
    assert logs["binding_161"]["conclusion"] == "AMBIGUOUS"
    assert logs["swift_99"]["conclusion"] == "CORROBORATED"
    assert logs["swift_99"]["null_value"] < 0.02
    assert logs["swift_99"]["alt_value"] > 0.20
    assert d["psychomotor_scan"]["hits"] == []
    assert d["mod126a"]["score10_occurrences"] >= 1
    assert d["mod126a"]["force_diff_occurrences"] >= 1


def test_arm_d_verdict_confirmed() -> None:
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_d_inherited_evidence_status"]["verdict"] == "H_090_INHERITED_STATUS_MIXED_CONFIRMED"


# --------------------------------------------------------------------- arm E + corpus
def test_arm_e_matches_current_corpus_scan() -> None:
    exp086 = _load_module("exp086_for_090", EXP086_TOOL)
    from tests._gtw_snapshot import snapshot_090_092
    summary = snapshot_090_092(exp086.scan(LEAN_DIR))
    raw_e = _load(RAW)["arm_e_lean_transfer_discipline"]
    cs = raw_e["corpus_summary"]
    for key in ("n_files", "n_theorems", "n_defs", "n_assumed_props",
                "n_sorries", "n_axioms", "n_mathlib_imports",
                "n_files_with_mathlib", "distinct_mathlib_modules"):
        assert key in cs
    assert summary["n_files"] == cs["n_files"] == 340
    assert summary["n_theorems"] == cs["n_theorems"] == 4876
    assert summary["n_assumed_props"] == cs["n_assumed_props"] == 298
    assert summary["n_sorries"] == cs["n_sorries"] == 0
    assert summary["n_axioms"] == cs["n_axioms"] == 0
    assert raw_e["measurements"]["min_new_verified_modules"] == 2
    assert raw_e["measurements"]["min_transfer_theorems"] == 33
    assert raw_e["measurements"]["min_inherited_theorems"] == 15


def test_arm_e_verdict_confirmed() -> None:
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_e_lean_transfer_discipline"]["verdict"] == "H_090_LEAN_TRANSFER_DISCIPLINE_CONFIRMED"


# --------------------------------------------------------------------- new Lean shape
def test_transfer_module_is_import_free_and_clean() -> None:
    assert TRANSFER_MODULE.is_file()
    clean = _strip_comments(TRANSFER_MODULE.read_text(encoding="utf-8"))
    assert not re.search(r"^\s*import\s+\S+", clean, re.M), "must be import-free"
    assert not re.search(r"\bsorry\b", clean)
    assert not re.search(r"^\s*axiom\s+", clean, re.M)
    exp086 = _load_module("exp086_shape_transfer", EXP086_TOOL)
    assert exp086.prop_fields(clean, "TransferGates") == [], (
        "TransferGates must stay data-only (zero Prop fields) so 298/298 accounting is invariant"
    )


def test_inherited_module_imports_mathlib_and_clean() -> None:
    assert INHERITED_MODULE.is_file()
    clean = _strip_comments(INHERITED_MODULE.read_text(encoding="utf-8"))
    assert re.search(r"^import Mathlib\s*$", clean, re.M)
    assert not re.search(r"\bsorry\b", clean)
    assert not re.search(r"^\s*axiom\s+", clean, re.M)


def test_transfer_module_declares_all_theorems_and_key_statements() -> None:
    src = TRANSFER_MODULE.read_text(encoding="utf-8")
    missing = [t for t in TRANSFER_THEOREMS if not re.search(rf"\btheorem\s+{re.escape(t)}\b", src)]
    assert not missing, f"missing transfer theorems: {missing}"
    # Key definitions / statements must not be weakened
    assert "def certify (g : TransferGates) : EvidenceTier :=" in src
    assert "g.usesQuoteToken" in src and "g.usesLookupToken" in src
    assert "def prefixDecoy" in src
    assert "theorem finite_prefix_heuristic_blind" in src
    assert "r * 199 < 3000" in src
    assert "def hereticWins" in src


def test_inherited_module_declares_all_theorems_and_key_statements() -> None:
    src = INHERITED_MODULE.read_text(encoding="utf-8")
    missing = [t for t in INHERITED_THEOREMS if not re.search(rf"\btheorem\s+{re.escape(t)}\b", src)]
    assert not missing, f"missing inherited theorems: {missing}"
    assert "def shSymbol (r k : ℝ) : ℝ :=" in src
    assert "theorem shSymbol_max_at_k1" in src
    assert "2 * lam * (φ - χ) * Real.exp (-((φ - χ) ^ 2))" in src
    assert "-lam * Real.sin (φ - χ) * Real.exp (-|g|)" in src
    assert "Complex.exp (-((τ * E / ħ : ℝ) : ℂ))" in src


def test_transfer_module_dual_kernel_verification() -> None:
    lean = _find_bin("lean")
    leanchecker = _find_bin("leanchecker")
    if lean is None:
        pytest.skip("lean binary not installed")
    r1 = subprocess.run(
        [lean, "-t", "0", str(TRANSFER_MODULE)],
        cwd=str(LEAN_DIR), capture_output=True, text=True, check=False, timeout=300,
    )
    combined = r1.stdout + r1.stderr
    assert r1.returncode == 0, f"lean -t 0 failed:\n{combined}"
    assert not re.search(r"declaration uses .sorry.|sorryAx", combined), combined
    for line in r1.stdout.splitlines():
        if "depends on axioms:" in line:
            listed = set(re.findall(r"[A-Za-z_][A-Za-z0-9_.]*", line.split("depends on axioms:", 1)[1]))
            assert listed <= STANDARD_AXIOMS, f"unexpected axioms: {line}"

    if leanchecker is not None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "Zeta23" / "Weil"
            out_dir.mkdir(parents=True)
            olean = out_dir / "TransferDisciplineVerified.olean"
            ro = subprocess.run(
                [lean, "-o", str(olean), str(TRANSFER_MODULE)],
                cwd=str(LEAN_DIR), capture_output=True, text=True, check=False, timeout=300,
            )
            assert ro.returncode == 0, f"lean -o failed:\n{ro.stdout}\n{ro.stderr}"
            assert olean.is_file()
            env = os.environ.copy()
            env["LEAN_PATH"] = td
            r2 = subprocess.run(
                [leanchecker, "Zeta23.Weil.TransferDisciplineVerified"],
                cwd=str(LEAN_DIR), env=env, capture_output=True, text=True,
                check=False, timeout=600,
            )
            assert r2.returncode == 0, f"leanchecker failed:\n{r2.stdout}\n{r2.stderr}"


def test_inherited_module_compiles_against_pinned_mathlib() -> None:
    root = _mathlib_root()
    if root is None:
        pytest.skip("no built mathlib matching the repo's pinned toolchain")
    proc = subprocess.run(
        ["lake", "env", "lean", "-t", "0", str(INHERITED_MODULE)],
        cwd=str(root), capture_output=True, text=True, check=False, timeout=600,
    )
    combined = proc.stdout + proc.stderr
    assert proc.returncode == 0, f"lean failed against Mathlib:\n{combined}"
    assert not re.search(r"declaration uses .sorry.|sorryAx", combined), combined


def test_ci_partition_covers_new_modules() -> None:
    import_free = "import Mathlib" not in TRANSFER_MODULE.read_text(encoding="utf-8")
    mathlib_importing = bool(re.search(r"^import Mathlib", INHERITED_MODULE.read_text(encoding="utf-8"), re.M))
    assert import_free is True
    assert mathlib_importing is True


# --------------------------------------------------------------------- Python references
def test_python_wick_and_schrodinger_reference() -> None:
    for E, tau, hbar in [(1.0, 0.7, 1.0), (2.3, 1.1, 0.5), (-0.4, 2.0, 3.0)]:
        lhs = np.exp(-1j * E * (-1j * tau) / hbar)
        rhs = np.exp(-(tau * E / hbar))
        assert np.isclose(lhs, rhs, rtol=1e-12, atol=1e-12)
    for E, t in [(1.0, 0.3), (2.5, -1.4)]:
        assert np.isclose(abs(np.exp(-1j * E * t)), 1.0, atol=1e-12)
    for c, sh in [(1.2, 0.7), (-0.3, 2.0)]:
        assert np.isclose(c * c - (1j * sh) ** 2, c * c + sh * sh, atol=1e-12)


def test_python_shadow_forces_match_finite_differences() -> None:
    eps = 1e-6
    for lam, chi, phi, g in [(1.0, 0.2, 0.9, 0.0), (2.5, -0.4, 1.2, 0.8), (-1.3, 0.7, -0.2, 1.7)]:
        def deriv_of(fn):
            return (fn(phi + eps) - fn(phi - eps)) / (2 * eps)

        # Suppression: V = (lam/2)(phi-chi)^2
        V_supp = lambda x: 0.5 * lam * (x - chi) ** 2
        F_supp = -deriv_of(V_supp)
        assert np.isclose(F_supp, lam * (chi - phi), atol=1e-6)

        # Repression: V = lam * exp(-(phi-chi)^2)
        V_rep = lambda x: lam * math.exp(-((x - chi) ** 2))
        F_rep = -deriv_of(V_rep)
        assert np.isclose(F_rep, 2 * lam * (phi - chi) * math.exp(-((phi - chi) ** 2)), atol=1e-6 * max(1.0, abs(lam)))

        # Resonance: V = -lam * cos(phi-chi)
        V_res = lambda x: -lam * math.cos(x - chi)
        F_res = -deriv_of(V_res)
        assert np.isclose(F_res, -lam * math.sin(phi - chi), atol=1e-6)

        # Attention (pointwise fixed g): V = -lam * cos(phi-chi) * exp(-|g|)
        V_att = lambda x: -lam * math.cos(x - chi) * math.exp(-abs(g))
        F_att = -deriv_of(V_att)
        assert np.isclose(F_att, -lam * math.sin(phi - chi) * math.exp(-abs(g)), atol=1e-6)


def test_python_swift_hohenberg_symbol_properties() -> None:
    for r in (0.3, 0.5, 1.2):
        for k in np.linspace(-2.0, 2.0, 41):
            val = r - (1 - k * k) ** 2
            assert val <= r + 1e-12
            assert val <= (r - (1 - 1.0) ** 2) + 1e-12
            assert (abs(val - r) < 1e-12) == (abs(abs(k) - 1) < 1e-12)
            assert (val > 0) == ((k * k - 1) ** 2 < r)


def test_python_transfer_gates_exhaustive_reference() -> None:
    """Exhaustively check all 128 TransferGates combinations against `certify` semantics."""
    from itertools import product

    def certify_py(g):
        dg, ka, num, zs, za, qt, lt = g
        if dg and ka and num and zs and za and not qt and not lt:
            return "kernelCertified"
        if qt or lt:
            return "quoteHeuristic"
        return "formalConjecture"

    for g in product([False, True], repeat=7):
        tier = certify_py(g)
        if tier == "kernelCertified":
            assert g == (True, True, True, True, True, False, False)
        if g[5] or g[6]:
            assert tier == "quoteHeuristic"
        if not g[1]:
            assert tier != "kernelCertified"


def test_python_prefix_blindness_reference() -> None:
    for N in (1, 3, 7):
        f = lambda t: (t % 2 == 0)
        decoy = lambda t: f(t) if t < N else (not f(N))
        assert [f(t) for t in range(N)] == [decoy(t) for t in range(N)]
        assert decoy(N) != f(N)
        # Any heuristic on the finite prefix cannot separate them
        heuristic = lambda prefix: ("cert", tuple(prefix))
        assert heuristic([f(t) for t in range(N)]) == heuristic([decoy(t) for t in range(N)])


def test_python_inquiry23_heretic_threshold_reference() -> None:
    def orthodox(a, C, r, h):
        return a - C * r * h

    def heretic(b, P, r, k):
        return b - P * r * k

    def wins(a, b, C, P, r, k, h):
        return orthodox(a, C, r, h) < heretic(b, P, r, k)

    # Phase 1, tol=0 and full tolerance
    assert not wins(1000, 800, 1, 25, 100, 8, 1)
    assert not wins(1000, 800, 1, 25, 0, 8, 1)
    # Phase 2, Inquisition / Liberalism / Permissive / full tolerance
    assert not wins(1000, 4000, 1, 25, 100, 8, 1)
    assert not wins(1000, 4000, 1, 25, 85, 8, 1)
    assert not wins(1000, 4000, 1, 25, 50, 8, 1)
    assert wins(1000, 4000, 1, 25, 0, 8, 1)
    # Exact threshold for all r in [-10, 200]: wins iff r*199 < 3000
    for r in range(-10, 201):
        assert wins(1000, 4000, 1, 25, r, 8, 1) == (r * 199 < 3000)
    assert wins(1000, 4000, 1, 25, 15, 8, 1)
    assert not wins(1000, 4000, 1, 25, 16, 8, 1)
    # General monotonicity in tolerance for nonneg net neighbor differential
    for r1 in range(0, 101, 5):
        for r2 in range(0, r1 + 1, 5):
            if wins(1000, 4000, 1, 25, r1, 8, 1):
                assert wins(1000, 4000, 1, 25, r2, 8, 1)
