#!/usr/bin/env python3
"""EXPERIMENT 092 — Einstufung der Rohdaten gegen das eingefrorene Prereg.

Dieses Skript entscheidet NICHTS neu. Es liest die Schwellen aus
`pt_gtw_network_transfer_092_prereg.json` (SHA-256-verifiziert gegen die
.sha256-Datei), vergleicht sie mit `pt_gtw_network_transfer_092_raw.json` und
schreibt die Urteile nach `pt_gtw_network_transfer_092_results.json`.

Disziplin:
  * Schwellen kommen AUSSCHLIESSLICH aus dem Prereg. Sie stehen hier nicht im Code.
  * Ist das Prereg nachtraeglich veraendert worden, bricht das Skript ab.
  * Fehlt eine Messung, wird der Arm als UNMEASURED eingestuft — nicht als bestanden.

Aufruf:
    python3 pt_gtw_network_transfer_092_evaluate.py
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent
PREREG = REPO / "pt_gtw_network_transfer_092_prereg.json"
PREREG_SHA = REPO / "pt_gtw_network_transfer_092_prereg.sha256"
RAW = REPO / "pt_gtw_network_transfer_092_raw.json"
RESULTS = REPO / "pt_gtw_network_transfer_092_results.json"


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
    """Compare one measurement dict against the frozen thresholds of one arm."""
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
        if key.startswith("max_") or key.endswith("_max"):
            ok = value <= limit
            rel = "<="
        elif key.startswith("min_") or key.endswith("_min"):
            ok = value >= limit
            rel = ">="
        else:
            raise ValueError(f"threshold {key!r} must be a max_/_max or min_/_min bound")
        checks.append(
            {
                "threshold": key,
                "limit": limit,
                "value": value,
                "relation": rel,
                "satisfied": ok,
            }
        )

    all_ok = all(c["satisfied"] for c in checks)
    return {
        "arm": arm_id,
        "verdict": ids["confirmed"] if all_ok else ids["refuted"],
        "null_hypothesis": arm["null_hypothesis"],
        "thresholds": thresholds,
        "checks": checks,
        "measurements": measurements,
        "reason": (
            "alle Schwellen erfuellt"
            if all_ok
            else "mindestens eine Schwelle verletzt: "
            + ", ".join(
                f"{c['threshold']}={c['value']} (gefordert {c['relation']} {c['limit']})"
                for c in checks
                if not c["satisfied"]
            )
        ),
    }


def evaluate(prereg: dict, raw: dict) -> dict:
    arms = prereg["arms"]
    verdicts = []
    for arm_id, arm in arms.items():
        meas = raw.get(arm_id, {}).get("measurements", {})
        verdicts.append(grade(arm_id, arm, meas))

    return {
        "experiment": "EXPERIMENT 092",
        "hypothesis_id": "H-GTW-092",
        "evaluated_at": raw.get("measured_at"),
        "prereg_sha256": hashlib.sha256(PREREG.read_bytes()).hexdigest(),
        "verdicts": verdicts,
        "summary": {
            "n_arms": len(verdicts),
            "confirmed": sum(1 for v in verdicts if "_CONFIRMED" in v["verdict"]),
            "refuted": sum(1 for v in verdicts if "_REFUTED" in v["verdict"]),
            "unmeasured": sum(1 for v in verdicts if v["verdict"] == "UNMEASURED"),
        },
    }


def main() -> int:
    prereg = verify_prereg()
    if not RAW.exists():
        sys.exit(f"FATAL: {RAW.name} missing — run pt_gtw_network_transfer_092.py first.")
    raw = json.loads(RAW.read_text())
    out = evaluate(prereg, raw)
    RESULTS.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for v in out["verdicts"]:
        print(f"  {v['arm']:46s} -> {v['verdict']}")
        print(f"      {v['reason']}")
    print(f"\n-> {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
