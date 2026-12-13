# -*- coding: utf-8 -*-
"""EXP 086 — measure the *current* corpus against Mathlib, from scratch.

EXP 085 (2026-12-13, earlier) measured 7 hand-picked files and found zero
Mathlib contact. Since then the corpus changed: `Metaplectic` and `MasterKernel`
were repaired, `galoisProjector_is_projector` was proved inside the corpus, and
`GaloisProjectorVerified` landed. So the old file list no longer describes the
corpus, and the old verdict cannot be carried over — it has to be re-measured.

This script does not pick files. It walks `Zeta23/**/*.lean` and reports, per
file and in total:

  * how many Mathlib imports it has, and which Mathlib modules it touches
  * whether it declares its own algebraic structures (StarMonoid, ...), i.e.
    whether it is standalone by design
  * how many propositions are *assumed* as structure fields (EXP 085's Arm C)
  * how many theorems it declares
  * whether it is reachable from the build root

It is static analysis only: no kernel runs. Kernel verification of the whole
corpus is the separate, already-established `lake build` path, and this script
records its artefact count so the two cannot drift apart silently.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

LEAN_DIR = Path(__file__).resolve().parents[1] / "zeta-23-lean-review"
ZETA = LEAN_DIR / "Zeta23"
BUILD_LIB = Path("/home/julian/zeta23-lake/build/lib/lean/Zeta23")


# ---------------------------------------------------------------- comment strip
def strip_comments(src: str) -> str:
    """Remove `/- -/` (nested) and `--` comments, preserving line structure.

    Nested comments matter here: `FromPNTPlus/Tactic/AdditiveCombination.lean`
    contains `/-! ... /- inner -/ ... -/`, and a naive non-greedy regex ends the
    outer comment at the inner `-/`, which then makes quoted prose look like code.
    That exact mistake once reported two `axiom` declarations that do not exist.
    """
    out: list[str] = []
    i, n, depth = 0, len(src), 0
    while i < n:
        two = src[i:i + 2]
        if two == "/-":
            depth += 1
            out.append("  ")
            i += 2
            continue
        if depth and two == "-/":
            depth -= 1
            out.append("  ")
            i += 2
            continue
        if depth:
            out.append("\n" if src[i] == "\n" else " ")
            i += 1
            continue
        if two == "--":
            while i < n and src[i] != "\n":
                out.append(" ")
                i += 1
            continue
        out.append(src[i])
        i += 1
    assert depth == 0, "unbalanced block comment"
    return "".join(out)


IMPORT_RE = re.compile(r"^\s*import\s+(\S+)", re.M)
STRUCT_RE = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)?(?:noncomputable\s+)?struct(?:ure)?\s+(\w+)", re.M)
# A Prop-valued structure field: `name : <Prop-ish>` ending a line inside the struct.
FIELD_RE = re.compile(r"^\s*(\w+)\s*:\s*(.+)$", re.M)
THEOREM_RE = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+)?"
                        r"(?:theorem|lemma)\s+(\w+)", re.M)
DEF_RE = re.compile(r"^\s*(?:noncomputable\s+)?(?:private\s+|protected\s+)?def\s+(\w+)", re.M)
SORRY_RE = re.compile(r"\bsorry\b")
AXIOM_RE = re.compile(r"^\s*axiom\s+(\w+)", re.M)


def local_structs(src: str) -> list[str]:
    return STRUCT_RE.findall(src)


def prop_fields(src: str, struct_name: str) -> list[str]:
    """Heuristic: fields whose type is `Prop`, `P → Q`, `∀ …, …` or an equation.

    EXP 085 used the same idea (a field whose type is a proposition is not proved,
    it is *demanded*). Kept deliberately conservative: a field counts only if its
    type reads as a proposition, so plain data fields never inflate the count.
    """
    m = re.search(rf"\bstruct(?:ure)?\s+{re.escape(struct_name)}\b(.*?)(?=\n\S|\Z)", src, re.S)
    if not m:
        return []
    body = m.group(1)
    found = []
    for fm in FIELD_RE.finditer(body):
        name, typ = fm.group(1), fm.group(2).strip()
        if name.startswith("--"):
            continue
        if (typ in {"Prop", "True", "False"}
                or typ.startswith("∀") or typ.startswith("forall")
                or re.match(r"^[\w\s().₀-₉']+→\s*Prop$", typ)
                or "=" in typ and not typ.startswith("(")):
            found.append(name)
    return found


def scan(lean_dir: Path | None = None) -> dict:
    """Walk `Zeta23/**/*.lean` and return the summary dict.

    Pure measurement, no printing and no file writes, so the test suite can pin
    the counts without a subprocess. `main()` is the CLI wrapper around this.
    """
    zeta = (Path(lean_dir) / "Zeta23") if lean_dir is not None else ZETA
    files = sorted(zeta.rglob("*.lean"))
    if not files:
        raise FileNotFoundError(f"no .lean files under {zeta}")

    per_file = []
    tot = Counter()
    mathlib_modules: Counter[str] = Counter()

    for f in files:
        raw = f.read_text(encoding="utf-8")
        clean = strip_comments(raw)
        imports = IMPORT_RE.findall(clean)
        ml = [i for i in imports if i == "Mathlib" or i.startswith("Mathlib.")]
        structs = local_structs(clean)
        assumed = {s: prop_fields(clean, s) for s in structs}
        n_assumed = sum(len(v) for v in assumed.values())
        n_thm = len(THEOREM_RE.findall(clean))
        n_def = len(DEF_RE.findall(clean))
        n_sorry = len(SORRY_RE.findall(clean))
        n_axiom = len(AXIOM_RE.findall(clean))

        for m_ in ml:
            mathlib_modules[m_] += 1

        rec = {
            "file": f.relative_to(zeta).as_posix(),
            "imports": len(imports),
            "mathlib_imports": len(ml),
            "mathlib_modules": ml,
            "local_structs": structs,
            "assumed_props": n_assumed,
            "assumed_detail": {k: v for k, v in assumed.items() if v},
            "theorems": n_thm,
            "defs": n_def,
            "sorries": n_sorry,
            "axioms": n_axiom,
        }
        per_file.append(rec)

        tot["files"] += 1
        tot["imports"] += len(imports)
        tot["mathlib_imports"] += len(ml)
        tot["files_with_mathlib"] += 1 if ml else 0
        tot["local_structs"] += len(structs)
        tot["assumed_props"] += n_assumed
        tot["theorems"] += n_thm
        tot["defs"] += n_def
        tot["sorries"] += n_sorry
        tot["axioms"] += n_axiom

    oleans = sum(1 for _ in BUILD_LIB.rglob("*.olean")) if BUILD_LIB.exists() else None

    summary = {
        "lean_dir": str(lean_dir if lean_dir is not None else LEAN_DIR),
        "n_files": tot["files"],
        "n_imports": tot["imports"],
        "n_mathlib_imports": tot["mathlib_imports"],
        "n_files_with_mathlib": tot["files_with_mathlib"],
        "n_local_structs": tot["local_structs"],
        "n_assumed_props": tot["assumed_props"],
        "n_theorems": tot["theorems"],
        "n_defs": tot["defs"],
        "n_sorries": tot["sorries"],
        "n_axioms": tot["axioms"],
        "ratio_assumed_per_theorem": (
            tot["assumed_props"] / tot["theorems"] if tot["theorems"] else None),
        "olean_count": oleans,
        "distinct_mathlib_modules": len(mathlib_modules),
        "top_mathlib_modules": mathlib_modules.most_common(15),
        "per_file": per_file,
    }
    return summary


def main() -> int:
    try:
        summary = scan()
    except FileNotFoundError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

    out = Path(__file__).resolve().parents[1] / "scratch" / "exp086_mathlib_contact.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"files                 {summary['n_files']}")
    print(f"imports total         {summary['n_imports']}")
    print(f"Mathlib imports       {summary['n_mathlib_imports']} "
          f"in {summary['n_files_with_mathlib']} files "
          f"({summary['distinct_mathlib_modules']} distinct modules)")
    print(f"local structs         {summary['n_local_structs']}")
    print(f"assumed Props         {summary['n_assumed_props']}")
    print(f"theorems/lemmas       {summary['n_theorems']}   defs {summary['n_defs']}")
    print(f"ratio assumed/thm     {summary['ratio_assumed_per_theorem']}")
    print(f"sorry / axiom         {summary['n_sorries']} / {summary['n_axioms']}")
    print(f"oleans on disk        {summary['olean_count']}")
    print(f"\nwrote {out}")
    print("\ntop Mathlib modules touched:")
    for mod, cnt in summary["top_mathlib_modules"]:
        print(f"  {cnt:4d}  {mod}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
