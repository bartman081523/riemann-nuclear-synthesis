#!/usr/bin/env python3
"""EXPERIMENT 085 — Audit des eigenen Lean-Korpus gegen die Behauptung "mehrere Kernel verifiziert".

WAS DIESES SKRIPT MISST (und was nicht)
---------------------------------------
Es prueft NICHT, ob die Beweise in Zeta23/Weil/*Verified.lean korrekt sind — das ist
ausschliesslich Sache der Kernel. Es misst, WAS die Beweise beweisen:

  Arm A  Kernel-Unabhaengigkeit : akzeptieren Lean-Elaborator, leanchecker und nanoda_bin
                                  denselben Korpus fehlerfrei?
  Arm B  Mathlib-Kontakt        : importiert der Korpus Mathlib und referenziert er
                                  echte Mathlib-Typen?
  Arm C  Annahme-Last           : wie viele Propositionen werden in Struktur-Feldern
                                  ANGENOMMEN statt bewiesen?

DAS SKRIPT ENTSCHEIDET NICHTS. Es schreibt nur Zahlen nach
`pt_lean_audit_085_raw.json`. Die Einstufung gegen die im Prereg fixierten Schwellen
macht `pt_lean_audit_085_evaluate.py`.

Aufruf:
    python3 pt_lean_audit_085.py            # nutzt den bereits gebauten Korpus in /tmp/exp085
    python3 pt_lean_audit_085.py --rebuild  # baut den Korpus neu (lean + leanchecker + nanoda)

Voraussetzungen: elan-Toolchain mit lean 4.33.0-rc2, leanchecker, nanoda_bin, lean4export.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = pathlib.Path(__file__).resolve().parent
LEAN_SRC = REPO / "zeta-23-lean-review" / "Zeta23" / "Weil"
# Repo-relative paths, identical in form to the list frozen in the prereg.
CORPUS_FILES = [
    "Zeta23/Weil/BSDModularVerified.lean",
    "Zeta23/Weil/GoogolScaleVerified.lean",
    "Zeta23/Weil/Kernel7UniversalVerified.lean",
    "Zeta23/Weil/LanglandsReciprocityVerified.lean",
    "Zeta23/Weil/MasterKernelVerified.lean",
    "Zeta23/Weil/ShorWeilVerified.lean",
    "Zeta23/Weil/StarProjectionConj.lean",
]
TOOLCHAIN_EXPECTED = "4.33.0-rc2"
WORKDIR = pathlib.Path("/tmp/exp085")
MODULE_DIR = WORKDIR / "Exp085"

# Nanoda braucht die drei halboffiziellen Axiome explizit erlaubt.
NANODA_CFG = {
    "export_file_path": str(WORKDIR / "all.ndjson"),
    "use_stdin": False,
    "nat_extension": True,
    "string_extension": True,
    "literal_overflow": True,
    "permitted_axioms": ["propext", "Classical.choice", "Quot.sound", "Lean.trustCompiler"],
    "unpermitted_axiom_hard_error": False,
    "print_success_message": True,
}


# --------------------------------------------------------------------------- helpers
def elan_bin(name: str) -> str:
    """Locate a Lean toolchain binary, preferring elan's bin dir over PATH."""
    elan = pathlib.Path.home() / ".elan" / "bin" / name
    if elan.exists():
        return str(elan)
    found = shutil.which(name)
    if not found:
        sys.exit(f"FATAL: required binary not found: {name}")
    return found


def run(cmd: list[str], *, cwd: pathlib.Path | None = None, env_extra: dict | None = None,
        timeout: int = 1800) -> tuple[int, str, str]:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env,
                           capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"TIMEOUT after {timeout}s (elapsed {time.time()-t0:.0f}s)"


def strip_comments(src: str) -> str:
    """Remove Lean block comments (`/- -/`) and line comments (`--`).

    Deliberately not a Lean parser: the audit needs only declaration boundaries and
    field types, both of which survive this reduction. Anything requiring real parsing
    is done by the kernels instead.
    """
    src = re.sub(r"/-.*?-/", "", src, flags=re.S)
    return re.sub(r"--[^\n]*", "", src)


def src_path(rel: str) -> pathlib.Path:
    """Map a repo-relative corpus path (as frozen in the prereg) to the file on disk."""
    return LEAN_SRC / pathlib.Path(rel).name


def corpus_sha256() -> tuple[str, dict[str, str]]:
    """SHA-256 over the concatenated corpus, in the frozen file order.

    The repo-relative path (not just the basename) is folded in, so the digest is tied
    to the frozen corpus listing rather than to a set of same-named files.
    """
    h = hashlib.sha256()
    per_file: dict[str, str] = {}
    for rel in CORPUS_FILES:
        data = src_path(rel).read_bytes()
        per_file[rel] = hashlib.sha256(data).hexdigest()
        h.update(rel.encode())
        h.update(b"\0")
        h.update(data)
    return h.hexdigest(), per_file


# --------------------------------------------------------------------------- arm B + C (static)
def measure_imports() -> dict:
    """Arm B: does the corpus import anything at all?"""
    imports: dict[str, list[str]] = {}
    total = 0
    for rel in CORPUS_FILES:
        found = re.findall(r"^\s*(?:public\s+)?import\s+(\S+)",
                           src_path(rel).read_text(), re.M)
        imports[rel] = found
        total += len(found)
    return {
        "imports_per_file": imports,
        "n_imports_total": total,
        "mathlib_imports": sorted({i for v in imports.values() for i in v if "Mathlib" in i}),
    }


def measure_assumptions() -> dict:
    """Arm C: structures, their Prop-valued fields (assumed axioms), theorem counts.

    A structure field whose type mentions `=`, `∀`, `→`, `∧`, `¬`, `<` or `↔` is
    counted as an ASSUMED PROPOSITION: the structure does not prove it, it demands it.
    Theorems taking such a structure as a parameter inherit those assumptions.
    """
    PROP_MARKERS = ("=", "∀", "→", "∧", "¬", "<", "↔")
    per_file: dict[str, dict] = {}
    tot = {"n_structures": 0, "n_assumed_props": 0, "n_theorems": 0}
    for rel in CORPUS_FILES:
        src = strip_comments(src_path(rel).read_text())
        structures: dict[str, dict] = {}
        for m in re.finditer(
            r"^(?:structure|class)\s+(\w+)(.*?)"
            r"(?=\n(?:structure|class|def|theorem|lemma|instance|end|namespace|#print)\b|\Z)",
            src, re.M | re.S,
        ):
            sname, body = m.group(1), m.group(2)
            assumed = []
            for fm in re.finditer(r"^\s{2,}(\w+)\s*:\s*(.+)$", body, re.M):
                ftype = fm.group(2).strip()
                if any(sym in ftype for sym in PROP_MARKERS):
                    assumed.append(fm.group(1))
            structures[sname] = {"n_fields": len(re.findall(r"^\s{2,}\w+\s*:", body, re.M)),
                                 "assumed_props": assumed}
        theorems = re.findall(r"^(?:theorem|lemma)\s+([A-Za-z0-9_.'\"]+)", src, re.M)
        n_assumed = sum(len(s["assumed_props"]) for s in structures.values())
        per_file[rel] = {
            "structures": structures,
            "n_structures": len(structures),
            "n_assumed_props": n_assumed,
            "n_theorems": len(theorems),
            "theorems": theorems,
        }
        tot["n_structures"] += len(structures)
        tot["n_assumed_props"] += n_assumed
        tot["n_theorems"] += len(theorems)
    tot["ratio_assumed_per_theorem"] = (
        tot["n_assumed_props"] / tot["n_theorems"] if tot["n_theorems"] else None
    )
    return {"per_file": per_file, "totals": tot}


# --------------------------------------------------------------------------- arm A (kernels)
def build_corpus() -> dict:
    """Copy the corpus into a module tree and build .olean files with the Lean elaborator.

    The trailing root-level `def main` demo shim is stripped: it is not a theorem, and
    keeping it would collide across modules in the combined `All` module.
    """
    if MODULE_DIR.exists():
        shutil.rmtree(MODULE_DIR)
    MODULE_DIR.mkdir(parents=True)
    for rel in CORPUS_FILES:
        txt = src_path(rel).read_text()
        idx = txt.rfind("\ndef main")
        if idx != -1:
            txt = txt[:idx] + "\n"
        (MODULE_DIR / pathlib.Path(rel).name).write_text(txt)
    (MODULE_DIR / "All.lean").write_text(
        "\n".join(f"import Exp085.{pathlib.Path(n).stem}" for n in CORPUS_FILES) + "\n"
    )
    env = {"LEAN_PATH": str(WORKDIR)}
    lean = elan_bin("lean")
    results = {}
    for rel in CORPUS_FILES + ["All.lean"]:
        mod = pathlib.Path(rel).stem
        rc, out, err = run([lean, "-o", str(MODULE_DIR / f"{mod}.olean"),
                            str(MODULE_DIR / f"{mod}.lean")],
                           cwd=WORKDIR, env_extra=env, timeout=600)
        results[mod] = {"rc": rc, "errors": len(re.findall(r"^error", out + err, re.M))}
    return results


def kernel1_lean() -> dict:
    lean = elan_bin("lean")
    rc, out, err = run([lean, str(MODULE_DIR / "All.lean")],
                       cwd=WORKDIR, env_extra={"LEAN_PATH": str(WORKDIR)}, timeout=900)
    return {
        "kernel": "lean (elaborator + kernel)",
        "exit": rc,
        "errors": len(re.findall(r"^error", out + err, re.M)),
        "sorry_warnings": len(re.findall(r"declaration uses 'sorry'", out + err)),
        "stderr_tail": err.strip().splitlines()[-3:],
    }


def kernel2_leanchecker() -> dict:
    lc = elan_bin("leanchecker")
    rc, out, err = run([lc, "Exp085.All"],
                       cwd=WORKDIR, env_extra={"LEAN_PATH": str(WORKDIR)}, timeout=1800)
    return {
        "kernel": "leanchecker (independent re-check of .olean)",
        "exit": rc,
        "stdout_lines": len(out.splitlines()),
        "problem_lines": len(re.findall(r"(?i)error|failed|sorryAx", out + err)),
        "stderr_tail": err.strip().splitlines()[-3:],
    }


def kernel3_nanoda() -> dict:
    exp = elan_bin("lean4export")
    nd = elan_bin("nanoda_bin")
    env = {"LEAN_PATH": str(WORKDIR)}
    rc, out, err = run([exp, "Exp085.All"], cwd=WORKDIR, env_extra=env, timeout=1800)
    export_lines = len(out.splitlines())
    if rc != 0:
        return {"kernel": "nanoda_bin", "exit": rc, "stage": "export_failed",
                "export_lines": export_lines, "stderr_tail": err.strip().splitlines()[-3:]}
    (WORKDIR / "all.ndjson").write_text(out)
    cfg_path = WORKDIR / "cfg_all.json"
    cfg_path.write_text(json.dumps(NANODA_CFG, indent=1))
    rc2, out2, err2 = run([nd, str(cfg_path)], cwd=WORKDIR, timeout=1800)
    combined = out2 + err2
    checked = re.search(r"Checked (\d+) declarations", combined)
    # nanoda prints "no typechecker errors" on success, which a naive regex would count
    # as one error. Require an explicit numeric count instead.
    m = re.search(r"Checked \d+ declarations with (\d+) typechecker errors", combined)
    n_errors = int(m.group(1)) if m else None
    if n_errors is None:
        # Fallback: a bare "no typechecker errors" phrase means zero.
        n_errors = 0 if re.search(r"with no typechecker errors", combined) else None
    return {
        "kernel": "nanoda_bin (external type checker)",
        "exit": rc2,
        "stage": "check",
        "export_lines": export_lines,
        "checked_declarations": int(checked.group(1)) if checked else None,
        "typechecker_errors": n_errors,
        "stdout_tail": combined.strip().splitlines()[-3:],
    }


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rebuild", action="store_true",
                    help="build the corpus and re-run all three kernels (slow)")
    args = ap.parse_args()

    missing = [n for n in CORPUS_FILES if not src_path(n).exists()]
    if missing:
        sys.exit(f"FATAL: corpus files missing: {missing}")

    corpus_hash, per_file_hash = corpus_sha256()
    print(f"corpus sha256 = {corpus_hash}")
    print(f"toolchain     = {TOOLCHAIN_EXPECTED}")

    record: dict = {
        "experiment": "EXPERIMENT 085",
        "hypothesis_id": "H-LEAN-085",
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "corpus": {
            "files": CORPUS_FILES,
            "sha256": corpus_hash,
            "sha256_per_file": per_file_hash,
            "toolchain_expected": TOOLCHAIN_EXPECTED,
        },
        "note": "RAW record. Contains measurements only, no verdicts. "
                "Verdicts are assigned in pt_lean_audit_085_evaluate.py against the frozen prereg.",
    }

    print("\n[Arm B] imports ...")
    record["arm_b_mathlib_contact"] = measure_imports()
    print(f"  imports total = {record['arm_b_mathlib_contact']['n_imports_total']}")

    print("[Arm C] assumption load ...")
    record["arm_c_assumption_load"] = measure_assumptions()
    t = record["arm_c_assumption_load"]["totals"]
    print(f"  structures={t['n_structures']} assumed_props={t['n_assumed_props']} "
          f"theorems={t['n_theorems']} ratio={t['ratio_assumed_per_theorem']}")

    if args.rebuild:
        print("\n[Arm A] building corpus ...")
        record["arm_a_build"] = build_corpus()
        print("[Arm A] kernel 1: lean ...")
        record["arm_a_kernel1"] = kernel1_lean()
        print(f"  exit={record['arm_a_kernel1']['exit']} errors={record['arm_a_kernel1']['errors']}")
        print("[Arm A] kernel 2: leanchecker ...")
        record["arm_a_kernel2"] = kernel2_leanchecker()
        print(f"  exit={record['arm_a_kernel2']['exit']}")
        print("[Arm A] kernel 3: nanoda_bin (export + check, slow) ...")
        record["arm_a_kernel3"] = kernel3_nanoda()
        print(f"  exit={record['arm_a_kernel3']['exit']} "
              f"checked={record['arm_a_kernel3'].get('checked_declarations')}")
    else:
        record["arm_a_kernel1"] = {"skipped": "run with --rebuild to measure"}
        record["arm_a_kernel2"] = {"skipped": "run with --rebuild to measure"}
        record["arm_a_kernel3"] = {"skipped": "run with --rebuild to measure"}

    out_path = REPO / "pt_lean_audit_085_raw.json"
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False))
    print(f"\n-> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
