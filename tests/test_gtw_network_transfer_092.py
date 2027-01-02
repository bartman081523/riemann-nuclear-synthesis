# -*- coding: utf-8 -*-
"""Tests für EXPERIMENT 092 — Kreatives GTW-Netzwerk-Transfer-Experiment.

Was diese Tests sichern:
  * das Prereg ist unverändert (SHA-256), deklariert alle fünf Arme, Schwellen
    und offengelegte Prior-Exposure; Schwellen stammen ausschließlich aus dem Prereg,
  * Rohdaten und Ergebnisse sind konsistent; fehlende Messungen werden UNMEASURED,
  * Arm A: Quellen-SHA-256, uni_267 kanonisch (2116 Einträge, 2110 Namen, 2087 Kanten,
    2091 Vorkommen, 3 Duplikatnamen, 1 Zyklus, 1 fehlende Referenz), Replay-Identität,
  * Arm B: 31 Atome -> 17 uni_286-Anker -> 14 direkt / 1 Formel / 2 1-Hop; Union-Baum
    101 kanonisch (+1 Platzhalter) / 178 Kanten / 13 Blätter (12 auflösbar, CPT_A494DF
    fehlt); 88 vollständige Eltern symbolisch (diff==0) und numerisch (0 Fehler) geprüft
    (176 Kanten), 2 Kanten wegen fehlendem Kind übersprungen; zugeordnete Schlüssel
    formelgleich zu uni_267,
  * Arm C: 18/18 eindeutige 1:1-Zuordnung (mean coverage 0.295899…, min 1/6), ehrliche
    Diversität (10 best_match-Sätze, 37 Perspektivensätze, 2 best_philosophen), Null
    (0.220845…) und Gap (0.075054…), Top-1-Kollisionen (9 distinct, 8 kept), dist0-only
    Baseline 11/18,
  * Arm D: Upgrade 2241/8964/2743 vs 2081/8324/243, +160 neue Einträge, 933 geänderte
    Overlap-Einträge, 8964/8964 exakte Perspektivensätze, 14/14 direkte Anker identisch,
    ehrliche best_match-Provenienzdiagnose (1765 exakt / 246 Case / 230 synthetisch),
  * Arm E: Lean-Korpus unverändert (340 Dateien, 4876 Theoreme, 298 assumed Props,
    0 sorry, 0 Axiome), 18/18 Deklarationen/Probes, quoteHeuristic only, kein
    kernelCertified, kein zirkulärer Beweis, keine reale Quanten-/QPU-Behauptung.
"""

from __future__ import annotations

import collections
import hashlib
import importlib.util
import json
import pathlib
import re
import sys
from fractions import Fraction
from pathlib import Path

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
PREREG = REPO / "pt_gtw_network_transfer_092_prereg.json"
PREREG_SHA = REPO / "pt_gtw_network_transfer_092_prereg.sha256"
RAW = REPO / "pt_gtw_network_transfer_092_raw.json"
RESULTS = REPO / "pt_gtw_network_transfer_092_results.json"
SCRIPT = REPO / "pt_gtw_network_transfer_092.py"
EVAL_SCRIPT = REPO / "pt_gtw_network_transfer_092_evaluate.py"
LEAN_DIR = REPO / "zeta-23-lean-review"
EXP086_TOOL = REPO / "tools" / "exp086_mathlib_contact.py"

EXPECTED_CORPUS_SHA256 = {
    "leibniz_monadology.txt": "d6b2b505581ca6f3e1c92d428d0dc645bd3590d683365e50455f6bc596a2e01b",
    "plato_timaeus.txt": "149ad25c3a8a72e9d41457b953cf8fb0f3a88a7b312bf2d90f849ce66755abe4",
    "spinoza_ethics.txt": "5839e85a9e142c5709ce579a43b5929b2c56d86e82030ac5f279b73e5fd12fe0",
    "wittgenstein_tractatus.txt": "c732aaf8029096bb08835a8f4fb9aaa88117e40a6e049cd863ea325d8b8b6b6f",
}
EXPECTED_SOURCE_SHA256 = {
    "uni_267_lexicon.json": "2102a71d764944124e365abdcd58118a7e6c89588d2aa79fdb1e543f10c00db4",
    "uni_286_total_semantic_conceptnet.json": "6dc89964ac0afcee41d69c1d43a12ef8e1d75b8e5002ba24b38fbe0605cb0228",
    "newest_transfer_uni_272_clarified_lexicon_poly.json": "3ba74ebb7b458600b45716fca7ed696e90441b39a79c4d6184aba61e4b4a9d74",
    "old_transfer_uni_272_clarified_lexicon_poly.json": "90b8d05f26917b0fe9da4fca9a7af4216c5a2cd65ed556fb02e842273a17129d",
}
NODE_IDS = [
    "S01_chebyshev",
    "S02_explicit_formula",
    "S03_rvm",
    "S04_mv",
    "S05_trivial_chain",
    "S06_lemmaR",
    "S07_master_assembly",
    "S08_traces",
    "S09_certificate",
    "S10_seam_mult2",
    "S11_seam_mult3",
    "S12_kfun",
    "S13_Gfun",
    "S14_thmA",
    "S15_thmB_mult",
    "S16_thmC_mult",
    "S17_thmD",
    "S18_thmE",
]
EXPECTED_ASSIGNED_KEYS = {
    "S01_chebyshev": "CPT_83B9A8",
    "S02_explicit_formula": "CPT_85297F",
    "S03_rvm": "CPT_52A9D5",
    "S04_mv": "CPT_FCB40C",
    "S05_trivial_chain": "CPT_24C3D6",
    "S06_lemmaR": "CPT_6BB5FE",
    "S07_master_assembly": "CPT_F064C9",
    "S08_traces": "CPT_7DF3A8",
    "S09_certificate": "CPT_3A505C",
    "S10_seam_mult2": "CPT_2201CC",
    "S11_seam_mult3": "CPT_7C5F02",
    "S12_kfun": "CPT_F9FE9C",
    "S13_Gfun": "CPT_9A101B",
    "S14_thmA": "CPT_1604E3",
    "S15_thmB_mult": "CPT_639FD6",
    "S16_thmC_mult": "CPT_6A7245",
    "S17_thmD": "CPT_440637",
    "S18_thmE": "CPT_7C31A5",
}


def _load(path: pathlib.Path) -> dict:
    assert path.is_file(), f"missing artefact: {path.name}"
    return json.loads(path.read_text(encoding="utf-8"))


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _external_root() -> pathlib.Path | None:
    raw = _load(RAW)
    root = pathlib.Path(raw.get("source_root", ""))
    if root.is_dir() and all((root / name).is_file() for name in EXPECTED_CORPUS_SHA256):
        return root
    return None


def _transfer_path() -> pathlib.Path | None:
    raw = _load(RAW)
    path = pathlib.Path(raw.get("transfer_json", ""))
    return path if path.is_file() else None


# --------------------------------------------------------------------- provenance
def test_prereg_is_frozen() -> None:
    expected = PREREG_SHA.read_text().split()[0]
    actual = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    assert actual == expected, "prereg was modified after freezing"


def test_prereg_declares_five_arms_and_verdict_ids() -> None:
    prereg = _load(PREREG)
    assert set(prereg["arms"]) == {
        "arm_a_source_network_integrity",
        "arm_b_network_derivation_reachability",
        "arm_c_creative_network_transfer_assignment",
        "arm_d_transfer_upgrade_and_provenance_control",
        "arm_e_epistemic_discipline_and_lean_provenance",
    }
    for name, arm in prereg["arms"].items():
        assert arm["verdict_ids"]["confirmed"].startswith("H_092_")
        assert arm["verdict_ids"]["refuted"].startswith("H_092_")
        assert arm["null_hypothesis"], f"{name} has no null hypothesis"
        assert arm["thresholds"], f"{name} has no thresholds"


def test_prereg_discloses_prior_exposure_and_scope_exclusion() -> None:
    prereg = _load(PREREG)
    exposure = prereg["known_prior_exposure"]
    assert "2241" in exposure and "2081" in exposure and "0.2958994709" in exposure
    assert "88" in exposure and "CPT_A494DF" in exposure
    exclusions = " ".join(prereg["scope_exclusion"]).lower()
    assert "zirkulär" in exclusions and "quoteheuristic" in exclusions
    assert "riemann-hypothese" in exclusions and "qpu" in exclusions


def test_results_cover_every_arm_with_prereg_thresholds() -> None:
    prereg = _load(PREREG)["arms"]
    results = _load(RESULTS)
    assert len(results["verdicts"]) == len(prereg)
    for v in results["verdicts"]:
        assert v["verdict"] != "UNMEASURED", f"{v['arm']} unmeasured"
        assert v["thresholds"] == prereg[v["arm"]]["thresholds"]
        assert v["verdict"] in prereg[v["arm"]]["verdict_ids"].values()


def test_evaluate_function_reproduces_results_json() -> None:
    mod = _load_module("pt_gtw_network_transfer_092_eval", EVAL_SCRIPT)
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


def test_missing_measurement_is_unmeasured_not_passed() -> None:
    mod = _load_module("pt_gtw_network_transfer_092_eval_unmeasured", EVAL_SCRIPT)
    prereg = _load(PREREG)
    out = mod.evaluate(prereg, {"measured_at": "x"})
    assert out["summary"]["unmeasured"] == 5
    assert out["summary"]["confirmed"] == 0
    assert all(v["verdict"] == "UNMEASURED" for v in out["verdicts"])


def test_summary_is_consistent_and_all_confirmed() -> None:
    results = _load(RESULTS)
    verdicts = [v["verdict"] for v in results["verdicts"]]
    assert results["summary"]["n_arms"] == len(verdicts) == 5
    assert results["summary"]["confirmed"] == sum("_CONFIRMED" in x for x in verdicts) == 5
    assert results["summary"]["refuted"] == sum("_REFUTED" in x for x in verdicts) == 0
    assert results["summary"]["unmeasured"] == 0
    assert results["prereg_sha256"] == PREREG_SHA.read_text().split()[0]


# --------------------------------------------------------------------- Arm A
def test_arm_a_source_hashes_and_network_counts_pinned() -> None:
    raw = _load(RAW)
    sf = raw["source_files"]
    for name, expected in EXPECTED_CORPUS_SHA256.items():
        assert sf["corpora"][name]["present"] is True
        assert sf["corpora"][name]["sha256"] == expected
        assert sf["corpora"][name]["sha256_match"] is True
    assert sf["uni_267_lexicon.json"]["sha256"] == EXPECTED_SOURCE_SHA256["uni_267_lexicon.json"]
    assert sf["uni_286_total_semantic_conceptnet.json"]["sha256"] == EXPECTED_SOURCE_SHA256["uni_286_total_semantic_conceptnet.json"]
    assert sf["newest_transfer"]["sha256"] == EXPECTED_SOURCE_SHA256["newest_transfer_uni_272_clarified_lexicon_poly.json"]
    assert sf["old_transfer"]["sha256"] == EXPECTED_SOURCE_SHA256["old_transfer_uni_272_clarified_lexicon_poly.json"]
    u = raw["u267"]
    assert u["entries"] == 2116
    assert u["unique_names"] == 2110
    assert u["canonical_edges"] == 2087
    assert u["all_edge_occurrences"] == 2091
    assert u["duplicate_names"] == {"CPT_CFCD20": 5, "GEOMETRY": 2, "INFORMATION": 2}
    assert u["directed_cycles"] == 1
    assert u["cycle_nodes"] == [["CPT_9EAB4E", "CPT_CFCD20"]]
    assert sorted(map(tuple, u["cycle_canonical_edges"])) == [
        ("CPT_9EAB4E", "CPT_CFCD20"),
        ("CPT_CFCD20", "CPT_9EAB4E"),
    ]
    assert u["missing_referenced_nodes"] == {"CPT_A494DF": 1}
    assert u["replay_identical"] == 1
    assert u["replay_mismatches"] == []


def test_arm_a_measurements_and_verdict_confirmed() -> None:
    raw_a = _load(RAW)["arm_a_source_network_integrity"]["measurements"]
    assert raw_a["min_corpora_present"] == 4
    assert raw_a["max_missing_corpora"] == 0
    assert raw_a["min_corpus_sha256_matches"] == 4
    assert raw_a["min_pinned_source_sha_matches"] == 4
    assert raw_a["max_pinned_source_sha_mismatches"] == 0
    assert raw_a["min_u267_entries"] == 2116
    assert raw_a["max_u267_entries"] == 2116
    assert raw_a["min_u267_unique_names"] == 2110
    assert raw_a["max_u267_unique_names"] == 2110
    assert raw_a["min_u267_canonical_edges"] == 2087
    assert raw_a["max_u267_canonical_edges"] == 2087
    assert raw_a["min_u267_all_edge_occurrences"] == 2091
    assert raw_a["max_u267_all_edge_occurrences"] == 2091
    assert raw_a["min_u267_duplicate_names"] == 3
    assert raw_a["max_u267_duplicate_names"] == 3
    assert raw_a["min_u267_directed_cycles"] == 1
    assert raw_a["max_u267_directed_cycles"] == 1
    assert raw_a["min_u267_cycle_canonical_edges"] == 2
    assert raw_a["max_u267_cycle_canonical_edges"] == 2
    assert raw_a["min_u267_missing_referenced_nodes"] == 1
    assert raw_a["max_u267_missing_referenced_nodes"] == 1
    assert raw_a["min_u267_replay_identical"] == 1
    assert raw_a["max_u267_replay_mismatches"] == 0
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_a_source_network_integrity"]["verdict"] == "H_092_SOURCE_NETWORK_INTEGRITY_CONFIRMED"


# --------------------------------------------------------------------- Arm B
def test_arm_b_atoms_anchors_and_resolution_pinned() -> None:
    raw = _load(RAW)
    u = raw["uni286"]
    assert u["entries"] == 369652
    assert u["atom_hits"] == 31
    assert u["atom_misses"] == 0
    assert u["atom_anchor_formula_matches"] == 31
    assert u["anchor_count"] == 17
    assert u["anchors_resolved"] == 17
    assert u["unresolved_anchors"] == []
    methods = collections.Counter(r["method"] for r in u["anchor_resolutions"].values())
    assert methods == {"direct": 14, "formula": 1, "network_1hop": 2}
    assert u["anchor_resolutions"]["SIMPLICITY"]["key"] == "CPT_2EBEC7"
    assert u["anchor_resolutions"]["FLOW"]["key"] == "CPT_6A7245"
    assert u["anchor_resolutions"]["ONE"]["key"] == "CPT_9C8A34"


def test_arm_b_tree_edges_leaves_and_verification_pinned() -> None:
    raw = _load(RAW)
    t = raw["derivation_tree"]
    assert t["canonical_nodes"] == 101
    assert t["nodes_with_placeholder"] == 102
    assert t["directed_edges"] == 178
    assert t["leaves_resolved"] == 12
    assert t["leaves_missing"] == 1
    assert len(t["leaves"]) == 13
    assert "CPT_A494DF" in t["leaves"]
    assert t["leaf_resolutions"]["CPT_A494DF"]["key"] is None
    assert len(t["cycle_edges"]) == 2
    assert t["missing_child_edges"] == [["CPT_FEDA0E", "CPT_A494DF"]]
    ev = t["edge_verification"]
    assert ev["verified_complete_parents_symbolic"] == 88
    assert ev["verified_complete_parent_edges"] == 176
    assert ev["symbolic_verification_failures"] == 0
    assert ev["numeric_parent_probes_passed"] == 88
    assert ev["numeric_parent_probes_failed"] == 0
    assert ev["unverified_edges_due_missing_child"] == 2
    assert ev["incomplete_parents"] == ["CPT_FEDA0E"]
    assert t["per_anchor"]["CPT_DE7689"]["max_depth"] == 13
    assert t["per_anchor"]["CPT_DE7689"]["nodes_incl_placeholder"] == 42


def test_arm_b_measurements_and_verdict_confirmed() -> None:
    raw = _load(RAW)
    b = raw["arm_b_network_derivation_reachability"]["measurements"]
    assert b["min_uni286_atom_hits"] == 31
    assert b["max_uni286_atom_misses"] == 0
    assert b["min_uni286_atom_anchor_formula_matches"] == 31
    assert b["min_anchor_count"] == 17
    assert b["max_anchor_count"] == 17
    assert b["min_anchors_resolved_in_new_transfer"] == 17
    assert b["max_anchors_unresolved_in_new_transfer"] == 0
    assert b["min_tree_canonical_nodes"] == 101
    assert b["max_tree_canonical_nodes"] == 101
    assert b["min_tree_nodes_with_placeholder"] == 102
    assert b["max_tree_nodes_with_placeholder"] == 102
    assert b["min_tree_directed_edges"] == 178
    assert b["max_tree_directed_edges"] == 178
    assert b["min_tree_leaves"] == 13
    assert b["max_tree_leaves"] == 13
    assert b["min_tree_leaves_resolved"] == 12
    assert b["max_tree_leaves_resolved"] == 12
    assert b["min_tree_leaves_missing"] == 1
    assert b["max_tree_leaves_missing"] == 1
    assert b["min_verified_complete_parents_symbolic"] == 88
    assert b["max_verified_complete_parents_symbolic"] == 88
    assert b["min_verified_complete_parent_edges"] == 176
    assert b["max_verified_complete_parent_edges"] == 176
    assert b["max_symbolic_verification_failures"] == 0
    assert b["min_numeric_parent_probes_passed"] == 88
    assert b["max_numeric_parent_probes_failed"] == 0
    assert b["min_unverified_edges_due_missing_child"] == 2
    assert b["max_unverified_edges_due_missing_child"] == 2
    assert b["min_assigned_uni267_formula_matches"] == 18
    assert b["max_assigned_uni267_formula_mismatches"] == 0
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_b_network_derivation_reachability"]["verdict"] == "H_092_NETWORK_DERIVATION_REACHABILITY_CONFIRMED"


# --------------------------------------------------------------------- Arm C
def test_arm_c_assignment_keys_coverage_and_null_pinned() -> None:
    c = _load(RAW)["creative_assignment"]
    ua = c["unique_assignment"]
    assert set(ua) == set(NODE_IDS)
    assert {nid: ua[nid]["transfer_key"] for nid in NODE_IDS} == EXPECTED_ASSIGNED_KEYS
    assert c["assigned_nodes"] == 18
    assert c["distinct_assigned_keys"] == 18
    assert c["assigned_key_reuse"] == 1
    assert c["mean_coverage"] == pytest.approx(0.2958994708994709)
    assert c["min_node_coverage"] == pytest.approx(1 / 6)
    assert c["assigned_dist0"] == 6
    assert c["assigned_dist1"] == 12
    assert c["network_1hop_assigned"] == 12
    null = c["null_baseline"]
    assert null["mean_overall"] == pytest.approx(0.22084516309083976)
    assert null["max_node"] == pytest.approx(0.3761904761904762)
    assert null["gap"] == pytest.approx(0.07505430780863112)
    assert c["mean_coverage"] - null["mean_overall"] == pytest.approx(null["gap"])
    assert c["top1_distinct_keys"] == 9
    assert c["top1_kept"] == 8
    assert c["distinct_best_match_sentences"] == 10
    assert c["distinct_perspective_sentences"] == 37
    assert c["perspective_pair_count"] == 72
    assert c["assigned_philosopher_pair_counts"] == {
        "Leibniz": 18, "Plato": 18, "Spinoza": 18, "Wittgenstein": 18
    }
    assert c["assigned_best_philosophers"] == {"Plato": 9, "Spinoza": 9}
    assert c["dist0_only_assigned"] == 11
    assert c["assigned_uni267_formula_matches"] == 18
    assert c["assigned_uni267_formula_mismatches"] == 0
    proper = c["top1_collisions"]
    assert proper["CPT_6A7245"] == sorted([
        "S06_lemmaR", "S11_seam_mult3", "S12_kfun", "S14_thmA",
        "S15_thmB_mult", "S16_thmC_mult", "S18_thmE",
    ])
    assert proper["CPT_83B9A8"] == sorted(["S01_chebyshev", "S08_traces", "S09_certificate"])
    assert proper["CPT_FCB40C"] == sorted(["S04_mv", "S07_master_assembly"])


def test_arm_c_records_are_quoteheuristic_only() -> None:
    ua = _load(RAW)["creative_assignment"]["unique_assignment"]
    for nid, rec in ua.items():
        assert rec["evidence_tier"] == "quoteHeuristic"
        assert rec["kernel_certified"] is False
        assert set(rec["perspectives"]) == {"Leibniz", "Plato", "Spinoza", "Wittgenstein"}
        assert rec["uni267_formula_matches"] is True
        for phil, prec in rec["perspectives"].items():
            assert prec["raw_substring_exact"] is True
            assert len(prec["sentence"]) >= 40


def test_arm_c_measurements_and_verdict_confirmed() -> None:
    c = _load(RAW)["arm_c_creative_network_transfer_assignment"]["measurements"]
    assert c["min_assigned_nodes"] == 18
    assert c["max_assigned_nodes"] == 18
    assert c["min_distinct_assigned_keys"] == 18
    assert c["max_distinct_assigned_keys"] == 18
    assert c["max_assigned_key_reuse"] == 1
    assert c["min_mean_coverage"] == pytest.approx(0.2958994708994709)
    assert c["min_min_node_coverage"] == pytest.approx(1 / 6)
    assert c["max_null_mean_coverage"] == pytest.approx(0.22084516309083976)
    assert c["max_null_max_node_coverage"] == pytest.approx(0.3761904761904762)
    assert c["min_alignment_gap"] == pytest.approx(0.07505430780863112)
    assert c["min_distinct_best_match_sentences"] == 10
    assert c["max_distinct_best_match_sentences"] == 10
    assert c["min_distinct_perspective_sentences"] == 37
    assert c["min_assigned_philosopher_pairs_each"] == 18
    assert c["min_assigned_best_philosophers"] == 2
    assert c["max_assigned_best_philosophers"] == 2
    assert c["min_top1_distinct_keys"] == 9
    assert c["min_top1_kept"] == 8
    assert c["min_dist0_only_assigned"] == 11
    assert c["min_quote_heuristic_assigned_nodes"] == 18
    assert c["max_kernel_certified_quote_claims"] == 0
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_c_creative_network_transfer_assignment"]["verdict"] == (
        "H_092_CREATIVE_NETWORK_TRANSFER_ASSIGNMENT_CONFIRMED"
    )


# --------------------------------------------------------------------- Arm D
def test_arm_d_transfer_update_and_provenance_pinned() -> None:
    raw = _load(RAW)
    tu = raw["transfer_upgrade"]
    new = tu["new"]
    old = tu["old"]
    up = tu["upgrade"]
    assert new["entries"] == 2241
    assert new["perspective_pairs"] == 8964
    assert new["unique_sentences"] == 2743
    assert new["unique_ratio_per_entry"] == pytest.approx(2743 / 2241)
    assert new["all_four_philosophers"] == 2241
    assert new["perspective_exact_raw_matches"] == 8964
    assert new["perspective_exact_raw_mismatches"] == 0
    assert new["best_match_exact_raw"] == 1765
    assert new["best_match_case_only"] == 246
    assert new["best_match_synthetic_nonraw"] == 230
    assert old["entries"] == 2081
    assert old["perspective_pairs"] == 8324
    assert old["unique_sentences"] == 243
    assert old["unique_ratio_per_entry"] == pytest.approx(243 / 2081)
    assert up["new_only_entries"] == 160
    assert up["new_only_prefixes"] == {"CPT": 9, "DREAM": 12, "LEGACY": 54, "SCIMIND": 85}
    assert up["old_only_entries"] == 0
    assert up["overlap_entries"] == 2081
    assert up["changed_overlap_entries"] == 933
    assert up["changed_overlap_perspectives"] == 933
    assert up["changed_overlap_best_match"] == 927
    assert up["changed_overlap_formula"] == 0
    assert up["changed_overlap_best_score"] == 0
    assert up["changed_overlap_best_philosopher"] == 0
    assert up["direct_anchors_identical_old_new"] == 14
    assert up["direct_anchors_changed_old_new"] == 0


def test_arm_d_measurements_and_verdict_confirmed() -> None:
    d = _load(RAW)["arm_d_transfer_upgrade_and_provenance_control"]["measurements"]
    assert d["min_new_transfer_entries"] == 2241
    assert d["max_new_transfer_entries"] == 2241
    assert d["min_perspective_exact_raw_matches"] == 8964
    assert d["max_perspective_exact_raw_mismatches"] == 0
    assert d["min_direct_anchors_identical_old_new"] == 14
    assert d["max_direct_anchors_changed_old_new"] == 0
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_d_transfer_upgrade_and_provenance_control"]["verdict"] == (
        "H_092_TRANSFER_UPGRADE_PROVENANCE_CONFIRMED"
    )


# --------------------------------------------------------------------- Arm E
def test_arm_e_lean_nodes_and_corpus_summary_pinned() -> None:
    raw = _load(RAW)
    nodes = raw["lean_provenance"]["nodes"]
    assert [n["node_id"] for n in nodes] == NODE_IDS
    assert raw["lean_provenance"]["lean_nodes_present"] == 18
    assert raw["lean_provenance"]["lean_node_probes_matched"] == 18
    for n in nodes:
        assert n["declaration_found"] is True
        assert n["probe_matched"] is True
    cs = raw["lean_provenance"]["corpus_summary"]
    assert cs["n_files"] == 340
    assert cs["n_theorems"] == 4876
    assert cs["n_assumed_props"] == 298
    assert cs["n_sorries"] == 0
    assert cs["n_axioms"] == 0


def test_arm_e_corpus_summary_matches_current_scan() -> None:
    exp086 = _load_module("exp086_for_092", EXP086_TOOL)
    from tests._gtw_snapshot import snapshot_090_092
    summary = snapshot_090_092(exp086.scan(LEAN_DIR))
    raw = _load(RAW)
    cs = raw["lean_provenance"]["corpus_summary"]
    for key in (
        "n_files", "n_theorems", "n_defs", "n_assumed_props",
        "n_sorries", "n_axioms", "n_mathlib_imports",
        "n_files_with_mathlib", "distinct_mathlib_modules",
    ):
        assert cs[key] == summary[key]


def test_arm_e_measurements_and_verdict_confirmed() -> None:
    e = _load(RAW)["arm_e_epistemic_discipline_and_lean_provenance"]["measurements"]
    assert e["min_lean_nodes_present"] == 18
    assert e["min_lean_node_probes_matched"] == 18
    assert e["min_corpus_files"] == 340
    assert e["max_corpus_files"] == 340
    assert e["min_corpus_theorems"] == 4876
    assert e["max_corpus_theorems"] == 4876
    assert e["min_corpus_assumed_props"] == 298
    assert e["max_corpus_assumed_props"] == 298
    assert e["max_corpus_sorries"] == 0
    assert e["max_corpus_axioms"] == 0
    assert e["max_kernel_certified_quote_claims"] == 0
    assert e["min_quote_heuristic_assigned_nodes"] == 18
    assert e["max_circular_proof_claims"] == 0
    assert e["max_real_quantum_or_qpu_claims"] == 0
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_e_epistemic_discipline_and_lean_provenance"]["verdict"] == (
        "H_092_EPISTEMIC_DISCIPLINE_LEAN_PROVENANCE_CONFIRMED"
    )


# --------------------------------------------------------------------- discipline & refs
def test_epistemic_discipline_no_circular_or_quantum_claims() -> None:
    raw = _load(RAW)
    st = raw["epistemic_status"]
    assert st["circular_proof_claimed"] is False
    assert st["real_quantum_or_qpu_claimed"] is False
    assert st["quote_ranking_claims_truth"] is False
    assert st["transfer_side_kernel_certified"] is False
    assert st["creative_experiment_only"] is True
    assert "quoteHeuristic" in st["quote_side"]
    assert "not full RH/GRH" in st["formal_side"]


def test_prereg_and_raw_method_ids_agree() -> None:
    raw = _load(RAW)
    prereg = _load(PREREG)
    assert raw["experiment"] == prereg["experiment"] == "EXPERIMENT 092"
    assert raw["hypothesis_id"] == prereg["hypothesis_id"] == "H-GTW-092"
    method = raw["method"]
    assert method["atom_table_count"] == 31
    assert method["node_count"] == 18
    assert method["allowed_philosophers"] == ["Leibniz", "Plato", "Spinoza", "Wittgenstein"]


def test_independent_reference_graph_and_formula_recompute() -> None:
    """Independent reload of external sources verifies the recorded graph/assignment invariants."""
    root = _external_root()
    transfer = _transfer_path()
    if root is None or transfer is None:
        pytest.skip("external GTW source root or transfer JSON not mounted")
    u267 = json.loads((root / "uni_267_lexicon.json").read_text())
    new = json.loads(transfer.read_text())
    raw = _load(RAW)
    # Independent canonical extraction (first occurrence in numeric level, words before constructs).
    canon = {}
    for lv in sorted(u267, key=int):
        for sec in ("words", "constructs"):
            for name, rec in u267[lv][sec].items():
                canon.setdefault(name, rec)
    assert len(canon) == raw["u267"]["unique_names"] == 2110
    edge_re = re.compile(r"^(PRODUCT|CONTRAST|MERGE)\(([^,]+),([^)]+)\)")
    edges = []
    for name, rec in canon.items():
        m = edge_re.match(rec.get("desc", ""))
        if m:
            edges.append((name, *m.groups()))
    assert len(edges) == raw["u267"]["canonical_edges"] == 2087
    # Assigned keys exist in transfer JSON and match uni_267 canonical formula.
    ua = raw["creative_assignment"]["unique_assignment"]
    for nid, rec in ua.items():
        key = rec["transfer_key"]
        assert key in new
        assert new[key]["formula"] == canon[key]["formula"] == rec["formula"]
    # Uniform null baseline recomputation for one node / overall mean check.
    formula_to_keys = collections.defaultdict(list)
    for k, v in new.items():
        formula_to_keys[v["formula"]].append(k)
    adj = collections.defaultdict(set)
    for parent, _op, a, b in edges:
        adj[parent].update([a, b])
        adj[a].add(parent)
        adj[b].add(parent)
    u286 = json.loads((root / "uni_286_total_semantic_conceptnet.json").read_text())
    script = _load_module("pt_gtw_network_transfer_092_for_ref", SCRIPT)
    reachable = script.build_reachability(
        {
            "canonical": {n: (None, None, rec) for n, rec in canon.items()},
            "dir_children": {},
            "undirected": adj,
        },
        new,
        formula_to_keys,
    )
    # Verify candidate count of S01 independently matches raw.
    nid, _rel, _decl, _probe, atoms = next(n for n in script.NODES if n[0] == "S01_chebyshev")
    cand_keys = set()
    for atom in atoms:
        anc = u286[atom]["a"]
        cand_keys.update(reachable(anc))
    assert len(cand_keys) == raw["creative_assignment"]["candidate_counts"][nid] == 19
    # Recompute coverage for each recorded assignment from atom reachability.
    node_atoms = {n[0]: n[4] for n in script.NODES}
    covered_mean = []
    for nid2, rec in ua.items():
        atoms2 = node_atoms[nid2]
        key = rec["transfer_key"]
        hit_atoms = [a for a in atoms2 if key in reachable(u286[a]["a"])]
        cov = Fraction(len(hit_atoms), len(atoms2))
        assert str(cov) == rec["coverage_fraction"]
        assert cov == Fraction(rec["matched_atoms"] and len(hit_atoms), len(atoms2))
        covered_mean.append(float(cov))
    assert sum(covered_mean) / 18 == pytest.approx(raw["creative_assignment"]["mean_coverage"])
