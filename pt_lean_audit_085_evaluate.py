#!/usr/bin/env python3
"""EXPERIMENT 085 — Einstufung der Rohdaten gegen das eingefrorene Prereg.

Dieses Skript entscheidet NICHTS neu. Es liest die Schwellen aus
`pt_lean_audit_085_prereg.json` (SHA-256-verifiziert gegen die .sha256-Datei),
vergleicht sie mit `pt_lean_audit_085_raw.json` und schreibt die Urteile nach
`pt_lean_audit_085_results.json`.

Disziplin:
  * Schwellen kommen AUSSCHLIESSLICH aus dem Prereg. Sie stehen hier nicht im Code.
  * Ist das Prereg nachtraeglich veraendert worden, bricht das Skript ab.
  * Fehlt eine Messung, wird der Arm als UNMEASURED eingestuft — nicht als bestanden.

Aufruf:
    python3 pt_lean_audit_085_evaluate.py
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent
PREREG = REPO / "pt_lean_audit_085_prereg.json"
PREREG_SHA = REPO / "pt_lean_audit_085_prereg.sha256"
RAW = REPO / "pt_lean_audit_085_raw.json"
RESULTS = REPO / "pt_lean_audit_085_results.json"


def verify_prereg() -> dict:
    """Load the prereg and prove it is byte-identical to the frozen digest."""
    if not PREREG_SHA.exists():
        sys.exit(f"FATAL: {PREREG_SHA.name} missing — cannot prove the prereg was frozen.")
    expected = PREREG_SHA.read_text().split()[0]
    actual = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    if actual != expected:
        sys.exit(
            "FATAL: prereg was modified after freezing.\n"
            f"  frozen: {expected}\n  actual: {actual}\n"
            "Thresholds must not be adjusted post-hoc (Einstufung statt Re-Decide)."
        )
    return json.loads(PREREG.read_text())


def grade(arm_id: str, arm: dict, measurements: dict) -> dict:
    """Compare one measurement dict against the frozen thresholds of one arm.

    Returns a verdict record. `measurements` must contain every key the arm's
    thresholds refer to; a missing key yields UNMEASURED rather than a pass.
    """
    thresholds = arm["thresholds"]
    ids = arm["verdict_ids"]
    missing = [k for k in thresholds if k not in measurements]
    if missing:
        return {
            "arm": arm_id,
            "verdict": "UNMEASURED",
            "reason": f"measurement(s) missing: {missing}",
            "thresholds": thresholds,
            "measurements": measurements,
        }

    checks: list[dict] = []
    for key, limit in thresholds.items():
        value = measurements[key]
        # Naming convention, accepted as either prefix or suffix so that the frozen
        # prereg wording (`max_errors`, `min_imports_for_contact`) needs no editing:
        #   max_* / *_max  ->  value must not exceed limit
        #   min_* / *_min  ->  value must be at least limit
        if key.startswith("max_") or key.endswith("_max"):
            ok = value <= limit
            rel = "<="
        elif key.startswith("min_") or key.endswith("_min"):
            ok = value >= limit
            rel = ">="
        else:
            raise ValueError(f"threshold {key!r} must be a max_/_max or min_/_min bound")
        checks.append({"threshold": key, "limit": limit, "value": value,
                       "relation": rel, "satisfied": ok})

    all_ok = all(c["satisfied"] for c in checks)
    return {
        "arm": arm_id,
        "verdict": ids["confirmed"] if all_ok else ids["refuted"],
        "null_hypothesis": arm["null_hypothesis"],
        "thresholds": thresholds,
        "checks": checks,
        "measurements": measurements,
        "reason": (
            "alle Schwellen erfuellt" if all_ok
            else "mindestens eine Schwelle verletzt: "
                 + ", ".join(f"{c['threshold']}={c['value']} (gefordert {c['relation']} {c['limit']})"
                             for c in checks if not c["satisfied"])
        ),
    }


def main() -> int:
    prereg = verify_prereg()
    if not RAW.exists():
        sys.exit(f"FATAL: {RAW.name} missing — run pt_lean_audit_085.py first.")
    raw = json.loads(RAW.read_text())

    # Corpus identity: the prereg froze a corpus; the raw record must name the same one.
    corpus_note = None
    if raw["corpus"]["files"] != prereg["corpus"]["files"]:
        corpus_note = ("WARNUNG: der gemessene Korpus ist nicht der im Prereg genannte. "
                       "Einstufung bezieht sich auf den GEMESSENEN Korpus.")

    arms = prereg["arms"]

    # --- Arm A: kernel independence
    k1 = raw.get("arm_a_kernel1", {})
    k2 = raw.get("arm_a_kernel2", {})
    k3 = raw.get("arm_a_kernel3", {})
    measured_a = {}
    if "errors" in k1 and "exit" in k2 and "exit" in k3:
        # A kernel "disagrees" if it errors or exits non-zero.
        kernel_errors = k1.get("errors", 0)
        kernel_errors += 0 if k2.get("exit") == 0 else 1
        kernel_errors += 0 if k3.get("exit") == 0 else 1
        measured_a = {"max_errors": kernel_errors}

    # --- Arm B: Mathlib contact
    mb = raw.get("arm_b_mathlib_contact", {})
    measured_b = {}
    if "n_imports_total" in mb:
        measured_b = {"min_imports_for_contact": mb["n_imports_total"]}

    # --- Arm C: assumption load
    mc = raw.get("arm_c_assumption_load", {}).get("totals", {})
    measured_c = {}
    if "ratio_assumed_per_theorem" in mc and mc["ratio_assumed_per_theorem"] is not None:
        measured_c = {"ratio_max": mc["ratio_assumed_per_theorem"]}

    verdicts = [
        grade("arm_a_kernel_independence", arms["arm_a_kernel_independence"], measured_a),
        grade("arm_b_mathlib_contact", arms["arm_b_mathlib_contact"], measured_b),
        grade("arm_c_assumption_load", arms["arm_c_assumption_load"], measured_c),
    ]

    out = {
        "experiment": "EXPERIMENT 085",
        "hypothesis_id": "H-LEAN-085",
        "evaluated_at": raw.get("measured_at"),
        "prereg_sha256": hashlib.sha256(PREREG.read_bytes()).hexdigest(),
        "corpus_sha256": raw["corpus"]["sha256"],
        "corpus_note": corpus_note,
        "kernel_evidence": {
            "kernel1_lean": k1,
            "kernel2_leanchecker": k2,
            "kernel3_nanoda": k3,
        },
        "verdicts": verdicts,
        "summary": {
            "n_arms": len(verdicts),
            "confirmed": sum(1 for v in verdicts if v["verdict"].endswith("CONFIRMED")
                             or "_CONFIRMED_" in v["verdict"]),
            "refuted": sum(1 for v in verdicts if "_REFUTED_" in v["verdict"]),
            "unmeasured": sum(1 for v in verdicts if v["verdict"] == "UNMEASURED"),
        },
    }
    RESULTS.write_text(json.dumps(out, indent=1, ensure_ascii=False))

    for v in verdicts:
        print(f"  {v['arm']:32s} -> {v['verdict']}")
        print(f"      {v['reason']}")
    print(f"\n-> {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
