#!/usr/bin/env python3
"""EXPERIMENT 090 — Raw-Messskript fuer den GTW-/Zitat-Transferdisziplin-Audit.

Dieses Skript entscheidet NICHTS. Es misst die Arme A-E aus den externen
GTW-/Causal-Integrity-Artefakten und dem lokalen Lean-Korpus und schreibt
einen Rohdatensatz (`pt_gtw_transfer_090_raw.json`). Die Einstufung gegen das
eingefrorene Prereg macht `pt_gtw_transfer_090_evaluate.py`.

Aufruf:
    python3 pt_gtw_transfer_090.py
    GTW_SOURCE_ROOT=/pfad GTW_NOTEBOOK=/pfad.ipynb python3 pt_gtw_transfer_090.py

Quelldateien werden ueber SHA-256 identifiziert. Fehlt ein externer Pfad,
bricht das Skript mit einer klaren Meldung ab (kein stiller Platzhalter).
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import sys
import time

import numpy as np

REPO = pathlib.Path(__file__).resolve().parent
LEAN_DIR = REPO / "zeta-23-lean-review"
EXP086_TOOL = REPO / "tools" / "exp086_mathlib_contact.py"

GTW_DEFAULT = pathlib.Path(
    os.environ.get(
        "GTW_SOURCE_ROOT",
        "/run/media/julian/ML3/faizal-rebuttal-gitlab-2/experiments-new-grouped-13778/"
        "group3_p2_5_machine",
    )
)
CAUSAL_DEFAULT = pathlib.Path(
    os.environ.get(
        "GTW_CAUSAL_INTEGRITY_ROOT",
        "/run/media/julian/ML3/faizal-rebuttal/Causal-Integrity",
    )
)
SOC_DEFAULT = pathlib.Path(
    os.environ.get(
        "GTW_SOC_ROOT",
        "/run/media/julian/ML3/faizal-rebuttal-gitlab-2/experiments-new-grouped-13778",
    )
)
NOTEBOOK_DEFAULT = pathlib.Path(
    os.environ.get(
        "GTW_NOTEBOOK",
        "/run/media/julian/ML3/faizal-rebuttal/Causal-Integrity/algo-universe.ipynb",
    )
)

# Fixed audited GTW script list (24 scripts; no hidden file picking).
GTW_SCRIPTS = [
    "uni_204_corrected.py",
    "uni_241_enhanced_gtw_machine.py",
    "uni_243_sympy_gtw_levels.py",
    "uni_266_global_narrative_wick.py",
    "uni_267_global_narrative_wick_optimized.py",
    "uni_267a_multi_source_wick.py",
    "uni_267b_geometric_tokenizer.py",
    "uni_267b_sh_vs_quaternion.py",
    "uni_270_geometric_tokenizer.py",
    "uni_270_semantic_bridge.py",
    "uni_270a_massive_semantic_bridge.py",
    "uni_271_philosophical_projection.py",
    "uni_272_clean_corpus.py",
    "uni_272_concept_clarification.py",
    "uni_272_poly_clarification.py",
    "uni_275_geometric_conceptnet.py",
    "uni_276_massive_conceptnet.py",
    "uni_278_reflexive_global_wick.py",
    "uni_278a_reflexive_formula_wick.py",
    "uni_MASTER_quantum_engine.py",
    "uni_MASTER_quantum_engine_formula.py",
    "uni_MASTER_quantum_engine_json.py",
    "uni_MASTER_breathing_engine.py",
    "uni_MASTER_breathing_engine_formulas.py",
]

QISKIT_IMPORT_RE = re.compile(r"(?im)^\s*(?:from|import)\s+qiskit\b")
QUANTUM_TOKEN_RE = re.compile(
    r"\b(?:qiskit|QuantumCircuit|Statevector|AerSimulator|ibmq|IBMQ|qpu)\b"
)
ZETA_TOKEN_RE = re.compile(
    r"\b(?:zeta|riemann|von_mangoldt|dirichlet|mobius|nontrivial\s+zero)\b",
    re.IGNORECASE,
)

NEW_VERIFIED_MODULES = (
    ("Weil/TransferDisciplineVerified.lean", "transfer"),
    ("Weil/InheritedPhenomenaVerified.lean", "inherited"),
)

N_SEEDS_DIM = 400


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_record(path: pathlib.Path) -> dict:
    return {
        "path": str(path),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def load_exp086():
    spec = importlib.util.spec_from_file_location("exp086_for_090", EXP086_TOOL)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def dimensional_resonance_scores(data: np.ndarray) -> dict[int, float]:
    """Exact reimplementation of uni_241 DimensionalResonance.test_dimensions."""
    data = np.asarray(data, dtype=float)
    out: dict[int, float] = {}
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


def measure_arm_a(src: pathlib.Path) -> dict:
    files = {}
    for name in (
        "uni_267_lexicon.json",
        "uni_272_clarified_lexicon_poly.json",
        "uni_277_clarified_global_lexicon.json",
    ):
        p = src / name
        if not p.is_file():
            raise FileNotFoundError(f"missing GTW lexicon: {p}")
        files[name] = file_record(p)

    # uni_267: 5 levels, words + constructs
    raw267 = json.loads((src / "uni_267_lexicon.json").read_text(encoding="utf-8"))
    word_names, construct_names = set(), set()
    word_entries = construct_entries = 0
    all_formulas: set[str] = set()
    zero_entries = 0
    promoted_words = 0
    promoted_zero_words = 0
    for _lvl, block in raw267.items():
        for word, item in block.get("words", {}).items():
            word_entries += 1
            word_names.add(word)
            f = str(item.get("formula", "")).strip()
            all_formulas.add(f)
            if f == "0":
                zero_entries += 1
            if "PROMOTED" in str(item.get("desc", "")):
                promoted_words += 1
                if f == "0":
                    promoted_zero_words += 1
        for cname, item in block.get("constructs", {}).items():
            construct_entries += 1
            construct_names.add(cname)
            f = str(item.get("formula", "")).strip()
            all_formulas.add(f)
            if f == "0":
                zero_entries += 1

    # uni_272: 2081 entries x 4 philosopher perspectives
    raw272 = json.loads(
        (src / "uni_272_clarified_lexicon_poly.json").read_text(encoding="utf-8")
    )
    formulas272: set[str] = set()
    sentences: list[str] = []
    per_phil: dict[str, list[str]] = collections.defaultdict(list)
    for _key, entry in raw272.items():
        formulas272.add(str(entry.get("formula")))
        for phil, pv in entry.get("perspectives", {}).items():
            sent = pv.get("sentence") if isinstance(pv, dict) else str(pv)
            sentences.append(str(sent))
            per_phil[phil].append(str(sent))
    uniq_sentences = set(sentences)
    quote_ratio = len(uniq_sentences) / len(raw272) if raw272 else 0.0
    top_sentence, top_sentence_count = (
        collections.Counter(sentences).most_common(1)[0] if sentences else ("", 0)
    )
    per_phil_stats = {}
    for phil, arr in sorted(per_phil.items()):
        c = collections.Counter(arr)
        top_cnt = c.most_common(1)[0][1] if arr else 0
        per_phil_stats[phil] = {
            "pairs": len(arr),
            "unique_sentences": len(c),
            "top_sentence_count": top_cnt,
            "top_sentence_share": round(top_cnt / len(arr), 6) if arr else 0.0,
        }

    # uni_277: 5000 entries, definitions
    raw277 = json.loads(
        (src / "uni_277_clarified_global_lexicon.json").read_text(encoding="utf-8")
    )
    defs = collections.Counter(str(v.get("definition")) for v in raw277.values())
    top_def, top_def_count = defs.most_common(1)[0]
    top_def_share = top_def_count / len(raw277) if raw277 else 0.0
    phil277 = collections.Counter(str(v.get("philosopher")) for v in raw277.values())
    type277 = collections.Counter(str(v.get("type")) for v in raw277.values())

    return {
        "files": files,
        "uni_267": {
            "levels": len(raw267),
            "word_entries": word_entries,
            "construct_entries": construct_entries,
            "total_entries": word_entries + construct_entries,
            "unique_word_names": len(word_names),
            "unique_constructs": len(construct_names),
            "unique_total_formulas": len(all_formulas),
            "zero_formula_entries": zero_entries,
            "promoted_words": promoted_words,
            "promoted_zero_formula_words": promoted_zero_words,
        },
        "uni_272": {
            "entries": len(raw272),
            "unique_formulas": len(formulas272),
            "perspective_pairs": len(sentences),
            "unique_sentences": len(uniq_sentences),
            "quote_unique_ratio_per_entry": quote_ratio,
            "top_sentence": top_sentence[:120],
            "top_sentence_count": top_sentence_count,
            "top_sentence_share_per_pair": round(top_sentence_count / len(sentences), 6)
            if sentences
            else 0.0,
            "per_philosopher": per_phil_stats,
        },
        "uni_277": {
            "entries": len(raw277),
            "unique_definitions": len(defs),
            "top_definition": top_def[:160],
            "top_definition_count": top_def_count,
            "top_definition_share": round(top_def_share, 6),
            "philosophers": dict(sorted(phil277.items())),
            "types": dict(sorted(type277.items())),
        },
        "measurements": {
            "max_quote_unique_ratio_per_entry": quote_ratio,
            "max_unique_definitions": len(defs),
            "min_top_definition_share": top_def_share,
            "min_promoted_zero_words": promoted_zero_words,
        },
    }


def measure_arm_b(src: pathlib.Path) -> dict:
    presented = []
    total_qiskit = total_quantum = total_zeta = 0
    per_file = {}
    for name in GTW_SCRIPTS:
        p = src / name
        if not p.is_file():
            raise FileNotFoundError(f"missing GTW script: {p}")
        presented.append(name)
        text = p.read_text(encoding="utf-8", errors="ignore")
        nq = len(QISKIT_IMPORT_RE.findall(text))
        nqu = len(QUANTUM_TOKEN_RE.findall(text))
        nz = len(ZETA_TOKEN_RE.findall(text))
        total_qiskit += nq
        total_quantum += nqu
        total_zeta += nz
        per_file[name] = {
            "sha256": sha256_file(p),
            "qiskit_import_lines": nq,
            "quantum_token_hits": nqu,
            "zeta_token_hits": nz,
        }
    # Count all audited files (fixed list, all present -> 24)
    return {
        "audited_scripts": presented,
        "per_file": per_file,
        "measurements": {
            "min_audited_scripts": len(presented),
            "max_qiskit_import_lines": total_qiskit,
            "max_quantum_token_hits": total_quantum,
            "max_zeta_token_hits": total_zeta,
        },
    }


def measure_arm_c(src: pathlib.Path) -> dict:
    src241 = src / "uni_241_enhanced_gtw_machine.py"
    text241 = src241.read_text(encoding="utf-8")
    hardcoded_hits = text241.count("if has_conservation and best_dim == 8:")
    hardcoded_grade_a = text241.count('grade = "A"')

    # Logged Phase-3 dimension fitness values from the real uni_241 run
    log241 = (src / "uni_241_enhanced_gtw_machine.log.txt").read_text(
        encoding="utf-8", errors="ignore"
    )
    logged_dims = {}
    for dim in (4, 6, 8):
        m = re.search(rf"^\s*{dim}D:\s*([0-9.]+)", log241, re.M)
        if m:
            logged_dims[str(dim)] = float(m.group(1))

    iid_wins: collections.Counter[int] = collections.Counter()
    perm_wins: collections.Counter[int] = collections.Counter()
    row8_wins: collections.Counter[int] = collections.Counter()
    fixed_lin = np.linspace(0.0, 1.0, 800)

    for seed in range(N_SEEDS_DIM):
        rng = np.random.default_rng(seed)
        # 1) iid standard normal trace, 800 values
        iid = rng.standard_normal(800)
        scores = dimensional_resonance_scores(iid)
        iid_wins[max(scores, key=scores.get)] += 1

        # 2) random permutation of linspace(0, 1, 800)
        perm = rng.permutation(fixed_lin)
        scores_p = dimensional_resonance_scores(perm)
        perm_wins[max(scores_p, key=scores_p.get)] += 1

        # 3) row-aligned 8D state history using the uni_241 WittgensteinMachine step
        state = rng.standard_normal(8)
        hist = [state.copy() for _ in range(50)]
        for _ in range(50):
            inp = rng.standard_normal(8) * 0.1
            actual = np.tanh(
                0.9 * state
                + 0.3 * np.sin(state)
                + 0.2 * inp
                + 0.05 * np.roll(state, 1)
                + 0.02 * rng.standard_normal(8)
            )
            state = actual
            hist.append(state.copy())
        scores_h = dimensional_resonance_scores(np.array(hist).flatten())
        row8_wins[max(scores_h, key=scores_h.get)] += 1

    iid_8d_frac = iid_wins[8] / N_SEEDS_DIM
    perm_8d_frac = perm_wins[8] / N_SEEDS_DIM
    row8_8d_frac = row8_wins[8] / N_SEEDS_DIM

    return {
        "source": file_record(src241),
        "log": file_record(src / "uni_241_enhanced_gtw_machine.log.txt"),
        "logged_dim_fitness": logged_dims,
        "hardcoded_synthesis_rule": {
            "rule": "if has_conservation and best_dim == 8:",
            "occurrences": hardcoded_hits,
            "grade_A_assignments": hardcoded_grade_a,
        },
        "baseline_n_seeds": N_SEEDS_DIM,
        "iid_winners": {str(k): int(v) for k, v in sorted(iid_wins.items())},
        "permuted_winners": {str(k): int(v) for k, v in sorted(perm_wins.items())},
        "row8_history_winners": {str(k): int(v) for k, v in sorted(row8_wins.items())},
        "measurements": {
            "max_iid_8d_win_fraction": iid_8d_frac,
            "max_permuted_8d_win_fraction": perm_8d_frac,
            "min_row8_history_8d_win_fraction": row8_8d_frac,
            "min_n_seeds": N_SEEDS_DIM,
            "min_hardcoded_synthesis_occurrences": hardcoded_hits,
        },
    }


def _parse_log_conclusion(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="ignore")
    status = "UNKNOWN"
    for token in ("CORROBORATED", "FALSIFIED", "AMBIGUOUS"):
        if f"CONCLUSION: {token}" in text:
            status = token
            break
    grade_m = re.search(r"EVIDENCE GRADE:\s*([A-F])", text)
    p_m = re.search(r"P-VALUE:\s*([-0-9.eE]+)", text)
    null_m = re.search(r"Null Hypothesis Result:\s*\{'([^']+)':\s*np\.float64\(([-0-9.eE]+)\)", text)
    alt_m = re.search(r"Alternative Hypothesis Result:\s*\{'([^']+)':\s*np\.float64\(([-0-9.eE]+)\)", text)
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "conclusion": status,
        "evidence_grade": grade_m.group(1) if grade_m else None,
        "p_value": float(p_m.group(1)) if p_m else None,
        "null_metric": null_m.group(1) if null_m else None,
        "null_value": float(null_m.group(2)) if null_m else None,
        "alt_metric": alt_m.group(1) if alt_m else None,
        "alt_value": float(alt_m.group(2)) if alt_m else None,
    }


def measure_arm_d(src: pathlib.Path, causal: pathlib.Path, soc: pathlib.Path) -> dict:
    # --- Inquiry 23 notebook cell 50 ---
    nb_path = pathlib.Path(
        os.environ.get("GTW_NOTEBOOK", str(causal / "algo-universe.ipynb"))
    )
    if not nb_path.is_file():
        raise FileNotFoundError(f"missing notebook: {nb_path}")
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    inquiry23 = None
    for idx, cell in enumerate(nb.get("cells", [])):
        cell_src = "".join(cell.get("source", []))
        if "FACRM INQUIRY 23" in cell_src:
            outputs = []
            for o in cell.get("outputs", []):
                if "text" in o:
                    outputs.append("".join(o["text"]))
                elif "data" in o and "text/plain" in o["data"]:
                    outputs.append("".join(o["data"]["text/plain"]))
            joined = "\n".join(outputs)
            inq_m = re.search(r"Final Innovation Rate \(Inquisition\):\s*([0-9.]+)", joined)
            lib_m = re.search(r"Final Innovation Rate \(Liberalism\):\s*([0-9.]+)", joined)
            per_m = re.search(r"Instability in Phase 1 \(Permissive\):\s*([0-9.]+)", joined)
            result_m = re.search(r"RESULT:\s*([A-Z]+)", joined)
            inquiry23 = {
                "cell_index": idx,
                "notebook": str(nb_path),
                "notebook_sha256": sha256_file(nb_path),
                "final_innovation_inquisition": float(inq_m.group(1)) if inq_m else None,
                "final_innovation_liberalism": float(lib_m.group(1)) if lib_m else None,
                "instability_phase1_permissive": float(per_m.group(1)) if per_m else None,
                "result_token": result_m.group(1) if result_m else None,
                "raw_tail": joined.strip().splitlines()[-8:],
            }
            break
    if inquiry23 is None:
        raise RuntimeError("FACRM INQUIRY 23 cell not found in notebook")

    # --- Curated logs ---
    logs = {
        "galileo_13": _parse_log_conclusion(soc / "group4_sociology" / "13_galileo_test.log.txt"),
        "ego_125": _parse_log_conclusion(soc / "group3_psychology" / "125_ego_genesis.log.txt"),
        "binding_161": _parse_log_conclusion(
            soc / "group1_theoretical_physics" / "161_binding_problem.log.txt"
        ),
        "swift_99": _parse_log_conclusion(soc / "group5_biology" / "99_swift_hohenberg.log.txt"),
    }

    # Number of curated logs that are FALSIFIED or AMBIGUOUS
    fab = sum(
        1
        for rec in logs.values()
        if rec["conclusion"] in {"FALSIFIED", "AMBIGUOUS"}
    ) + (1 if inquiry23["result_token"] == "FALSIFIED" else 0)

    # --- psychomotor source scan (.py and .log.txt in curated experiment roots) ---
    psycho_hits = []
    scanned = 0
    for root in (soc, causal):
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            if p.is_file() and (p.suffix == ".py" or p.name.endswith(".log.txt")):
                scanned += 1
                if "psychomotor" in p.read_text(encoding="utf-8", errors="ignore").lower():
                    psycho_hits.append(str(p))

    # --- 126a manual score hardcoding ---
    src126a = causal / "126a.py.txt.py"
    text126a = src126a.read_text(encoding="utf-8", errors="ignore")
    score10_occ = len(re.findall(r"score\s*=\s*10", text126a))
    force_diff_occ = len(re.findall(r"-sp\.diff\(V,\s*phi\)", text126a))

    inq_rate = max(
        v
        for v in (
            inquiry23["final_innovation_inquisition"],
            inquiry23["final_innovation_liberalism"],
        )
        if v is not None
    )
    swift_null = logs["swift_99"]["null_value"]
    swift_alt = logs["swift_99"]["alt_value"]

    return {
        "inquiry23": inquiry23,
        "logs": logs,
        "psychomotor_scan": {
            "files_scanned": scanned,
            "hits": psycho_hits,
        },
        "mod126a": {
            "source": file_record(src126a),
            "log": file_record(causal / "126a.log.txt"),
            "score10_occurrences": score10_occ,
            "force_diff_occurrences": force_diff_occ,
        },
        "measurements": {
            "min_falsified_or_ambiguous_logs": fab,
            "max_psychomotor_source_hits": len(psycho_hits),
            "min_hardcoded_score10_occurrences": score10_occ,
            "max_inquiry23_innovation_rate": inq_rate,
            "max_swift_null_variance": swift_null,
            "min_swift_alt_variance": swift_alt,
        },
    }


def measure_arm_e() -> dict:
    exp086 = load_exp086()
    summary = exp086.scan(LEAN_DIR)
    per_file = {rec["file"]: rec for rec in summary["per_file"]}
    transfer = per_file.get("Weil/TransferDisciplineVerified.lean")
    inherited = per_file.get("Weil/InheritedPhenomenaVerified.lean")
    present = sum(
        1 for name, _kind in NEW_VERIFIED_MODULES if (LEAN_DIR / "Zeta23" / name).is_file()
    )
    new_sorries = (
        (transfer["sorries"] if transfer else 0)
        + (inherited["sorries"] if inherited else 0)
    )
    new_axioms = (
        (transfer["axioms"] if transfer else 0)
        + (inherited["axioms"] if inherited else 0)
    )
    transfer_theorems = transfer["theorems"] if transfer else 0
    inherited_theorems = inherited["theorems"] if inherited else 0
    return {
        "new_modules": {
            "Weil/TransferDisciplineVerified.lean": transfer,
            "Weil/InheritedPhenomenaVerified.lean": inherited,
        },
        "corpus_summary": {
            "n_files": summary["n_files"],
            "n_theorems": summary["n_theorems"],
            "n_defs": summary["n_defs"],
            "n_assumed_props": summary["n_assumed_props"],
            "n_sorries": summary["n_sorries"],
            "n_axioms": summary["n_axioms"],
            "n_mathlib_imports": summary["n_mathlib_imports"],
            "n_files_with_mathlib": summary["n_files_with_mathlib"],
            "distinct_mathlib_modules": summary["distinct_mathlib_modules"],
        },
        "measurements": {
            "min_new_verified_modules": present,
            "max_new_modules_sorries": new_sorries,
            "max_new_modules_axioms": new_axioms,
            "min_transfer_theorems": transfer_theorems,
            "min_inherited_theorems": inherited_theorems,
            "min_corpus_theorems": summary["n_theorems"],
            "min_corpus_files": summary["n_files"],
            "max_corpus_assumed_props": summary["n_assumed_props"],
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-root", default=str(GTW_DEFAULT))
    ap.add_argument("--causal-root", default=str(CAUSAL_DEFAULT))
    ap.add_argument("--soc-root", default=str(SOC_DEFAULT))
    ap.add_argument("--out", default=str(REPO / "pt_gtw_transfer_090_raw.json"))
    args = ap.parse_args()

    src = pathlib.Path(args.source_root)
    causal = pathlib.Path(args.causal_root)
    soc = pathlib.Path(args.soc_root)
    for label, p in (("GTW source root", src), ("Causal-Integrity root", causal), ("Sociology root", soc)):
        if not p.is_dir():
            sys.exit(f"FATAL: {label} not found: {p}")

    record: dict = {
        "experiment": "EXPERIMENT 090",
        "hypothesis_id": "H-GTW-090",
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source_root": str(src),
        "causal_root": str(causal),
        "soc_root": str(soc),
        "note": "RAW record. Contains measurements and source hashes only, no verdicts. "
                "Verdicts are assigned in pt_gtw_transfer_090_evaluate.py against the frozen prereg.",
    }

    print("[Arm A] GTW lexicon collapse ...")
    record["arm_a_gtw_lexicon_collapse"] = measure_arm_a(src)
    print("  ", record["arm_a_gtw_lexicon_collapse"]["measurements"])

    print("[Arm B] GTW quantum/zeta token scan ...")
    record["arm_b_gtw_no_quantum_or_zeta_channel"] = measure_arm_b(src)
    print("  ", record["arm_b_gtw_no_quantum_or_zeta_channel"]["measurements"])

    print("[Arm C] dimensional resonance bases ...")
    record["arm_c_dimresonance_artifact"] = measure_arm_c(src)
    print("  ", record["arm_c_dimresonance_artifact"]["measurements"])

    print("[Arm D] inherited evidence logs ...")
    record["arm_d_inherited_evidence_status"] = measure_arm_d(src, causal, soc)
    print("  ", record["arm_d_inherited_evidence_status"]["measurements"])

    print("[Arm E] Lean transfer discipline scanner ...")
    record["arm_e_lean_transfer_discipline"] = measure_arm_e()
    print("  ", record["arm_e_lean_transfer_discipline"]["measurements"])

    out = pathlib.Path(args.out)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\n-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
