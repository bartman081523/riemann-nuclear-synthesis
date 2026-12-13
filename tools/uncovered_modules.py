# -*- coding: utf-8 -*-
"""Print the Zeta23 modules that no CI job reaches.

Why this exists
---------------
The two Lean jobs in CI partition the corpus by `*Verified.lean` × `^import
Mathlib`. A module whose name does not end in `Verified` falls through both
glob patterns and is checked by nobody. Measured 2026-12-13: 7 of 328 modules
were in that hole, including `Zeta23/Weil/Metaplectic.lean` and
`Zeta23/Weil/MasterKernel.lean` — the two files that had never compiled, because
the matrix norm is a `scoped instance` in Mathlib and a `sorry` accepts a goal
Lean could not even state.

The set is computed, never listed by hand: a hand-written list is exactly the
thing that goes stale when a file is added.

Definition used
---------------
A module is "reached" iff it is `Zeta23` itself or lies in the transitive import
closure of `Zeta23.lean`, which is what `lake build` (the default target) builds.
Everything else is unreached. That is an objective criterion and it matches what
`lake build` was measured to do (9010 of 9024 jobs, 16 of 328 files left without
an olean).

Usage
-----
    python tools/uncovered_modules.py            # module names, one per line
    python tools/uncovered_modules.py --check    # exit 1 if none are uncovered

Run from `zeta-23-lean-review/` or pass `--lean-dir`.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT_MODULE = "Zeta23"
IMPORT_RE = re.compile(r"^\s*import\s+(\S+)", re.M)


def load_graph(lean_dir: Path) -> dict[str, list[str]]:
    """Module name -> local modules it imports (Mathlib and friends dropped)."""
    files = [lean_dir / f"{ROOT_MODULE}.lean", *sorted((lean_dir / ROOT_MODULE).rglob("*.lean"))]
    names = {
        str(f.relative_to(lean_dir).with_suffix("")).replace("/", "."): f
        for f in files
    }
    graph = {}
    for name, path in names.items():
        imports = IMPORT_RE.findall(path.read_text(encoding="utf-8"))
        graph[name] = [i for i in imports if i in names]
    return graph


def reachable(graph: dict[str, list[str]], start: str = ROOT_MODULE) -> set[str]:
    seen: set[str] = set()
    stack = [start]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        stack.extend(graph.get(node, []))
    return seen


def uncovered(lean_dir: Path) -> list[str]:
    graph = load_graph(lean_dir)
    if ROOT_MODULE not in graph:
        raise SystemExit(f"no {ROOT_MODULE}.lean in {lean_dir}")
    reached = reachable(graph)
    return sorted(set(graph) - reached)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lean-dir", default=".",
                    help="directory holding Zeta23.lean (default: .)")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 when the uncovered set is empty")
    args = ap.parse_args(argv)

    lean_dir = Path(args.lean_dir).resolve()
    missing = uncovered(lean_dir)
    for m in missing:
        print(m)

    if args.check and not missing:
        print("::error::no module is uncovered — the reachability analysis broke",
              file=sys.stderr)
        return 1
    print(f"[uncovered_modules] {len(missing)} module(s) outside the default target",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
