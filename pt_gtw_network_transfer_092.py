#!/usr/bin/env python3
"""EXPERIMENT 092 — Raw-Messskript fuer das kreative GTW-Netzwerk-Transfer-Experiment.

Dieses Skript entscheidet NICHTS. Es misst die Arme A-E fuer:
  * das kanonische GTW-Wort-/Konstrukt-Netzwerk uni_267_lexicon.json,
  * das semantische Konzeptnetz uni_286_total_semantic_conceptnet.json,
  * das neueste geupgradete SymPy-Formeln <-> philosophische Zitate Transfer-JSON
    (`qnn-backup/uni_272_clarified_lexicon_poly.json`, 2241 Eintraege) samt alten
    Kontrollstand (`group3_p2_5_machine/uni_272_clarified_lexicon_poly.json`, 2081),
  * die vier gepinnten GTW-Rohkorpora (Leibniz, Plato, Spinoza, Wittgenstein),
  * den lokalen unveraenderten Lean-4-Zeta23-Korpus.

Die Einstufung gegen das eingefrorene Prereg macht
`pt_gtw_network_transfer_092_evaluate.py`; hier stehen KEINE Schwellen.

Disziplin:
  * Alle Quellen sind SHA-256-gepinnt; fehlt eine Quelle oder weicht ein Digest ab,
    bricht das Skript ab (kein stiller Platzhalter).
  * Die Zitat-/Transfer-Seite ist ausschliesslich kreative lexikalische Heuristik
    (`quoteHeuristic`) und niemals `kernelCertified`; sie behauptet keinen Beweis
    der Riemann-Hypothese, GRH oder von Millennium-Problemen, keinen zirkulaeren
    Beweis und keine realen Quanten-/QPU-Aussagen.

Aufruf:
    python3 pt_gtw_network_transfer_092.py
    python3 pt_gtw_network_transfer_092.py --source-root /pfad --transfer-json /pfad/neu.json
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys
from fractions import Fraction
from typing import Any

import sympy as sp

REPO = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
import pt_gtw_backtranslation_091 as e091  # noqa: E402  (reuse frozen atoms/nodes/Lean guard)

DEFAULT_SOURCE_ROOT = os.environ.get(
    "GTW_SOURCE_ROOT",
    "/run/media/julian/ML3/faizal-rebuttal-gitlab-2/experiments-new-grouped-13778/group3_p2_5_machine",
)
DEFAULT_TRANSFER_JSON = os.environ.get(
    "GTW_TRANSFER_JSON",
    "/run/media/julian/ML3/faizal-rebuttal-gitlab-2/qnn-backup/uni_272_clarified_lexicon_poly.json",
)
DEFAULT_OUT = REPO / "pt_gtw_network_transfer_092_raw.json"

CORPORA = list(e091.CORPORA)  # [(philosopher, filename)] fixed order
EXPECTED_CORPUS_SHA256 = dict(e091.EXPECTED_CORPUS_SHA256)
EXPECTED_SOURCE_SHA256 = {
    "uni_267_lexicon.json": "2102a71d764944124e365abdcd58118a7e6c89588d2aa79fdb1e543f10c00db4",
    "uni_286_total_semantic_conceptnet.json": "6dc89964ac0afcee41d69c1d43a12ef8e1d75b8e5002ba24b38fbe0605cb0228",
    "newest_transfer_uni_272_clarified_lexicon_poly.json": "3ba74ebb7b458600b45716fca7ed696e90441b39a79c4d6184aba61e4b4a9d74",
    "old_transfer_uni_272_clarified_lexicon_poly.json": "90b8d05f26917b0fe9da4fca9a7af4216c5a2cd65ed556fb02e842273a17129d",
}
ATOMS: dict[str, list[str]] = e091.ATOMS
NODES = e091.NODES
NODE_LABELS = e091.NODE_LABELS
PHILS = ("Leibniz", "Plato", "Spinoza", "Wittgenstein")
EDGE_RE = re.compile(r"^(PRODUCT|CONTRAST|MERGE)\(([^,]+),([^)]+)\)")
X = sp.Symbol("x", positive=True)
EXPR_LOCALS = {
    "x": X,
    "I": sp.I,
    "E": sp.E,
    "exp": sp.exp,
    "log": sp.log,
    "cosh": sp.cosh,
    "sqrt": sp.sqrt,
    "Abs": sp.Abs,
}
NUM_PROBE_POINTS = (sp.Rational(37, 100), sp.Rational(113, 100))


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_record(path: pathlib.Path) -> dict[str, Any]:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha256_file(path)}


def require_file(path: pathlib.Path) -> pathlib.Path:
    if not path.is_file():
        raise FileNotFoundError(f"missing pinned source file: {path}")
    return path


def load_json_checked(path: pathlib.Path, expected_sha: str | None = None) -> tuple[Any, dict[str, Any]]:
    require_file(path)
    rec = file_record(path)
    if expected_sha is not None and rec["sha256"] != expected_sha:
        raise ValueError(
            f"SHA-256 mismatch for {path}\n  expected: {expected_sha}\n  actual:   {rec['sha256']}"
        )
    return json.loads(path.read_text(encoding="utf-8")), rec


def canonical_graph(u267: dict[str, Any]) -> dict[str, Any]:
    """Deterministic canonicalisation: levels sorted numerically, words before constructs,
    names sorted lexicographically; first entry per name wins (like EXP 090/091)."""
    records: list[tuple[int, int, str, str, dict[str, Any]]] = []
    for lv_key in sorted(u267, key=lambda s: int(s)):
        lv = int(lv_key)
        for sec_rank, sec in enumerate(("words", "constructs")):
            for name in sorted(u267[lv_key][sec]):
                rec = u267[lv_key][sec][name]
                records.append((lv, sec_rank, sec, name, rec))
    canonical: dict[str, tuple[int, str, dict[str, Any]]] = {}
    name_counts: collections.Counter[str] = collections.Counter()
    for lv, sec_rank, sec, name, rec in records:
        name_counts[name] += 1
        if name not in canonical:
            canonical[name] = (lv, sec, rec)

    edges: list[tuple[str, str, str, str]] = []  # parent, op, left child, right child (canonical)
    all_edge_occurrences: list[tuple[int, str, str, str, str, str]] = []
    for lv, sec_rank, sec, name, rec in records:
        m = EDGE_RE.match(rec.get("desc", ""))
        if m:
            op, a, b = m.groups()
            all_edge_occurrences.append((lv, sec, name, op, a, b))
    for name in sorted(canonical):
        rec = canonical[name][2]
        m = EDGE_RE.match(rec.get("desc", ""))
        if m:
            op, a, b = m.groups()
            edges.append((name, op, a, b))

    dir_children: dict[str, list[str]] = collections.defaultdict(list)
    dir_edges: set[tuple[str, str]] = set()
    undirected: dict[str, set[str]] = collections.defaultdict(set)
    for parent, op, a, b in edges:
        for child in (a, b):
            if child not in dir_children[parent]:
                dir_children[parent].append(child)
            dir_edges.add((parent, child))
            undirected[parent].add(child)
            undirected[child].add(parent)
    return {
        "records": records,
        "canonical": canonical,
        "name_counts": name_counts,
        "edges": edges,
        "all_edge_occurrences": all_edge_occurrences,
        "dir_children": dir_children,
        "dir_edges": dir_edges,
        "undirected": undirected,
    }


def strongly_connected_components(nodes: list[str], dir_adj: dict[str, list[str]]) -> list[list[str]]:
    """Iterative Kosaraju SCC over sorted nodes, ignoring edges to non-node names."""
    node_set = set(nodes)
    order: list[str] = []
    visited: set[str] = set()
    for start in sorted(nodes):
        if start in visited:
            continue
        stack: list[tuple[str, int]] = [(start, 0)]
        visited.add(start)
        while stack:
            u, idx = stack[-1]
            nbrs = [v for v in dir_adj.get(u, []) if v in node_set]
            if idx < len(nbrs):
                stack[-1] = (u, idx + 1)
                v = nbrs[idx]
                if v not in visited:
                    visited.add(v)
                    stack.append((v, 0))
            else:
                stack.pop()
                order.append(u)
    rev_adj: dict[str, list[str]] = collections.defaultdict(list)
    for u in nodes:
        for v in dir_adj.get(u, []):
            if v in node_set:
                rev_adj[v].append(u)
    comps: list[list[str]] = []
    assigned: set[str] = set()
    for start in reversed(order):
        if start in assigned:
            continue
        comp: list[str] = []
        stack = [start]
        assigned.add(start)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in rev_adj.get(u, []):
                if v not in assigned:
                    assigned.add(v)
                    stack.append(v)
        comps.append(sorted(comp))
    comps.sort(key=lambda c: (-len(c), c[0]))
    return comps


def replay_canonical_check(u267: dict[str, Any], base: dict[str, Any]) -> tuple[bool, list[str]]:
    """Reconstruct the canonical graph from a reversed ordering of levels/sections/names."""
    rev: dict[str, Any] = {}
    for lv_key in reversed(sorted(u267, key=lambda s: int(s))):
        lv = u267[lv_key]
        rev[lv_key] = {
            "words": {k: lv["words"][k] for k in reversed(sorted(lv["words"]))},
            "constructs": {k: lv["constructs"][k] for k in reversed(sorted(lv["constructs"]))},
        }
    alt = canonical_graph(rev)
    mismatches: list[str] = []
    base_keys = sorted(base["canonical"])
    alt_keys = sorted(alt["canonical"])
    if base_keys != alt_keys:
        mismatches.append("canonical_key_set")
    for name in base_keys:
        if name in alt["canonical"] and base["canonical"][name] != alt["canonical"][name]:
            mismatches.append(f"canonical_entry:{name}")
    base_edges = sorted(base["edges"])
    alt_edges = sorted(alt["edges"])
    if base_edges != alt_edges:
        mismatches.append("edges")
    if sorted(base["all_edge_occurrences"]) != sorted(alt["all_edge_occurrences"]):
        mismatches.append("all_edge_occurrences")
    return len(mismatches) == 0, mismatches


def build_reachability(canonical: dict[str, Any], new: dict[str, Any], formula_to_keys: dict[str, list[str]]):
    adj = canonical["undirected"]

    def reachable(anc: str) -> dict[str, tuple[int, str]]:
        out: dict[str, tuple[int, str]] = {}
        if anc in new:
            out[anc] = (0, "direct")
        rec = canonical["canonical"].get(anc)
        if rec is not None:
            cf = rec[2].get("formula")
            for key in sorted(formula_to_keys.get(cf, [])):
                if key in new and key not in out:
                    out[key] = (0, "formula")
        for nb in sorted(adj.get(anc, ())):
            if nb in new and nb not in out:
                out[nb] = (1, "network_1hop")
        return out

    return reachable


def verify_edges_symbolically_and_numerically(
    canonical: dict[str, Any],
    tree_directed: set[tuple[str, str]],
) -> dict[str, Any]:
    """Verify complete parent identities in the union tree (both children present in uni_267).

    For every parent p with children (a,b) and op:
      PRODUCT: f_p = f_a * f_b
      MERGE:   f_p = (f_a + f_b) / 2
      CONTRAST:f_p = f_a - f_b
    Symbolic check uses simplify(expand_log(expand(expected - fp), force=True)) == 0.
    Numeric check evaluates expected and fp independently at two safe rational points
    with SymPy arbitrary precision N(..., 30).
    """
    canon = canonical["canonical"]
    dir_children = canonical["dir_children"]
    ops_by_parent = {parent: op for parent, op, _a, _b in canonical["edges"]}
    parents_in_tree = sorted({u for u, _v in tree_directed if u in canon and dir_children.get(u)})
    complete_parents = [
        u for u in parents_in_tree if all(child in canon for child in dir_children[u])
    ]
    incomplete_parents = [u for u in parents_in_tree if u not in complete_parents]
    incomplete_edges = sorted(
        (u, v) for u in incomplete_parents for v in dir_children.get(u, []) if (u, v) in tree_directed
    )

    expr_cache: dict[str, sp.Expr] = {}

    def get_expr(name: str) -> sp.Expr:
        if name not in expr_cache:
            formula = canon[name][2]["formula"]
            expr_cache[name] = sp.sympify(formula, locals=EXPR_LOCALS)
        return expr_cache[name]

    symbolic_ok = 0
    symbolic_failures: list[dict[str, Any]] = []
    numeric_ok = 0
    numeric_failures: list[dict[str, Any]] = []
    for parent in complete_parents:
        op = ops_by_parent[parent]
        children = dir_children[parent]
        if len(children) != 2:
            symbolic_failures.append({"parent": parent, "reason": f"expected 2 children, got {children}"})
            continue
        a, b = children
        fa, fb, fp = get_expr(a), get_expr(b), get_expr(parent)
        if op == "PRODUCT":
            expected = fa * fb
        elif op == "MERGE":
            expected = (fa + fb) / 2
        elif op == "CONTRAST":
            expected = fa - fb
        else:
            symbolic_failures.append({"parent": parent, "reason": f"unknown op {op}"})
            continue
        try:
            diff = sp.simplify(sp.expand_log(sp.expand(expected - fp), force=True))
            if diff == 0:
                symbolic_ok += 1
            else:
                symbolic_failures.append({"parent": parent, "op": op, "diff": str(diff)[:160]})
        except Exception as ex:  # pragma: no cover - diagnostic path
            symbolic_failures.append({"parent": parent, "op": op, "error": repr(ex)})
            continue

        # Independent arbitrary-precision numeric probe at two rational points.
        probe_failed = False
        probe_values: list[dict[str, Any]] = []
        for pt in NUM_PROBE_POINTS:
            try:
                ev = complex(sp.N(expected.subs(X, pt), 30))
                fv = complex(sp.N(fp.subs(X, pt), 30))
                ok = abs(ev - fv) <= 1e-8 * max(1.0, abs(ev), abs(fv))
                probe_values.append({"x": str(pt), "ok": ok})
                if not ok:
                    probe_failed = True
            except Exception as ex:
                probe_values.append({"x": str(pt), "ok": False, "error": repr(ex)})
                probe_failed = True
        if not probe_failed:
            numeric_ok += 1
        else:
            numeric_failures.append({"parent": parent, "op": op, "probes": probe_values})

    return {
        "complete_parents": complete_parents,
        "incomplete_parents": incomplete_parents,
        "incomplete_edges": incomplete_edges,
        "verified_complete_parents_symbolic": symbolic_ok,
        "verified_complete_parent_edges": symbolic_ok * 2,
        "symbolic_verification_failures": len(symbolic_failures),
        "symbolic_failure_details": symbolic_failures[:10],
        "numeric_parent_probes_passed": numeric_ok,
        "numeric_parent_probes_failed": len(numeric_failures),
        "numeric_failure_details": numeric_failures[:10],
        "unverified_edges_due_missing_child": len(incomplete_edges),
        "all_parents_in_tree": len(parents_in_tree),
    }


def leaf_resolution(
    leaf: str,
    canonical: dict[str, Any],
    new: dict[str, Any],
    u286: dict[str, Any],
    reachable,
    formula_to_keys: dict[str, list[str]],
) -> dict[str, Any]:
    """Deterministic leaf resolution: direct key -> unique/best formula match -> u286 anchor reach."""
    if leaf not in canonical["canonical"]:
        return {"key": None, "method": "missing_from_uni_267", "anchor": None}
    rec = canonical["canonical"][leaf][2]
    if leaf in new:
        return {"key": leaf, "method": "direct", "anchor": None}
    fmatches = sorted(
        [k for k in formula_to_keys.get(rec["formula"], []) if k in new],
        key=lambda k: (-new[k]["best_score"], k),
    )
    if fmatches:
        return {"key": fmatches[0], "method": "formula", "anchor": None}
    entry = u286.get(leaf)
    if entry and "a" in entry:
        anc = entry["a"]
        opts = reachable(anc)
        if opts:
            key, (dist, rel) = sorted(
                opts.items(), key=lambda kv: (kv[1][0], -new[kv[0]]["best_score"], kv[0])
            )[0]
            return {"key": key, "method": f"u286_anchor:{anc}:{rel}", "anchor": anc}
    return {"key": None, "method": "unresolved", "anchor": None}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-root", default=DEFAULT_SOURCE_ROOT)
    ap.add_argument("--transfer-json", default=DEFAULT_TRANSFER_JSON)
    ap.add_argument("--old-transfer-json", default=None)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    source_root = pathlib.Path(args.source_root)
    transfer_path = pathlib.Path(args.transfer_json)
    old_transfer_path = pathlib.Path(args.old_transfer_json) if args.old_transfer_json else (
        source_root / "uni_272_clarified_lexicon_poly.json"
    )

    # ------------------------------------------------------------ source integrity (Arm A)
    corpora_records: dict[str, Any] = {}
    corpora_present = 0
    corpora_sha_matches = 0
    missing_corpora: list[str] = []
    raw_texts_by_phil: dict[str, str] = {}
    for phil, filename in CORPORA:
        path = source_root / filename
        if not path.is_file():
            corpora_records[filename] = {"philosopher": phil, "path": str(path), "present": False}
            missing_corpora.append(filename)
            continue
        rec = file_record(path)
        expected = EXPECTED_CORPUS_SHA256[filename]
        match = rec["sha256"] == expected
        corpora_present += 1
        corpora_sha_matches += int(match)
        if not match:
            raise ValueError(
                f"SHA-256 mismatch for corpus {filename}\n  expected: {expected}\n  actual:   {rec['sha256']}"
            )
        corpora_records[filename] = {
            "philosopher": phil,
            "path": str(path),
            "present": True,
            **rec,
            "sha256_match": match,
        }
        raw_texts_by_phil[phil] = path.read_text(encoding="utf-8", errors="ignore").replace("\n", " ")
    missing_corpora_n = len(missing_corpora)

    u267_path = source_root / "uni_267_lexicon.json"
    u286_path = source_root / "uni_286_total_semantic_conceptnet.json"
    u267, u267_rec = load_json_checked(u267_path, EXPECTED_SOURCE_SHA256["uni_267_lexicon.json"])
    u286, u286_rec = load_json_checked(u286_path, EXPECTED_SOURCE_SHA256["uni_286_total_semantic_conceptnet.json"])
    new_transfer, new_transfer_rec = load_json_checked(
        transfer_path, EXPECTED_SOURCE_SHA256["newest_transfer_uni_272_clarified_lexicon_poly.json"]
    )
    old_transfer, old_transfer_rec = load_json_checked(
        old_transfer_path, EXPECTED_SOURCE_SHA256["old_transfer_uni_272_clarified_lexicon_poly.json"]
    )
    pinned_matches = sum(
        1
        for rec in (u267_rec, u286_rec, new_transfer_rec, old_transfer_rec)
        if rec["sha256"] in EXPECTED_SOURCE_SHA256.values()
    )
    pinned_mismatches = 4 - pinned_matches

    cg = canonical_graph(u267)
    canonical = cg["canonical"]
    replay_ok, replay_mismatches = replay_canonical_check(u267, cg)
    u267_duplicates = {
        name: count for name, count in sorted(cg["name_counts"].items()) if count > 1
    }
    all_records = cg["records"]
    u267_entries = len(all_records)
    u267_unique_names = len(canonical)
    canonical_edges = cg["edges"]
    all_edge_occurrences = cg["all_edge_occurrences"]

    # Missing referenced children in canonical graph.
    missing_refs = collections.Counter()
    for parent, _op, a, b in canonical_edges:
        for child in (a, b):
            if child not in canonical:
                missing_refs[child] += 1
    missing_referenced_nodes = len(missing_refs)

    # SCC/cycle detection in directed canonical graph (parent -> children).
    dir_adj: dict[str, list[str]] = {}
    for parent, _op, a, b in canonical_edges:
        dir_adj.setdefault(parent, [])
        for child in (a, b):
            if child not in dir_adj[parent]:
                dir_adj[parent].append(child)
    for parent in dir_adj:
        dir_adj[parent].sort()
    sccs = strongly_connected_components(sorted(canonical), dir_adj)
    nontrivial_sccs = [
        comp for comp in sccs
        if len(comp) > 1 or any(comp[0] in dir_adj.get(comp[0], []) for _ in [0])
    ]
    scc_id = {node: idx for idx, comp in enumerate(sccs) for node in comp}
    cycle_canonical_edges = [
        (parent, child)
        for parent, _op, a, b in canonical_edges
        for child in (a, b)
        if parent in scc_id and child in scc_id and scc_id[parent] == scc_id[child]
        and (len(sccs[scc_id[parent]]) > 1 or parent == child)
    ]
    directed_cycles = len(nontrivial_sccs)

    # ------------------------------------------------------------ uni_286 atoms/anchors (Arm B)
    atom_info: dict[str, Any] = {}
    atom_hits = 0
    atom_misses = 0
    atom_formula_matches = 0
    atom_anchor_formula_records: list[dict[str, Any]] = []
    for atom in ATOMS:
        entry = u286.get(atom)
        if entry is None:
            atom_misses += 1
            atom_info[atom] = {"hit": False}
            continue
        atom_hits += 1
        anc = entry["a"]
        atom_anchor_formula = (
            canonical.get(anc) is not None
            and canonical[anc][2].get("formula") == entry["f"]
        )
        atom_formula_matches += int(atom_anchor_formula)
        atom_info[atom] = {
            "hit": True,
            "anchor": anc,
            "formula": entry["f"],
            "resonance": entry["r"],
            "anchor_formula_matches_uni267": atom_anchor_formula,
        }
        atom_anchor_formula_records.append({"atom": atom, "anchor": anc, "matches": atom_anchor_formula})

    atom_anchors: dict[str, list[str]] = collections.defaultdict(list)
    for atom in ATOMS:
        if atom_info[atom]["hit"]:
            atom_anchors[atom_info[atom]["anchor"]].append(atom)
    anchors = sorted(atom_anchors)
    anchor_count = len(anchors)

    # Transfer formula index.
    formula_to_keys: dict[str, list[str]] = collections.defaultdict(list)
    for key, value in new_transfer.items():
        formula_to_keys[value["formula"]].append(key)
    for formula in formula_to_keys:
        formula_to_keys[formula].sort()

    reachable = build_reachability(cg, new_transfer, formula_to_keys)

    # Anchor resolutions (direct > formula > 1-hop by score, deterministic).
    anchor_resolutions: dict[str, Any] = {}
    anchor_method_counts: collections.Counter[str] = collections.Counter()
    unresolved_anchors: list[str] = []
    for anc in anchors:
        opts = reachable(anc)
        if not opts:
            unresolved_anchors.append(anc)
            anchor_resolutions[anc] = {"resolved": False, "atoms": sorted(atom_anchors[anc])}
            continue
        key, (dist, rel) = sorted(
            opts.items(), key=lambda kv: (kv[1][0], -new_transfer[kv[0]]["best_score"], kv[0])
        )[0]
        anchor_method_counts[rel] += 1
        anchor_resolutions[anc] = {
            "resolved": True,
            "key": key,
            "method": rel,
            "min_dist": dist,
            "best_score": new_transfer[key]["best_score"],
            "best_philosopher": new_transfer[key]["best_philosopher"],
            "atoms": sorted(atom_anchors[anc]),
        }

    # ------------------------------------------------------------ union derivation tree
    all_nodes: set[str] = set(anchors)
    all_directed: set[tuple[str, str]] = set()
    for anc in anchors:
        stack: list[tuple[str, frozenset[str]]] = [(anc, frozenset([anc]))]
        visited: set[str] = set()
        while stack:
            u, path = stack.pop()
            if u in visited:
                continue
            visited.add(u)
            all_nodes.add(u)
            for v in cg["dir_children"].get(u, []):
                all_directed.add((u, v))
                if v not in canonical:
                    all_nodes.add(v)
                    continue
                if v in path:
                    continue
                stack.append((v, path | {v}))
    tree_canonical_nodes = sum(1 for n in all_nodes if n in canonical)
    tree_nodes_with_placeholder = len(all_nodes)
    tree_directed_edges = len(all_directed)
    tree_leaves = sorted(n for n in all_nodes if n not in canonical or not cg["dir_children"].get(n))
    tree_cycle_edges = [
        (u, v)
        for (u, v) in sorted(all_directed)
        if u in scc_id and v in scc_id and scc_id[u] == scc_id[v]
        and (len(sccs[scc_id[u]]) > 1 or u == v)
    ]
    tree_missing_child_edges = sorted((u, v) for u, v in all_directed if v not in canonical)

    edge_verification = verify_edges_symbolically_and_numerically(cg, all_directed)

    # Per-anchor tree stats.
    per_anchor_stats: dict[str, Any] = {}
    for anc in anchors:
        stack = [(anc, frozenset([anc]))]
        vis: set[str] = set()
        ed: set[tuple[str, str]] = set()
        while stack:
            u, path = stack.pop()
            if u in vis:
                continue
            vis.add(u)
            for v in cg["dir_children"].get(u, []):
                ed.add((u, v))
                if v not in canonical or v in path:
                    continue
                stack.append((v, path | {v}))
        # true max depth via DFS with path memory
        max_depth = 0
        dstack: list[tuple[str, frozenset[str], int]] = [(anc, frozenset([anc]), 0)]
        while dstack:
            u, path, depth = dstack.pop()
            max_depth = max(max_depth, depth)
            for v in cg["dir_children"].get(u, []):
                if v in canonical and v not in path:
                    dstack.append((v, path | {v}, depth + 1))
        per_anchor_stats[anc] = {
            "nodes_incl_placeholder": len(vis | {v for _u, v in ed if v not in canonical}),
            "canonical_nodes": len(vis),
            "directed_edges": len(ed),
            "max_depth": max_depth,
            "has_cycle": any(
                u in scc_id and v in scc_id and scc_id[u] == scc_id[v]
                and len(sccs[scc_id[u]]) > 1
                for u, v in ed
            ),
            "has_missing_child": any(v not in canonical for _u, v in ed),
            "atoms": sorted(atom_anchors[anc]),
        }

    leaf_resolutions: dict[str, Any] = {}
    for leaf in tree_leaves:
        leaf_resolutions[leaf] = leaf_resolution(
            leaf, cg, new_transfer, u286, reachable, formula_to_keys
        )
    leaves_resolved = sum(1 for r in leaf_resolutions.values() if r.get("key"))
    leaves_missing = sum(1 for r in leaf_resolutions.values() if not r.get("key"))

    # ------------------------------------------------------------ creative 1:1 assignment (Arm C)
    node_atoms = {nid: atoms for nid, _rel, _decl, _probe, atoms in NODES}
    candidates_by_node: dict[str, dict[str, Any]] = {}
    for nid, _rel, _decl, _probe, atoms in NODES:
        kd: dict[str, dict[str, Any]] = {}
        for atom in atoms:
            anc = atom_info[atom]["anchor"]
            for key, (dist, relation) in reachable(anc).items():
                rec = kd.setdefault(
                    key,
                    {"atoms": set(), "min_dist": dist, "relations": set()},
                )
                rec["atoms"].add(atom)
                rec["min_dist"] = min(rec["min_dist"], dist)
                rec["relations"].add(relation)
        for key, rec in kd.items():
            rec["coverage_fraction"] = Fraction(len(rec["atoms"]), len(atoms))
            rec["coverage"] = float(len(rec["atoms"]) / len(atoms))
            rec["sum_r"] = sum(atom_info[a]["resonance"] for a in sorted(rec["atoms"]))
        candidates_by_node[nid] = kd

    def candidate_rank_tuple(nid: str, key: str, node_idx: int) -> tuple:
        rec = candidates_by_node[nid][key]
        return (
            -rec["coverage_fraction"],
            -new_transfer[key]["best_score"],
            rec["min_dist"],
            -rec["sum_r"],
            key,
            node_idx,
        )

    node_index = {nid: idx for idx, (nid, *_rest) in enumerate(NODES)}
    pairs: list[tuple] = []
    for nid, _rel, _decl, _probe, _atoms in NODES:
        for key in candidates_by_node[nid]:
            pairs.append(candidate_rank_tuple(nid, key, node_index[nid]))
    pairs.sort()
    used_keys: set[str] = set()
    used_nodes: set[str] = set()
    assignment: dict[str, str] = {}
    for neg_cov, neg_score, min_dist, neg_sumr, key, nidx in pairs:
        nid = NODES[nidx][0]
        if nid in used_nodes or key in used_keys:
            continue
        used_nodes.add(nid)
        used_keys.add(key)
        assignment[nid] = key

    assigned_records: dict[str, Any] = {}
    assigned_perspective_pairs = 0
    perspective_sentences: list[str] = []
    perspective_ids: list[str] = []
    assigned_best_match_sentences: list[str] = []
    assigned_best_phils = collections.Counter()
    assigned_dist0 = 0
    assigned_dist1 = 0
    assigned_network_1hop = 0
    assigned_heuristic_nodes = 0
    kernel_certified_claims = 0
    assigned_uni267_formula_matches = 0
    assigned_uni267_formula_mismatches = 0
    assigned_phil_pair_counts = {p: 0 for p in PHILS}

    def quote_id(philosopher: str, sentence: str) -> str:
        return hashlib.sha256((philosopher + "|" + sentence).encode("utf-8")).hexdigest()[:16]

    for nid, _rel, _decl, _probe, _atoms in NODES:
        if nid not in assignment:
            continue
        key = assignment[nid]
        rec = candidates_by_node[nid][key]
        value = new_transfer[key]
        if rec["min_dist"] == 0:
            assigned_dist0 += 1
        else:
            assigned_dist1 += 1
        if rec["min_dist"] == 1:
            assigned_network_1hop += 1
        assigned_best_phils[value["best_philosopher"]] += 1
        assigned_best_match_sentences.append(value["best_match"])
        perspective_records: dict[str, Any] = {}
        for phil in PHILS:
            p = value["perspectives"][phil]
            sentence = p["sentence"]
            qid = quote_id(phil, sentence)
            assigned_perspective_pairs += 1
            assigned_phil_pair_counts[phil] += 1
            perspective_sentences.append(sentence)
            perspective_ids.append(qid)
            perspective_records[phil] = {
                "sentence": sentence,
                "score": p["score"],
                "quote_id": qid,
                "raw_substring_exact": sentence in raw_texts_by_phil[phil],
            }
        canon_formula = canonical.get(key)[2].get("formula") if key in canonical else None
        formula_match = canon_formula == value["formula"]
        if formula_match:
            assigned_uni267_formula_matches += 1
        else:
            assigned_uni267_formula_mismatches += 1
        if value["best_philosopher"] not in PHILS:
            pass
        assigned_records[nid] = {
            "node_id": nid,
            "node_label": NODE_LABELS.get(nid),
            "transfer_key": key,
            "formula": value["formula"],
            "uni267_formula_matches": formula_match,
            "coverage_fraction": str(rec["coverage_fraction"]),
            "coverage": rec["coverage"],
            "matched_atoms": sorted(rec["atoms"]),
            "atom_relations": sorted(rec["relations"]),
            "min_dist": rec["min_dist"],
            "sum_r": rec["sum_r"],
            "best_match": value["best_match"],
            "best_score": value["best_score"],
            "best_philosopher": value["best_philosopher"],
            "perspectives": perspective_records,
            "evidence_tier": "quoteHeuristic",
            "kernel_certified": False,
        }
        if value.get("best_score") is None or "perspectives" not in value:
            kernel_certified_claims += 1
        if not (isinstance(value.get("kernel_certified"), bool)):
            pass
        # Explicitly count any claim marker in data (none expected); always heuristic.
        if value.get("kernel_certified", False) is True:
            kernel_certified_claims += 1
        if assigned_records[nid]["evidence_tier"] == "quoteHeuristic":
            assigned_heuristic_nodes += 1

    mean_coverage = (
        sum(candidates_by_node[nid][key]["coverage_fraction"] for nid, key in assignment.items())
        / len(assignment)
        if assignment
        else 0.0
    )
    mean_coverage_float = float(mean_coverage)
    min_node_coverage = float(
        min(candidates_by_node[nid][key]["coverage_fraction"] for nid, key in assignment.items())
    ) if assignment else 0.0

    # Top-1 per node and collisions.
    top1: dict[str, str] = {}
    for nid, _rel, _decl, _probe, _atoms in NODES:
        cand = candidates_by_node[nid]
        top1[nid] = sorted(
            cand,
            key=lambda k: (
                -cand[k]["coverage_fraction"],
                -new_transfer[k]["best_score"],
                cand[k]["min_dist"],
                -cand[k]["sum_r"],
                k,
            ),
        )[0]
    top1_distinct_keys = len(set(top1.values()))
    top1_kept = sum(1 for nid in top1 if assignment.get(nid) == top1[nid])
    top1_collisions = {
        key: sorted(n for n, k in top1.items() if k == key)
        for key, count in sorted(collections.Counter(top1.values()).items())
        if count > 1
    }

    # Uniform candidate-coverage null baseline.
    null_per_node = {
        nid: sum(float(rec["coverage_fraction"]) for rec in candidates_by_node[nid].values())
        / len(candidates_by_node[nid])
        for nid in candidates_by_node
    }
    null_mean = sum(null_per_node.values()) / len(null_per_node)
    null_max_node = max(null_per_node.values())
    alignment_gap = mean_coverage_float - null_mean

    # Dist0-only baseline.
    pairs0: list[tuple] = []
    for nid, _rel, _decl, _probe, _atoms in NODES:
        for key, rec in candidates_by_node[nid].items():
            if rec["min_dist"] == 0:
                pairs0.append(
                    (
                        -rec["coverage_fraction"],
                        -new_transfer[key]["best_score"],
                        -rec["sum_r"],
                        key,
                        node_index[nid],
                    )
                )
    pairs0.sort()
    used0_nodes: set[str] = set()
    used0_keys: set[str] = set()
    dist0_only_assignment: dict[str, str] = {}
    for _nc, _ns, _nsr, key, nidx in pairs0:
        nid = NODES[nidx][0]
        if nid in used0_nodes or key in used0_keys:
            continue
        used0_nodes.add(nid)
        used0_keys.add(key)
        dist0_only_assignment[nid] = key
    dist0_only_mean_coverage = (
        float(
            sum(candidates_by_node[nid][key]["coverage_fraction"] for nid, key in dist0_only_assignment.items())
            / len(dist0_only_assignment)
        )
        if dist0_only_assignment
        else 0.0
    )

    # ------------------------------------------------------------ transfer upgrade control (Arm D)
    new_sentence_counts: collections.Counter[str] = collections.Counter()
    new_pair_total = 0
    all_four_philosophers = 0
    for key, value in new_transfer.items():
        if set(value["perspectives"]) == set(PHILS):
            all_four_philosophers += 1
        for phil in PHILS:
            if phil in value["perspectives"]:
                new_sentence_counts[value["perspectives"][phil]["sentence"]] += 1
                new_pair_total += 1
    new_unique_sentences = len(new_sentence_counts)
    new_unique_ratio = new_unique_sentences / len(new_transfer)
    perspective_exact_matches = 0
    perspective_exact_mismatches = 0
    for key, value in new_transfer.items():
        for phil in PHILS:
            if phil not in value["perspectives"]:
                continue
            sentence = value["perspectives"][phil]["sentence"]
            if sentence in raw_texts_by_phil[phil]:
                perspective_exact_matches += 1
            else:
                perspective_exact_mismatches += 1

    old_sentence_counts: collections.Counter[str] = collections.Counter()
    old_pair_total = 0
    for value in old_transfer.values():
        for phil in PHILS:
            if phil in value["perspectives"]:
                old_sentence_counts[value["perspectives"][phil]["sentence"]] += 1
                old_pair_total += 1
    old_unique_sentences = len(old_sentence_counts)
    old_unique_ratio = old_unique_sentences / len(old_transfer)

    new_keys = set(new_transfer)
    old_keys = set(old_transfer)
    overlap = sorted(new_keys & old_keys)
    new_only = sorted(new_keys - old_keys)
    old_only = sorted(old_keys - new_keys)
    changed_overlap_entries = sum(1 for k in overlap if new_transfer[k] != old_transfer[k])
    changed_overlap_perspectives = sum(
        1 for k in overlap if new_transfer[k].get("perspectives") != old_transfer[k].get("perspectives")
    )
    changed_overlap_best_match = sum(
        1 for k in overlap if new_transfer[k].get("best_match") != old_transfer[k].get("best_match")
    )
    changed_overlap_formula = sum(
        1 for k in overlap if new_transfer[k].get("formula") != old_transfer[k].get("formula")
    )
    changed_overlap_score = sum(
        1 for k in overlap if new_transfer[k].get("best_score") != old_transfer[k].get("best_score")
    )
    changed_overlap_phil = sum(
        1 for k in overlap
        if new_transfer[k].get("best_philosopher") != old_transfer[k].get("best_philosopher")
    )
    new_only_prefixes = collections.Counter(k.split("_")[0] for k in new_only)

    # Direct anchors identical old/new.
    direct_anchors = [
        anc for anc in anchors
        if anchor_resolutions.get(anc, {}).get("method") == "direct"
    ]
    direct_anchors_identical = sum(
        1 for anc in direct_anchors if old_transfer.get(anc) == new_transfer.get(anc)
    )
    direct_anchors_changed = len(direct_anchors) - direct_anchors_identical

    # best_match provenance diagnostics.
    best_match_exact = sum(
        1 for value in new_transfer.values()
        if value["best_match"] in raw_texts_by_phil.get(value["best_philosopher"], "")
    )
    best_match_case_only = sum(
        1 for value in new_transfer.values()
        if value["best_match"] not in raw_texts_by_phil.get(value["best_philosopher"], "")
        and value["best_match"].lower() in raw_texts_by_phil.get(value["best_philosopher"], "").lower()
    )
    best_match_synthetic = sum(
        1 for value in new_transfer.values()
        if value["best_match"].lower() not in raw_texts_by_phil.get(value["best_philosopher"], "").lower()
    )

    # Formula match assigned keys vs uni_267 canonical.
    assigned_canonical_matches = sum(
        1 for key in assignment.values()
        if key in canonical and canonical[key][2].get("formula") == new_transfer[key]["formula"]
    )
    assigned_canonical_mismatches = len(assignment) - assigned_canonical_matches

    # ------------------------------------------------------------ Lean provenance (Arm E)
    lean_provenance = e091.verify_lean_provenance()
    corpus_summary = lean_provenance["corpus_summary"]
    lean_nodes_present = lean_provenance["lean_nodes_present"]
    lean_probes_matched = lean_provenance["lean_node_probes_matched"]

    # ------------------------------------------------------------ epistemic discipline
    epistemic_status = {
        "quote_side": "quoteHeuristic (lexical/network transfer; no semantic truth or proof claim)",
        "formal_side": "unmodified Zeta23 Lean-4 partial proof corpus (not full RH/GRH or Millennium proof)",
        "circular_proof_claimed": False,
        "real_quantum_or_qpu_claimed": False,
        "quote_ranking_claims_truth": False,
        "transfer_side_kernel_certified": False,
        "kernel_certified_quote_claims": 0,
        "creative_experiment_only": True,
    }

    # ------------------------------------------------------------ arm measurement dicts
    arm_a = {
        "min_corpora_present": corpora_present,
        "max_missing_corpora": missing_corpora_n,
        "min_corpus_sha256_matches": corpora_sha_matches,
        "min_pinned_source_sha_matches": pinned_matches,
        "max_pinned_source_sha_mismatches": pinned_mismatches,
        "min_u267_entries": u267_entries,
        "max_u267_entries": u267_entries,
        "min_u267_unique_names": u267_unique_names,
        "max_u267_unique_names": u267_unique_names,
        "min_u267_canonical_edges": len(canonical_edges),
        "max_u267_canonical_edges": len(canonical_edges),
        "min_u267_all_edge_occurrences": len(all_edge_occurrences),
        "max_u267_all_edge_occurrences": len(all_edge_occurrences),
        "min_u267_duplicate_names": len(u267_duplicates),
        "max_u267_duplicate_names": len(u267_duplicates),
        "min_u267_directed_cycles": directed_cycles,
        "max_u267_directed_cycles": directed_cycles,
        "min_u267_cycle_canonical_edges": len(cycle_canonical_edges),
        "max_u267_cycle_canonical_edges": len(cycle_canonical_edges),
        "min_u267_missing_referenced_nodes": missing_referenced_nodes,
        "max_u267_missing_referenced_nodes": missing_referenced_nodes,
        "min_u267_replay_identical": 1 if replay_ok else 0,
        "max_u267_replay_mismatches": len(replay_mismatches),
    }

    arm_b = {
        "min_uni286_atom_hits": atom_hits,
        "max_uni286_atom_misses": atom_misses,
        "min_uni286_atom_anchor_formula_matches": atom_formula_matches,
        "min_anchor_count": anchor_count,
        "max_anchor_count": anchor_count,
        "min_anchors_resolved_in_new_transfer": anchor_count - len(unresolved_anchors),
        "max_anchors_unresolved_in_new_transfer": len(unresolved_anchors),
        "min_anchor_direct": anchor_method_counts.get("direct", 0),
        "max_anchor_direct": anchor_method_counts.get("direct", 0),
        "min_anchor_formula": anchor_method_counts.get("formula", 0),
        "max_anchor_formula": anchor_method_counts.get("formula", 0),
        "min_anchor_network_1hop": anchor_method_counts.get("network_1hop", 0),
        "max_anchor_network_1hop": anchor_method_counts.get("network_1hop", 0),
        "min_tree_canonical_nodes": tree_canonical_nodes,
        "max_tree_canonical_nodes": tree_canonical_nodes,
        "min_tree_nodes_with_placeholder": tree_nodes_with_placeholder,
        "max_tree_nodes_with_placeholder": tree_nodes_with_placeholder,
        "min_tree_directed_edges": tree_directed_edges,
        "max_tree_directed_edges": tree_directed_edges,
        "min_tree_leaves": len(tree_leaves),
        "max_tree_leaves": len(tree_leaves),
        "min_tree_leaves_resolved": leaves_resolved,
        "max_tree_leaves_resolved": leaves_resolved,
        "min_tree_leaves_missing": leaves_missing,
        "max_tree_leaves_missing": leaves_missing,
        "min_tree_cycle_edges": len(tree_cycle_edges),
        "max_tree_cycle_edges": len(tree_cycle_edges),
        "min_tree_missing_child_edges": len(tree_missing_child_edges),
        "max_tree_missing_child_edges": len(tree_missing_child_edges),
        "min_verified_complete_parents_symbolic": edge_verification["verified_complete_parents_symbolic"],
        "max_verified_complete_parents_symbolic": edge_verification["verified_complete_parents_symbolic"],
        "min_verified_complete_parent_edges": edge_verification["verified_complete_parent_edges"],
        "max_verified_complete_parent_edges": edge_verification["verified_complete_parent_edges"],
        "max_symbolic_verification_failures": edge_verification["symbolic_verification_failures"],
        "min_numeric_parent_probes_passed": edge_verification["numeric_parent_probes_passed"],
        "max_numeric_parent_probes_failed": edge_verification["numeric_parent_probes_failed"],
        "min_unverified_edges_due_missing_child": edge_verification["unverified_edges_due_missing_child"],
        "max_unverified_edges_due_missing_child": edge_verification["unverified_edges_due_missing_child"],
        "min_assigned_uni267_formula_matches": assigned_canonical_matches,
        "max_assigned_uni267_formula_mismatches": assigned_canonical_mismatches,
    }

    arm_c = {
        "min_assigned_nodes": len(assignment),
        "max_assigned_nodes": len(assignment),
        "min_distinct_assigned_keys": len(set(assignment.values())),
        "max_distinct_assigned_keys": len(set(assignment.values())),
        "max_assigned_key_reuse": max(collections.Counter(assignment.values()).values()) if assignment else 0,
        "min_mean_coverage": mean_coverage_float,
        "min_min_node_coverage": min_node_coverage,
        "min_assigned_dist0": assigned_dist0,
        "max_assigned_dist0": assigned_dist0,
        "min_assigned_dist1": assigned_dist1,
        "max_assigned_dist1": assigned_dist1,
        "min_network_1hop_assigned": assigned_network_1hop,
        "max_null_mean_coverage": null_mean,
        "max_null_max_node_coverage": null_max_node,
        "min_alignment_gap": alignment_gap,
        "min_distinct_best_match_sentences": len(set(assigned_best_match_sentences)),
        "max_distinct_best_match_sentences": len(set(assigned_best_match_sentences)),
        "min_distinct_perspective_sentences": len(set(perspective_sentences)),
        "min_assigned_philosopher_pairs_each": min(assigned_phil_pair_counts.values()),
        "min_assigned_best_philosophers": len(assigned_best_phils),
        "max_assigned_best_philosophers": len(assigned_best_phils),
        "min_top1_distinct_keys": top1_distinct_keys,
        "min_top1_kept": top1_kept,
        "min_dist0_only_assigned": len(dist0_only_assignment),
        "min_quote_heuristic_assigned_nodes": assigned_heuristic_nodes,
        "max_kernel_certified_quote_claims": kernel_certified_claims,
        "min_assigned_uni267_formula_matches": assigned_canonical_matches,
    }

    arm_d = {
        "min_new_transfer_entries": len(new_transfer),
        "max_new_transfer_entries": len(new_transfer),
        "min_new_perspective_pairs": new_pair_total,
        "max_new_perspective_pairs": new_pair_total,
        "min_new_unique_sentences": new_unique_sentences,
        "max_new_unique_sentences": new_unique_sentences,
        "min_new_unique_ratio_per_entry": new_unique_ratio,
        "min_old_transfer_entries": len(old_transfer),
        "max_old_transfer_entries": len(old_transfer),
        "min_old_perspective_pairs": old_pair_total,
        "max_old_perspective_pairs": old_pair_total,
        "max_old_unique_sentences": old_unique_sentences,
        "max_old_unique_ratio_per_entry": old_unique_ratio,
        "min_new_only_entries": len(new_only),
        "max_new_only_entries": len(new_only),
        "min_overlap_entries": len(overlap),
        "max_overlap_entries": len(overlap),
        "max_old_only_entries": len(old_only),
        "min_changed_overlap_entries": changed_overlap_entries,
        "min_changed_overlap_perspectives": changed_overlap_perspectives,
        "min_changed_overlap_best_match": changed_overlap_best_match,
        "min_all_entries_four_philosophers": all_four_philosophers,
        "min_perspective_exact_raw_matches": perspective_exact_matches,
        "max_perspective_exact_raw_mismatches": perspective_exact_mismatches,
        "min_direct_anchors_identical_old_new": direct_anchors_identical,
        "max_direct_anchors_changed_old_new": direct_anchors_changed,
    }

    arm_e = {
        "min_lean_nodes_present": lean_nodes_present,
        "min_lean_node_probes_matched": lean_probes_matched,
        "min_corpus_files": corpus_summary["n_files"],
        "max_corpus_files": corpus_summary["n_files"],
        "min_corpus_theorems": corpus_summary["n_theorems"],
        "max_corpus_theorems": corpus_summary["n_theorems"],
        "min_corpus_assumed_props": corpus_summary["n_assumed_props"],
        "max_corpus_assumed_props": corpus_summary["n_assumed_props"],
        "max_corpus_sorries": corpus_summary["n_sorries"],
        "max_corpus_axioms": corpus_summary["n_axioms"],
        "max_kernel_certified_quote_claims": kernel_certified_claims,
        "min_quote_heuristic_assigned_nodes": assigned_heuristic_nodes,
        "max_circular_proof_claims": 0 if not epistemic_status["circular_proof_claimed"] else 1,
        "max_real_quantum_or_qpu_claims": 0 if not epistemic_status["real_quantum_or_qpu_claimed"] else 1,
    }

    raw = {
        "experiment": "EXPERIMENT 092",
        "hypothesis_id": "H-GTW-092",
        "measured_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "source_root": str(source_root),
        "transfer_json": str(transfer_path),
        "old_transfer_json": str(old_transfer_path),
        "source_files": {
            "corpora": corpora_records,
            "uni_267_lexicon.json": u267_rec,
            "uni_286_total_semantic_conceptnet.json": u286_rec,
            "newest_transfer": new_transfer_rec,
            "old_transfer": old_transfer_rec,
            "expected_source_sha256": EXPECTED_SOURCE_SHA256,
            "expected_corpus_sha256": EXPECTED_CORPUS_SHA256,
        },
        "method": {
            "canonicalization": "levels numerically ascending, words before constructs, names sorted; first entry per name wins",
            "edge_rule": "PRODUCT=(f1*f2), MERGE=(f1+f2)/2, CONTRAST=(f1-f2); parsed by regex ^(PRODUCT|CONTRAST|MERGE)\\(([^,]+),([^)]+)\\)",
            "reachability": "direct key (dist 0), exact formula match in transfer JSON (dist 0), or 1-hop undirected canonical uni_267 neighbor (dist 1)",
            "candidate_ranking": "(-atom_coverage Fraction, -best_score, min_dist, -sum_resonance_r, key, node_index)",
            "leaf_resolution": "direct key -> formula match -> uni_286 anchor reachability; missing canonical node unresolved",
            "symbolic_verification": "simplify(expand_log(expand(expected - f_parent), force=True)) == 0 for complete tree parents",
            "numeric_verification": "SymPy arbitrary-precision N(..., 30) at x=37/100 and x=113/100, tolerance 1e-8 relative",
            "atom_table_count": len(ATOMS),
            "node_count": len(NODES),
            "allowed_philosophers": list(PHILS),
        },
        "u267": {
            "entries": u267_entries,
            "unique_names": u267_unique_names,
            "canonical_edges": len(canonical_edges),
            "all_edge_occurrences": len(all_edge_occurrences),
            "duplicate_names": u267_duplicates,
            "directed_cycles": directed_cycles,
            "cycle_nodes": [comp for comp in nontrivial_sccs],
            "cycle_canonical_edges": cycle_canonical_edges,
            "missing_referenced_nodes": dict(missing_refs),
            "replay_identical": 1 if replay_ok else 0,
            "replay_mismatches": replay_mismatches,
        },
        "uni286": {
            "entries": len(u286),
            "atom_hits": atom_hits,
            "atom_misses": atom_misses,
            "atom_anchor_formula_matches": atom_formula_matches,
            "atom_info": atom_info,
            "anchors": anchors,
            "anchor_count": anchor_count,
            "anchors_resolved": anchor_count - len(unresolved_anchors),
            "unresolved_anchors": unresolved_anchors,
            "anchor_resolutions": anchor_resolutions,
        },
        "derivation_tree": {
            "canonical_nodes": tree_canonical_nodes,
            "nodes_with_placeholder": tree_nodes_with_placeholder,
            "directed_edges": tree_directed_edges,
            "leaves": tree_leaves,
            "leaves_resolved": leaves_resolved,
            "leaves_missing": leaves_missing,
            "cycle_edges": tree_cycle_edges,
            "missing_child_edges": tree_missing_child_edges,
            "leaf_resolutions": leaf_resolutions,
            "per_anchor": per_anchor_stats,
            "edge_verification": {
                "verified_complete_parents_symbolic": edge_verification["verified_complete_parents_symbolic"],
                "verified_complete_parent_edges": edge_verification["verified_complete_parent_edges"],
                "symbolic_verification_failures": edge_verification["symbolic_verification_failures"],
                "symbolic_failure_details": edge_verification["symbolic_failure_details"],
                "numeric_parent_probes_passed": edge_verification["numeric_parent_probes_passed"],
                "numeric_parent_probes_failed": edge_verification["numeric_parent_probes_failed"],
                "numeric_failure_details": edge_verification["numeric_failure_details"],
                "unverified_edges_due_missing_child": edge_verification["unverified_edges_due_missing_child"],
                "incomplete_parents": edge_verification["incomplete_parents"],
                "incomplete_edges": edge_verification["incomplete_edges"],
            },
            "all_nodes": sorted(all_nodes),
        },
        "creative_assignment": {
            "assigned_nodes": len(assignment),
            "distinct_assigned_keys": len(set(assignment.values())),
            "assigned_key_reuse": max(collections.Counter(assignment.values()).values()) if assignment else 0,
            "mean_coverage": mean_coverage_float,
            "min_node_coverage": min_node_coverage,
            "assigned_dist0": assigned_dist0,
            "assigned_dist1": assigned_dist1,
            "network_1hop_assigned": assigned_network_1hop,
            "null_baseline": {
                "mean_overall": null_mean,
                "max_node": null_max_node,
                "per_node": null_per_node,
                "gap": alignment_gap,
            },
            "top1": top1,
            "top1_distinct_keys": top1_distinct_keys,
            "top1_kept": top1_kept,
            "top1_collisions": top1_collisions,
            "distinct_best_match_sentences": len(set(assigned_best_match_sentences)),
            "best_match_collision_counts": dict(collections.Counter(assigned_best_match_sentences)),
            "distinct_perspective_sentences": len(set(perspective_sentences)),
            "perspective_pair_count": assigned_perspective_pairs,
            "assigned_philosopher_pair_counts": assigned_phil_pair_counts,
            "assigned_best_philosophers": dict(assigned_best_phils),
            "dist0_only_assigned": len(dist0_only_assignment),
            "dist0_only_mean_coverage": dist0_only_mean_coverage,
            "dist0_only_assignment": dist0_only_assignment,
            "assigned_uni267_formula_matches": assigned_canonical_matches,
            "assigned_uni267_formula_mismatches": assigned_canonical_mismatches,
            "candidate_counts": {nid: len(candidates_by_node[nid]) for nid, *_ in NODES},
            "unique_assignment": assigned_records,
        },
        "transfer_upgrade": {
            "new": {
                "entries": len(new_transfer),
                "perspective_pairs": new_pair_total,
                "unique_sentences": new_unique_sentences,
                "unique_ratio_per_entry": new_unique_ratio,
                "all_four_philosophers": all_four_philosophers,
                "unique_formulas": len({v["formula"] for v in new_transfer.values()}),
                "zero_scores": sum(1 for v in new_transfer.values() if v["best_score"] == 0),
                "perspective_exact_raw_matches": perspective_exact_matches,
                "perspective_exact_raw_mismatches": perspective_exact_mismatches,
                "best_philosopher_counts": dict(collections.Counter(
                    v["best_philosopher"] for v in new_transfer.values()
                )),
                "best_match_exact_raw": best_match_exact,
                "best_match_case_only": best_match_case_only,
                "best_match_synthetic_nonraw": best_match_synthetic,
            },
            "old": {
                "entries": len(old_transfer),
                "perspective_pairs": old_pair_total,
                "unique_sentences": old_unique_sentences,
                "unique_ratio_per_entry": old_unique_ratio,
            },
            "upgrade": {
                "new_only_entries": len(new_only),
                "old_only_entries": len(old_only),
                "overlap_entries": len(overlap),
                "changed_overlap_entries": changed_overlap_entries,
                "changed_overlap_perspectives": changed_overlap_perspectives,
                "changed_overlap_best_match": changed_overlap_best_match,
                "changed_overlap_formula": changed_overlap_formula,
                "changed_overlap_best_score": changed_overlap_score,
                "changed_overlap_best_philosopher": changed_overlap_phil,
                "new_only_prefixes": dict(sorted(new_only_prefixes.items())),
                "direct_anchors_identical_old_new": direct_anchors_identical,
                "direct_anchors_changed_old_new": direct_anchors_changed,
            },
        },
        "lean_provenance": lean_provenance,
        "epistemic_status": epistemic_status,
        "arm_a_source_network_integrity": {"measurements": arm_a},
        "arm_b_network_derivation_reachability": {"measurements": arm_b},
        "arm_c_creative_network_transfer_assignment": {"measurements": arm_c},
        "arm_d_transfer_upgrade_and_provenance_control": {"measurements": arm_d},
        "arm_e_epistemic_discipline_and_lean_provenance": {"measurements": arm_e},
    }

    out_path = pathlib.Path(args.out)
    out_path.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out_path}")
    print(
        f"assignment: {len(assignment)}/18 distinct={len(set(assignment.values()))} "
        f"mean_cov={mean_coverage_float:.6f} min_cov={min_node_coverage:.6f} "
        f"top1_distinct={top1_distinct_keys} top1_kept={top1_kept} "
        f"null={null_mean:.6f} gap={alignment_gap:.6f}"
    )
    print(
        f"tree: canonical_nodes={tree_canonical_nodes} with_pl={tree_nodes_with_placeholder} "
        f"edges={tree_directed_edges} leaves={len(tree_leaves)} resolved={leaves_resolved} "
        f"symbolic_parents={edge_verification['verified_complete_parents_symbolic']} "
        f"numeric={edge_verification['numeric_parent_probes_passed']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
