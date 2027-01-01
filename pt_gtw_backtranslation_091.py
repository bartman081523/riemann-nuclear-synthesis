#!/usr/bin/env python3
"""EXPERIMENT 091 — Raw-Messskript fuer die deterministische Rueckuebersetzung
der Zeta23-Beweis-Leiter auf philosophische Zitate (GTW-Rohkorpora).

Dieses Skript entscheidet NICHTS. Es misst die Arme A-E aus den vier externen
GTW-Rohkorpora, den drei GTW-Lexika (nur als Kollaps-Kontrolle) und dem lokalen
Lean-4-Korpus und schreibt einen Rohdatensatz (`pt_gtw_backtranslation_091_raw.json`).
Die Einstufung gegen das eingefrorene Prereg macht
`pt_gtw_backtranslation_091_evaluate.py`.

Wichtig (Epistemic Discipline):
  * Die formale Seite sind Zeta23-Teilbeweise der kritischen Linie (18 ausgewaehlte
    Lean-Knoten: Hilfslemmas, Assembly-/Zertifikatskette und Theoreme A-E) —
    KEIN Beweis der vollen Riemann-Hypothese oder GRH.
  * Die Zitatabbildung ist reine lexikalische Heuristik (Atom-Co-Occurrence plus
    IDF-Tie-Break) und traegt ausschliesslich die Evidenzstufe `quoteHeuristic`.
    Sie erhebt KEINEN `kernelCertified`-Anspruch und behauptet keinen zirkulaeren
    Beweis aus Zitaten.
  * Die Extraktion ist deterministisch: feste Dateireihenfolge (Leibniz, Plato,
    Spinoza, Wittgenstein), feste Filter- und Splitterregeln, per-Philosoph-Dedupe
    ueber die lowercased Satzform, stabile 16-Hex-SHA-256-Quote-IDs.

Aufruf:
    python3 pt_gtw_backtranslation_091.py
    GTW_SOURCE_ROOT=/pfad python3 pt_gtw_backtranslation_091.py

Quelldateien werden ueber SHA-256 identifiziert. Fehlt ein externer Pfad oder
eine Lean-Datei, bricht das Skript mit klarer Meldung ab (kein stiller Platzhalter).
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
from fractions import Fraction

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

# Fixed order: deterministic extraction and stable IDF/atom statistics.
CORPORA = [
    ("Leibniz", "leibniz_monadology.txt"),
    ("Plato", "plato_timaeus.txt"),
    ("Spinoza", "spinoza_ethics.txt"),
    ("Wittgenstein", "wittgenstein_tractatus.txt"),
]

# SHA-256 pinned from the audited source files (no silent substitution).
EXPECTED_CORPUS_SHA256 = {
    "leibniz_monadology.txt": "d6b2b505581ca6f3e1c92d428d0dc645bd3590d683365e50455f6bc596a2e01b",
    "plato_timaeus.txt": "149ad25c3a8a72e9d41457b953cf8fb0f3a88a7b312bf2d90f849ce66755abe4",
    "spinoza_ethics.txt": "5839e85a9e142c5709ce579a43b5929b2c56d86e82030ac5f279b73e5fd12fe0",
    "wittgenstein_tractatus.txt": "c732aaf8029096bb08835a8f4fb9aaa88117e40a6e049cd863ea325d8b8b6b6f",
}

GTW_LEXICA = [
    "uni_267_lexicon.json",
    "uni_272_clarified_lexicon_poly.json",
    "uni_277_clarified_global_lexicon.json",
]

SKIP_PHRASES = [
    "Project Gutenberg",
    "eBook",
    "License",
    "United States",
    "Section",
    "Chapter",
    "End of the Project",
    "http",
]

HEADER_RE = re.compile(
    r"^(?:Title:|Author:|Translator:|TIMAEUS\s+INTRODUCTION|"
    r"Tractatus Logico-Philosophicus \||Leibniz's Monadology.*Source|"
    r"Monadology Source)",
    re.IGNORECASE,
)
SPLIT_RE = re.compile(r"(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s")
TOK_RE = re.compile(r"[^\W\d_]+", re.UNICODE)

MIN_QUOTE_CHARS = 40
MIN_QUOTE_TOKENS = 6
CANDIDATE_CAP = 120

# 31 concept atoms with English/German surface trigger tokens (frozen in the
# prereg `known_prior_exposure` and in the prototype; scoring uses set membership).
# Note: the prose of known_prior_exposure says "30 konzeptionelle Atome" (off-by-one
# prose typo); the actual authoritative table below has 31 entries and is unchanged.
ATOMS: dict[str, list[str]] = {
    "ZERO": ["zero", "nothing", "absence", "negation", "empty", "emptiness", "void", "nought", "none", "null", "nichts"],
    "ONE": ["one", "unity", "single", "unitary", "identical", "identity", "same", "undivided", "whole", "eins", "einheit"],
    "MANY": ["many", "multitude", "number", "numbers", "plurality", "collection", "aggregate", "variety", "diversity", "repetition", "plural", "vielheit", "viele"],
    "PART": ["part", "parts", "portion", "member", "members", "mode", "modes", "element", "elements", "component", "components", "teil", "teile"],
    "SIMPLE": ["simple", "indivisible", "uncompounded", "elementary", "atoms", "monad", "monads", "atom", "einfach"],
    "DISTINCT": ["distinct", "different", "differ", "separate", "separated", "various", "diverse", "distinction", "difference", "verschieden"],
    "LINE": ["line", "middle", "midpoint", "half", "centre", "center", "axis", "intermediate", "mean", "equidistant", "between", "linie", "mitte"],
    "LIMIT": ["limit", "limits", "bound", "bounds", "bounded", "finite", "infinite", "unbounded", "terminate", "termination", "boundary", "confine", "endless", "limited", "grenze", "unendlich", "endlich"],
    "ORDER": ["order", "ordered", "arrangement", "rank", "series", "succession", "sequence", "degree", "degrees", "hierarchy", "disposition", "arrange", "successive", "reihe", "ordnung"],
    "PROPORTION": ["proportion", "proportions", "ratio", "ratios", "measure", "measures", "fraction", "equal", "equality", "analogy", "correspondence", "relations", "verhältnis", "gleich"],
    "COUNT": ["count", "counts", "counting", "number", "numbers", "enumerate", "reckon", "calculate", "sum", "sums", "compute", "arithmetic", "enumerated", "reckoning", "calculation", "zahl", "zahlen", "rechnen"],
    "PROOF": ["proof", "proofs", "prove", "proves", "proved", "demonstration", "demonstrate", "deduction", "deduce", "argument", "reasoning", "reason", "establish", "evident", "beweis", "beweisen"],
    "PROPOSITION": ["proposition", "propositions", "theorem", "assertion", "statement", "affirmation", "axiom", "principle", "law", "satz", "sätze"],
    "TRUTH": ["truth", "true", "certainty", "certain", "evident", "evidence", "fact", "reality", "real", "veracity", "falsehood", "error", "wahrheit", "wahr"],
    "FORM": ["form", "forms", "shape", "figure", "structure", "pattern", "species", "nature", "essence", "configuration", "gestalt"],
    "TIME": ["time", "duration", "moment", "eternal", "eternity", "everlasting", "always", "immutable", "permanent", "necessary", "necessity", "succession", "zeit", "ewig"],
    "SUBSTANCE": ["substance", "substances", "being", "existence", "exist", "exists", "ground", "foundation", "entity", "entities", "thing", "things", "independent", "substanz", "ding", "wesen"],
    "CAUSE": ["cause", "causes", "causation", "origin", "source", "produce", "produces", "derive", "effect", "effects", "depends", "ursache"],
    "SYMMETRY": ["same", "equal", "equality", "like", "alike", "correspondence", "reflection", "reciprocal", "symmetry", "agreement", "similar", "resembl", "proportional", "spiegel"],
    "CONTRADICTION": ["contradiction", "contradictory", "impossible", "absurd", "cannot", "negation", "deny", "denied", "opposite", "contrary", "conflict", "inconsistent", "repugnant", "widerspruch"],
    "SIGN": ["sign", "signs", "symbol", "symbols", "mark", "expression", "notation", "word", "words", "name", "names", "language", "propositional", "ideograph", "zeichen"],
    "LOGIC": ["logic", "logical", "inference", "infer", "follows", "follow", "consequence", "consequent", "entail", "implies", "implication", "deductive", "logik", "folge"],
    "OBJECT": ["object", "objects", "thing", "things", "world", "worlds", "universe", "reality", "external", "matter", "body", "gegenstand"],
    "VARIABLE": ["variable", "variables", "unknown", "indeterminate", "arbitrary", "general", "place", "substituted"],
    "FINITE": ["finite", "infinite", "infinity", "unbounded", "boundless", "unlimited", "endless", "terminate", "confined", "unendlich", "endlich"],
    "COMBINE": ["compound", "compounds", "combination", "combine", "composed", "composition", "aggregate", "sum", "whole", "together", "joined", "union", "collection", "aggregatum", "zusammengesetzt"],
    "DIVIDE": ["divide", "divided", "division", "partition", "separate", "separated", "split", "distribute", "distribution", "parts", "portion", "divisible", "divisibility", "teilen"],
    "NECESSITY": ["necessary", "necessarily", "necessity", "possible", "possibility", "contingent", "must", "cannot", "required", "require", "notwendig", "möglich"],
    "SELF": ["self", "itself", "same", "own", "reflection", "reflected", "mirror", "reciprocal"],
    "UNIVERSAL": ["all", "every", "any", "universal", "general", "whatever", "each", "everything"],
    "OPTIMAL": ["best", "optimum", "optimal", "perfect", "greatest", "maximum", "supreme", "exact", "perfect"],
}

# 18 formal proof nodes of the Zeta23 critical-line ladder.
# Each entry: (node_id, lean relative path, declaration name, statement probe, atoms)
NODES: list[tuple[str, str, str, str, list[str]]] = [
    ("S01_chebyshev", "Zeta23/Chebyshev.lean", "chebyshevMertens", "ChebyshevMertens",
     ["COUNT", "LIMIT", "ORDER", "PROOF"]),
    ("S02_explicit_formula", "Zeta23/Final.lean", "zetaEF", "EF_lit",
     ["SYMMETRY", "COUNT", "LOGIC", "PROOF", "SELF"]),
    ("S03_rvm", "Zeta23/Final.lean", "riemannVonMangoldt_zeta", "RiemannVonMangoldt",
     ["COUNT", "ORDER", "LIMIT", "TIME", "LOGIC"]),
    ("S04_mv", "Zeta23/MV/Final.lean", "mv_hilbert", "MVHilbert",
     ["PROPORTION", "ORDER", "LIMIT", "SYMMETRY", "PROOF"]),
    ("S05_trivial_chain", "Zeta23/Statement.lean", "trivial_chain", "N0star",
     ["PART", "MANY", "COUNT", "ORDER", "LOGIC", "DIVIDE"]),
    ("S06_lemmaR", "Zeta23/ZeroSide/TightMult.lean", "lemmaR_tight", "rtrace",
     ["PART", "SIMPLE", "MANY", "COUNT", "PROPORTION", "PROOF"]),
    ("S07_master_assembly", "Zeta23/Weil/MasterAssemblyVerified.lean", "cert_eq_penalties", "penalties",
     ["COUNT", "PART", "PROOF", "PROPOSITION", "TRUTH", "SYMMETRY"]),
    ("S08_traces", "Zeta23/PrimeSideB/Final.lean", "thm_traces", "ThmTracesHyp",
     ["COUNT", "ORDER", "PROPORTION", "LIMIT", "CAUSE"]),
    ("S09_certificate", "Zeta23/Assembly/Certificate.lean", "count_certificate", "lower T",
     ["PROOF", "LIMIT", "COUNT", "PROPORTION", "LOGIC"]),
    ("S10_seam_mult2", "Zeta23/Assembly/SeamMult.lean", "seamA_mult2", "N0s",
     ["SIMPLE", "LINE", "COUNT", "PART", "TRUTH", "DIVIDE"]),
    ("S11_seam_mult3", "Zeta23/Assembly/SeamMult.lean", "seamA_mult3", "Nd",
     ["DISTINCT", "MANY", "COUNT", "PROOF", "TRUTH", "DIVIDE"]),
    ("S12_kfun", "Zeta23/FinalMult.lean", "Hfun_eq_two_sub_kfun", "kfun",
     ["PROPORTION", "COUNT", "LIMIT", "FORM", "SYMMETRY"]),
    ("S13_Gfun", "Zeta23/FinalMult.lean", "Gfun_ge_near_one", "Gfun",
     ["PROPORTION", "LIMIT", "COUNT", "TRUTH", "PROOF", "OPTIMAL"]),
    ("S14_thmA", "Zeta23/Final.lean", "thmA₀", "2 / 3",
     ["PROPORTION", "LINE", "ZERO", "COUNT", "LIMIT", "TRUTH", "DISTINCT"]),
    ("S15_thmB_mult", "Zeta23/FinalMult.lean", "thmB₀_mult", "2 / 3",
     ["PROPORTION", "SIMPLE", "LINE", "ZERO", "COUNT", "TRUTH"]),
    ("S16_thmC_mult", "Zeta23/FinalMult.lean", "thmC₀_mult", "5 / 6",
     ["PROPORTION", "DISTINCT", "MANY", "ZERO", "COUNT", "TRUTH"]),
    ("S17_thmD", "Zeta23/ThmD/Final.lean", "thmD₀", "HD 1",
     ["PROPORTION", "LINE", "LIMIT", "ORDER", "TRUTH", "SYMMETRY", "OPTIMAL"]),
    ("S18_thmE", "Zeta23/ThmE/Mult.lean", "thmE_C₀_mult", "NdistL",
     ["ONE", "PROPORTION", "DISTINCT", "MANY", "TRUTH", "PROOF", "UNIVERSAL"]),
]

# Human-readable labels (documentation only, never used in scoring).
NODE_LABELS = {
    "S01_chebyshev": "Chebyshev/Mertens-Stufe",
    "S02_explicit_formula": "Explizite Formel (zetaEF)",
    "S03_rvm": "Riemann–von Mangoldt (Zeta)",
    "S04_mv": "Montgomery–Vaughan / Hilbert-Ungleichung",
    "S05_trivial_chain": "Triviale Nullstellen-Kette",
    "S06_lemmaR": "Lemma R (TightMult)",
    "S07_master_assembly": "Master-Assembly (Zertifikat = Strafen + Paarquadrat)",
    "S08_traces": "Spuren-Satz (PrimeSideB)",
    "S09_certificate": "Zertifikats-Zaehlung",
    "S10_seam_mult2": "Seam-A-Multiplizitaet c=2 (simple)",
    "S11_seam_mult3": "Seam-A-Multiplizitaet c=3 (distinct)",
    "S12_kfun": "Hfun = 2 - kfun",
    "S13_Gfun": "Gfun-Untergrenze nahe 1",
    "S14_thmA": "Theorem A: 2/3-eps distinct on-line",
    "S15_thmB_mult": "Theorem B_mult: 2/3-eps simple on-line",
    "S16_thmC_mult": "Theorem C_mult: 5/6-eps distinct on-line",
    "S17_thmD": "Theorem D: HD=1-eps (Montgomery-Taylor)",
    "S18_thmE": "Theorem E (Dirichlet-L): 5/6 distinct / 2/3 simple",
}


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_record(path: pathlib.Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha256_file(path)}


def load_exp086():
    spec = importlib.util.spec_from_file_location("exp086_for_091", EXP086_TOOL)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_quotes(root: pathlib.Path, order: list[tuple[str, str]]) -> tuple[list[dict], dict]:
    """Deterministic quote extraction from raw corpora.

    Returns (quotes, per_philosopher_stats). Each quote carries provenance,
    token set, token count and a 16-hex quote_id. Dedupe happens per philosopher
    on the lowercased normalized sentence (first occurrence wins).
    """
    all_quotes: list[dict] = []
    per_phil: dict[str, dict] = {}
    for phil, filename in order:
        path = root / filename
        if not path.is_file():
            raise FileNotFoundError(f"missing raw corpus: {path}")
        raw_text = path.read_text(encoding="utf-8", errors="ignore").replace("\n", " ")
        raw_split_count = len(SPLIT_RE.split(raw_text))
        seen_ph: set[str] = set()
        kept: list[dict] = []
        for idx, segment in enumerate(SPLIT_RE.split(raw_text)):
            sc = re.sub(r"\s+", " ", segment).strip()
            if len(sc) < MIN_QUOTE_CHARS:
                continue
            if any(bad in sc for bad in SKIP_PHRASES):
                continue
            if HEADER_RE.search(sc):
                continue
            sc_low = sc.lower()
            toks = TOK_RE.findall(sc_low)
            if len(toks) < MIN_QUOTE_TOKENS:
                continue
            if sc_low in seen_ph:
                continue
            seen_ph.add(sc_low)
            kept.append(
                {
                    "phil": phil,
                    "source_file": filename,
                    "source_kind": "raw_corpus",
                    "idx": idx,
                    "sentence": sc,
                    "tok": set(toks),
                    "ntok": len(toks),
                    "quote_id": hashlib.sha256((phil + "|" + sc).encode("utf-8")).hexdigest()[:16],
                    "evidence_tier": "quoteHeuristic",
                    "kernel_certified": False,
                }
            )
        per_phil[phil] = {
            "source_file": filename,
            "sha256": sha256_file(path),
            "bytes": path.stat().st_size,
            "raw_split_segments": raw_split_count,
            "kept_quotes": len(kept),
        }
        all_quotes.extend(kept)
    return all_quotes, per_phil


def build_atom_sets() -> dict[str, set[str]]:
    return {a: set(ts) for a, ts in ATOMS.items()}


def match_node(atoms_list: list[str], quote: dict, atom_sets: dict[str, set[str]],
               atom_df: dict[str, int], df: collections.Counter) -> tuple[int, int, int, list[str], list[str]]:
    matched_atoms: list[str] = []
    matched_terms: set[str] = set()
    toks = quote["tok"]
    for atom in atoms_list:
        inter = toks & atom_sets[atom]
        if inter:
            matched_atoms.append(atom)
            matched_terms |= inter
    cov = len(matched_atoms)
    idf = sum(1_000_000 // (atom_df[a] + 1) for a in matched_atoms)
    tidf = sum(1_000_000 // (df[t] + 1) for t in sorted(matched_terms))
    return cov, idf, tidf, matched_atoms, sorted(matched_terms)


def compute_alignment(quotes: list[dict], atom_sets: dict[str, set[str]]):
    """Compute candidates, top-1, unique greedy 1:1 assignment, null, reverse."""
    df: collections.Counter = collections.Counter()
    for quote in quotes:
        for token in quote["tok"]:
            df[token] += 1
    atom_df = {
        atom: sum(1 for quote in quotes if quote["tok"] & atom_sets[atom])
        for atom in ATOMS
    }

    cands: dict[str, list[tuple]] = {}
    null_covs: dict[str, float] = {}
    matched_detail: dict[tuple[str, str], tuple[int, int, int, list[str], list[str]]] = {}

    for nid, _rel, _decl, _probe, atoms_list in NODES:
        scored: list[tuple] = []
        totalcov = 0
        for quote in quotes:
            cov, idf, tidf, ma, mt = match_node(atoms_list, quote, atom_sets, atom_df, df)
            totalcov += cov
            if cov == 0:
                continue
            matched_detail[(nid, quote["quote_id"])] = (cov, idf, tidf, ma, mt)
            scored.append((cov, idf, tidf, -quote["ntok"], quote["phil"], quote["idx"], quote["quote_id"], quote))
        scored.sort(key=lambda x: (-x[0], -x[1], -x[2], x[3], x[4], x[5], x[6]))
        cands[nid] = scored
        null_covs[nid] = totalcov / (len(quotes) * len(atoms_list)) if quotes else 0.0

    # Top-1 per node (collisions are explicitly allowed and diagnosed).
    top1: dict[str, dict] = {}
    top1_collisions: dict[str, list[str]] = collections.defaultdict(list)
    top1_counts: collections.Counter = collections.Counter()
    for nid, _rel, _decl, _probe, atoms_list in NODES:
        if not cands[nid]:
            top1[nid] = {
                "quote_id": None, "philosopher": None, "sentence_index": None,
                "coverage": 0.0, "matched_atoms": [],
            }
            continue
        row = cands[nid][0]
        cov, idf, tidf, negnt, phil, idx, qid, quote = row
        top1_counts[qid] += 1
        top1_collisions[qid].append(nid)
        top1[nid] = {
            "quote_id": qid,
            "philosopher": phil,
            "sentence_index": idx,
            "sentence": quote["sentence"],
            "coverage": cov / len(atoms_list),
            "coverage_numerator": cov,
            "coverage_denominator": len(atoms_list),
            "matched_atoms": matched_detail[(nid, qid)][3],
            "idf": idf,
            "tidf": tidf,
            "ntok": quote["ntok"],
            "evidence_tier": "quoteHeuristic",
        }

    # Unique greedy 1:1 assignment over the top CANDIDATE_CAP+1 candidates per node.
    pairs: list[tuple] = []
    for nid, _rel, _decl, _probe, atoms_list in NODES:
        L = len(atoms_list)
        seenq: set[str] = set()
        for rank, row in enumerate(cands[nid]):
            cov, idf, tidf, negnt, phil, idx, qid, quote = row
            if qid in seenq:
                continue
            seenq.add(qid)
            pairs.append((Fraction(cov, L), cov, idf, tidf, -negnt, phil, idx, qid, nid, rank, row))
            if rank >= CANDIDATE_CAP:
                break
    pairs.sort(key=lambda p: (-p[0], -p[1], -p[2], -p[3], p[4], p[5], p[6], p[7], p[8]))

    assigned: dict[str, tuple] = {}
    used: set[str] = set()
    ucovs: list[float] = []
    keep_top = 0
    for p in pairs:
        ratio, cov, idf, tidf, negnt, phil, idx, qid, nid, rank, row = p
        if nid in assigned or qid in used:
            continue
        assigned[nid] = p
        used.add(qid)
        ucovs.append(float(ratio))
        if cands[nid][0][6] == qid:
            keep_top += 1
        if len(assigned) == len(NODES):
            break

    # Reverse walk: for each assigned quote, score all 18 nodes and find rank.
    node_order = [nid for nid, _rel, _decl, _probe, _atoms in NODES]
    node_atoms = {nid: atoms for nid, _rel, _decl, _probe, atoms in NODES}

    def score_nodes_for_quote(quote: dict) -> list[tuple]:
        out: list[tuple] = []
        for nid2 in node_order:
            al2 = node_atoms[nid2]
            cov, idf, tidf, _ma, _mt = match_node(al2, quote, atom_sets, atom_df, df)
            out.append((Fraction(cov, len(al2)), cov, idf, tidf, nid2))
        out.sort(key=lambda x: (-x[0], -x[1], -x[2], -x[3], node_order.index(x[4])))
        return out

    rev_ranks: dict[str, int] = {}
    top1_correct = 0
    mrr = 0.0
    assigned_records: dict[str, dict] = {}
    for nid, _rel, _decl, _probe, atoms_list in NODES:
        p = assigned.get(nid)
        if p is None:
            continue
        ratio, cov, idf, tidf, negnt, phil, idx, qid, _nid, rank, row = p
        quote = row[7]
        scores = score_nodes_for_quote(quote)
        rev_rank = next(i + 1 for i, s in enumerate(scores) if s[4] == nid)
        rev_ranks[nid] = rev_rank
        top1_correct += int(rev_rank == 1)
        mrr += 1.0 / rev_rank
        matched_atoms = matched_detail[(nid, qid)][3]
        matched_terms = matched_detail[(nid, qid)][4]
        assigned_records[nid] = {
            "node_id": nid,
            "label": NODE_LABELS[nid],
            "atoms": atoms_list,
            "quote_id": qid,
            "philosopher": phil,
            "sentence_index": idx,
            "sentence": quote["sentence"],
            "ntok": quote["ntok"],
            "matched_atoms": matched_atoms,
            "matched_terms": matched_terms,
            "coverage": float(ratio),
            "coverage_numerator": cov,
            "coverage_denominator": len(atoms_list),
            "idf": idf,
            "tidf": tidf,
            "top1": bool(cands[nid][0][6] == qid),
            "candidate_rank": rank + 1,
            "reverse_rank": rev_rank,
            "reverse_top1": bool(rev_rank == 1),
            "evidence_tier": "quoteHeuristic",
            "kernel_certified": False,
        }

    n_nodes = len(NODES)
    top1_mean_cov = (
        sum(cands[nid][0][0] / len(al) for nid, _r, _d, _p, al in NODES if cands[nid]) / n_nodes
        if n_nodes else 0.0
    )
    unique_mean_cov = sum(ucovs) / len(ucovs) if ucovs else 0.0
    unique_min_cov = min(ucovs) if ucovs else 0.0
    null_mean_overall = sum(null_covs.values()) / len(null_covs) if null_covs else 0.0
    null_max_node = max(null_covs.values()) if null_covs else 0.0
    gap = unique_mean_cov - null_mean_overall

    return {
        "df": df,
        "atom_df": atom_df,
        "candidates": cands,
        "top1": top1,
        "top1_mean_coverage": top1_mean_cov,
        "top1_distinct_quotes": len({v["quote_id"] for v in top1.values() if v["quote_id"]}),
        "top1_collisions": {
            qid: sorted(nids)
            for qid, nids in sorted(top1_collisions.items())
            if len(nids) > 1
        },
        "assigned": assigned_records,
        "assigned_nodes": len(assigned_records),
        "distinct_assigned_quotes": len(used),
        "assigned_quote_reuse": max(collections.Counter(used).values()) if used else 0,
        "unique_mean_coverage": unique_mean_cov,
        "unique_min_node_coverage": unique_min_cov,
        "top1_kept": keep_top,
        "null_per_node": null_covs,
        "null_mean_overall": null_mean_overall,
        "null_max_node": null_max_node,
        "alignment_gap": gap,
        "reverse_ranks": rev_ranks,
        "reverse_top1_correct": top1_correct,
        "reverse_top1_fraction": top1_correct / n_nodes if n_nodes else 0.0,
        "reverse_mrr": mrr / n_nodes if n_nodes else 0.0,
        "reverse_misses": {nid: r for nid, r in rev_ranks.items() if r != 1},
    }


def measure_gtw_collapse_control(root: pathlib.Path) -> dict:
    """Independent re-measurement of the EXP 090 collapse pins (control only)."""
    for name in GTW_LEXICA:
        path = root / name
        if not path.is_file():
            raise FileNotFoundError(f"missing GTW lexicon: {path}")
    files = {name: file_record(root / name) for name in GTW_LEXICA}

    raw267 = json.loads((root / "uni_267_lexicon.json").read_text(encoding="utf-8"))
    promoted_words = 0
    promoted_zero_words = 0
    word_entries = 0
    construct_entries = 0
    for _lvl, block in raw267.items():
        for _word, item in block.get("words", {}).items():
            word_entries += 1
            formula = str(item.get("formula", "")).strip()
            if "PROMOTED" in str(item.get("desc", "")):
                promoted_words += 1
                if formula == "0":
                    promoted_zero_words += 1
        for _cname, _item in block.get("constructs", {}).items():
            construct_entries += 1

    raw272 = json.loads((root / "uni_272_clarified_lexicon_poly.json").read_text(encoding="utf-8"))
    sentences: list[str] = []
    for _key, entry in raw272.items():
        for _phil, pv in entry.get("perspectives", {}).items():
            sent = pv.get("sentence") if isinstance(pv, dict) else str(pv)
            sentences.append(str(sent))
    unique_sentences = set(sentences)
    quote_ratio = len(unique_sentences) / len(raw272) if raw272 else 0.0

    raw277 = json.loads((root / "uni_277_clarified_global_lexicon.json").read_text(encoding="utf-8"))
    defs = collections.Counter(str(v.get("definition")) for v in raw277.values())
    _top_def, top_def_count = defs.most_common(1)[0]
    top_def_share = top_def_count / len(raw277) if raw277 else 0.0

    return {
        "files": files,
        "uni_267": {
            "word_entries": word_entries,
            "construct_entries": construct_entries,
            "promoted_words": promoted_words,
            "promoted_zero_words": promoted_zero_words,
        },
        "uni_272": {
            "entries": len(raw272),
            "perspective_pairs": len(sentences),
            "unique_sentences": len(unique_sentences),
            "quote_unique_ratio_per_entry": quote_ratio,
        },
        "uni_277": {
            "entries": len(raw277),
            "unique_definitions": len(defs),
            "top_definition_count": top_def_count,
            "top_definition_share": top_def_share,
        },
    }


def verify_lean_provenance() -> dict:
    exp086 = load_exp086()
    summary = exp086.scan(LEAN_DIR)
    node_records: list[dict] = []
    present = 0
    probes_matched = 0
    for nid, rel, name, probe, atoms in NODES:
        path = LEAN_DIR / rel
        if not path.is_file():
            raise FileNotFoundError(f"missing Lean file for {nid}: {path}")
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        pat = re.compile(r"^(?:private\s+)?(?:theorem|lemma|def)\s+" + re.escape(name) + r"(?=[\s({:])")
        hit = [i for i, line in enumerate(lines) if pat.search(line)]
        if not hit:
            node_records.append(
                {
                    "node_id": nid, "lean_file": rel, "declaration": name, "atoms": atoms,
                    "declaration_found": False, "line": None, "probe": probe,
                    "probe_matched": False, "file_sha256": sha256_file(path),
                }
            )
            continue
        i = hit[0]
        present += 1
        block: list[str] = []
        for j in range(i, min(len(lines), i + 10)):
            block.append(lines[j])
            if ":=" in lines[j] or " where" in lines[j]:
                break
        block_text = "\n".join(block)
        ok = probe in block_text
        if ok:
            probes_matched += 1
        node_records.append(
            {
                "node_id": nid,
                "lean_file": rel,
                "declaration": name,
                "atoms": atoms,
                "declaration_found": True,
                "line": i + 1,
                "probe": probe,
                "probe_matched": ok,
                "file_sha256": sha256_file(path),
                "declaration_excerpt": block_text,
            }
        )
    return {
        "nodes": node_records,
        "lean_nodes_present": present,
        "lean_node_probes_matched": probes_matched,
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
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-root", default=str(GTW_DEFAULT))
    ap.add_argument("--out", default=str(REPO / "pt_gtw_backtranslation_091_raw.json"))
    args = ap.parse_args()

    src = pathlib.Path(args.source_root)
    if not src.is_dir():
        sys.exit(f"FATAL: GTW source root not found: {src}")
    if not LEAN_DIR.is_dir():
        sys.exit(f"FATAL: Lean corpus dir not found: {LEAN_DIR}")

    # --- Arm A/D extraction + corpus hashes ---
    corpora_records = {}
    missing_corpora = 0
    sha_matches = 0
    for _phil, filename in CORPORA:
        path = src / filename
        if not path.is_file():
            missing_corpora += 1
            corpora_records[filename] = {"path": str(path), "present": False, "sha256": None}
            continue
        actual = sha256_file(path)
        expected = EXPECTED_CORPUS_SHA256[filename]
        match = actual == expected
        if match:
            sha_matches += 1
        corpora_records[filename] = {
            "path": str(path),
            "present": True,
            "bytes": path.stat().st_size,
            "sha256": actual,
            "expected_sha256": expected,
            "sha256_match": match,
        }
    if missing_corpora:
        sys.exit(f"FATAL: {missing_corpora} of 4 raw corpora missing under {src}")

    quotes, per_phil = load_quotes(src, CORPORA)
    atom_sets = build_atom_sets()
    normal = compute_alignment(quotes, atom_sets)

    # Replay with reversed philosopher order (must be identical).
    quotes_rev, per_phil_rev = load_quotes(src, list(reversed(CORPORA)))
    reverse = compute_alignment(quotes_rev, atom_sets)

    c_norm = collections.Counter((q["phil"], q["idx"], q["sentence"]) for q in quotes)
    c_rev = collections.Counter((q["phil"], q["idx"], q["sentence"]) for q in quotes_rev)
    replay_mismatches = sum(abs(c_norm[k] - c_rev[k]) for k in set(c_norm) | set(c_rev))
    replay_identical = 1 if (c_norm == c_rev and len(quotes) == len(quotes_rev)) else 0

    # Assignment replay compares node -> quote_id under the two orders.
    assign_map_norm = {nid: rec["quote_id"] for nid, rec in normal["assigned"].items()}
    assign_map_rev = {nid: rec["quote_id"] for nid, rec in reverse["assigned"].items()}
    assignment_replay_mismatches = sum(
        1 for nid, _rel, _decl, _probe, _atoms in NODES
        if assign_map_norm.get(nid) != assign_map_rev.get(nid)
    )
    assignment_replay_identical = (
        1
        if assignment_replay_mismatches == 0
        and len(assign_map_norm) == len(NODES)
        and len(assign_map_rev) == len(NODES)
        else 0
    )

    duplicate_quote_ids = len([q["quote_id"] for q in quotes]) - len({q["quote_id"] for q in quotes})
    philosophers_with_quotes = sum(1 for phil in per_phil if per_phil[phil]["kept_quotes"] > 0)
    non_raw_sources = sum(1 for q in quotes if q.get("source_kind") != "raw_corpus")

    collapse = measure_gtw_collapse_control(src)
    lean = verify_lean_provenance()

    # Evidence-tier discipline on the actual assigned records.
    assigned_records = normal["assigned"]
    quote_heuristic_nodes = sum(
        1 for rec in assigned_records.values()
        if rec["evidence_tier"] == "quoteHeuristic" and not rec["kernel_certified"]
    )
    kernel_certified_quote_claims = sum(
        1 for rec in assigned_records.values()
        if rec["kernel_certified"] or rec["evidence_tier"] == "kernelCertified"
    )

    arm_a_measurements = {
        "min_corpora_present": 4 - missing_corpora,
        "max_missing_corpora": missing_corpora,
        "min_corpus_sha256_matches": sha_matches,
        "min_raw_quotes": len(quotes),
        "max_raw_quotes": len(quotes),
        "min_philosophers_with_quotes": philosophers_with_quotes,
        "max_duplicate_quote_ids": duplicate_quote_ids,
        "min_replay_identical": replay_identical,
        "max_replay_mismatches": replay_mismatches,
    }
    arm_b_measurements = {
        "min_unique_mean_coverage": normal["unique_mean_coverage"],
        "min_unique_min_node_coverage": normal["unique_min_node_coverage"],
        "min_top1_mean_coverage": normal["top1_mean_coverage"],
        "max_null_mean_coverage": normal["null_mean_overall"],
        "max_null_max_node_coverage": normal["null_max_node"],
        "min_alignment_gap": normal["alignment_gap"],
    }
    arm_c_measurements = {
        "min_assigned_nodes": normal["assigned_nodes"],
        "min_distinct_assigned_quotes": normal["distinct_assigned_quotes"],
        "max_assigned_quote_reuse": normal["assigned_quote_reuse"],
        "min_reverse_top1_fraction": normal["reverse_top1_fraction"],
        "min_reverse_mrr": normal["reverse_mrr"],
        "min_assignment_replay_identical": assignment_replay_identical,
        "max_assignment_replay_mismatches": assignment_replay_mismatches,
    }
    arm_d_measurements = {
        "max_gtw_quote_unique_ratio_per_entry": collapse["uni_272"]["quote_unique_ratio_per_entry"],
        "max_gtw_unique_definitions": collapse["uni_277"]["unique_definitions"],
        "min_gtw_top_definition_share": collapse["uni_277"]["top_definition_share"],
        "min_gtw_promoted_zero_words": collapse["uni_267"]["promoted_zero_words"],
        "min_raw_quotes": len(quotes),
        "max_quotes_sourced_from_gtw_lexica": non_raw_sources,
    }
    corpus = lean["corpus_summary"]
    arm_e_measurements = {
        "min_lean_nodes_present": lean["lean_nodes_present"],
        "min_lean_node_probes_matched": lean["lean_node_probes_matched"],
        "min_corpus_files": corpus["n_files"],
        "max_corpus_files": corpus["n_files"],
        "min_corpus_theorems": corpus["n_theorems"],
        "max_corpus_theorems": corpus["n_theorems"],
        "min_corpus_assumed_props": corpus["n_assumed_props"],
        "max_corpus_assumed_props": corpus["n_assumed_props"],
        "max_corpus_sorries": corpus["n_sorries"],
        "max_corpus_axioms": corpus["n_axioms"],
        "max_kernel_certified_quote_claims": kernel_certified_quote_claims,
        "min_quote_heuristic_assigned_nodes": quote_heuristic_nodes,
    }

    record: dict = {
        "experiment": "EXPERIMENT 091",
        "hypothesis_id": "H-GTW-091",
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source_root": str(src),
        "lean_root": str(LEAN_DIR),
        "note": (
            "RAW record. Contains measurements, deterministic mapping details and source hashes only; "
            "NO verdicts. Verdicts are assigned by pt_gtw_backtranslation_091_evaluate.py against the "
            "frozen prereg. The quote side is lexical quoteHeuristic only, never kernelCertified and "
            "never a proof of RH/GRH/Millennium problems; the formal side is the Zeta23 critical-line "
            "proof ladder (partial theorems A-E + lemmas), not full RH/GRH."
        ),
        "epistemic_status": {
            "formal_side": "Zeta23 critical-line proof ladder (Theorems A-E partial bounds + lemmas; not full RH/GRH)",
            "quote_side": "quoteHeuristic (deterministic lexical atom co-occurrence + IDF tie-break)",
            "circular_proof_claimed": False,
            "kernel_certified_quote_claims": kernel_certified_quote_claims,
            "real_quantum_or_qpu_claimed": False,
            "quote_ranking_claims_truth": False,
        },
        "method": {
            "corpus_order": [phil for phil, _f in CORPORA],
            "skip_phrases": SKIP_PHRASES,
            "header_regex": HEADER_RE.pattern,
            "split_regex": SPLIT_RE.pattern,
            "token_regex": TOK_RE.pattern,
            "min_quote_chars": MIN_QUOTE_CHARS,
            "min_quote_tokens": MIN_QUOTE_TOKENS,
            "candidate_cap": CANDIDATE_CAP,
            "atoms": ATOMS,
            "nodes": [
                {
                    "node_id": nid, "label": NODE_LABELS[nid], "lean_file": rel,
                    "declaration": decl, "probe": probe, "atoms": atoms,
                }
                for nid, rel, decl, probe, atoms in NODES
            ],
            "score": (
                "atom coverage primary; then integer atom-IDF (1e6 // (atom_df+1)), "
                "term-IDF (1e6 // (df+1)), deterministic sentence-length/philosopher/index/quote_id tie-breaks; "
                "1:1 unique greedy matching over top 121 candidates per node; reverse walk scores all 18 nodes"
            ),
        },
        "source_files": {
            "corpora": corpora_records,
            "gtw_lexica_control_only": collapse["files"],
        },
        "extraction": {
            "per_philosopher": per_phil,
            "raw_quotes": len(quotes),
            "unique_quote_ids": len({q["quote_id"] for q in quotes}),
            "duplicate_quote_ids": duplicate_quote_ids,
            "philosophers_with_quotes": philosophers_with_quotes,
            "reversed_order_per_philosopher": per_phil_rev,
            "replay_identical": replay_identical,
            "replay_mismatches": replay_mismatches,
        },
        "alignment": {
            "top1": normal["top1"],
            "top1_mean_coverage": normal["top1_mean_coverage"],
            "top1_distinct_quotes": normal["top1_distinct_quotes"],
            "top1_collisions": normal["top1_collisions"],
            "unique_assignment": normal["assigned"],
            "assigned_nodes": normal["assigned_nodes"],
            "distinct_assigned_quotes": normal["distinct_assigned_quotes"],
            "assigned_quote_reuse": normal["assigned_quote_reuse"],
            "unique_mean_coverage": normal["unique_mean_coverage"],
            "unique_min_node_coverage": normal["unique_min_node_coverage"],
            "top1_kept": normal["top1_kept"],
            "null_baseline": {
                "per_node": normal["null_per_node"],
                "mean_overall": normal["null_mean_overall"],
                "max_node": normal["null_max_node"],
                "gap": normal["alignment_gap"],
            },
            "reverse": {
                "ranks": normal["reverse_ranks"],
                "top1_correct": normal["reverse_top1_correct"],
                "top1_fraction": normal["reverse_top1_fraction"],
                "mrr": normal["reverse_mrr"],
                "misses": normal["reverse_misses"],
            },
            "assignment_replay_identical": assignment_replay_identical,
            "assignment_replay_mismatches": assignment_replay_mismatches,
        },
        "gtw_lexicon_collapse_control": collapse,
        "lean_provenance": lean,
        "arm_a_deterministic_extraction": {
            "measurements": arm_a_measurements,
        },
        "arm_b_atom_alignment_above_null": {
            "measurements": arm_b_measurements,
        },
        "arm_c_unique_assignment_and_reverse": {
            "measurements": arm_c_measurements,
        },
        "arm_d_gtw_lexicon_collapse_control": {
            "measurements": arm_d_measurements,
        },
        "arm_e_lean_provenance_and_discipline": {
            "measurements": arm_e_measurements,
        },
    }

    out = pathlib.Path(args.out)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"quotes={len(quotes)} per_phil={ {p: per_phil[p]['kept_quotes'] for p in per_phil} }")
    print(f"unique={normal['assigned_nodes']} mean_cov={normal['unique_mean_coverage']:.6f} "
          f"null={normal['null_mean_overall']:.6f} gap={normal['alignment_gap']:.6f}")
    print(f"reverse_top1={normal['reverse_top1_correct']}/{len(NODES)} mrr={normal['reverse_mrr']:.6f}")
    print(f"\n-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
