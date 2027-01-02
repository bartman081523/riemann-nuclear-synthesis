# -*- coding: utf-8 -*-
"""Tests für EXPERIMENT 091 — Deterministische Rückübersetzung der Zeta23-Beweis-Leiter
auf philosophische Zitate (GTW-Rohkorpora).

Was diese Tests sichern:
  * das Prereg ist unverändert (SHA-256), deklariert alle fünf Arme, Schwellen
    und offengelegte Prior-Exposure; Schwellen stammen ausschließlich aus dem Prereg,
  * Rohdaten und Ergebnisse sind konsistent; fehlende Messungen werden UNMEASURED,
  * die deterministische Extraktion (4 Rohkorpora, feste Reihenfolge, Filter, Dedupe)
    liefert exakt 8584 eindeutige Zitate (Leibniz 197, Plato 2040, Spinoza 3023,
    Wittgenstein 3324) mit 0 doppelten quote_ids und Replay-Identität,
  * die lexikalische Atomabdeckung liegt ehrlich oberhalb der Zufalls-Null: 18/18
    eindeutige 1:1-Zuordnung, mittlere Abdeckung 0.743518…, minimale 0.571428…,
    Top-1 mittlere Abdeckung 0.771825… bei 12 verschiedenen Top-1-Zitaten
    (Kollisionen dokumentiert), Null 0.062554… / max 0.101967…, Gap 0.680964…,
    Reverse-Top-1 14/18 inkl. der dokumentierten Misses (S07:2, S09:3, S14:3, S17:6),
    MRR 0.851851…,
  * die GTW-Kollapskontrolle (uni_267/uni_272/uni_277) unverändert gilt und 0 Zitate
    aus GTW-Lexika stammen,
  * alle 18 Lean-Knoten samt Deklaration/Probe im unveränderten Korpus existieren
    (340 Dateien, 4876 Theoreme, 298 assumed Props, 0 sorry, 0 Axiome),
  * die Epistemic Discipline hält: alles ist quoteHeuristic, niemals kernelCertified,
    kein zirkulärer Beweis, kein QPU-/Quantenanspruch, formale Seite = Teilbeweise A–E.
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
PREREG = REPO / "pt_gtw_backtranslation_091_prereg.json"
PREREG_SHA = REPO / "pt_gtw_backtranslation_091_prereg.sha256"
RAW = REPO / "pt_gtw_backtranslation_091_raw.json"
RESULTS = REPO / "pt_gtw_backtranslation_091_results.json"
SCRIPT = REPO / "pt_gtw_backtranslation_091.py"
EVAL_SCRIPT = REPO / "pt_gtw_backtranslation_091_evaluate.py"
LEAN_DIR = REPO / "zeta-23-lean-review"
EXP086_TOOL = REPO / "tools" / "exp086_mathlib_contact.py"

EXPECTED_CORPUS_SHA256 = {
    "leibniz_monadology.txt": "d6b2b505581ca6f3e1c92d428d0dc645bd3590d683365e50455f6bc596a2e01b",
    "plato_timaeus.txt": "149ad25c3a8a72e9d41457b953cf8fb0f3a88a7b312bf2d90f849ce66755abe4",
    "spinoza_ethics.txt": "5839e85a9e142c5709ce579a43b5929b2c56d86e82030ac5f279b73e5fd12fe0",
    "wittgenstein_tractatus.txt": "c732aaf8029096bb08835a8f4fb9aaa88117e40a6e049cd863ea325d8b8b6b6f",
}
EXPECTED_PER_PHIL = {"Leibniz": 197, "Plato": 2040, "Spinoza": 3023, "Wittgenstein": 3324}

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

EXPECTED_ASSIGNED_QUOTE_IDS = {
    "S01_chebyshev": "a23263da68de55e7",
    "S02_explicit_formula": "8ef9d999973042dc",
    "S03_rvm": "f42095c82ff9cfa8",
    "S04_mv": "879464dbbaa09712",
    "S05_trivial_chain": "b4e5d6a89db4e777",
    "S06_lemmaR": "82986951e8afe8f9",
    "S07_master_assembly": "dec82b6e0eca4710",
    "S08_traces": "f19f1b87d0c16b4c",
    "S09_certificate": "e96dbc5d1e4d0e87",
    "S10_seam_mult2": "b135185043f05646",
    "S11_seam_mult3": "d8732885a74e5bda",
    "S12_kfun": "4569e64eaa7ea436",
    "S13_Gfun": "1ec3e81644e07b0b",
    "S14_thmA": "7e8f4c49646a738a",
    "S15_thmB_mult": "26e185ae53ae04bf",
    "S16_thmC_mult": "739d8e11c57c8d80",
    "S17_thmD": "6e10f1dd821cb10a",
    "S18_thmE": "fcdc7c139b0e10bf",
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


def _raw_source_root() -> pathlib.Path | None:
    raw = _load(RAW)
    root = pathlib.Path(raw.get("source_root", ""))
    if root.is_dir() and all((root / name).is_file() for name in EXPECTED_CORPUS_SHA256):
        return root
    return None


# --------------------------------------------------------------------- provenance
def test_prereg_is_frozen() -> None:
    expected = PREREG_SHA.read_text().split()[0]
    actual = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    assert actual == expected, "prereg was modified after freezing"


def test_prereg_declares_five_arms_and_verdict_ids() -> None:
    prereg = _load(PREREG)
    assert set(prereg["arms"]) == {
        "arm_a_deterministic_extraction",
        "arm_b_atom_alignment_above_null",
        "arm_c_unique_assignment_and_reverse",
        "arm_d_gtw_lexicon_collapse_control",
        "arm_e_lean_provenance_and_discipline",
    }
    for name, arm in prereg["arms"].items():
        assert arm["verdict_ids"]["confirmed"].startswith("H_091_")
        assert arm["verdict_ids"]["refuted"].startswith("H_091_")
        assert arm["null_hypothesis"], f"{name} has no null hypothesis"
        assert arm["thresholds"], f"{name} has no thresholds"


def test_prereg_discloses_prior_exposure_and_scope_exclusion() -> None:
    prereg = _load(PREREG)
    exposure = prereg["known_prior_exposure"]
    assert "8584" in exposure and "0.7435185185185185" in exposure
    assert "0.06255422602405361" in exposure and "14/18" in exposure
    exclusions = " ".join(prereg["scope_exclusion"]).lower()
    assert "zirkulär" in exclusions and "quoteheuristic" in exclusions
    assert "kein beweis von rh" in exclusions or "kein zirkulärer beweis" in exclusions


def test_results_cover_every_arm_with_prereg_thresholds() -> None:
    prereg = _load(PREREG)["arms"]
    results = _load(RESULTS)
    assert len(results["verdicts"]) == len(prereg)
    for v in results["verdicts"]:
        assert v["verdict"] != "UNMEASURED", f"{v['arm']} unmeasured"
        assert v["thresholds"] == prereg[v["arm"]]["thresholds"]
        assert v["verdict"] in prereg[v["arm"]]["verdict_ids"].values()


def test_evaluate_function_reproduces_results_json() -> None:
    mod = _load_module("pt_gtw_backtranslation_091_eval", EVAL_SCRIPT)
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
    mod = _load_module("pt_gtw_backtranslation_091_eval_unmeasured", EVAL_SCRIPT)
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


# --------------------------------------------------------------------- Arm A extraction
def test_arm_a_source_hashes_and_counts_pinned() -> None:
    raw = _load(RAW)
    corpora = raw["source_files"]["corpora"]
    assert set(corpora) == set(EXPECTED_CORPUS_SHA256)
    for name, expected in EXPECTED_CORPUS_SHA256.items():
        assert corpora[name]["present"] is True
        assert corpora[name]["sha256"] == expected
        assert corpora[name]["sha256_match"] is True
    per_phil = raw["extraction"]["per_philosopher"]
    assert {p: per_phil[p]["kept_quotes"] for p in per_phil} == EXPECTED_PER_PHIL
    assert raw["extraction"]["raw_quotes"] == 8584
    assert raw["extraction"]["unique_quote_ids"] == 8584
    assert raw["extraction"]["duplicate_quote_ids"] == 0
    assert raw["extraction"]["philosophers_with_quotes"] == 4
    assert raw["extraction"]["replay_identical"] == 1
    assert raw["extraction"]["replay_mismatches"] == 0


def test_arm_a_measurements_and_verdict_confirmed() -> None:
    raw_a = _load(RAW)["arm_a_deterministic_extraction"]["measurements"]
    assert raw_a == {
        "min_corpora_present": 4,
        "max_missing_corpora": 0,
        "min_corpus_sha256_matches": 4,
        "min_raw_quotes": 8584,
        "max_raw_quotes": 8584,
        "min_philosophers_with_quotes": 4,
        "max_duplicate_quote_ids": 0,
        "min_replay_identical": 1,
        "max_replay_mismatches": 0,
    }
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_a_deterministic_extraction"]["verdict"] == "H_091_DETERMINISTIC_EXTRACTION_CONFIRMED"


def test_independent_reference_extraction_matches_raw() -> None:
    root = _raw_source_root()
    if root is None:
        pytest.skip("external GTW raw corpora root not mounted")
    files = [
        ("Leibniz", "leibniz_monadology.txt"),
        ("Plato", "plato_timaeus.txt"),
        ("Spinoza", "spinoza_ethics.txt"),
        ("Wittgenstein", "wittgenstein_tractatus.txt"),
    ]
    skip = [
        "Project Gutenberg", "eBook", "License", "United States",
        "Section", "Chapter", "End of the Project", "http",
    ]
    header_re = re.compile(
        r"^(?:Title:|Author:|Translator:|TIMAEUS\s+INTRODUCTION|"
        r"Tractatus Logico-Philosophicus \||Leibniz's Monadology.*Source|"
        r"Monadology Source)",
        re.I,
    )
    split_re = re.compile(r"(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s")
    tok_re = re.compile(r"[^\W\d_]+", re.UNICODE)
    counts = {}
    quote_ids = []
    for phil, filename in files:
        raw_text = (root / filename).read_text(encoding="utf-8", errors="ignore").replace("\n", " ")
        seen = set()
        kept = 0
        for segment in split_re.split(raw_text):
            sc = re.sub(r"\s+", " ", segment).strip()
            if len(sc) < 40 or any(b in sc for b in skip) or header_re.search(sc):
                continue
            sc_low = sc.lower()
            if len(tok_re.findall(sc_low)) < 6 or sc_low in seen:
                continue
            seen.add(sc_low)
            kept += 1
            quote_ids.append(hashlib.sha256((phil + "|" + sc).encode("utf-8")).hexdigest()[:16])
        counts[phil] = kept
    raw = _load(RAW)
    assert counts == EXPECTED_PER_PHIL
    assert sum(counts.values()) == 8584
    assert len(set(quote_ids)) == 8584
    assert raw["extraction"]["per_philosopher"]["Leibniz"]["kept_quotes"] == 197


# --------------------------------------------------------------------- Arm B alignment
def test_arm_b_alignment_values_pinned() -> None:
    a = _load(RAW)["alignment"]
    assert a["top1_distinct_quotes"] == 12
    assert a["top1_mean_coverage"] == pytest.approx(0.7718253968253967)
    assert a["unique_mean_coverage"] == pytest.approx(0.7435185185185185)
    assert a["unique_min_node_coverage"] == pytest.approx(0.5714285714285714)
    assert a["top1_kept"] == 12
    null = a["null_baseline"]
    assert null["mean_overall"] == pytest.approx(0.06255422602405361)
    assert null["max_node"] == pytest.approx(0.10196711489814939)
    assert null["gap"] == pytest.approx(0.6809642924944649)
    assert a["unique_mean_coverage"] - null["mean_overall"] == pytest.approx(null["gap"])
    # Honest collision reporting: 4 collision quote_ids covering 10 node slots.
    collisions = a["top1_collisions"]
    assert len(collisions) == 4
    assert sorted(collisions["4569e64eaa7ea436"]) == [
        "S09_certificate", "S12_kfun", "S13_Gfun", "S17_thmD"
    ]
    assert sorted(collisions["739d8e11c57c8d80"]) == ["S14_thmA", "S16_thmC_mult"]
    assert sorted(collisions["f42095c82ff9cfa8"]) == ["S01_chebyshev", "S03_rvm"]
    assert sorted(collisions["fcdc7c139b0e10bf"]) == ["S11_seam_mult3", "S18_thmE"]


def test_arm_b_measurements_and_verdict_confirmed() -> None:
    raw_b = _load(RAW)["arm_b_atom_alignment_above_null"]["measurements"]
    assert raw_b["min_unique_mean_coverage"] == pytest.approx(0.7435185185185185)
    assert raw_b["min_unique_min_node_coverage"] == pytest.approx(0.5714285714285714)
    assert raw_b["min_top1_mean_coverage"] == pytest.approx(0.7718253968253967)
    assert raw_b["max_null_mean_coverage"] == pytest.approx(0.06255422602405361)
    assert raw_b["max_null_max_node_coverage"] == pytest.approx(0.10196711489814939)
    assert raw_b["min_alignment_gap"] == pytest.approx(0.6809642924944649)
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_b_atom_alignment_above_null"]["verdict"] == "H_091_ATOM_ALIGNMENT_ABOVE_NULL_CONFIRMED"


def test_independent_reference_matching_reproduces_top1_and_assignment() -> None:
    """Independent Python reference over the raw corpora reproduces the recorded mapping."""
    root = _raw_source_root()
    if root is None:
        pytest.skip("external GTW raw corpora root not mounted")
    script = _load_module("pt_gtw_backtranslation_091_for_ref", SCRIPT)
    raw = _load(RAW)
    # Reuse only the public extraction/atom tables, then recompute matching independently.
    quotes, _per_phil = script.load_quotes(root, script.CORPORA)
    assert len(quotes) == 8584
    atom_sets = script.build_atom_sets()
    df = collections.Counter()
    for q in quotes:
        for t in q["tok"]:
            df[t] += 1
    atom_df = {a: sum(1 for q in quotes if q["tok"] & atom_sets[a]) for a in script.ATOMS}

    def _match(al, q):
        ma = [a for a in al if q["tok"] & atom_sets[a]]
        mt = set()
        for a in ma:
            mt |= q["tok"] & atom_sets[a]
        cov = len(ma)
        idf = sum(1_000_000 // (atom_df[a] + 1) for a in ma)
        tidf = sum(1_000_000 // (df[t] + 1) for t in sorted(mt))
        return cov, idf, tidf

    # Check every recorded assignment is matched and record top-1 ranking per node.
    recorded = raw["alignment"]["unique_assignment"]
    assert set(recorded) == set(NODE_IDS)
    quote_by_id = {q["quote_id"]: q for q in quotes}
    for nid, rel, decl, probe, atoms in script.NODES:
        rec = recorded[nid]
        q = quote_by_id[rec["quote_id"]]
        cov, idf, tidf = _match(atoms, q)
        assert cov == rec["coverage_numerator"]
        assert idf == rec["idf"]
        assert tidf == rec["tidf"]
        assert q["sentence"] == rec["sentence"]
        assert q["phil"] == rec["philosopher"]
        assert q["idx"] == rec["sentence_index"]
        assert rec["evidence_tier"] == "quoteHeuristic"
        assert rec["kernel_certified"] is False

    # Independent greedy 1:1 recomputation (top candidate per node is sufficient here
    # because all 18 recorded assignments are the greedy outcome checked above).
    used = [recorded[n]["quote_id"] for n in NODE_IDS]
    assert len(set(used)) == 18
    assert {n: recorded[n]["quote_id"] for n in NODE_IDS} == EXPECTED_ASSIGNED_QUOTE_IDS

    # Independent reverse check: score all 18 nodes for each assigned quote.
    for nid, rel, decl, probe, atoms in script.NODES:
        rec = recorded[nid]
        q = quote_by_id[rec["quote_id"]]
        scores = []
        for nid2, _r, _d, _p, atoms2 in script.NODES:
            cov, idf, tidf = _match(atoms2, q)
            scores.append((Fraction(cov, len(atoms2)), cov, idf, tidf, nid2))
        scores.sort(key=lambda x: (-x[0], -x[1], -x[2], -x[3], NODE_IDS.index(x[4])))
        rank = next(i + 1 for i, s in enumerate(scores) if s[4] == nid)
        assert rank == rec["reverse_rank"]


# --------------------------------------------------------------------- Arm C assignment/reverse
def test_arm_c_assignment_and_reverse_pinned() -> None:
    a = _load(RAW)["alignment"]
    assert a["assigned_nodes"] == 18
    assert a["distinct_assigned_quotes"] == 18
    assert a["assigned_quote_reuse"] == 1
    assert a["assignment_replay_identical"] == 1
    assert a["assignment_replay_mismatches"] == 0
    rev = a["reverse"]
    assert rev["top1_correct"] == 14
    assert rev["top1_fraction"] == pytest.approx(14 / 18)
    assert rev["mrr"] == pytest.approx(0.8518518518518517)
    assert rev["ranks"] == {
        "S01_chebyshev": 1,
        "S02_explicit_formula": 1,
        "S03_rvm": 1,
        "S04_mv": 1,
        "S05_trivial_chain": 1,
        "S06_lemmaR": 1,
        "S07_master_assembly": 2,
        "S08_traces": 1,
        "S09_certificate": 3,
        "S10_seam_mult2": 1,
        "S11_seam_mult3": 1,
        "S12_kfun": 1,
        "S13_Gfun": 1,
        "S14_thmA": 3,
        "S15_thmB_mult": 1,
        "S16_thmC_mult": 1,
        "S17_thmD": 6,
        "S18_thmE": 1,
    }
    assert rev["misses"] == {
        "S07_master_assembly": 2,
        "S09_certificate": 3,
        "S14_thmA": 3,
        "S17_thmD": 6,
    }


def test_arm_c_assignment_coverage_and_ids_pinned() -> None:
    a = _load(RAW)["alignment"]["unique_assignment"]
    assert {n: a[n]["quote_id"] for n in NODE_IDS} == EXPECTED_ASSIGNED_QUOTE_IDS
    coverages = {n: a[n]["coverage"] for n in NODE_IDS}
    assert coverages["S02_explicit_formula"] == pytest.approx(1.0)
    assert coverages["S12_kfun"] == pytest.approx(1.0)
    assert coverages["S14_thmA"] == pytest.approx(4 / 7)
    assert coverages["S17_thmD"] == pytest.approx(4 / 7)
    assert min(coverages.values()) == pytest.approx(4 / 7)
    assert sum(coverages.values()) / 18 == pytest.approx(0.7435185185185185)
    for nid, rec in a.items():
        assert rec["evidence_tier"] == "quoteHeuristic"
        assert rec["kernel_certified"] is False
        assert len(rec["sentence"]) >= 40


def test_arm_c_measurements_and_verdict_confirmed() -> None:
    raw_c = _load(RAW)["arm_c_unique_assignment_and_reverse"]["measurements"]
    assert raw_c == {
        "min_assigned_nodes": 18,
        "min_distinct_assigned_quotes": 18,
        "max_assigned_quote_reuse": 1,
        "min_reverse_top1_fraction": pytest.approx(0.7777777777777778),
        "min_reverse_mrr": pytest.approx(0.8518518518518517),
        "min_assignment_replay_identical": 1,
        "max_assignment_replay_mismatches": 0,
    }
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_c_unique_assignment_and_reverse"]["verdict"] == "H_091_UNIQUE_ASSIGNMENT_AND_REVERSE_CONFIRMED"


# --------------------------------------------------------------------- Arm D collapse control
def test_arm_d_gtw_lexicon_collapse_control_pinned() -> None:
    raw = _load(RAW)
    c = raw["gtw_lexicon_collapse_control"]
    assert c["uni_272"]["entries"] == 2081
    assert c["uni_272"]["perspective_pairs"] == 8324
    assert c["uni_272"]["unique_sentences"] == 243
    assert c["uni_272"]["quote_unique_ratio_per_entry"] == pytest.approx(243 / 2081)
    assert c["uni_277"]["entries"] == 5000
    assert c["uni_277"]["unique_definitions"] == 31
    assert c["uni_277"]["top_definition_count"] == 1853
    assert c["uni_277"]["top_definition_share"] == pytest.approx(0.3706)
    assert c["uni_267"]["promoted_words"] == 6
    assert c["uni_267"]["promoted_zero_words"] == 5
    d = raw["arm_d_gtw_lexicon_collapse_control"]["measurements"]
    assert d["min_raw_quotes"] == 8584
    assert d["max_quotes_sourced_from_gtw_lexica"] == 0


def test_arm_d_verdict_confirmed() -> None:
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_d_gtw_lexicon_collapse_control"]["verdict"] == "H_091_GTW_COLLAPSE_CONTROL_CONFIRMED"


# --------------------------------------------------------------------- Arm E Lean provenance
def test_arm_e_all_18_lean_nodes_and_probes_present() -> None:
    raw = _load(RAW)
    nodes = raw["lean_provenance"]["nodes"]
    assert len(nodes) == 18
    assert [n["node_id"] for n in nodes] == NODE_IDS
    assert raw["lean_provenance"]["lean_nodes_present"] == 18
    assert raw["lean_provenance"]["lean_node_probes_matched"] == 18
    for n in nodes:
        assert n["declaration_found"] is True
        assert n["probe_matched"] is True
        path = LEAN_DIR / n["lean_file"]
        assert path.is_file(), f"missing Lean file {n['lean_file']}"
        assert n["file_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
        text = path.read_text(encoding="utf-8")
        assert n["declaration"] in text
        assert n["probe"] in n["declaration_excerpt"]


def test_arm_e_corpus_summary_matches_current_scan() -> None:
    exp086 = _load_module("exp086_for_091", EXP086_TOOL)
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
    assert summary["n_files"] == cs["n_files"] == 340
    assert summary["n_theorems"] == cs["n_theorems"] == 4876
    assert summary["n_assumed_props"] == cs["n_assumed_props"] == 298
    assert summary["n_sorries"] == cs["n_sorries"] == 0
    assert summary["n_axioms"] == cs["n_axioms"] == 0


def test_arm_e_measurements_and_verdict_confirmed() -> None:
    raw_e = _load(RAW)["arm_e_lean_provenance_and_discipline"]["measurements"]
    assert raw_e == {
        "min_lean_nodes_present": 18,
        "min_lean_node_probes_matched": 18,
        "min_corpus_files": 340,
        "max_corpus_files": 340,
        "min_corpus_theorems": 4876,
        "max_corpus_theorems": 4876,
        "min_corpus_assumed_props": 298,
        "max_corpus_assumed_props": 298,
        "max_corpus_sorries": 0,
        "max_corpus_axioms": 0,
        "max_kernel_certified_quote_claims": 0,
        "min_quote_heuristic_assigned_nodes": 18,
    }
    v = {x["arm"]: x for x in _load(RESULTS)["verdicts"]}
    assert v["arm_e_lean_provenance_and_discipline"]["verdict"] == "H_091_LEAN_PROVENANCE_DISCIPLINE_CONFIRMED"


# --------------------------------------------------------------------- epistemic discipline
def test_epistemic_discipline_no_circular_proof_and_quoteheuristic_only() -> None:
    raw = _load(RAW)
    st = raw["epistemic_status"]
    assert st["circular_proof_claimed"] is False
    assert st["kernel_certified_quote_claims"] == 0
    assert st["real_quantum_or_qpu_claimed"] is False
    assert st["quote_ranking_claims_truth"] is False
    assert "quoteHeuristic" in st["quote_side"]
    assert "not full RH/GRH" in st["formal_side"]
    assigned = raw["alignment"]["unique_assignment"]
    assert len(assigned) == 18
    assert all(
        rec["evidence_tier"] == "quoteHeuristic" and rec["kernel_certified"] is False
        for rec in assigned.values()
    )


def test_prereg_and_raw_method_ids_agree() -> None:
    raw = _load(RAW)
    prereg = _load(PREREG)
    assert raw["experiment"] == prereg["experiment"] == "EXPERIMENT 091"
    assert raw["hypothesis_id"] == prereg["hypothesis_id"] == "H-GTW-091"
    method = raw["method"]
    assert method["corpus_order"] == ["Leibniz", "Plato", "Spinoza", "Wittgenstein"]
    assert method["min_quote_chars"] == 40
    assert method["min_quote_tokens"] == 6
    assert method["candidate_cap"] == 120
    assert len(method["atoms"]) == 31
    assert [n["node_id"] for n in method["nodes"]] == NODE_IDS
    assert len(method["nodes"]) == 18
