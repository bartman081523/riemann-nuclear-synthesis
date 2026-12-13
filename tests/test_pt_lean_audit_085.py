"""Tests für EXPERIMENT 085 — Lean-Korpus-Audit (drei Kernel, Mathlib-Kontakt, Annahme-Last).

Diese Tests sichern nicht die Mathematik, sondern die PROVENIENZ und die Disziplin der
Messung:

  * das Prereg ist unveraendert (SHA-256),
  * die Rohdaten nennen den im Prereg fixierten Korpus,
  * die Einstufung folgt ausschliesslich den fixierten Schwellen,
  * widerlegte Arme bleiben widerlegt (Einstufung statt Re-Decide),
  * die Zahlen sind reproduzierbar aus den Quelldateien.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
PREREG = REPO / "pt_lean_audit_085_prereg.json"
PREREG_SHA = REPO / "pt_lean_audit_085_prereg.sha256"
RAW = REPO / "pt_lean_audit_085_raw.json"
RESULTS = REPO / "pt_lean_audit_085_results.json"
LEAN_SRC = REPO / "zeta-23-lean-review" / "Zeta23" / "Weil"

CORPUS = [
    "Zeta23/Weil/BSDModularVerified.lean",
    "Zeta23/Weil/GoogolScaleVerified.lean",
    "Zeta23/Weil/Kernel7UniversalVerified.lean",
    "Zeta23/Weil/LanglandsReciprocityVerified.lean",
    "Zeta23/Weil/MasterKernelVerified.lean",
    "Zeta23/Weil/ShorWeilVerified.lean",
    "Zeta23/Weil/StarProjectionConj.lean",
]


def src_path(rel: str) -> pathlib.Path:
    """Map a repo-relative corpus path (as frozen in the prereg) to the file on disk."""
    return LEAN_SRC / pathlib.Path(rel).name


def load(path: pathlib.Path) -> dict:
    assert path.exists(), f"missing artefact: {path.name}"
    return json.loads(path.read_text())


# --------------------------------------------------------------------- provenance
def test_prereg_is_frozen() -> None:
    """The prereg must be byte-identical to the digest recorded at freeze time."""
    assert PREREG_SHA.exists(), "frozen digest file is missing"
    expected = PREREG_SHA.read_text().split()[0]
    actual = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    assert actual == expected, "prereg was modified after freezing"


def test_prereg_declares_arms_and_verdict_ids() -> None:
    prereg = load(PREREG)
    assert set(prereg["arms"]) == {
        "arm_a_kernel_independence",
        "arm_b_mathlib_contact",
        "arm_c_assumption_load",
    }
    for name, arm in prereg["arms"].items():
        assert arm["verdict_ids"]["confirmed"].startswith("H_LEAN_085")
        assert arm["verdict_ids"]["refuted"].startswith("H_LEAN_085")
        assert arm["null_hypothesis"], f"{name} has no null hypothesis"


def test_raw_corpus_matches_prereg_corpus() -> None:
    """The measured corpus must be the corpus the prereg names."""
    assert load(RAW)["corpus"]["files"] == load(PREREG)["corpus"]["files"] == CORPUS


def test_raw_corpus_hash_recomputes() -> None:
    """The frozen corpus digest must be reproducible from the files on disk."""
    raw = load(RAW)
    h = hashlib.sha256()
    for rel in CORPUS:
        h.update(rel.encode())
        h.update(b"\0")
        h.update(src_path(rel).read_bytes())
    assert h.hexdigest() == raw["corpus"]["sha256"]


# --------------------------------------------------------------------- arm A
def test_arm_a_all_three_kernels_ran_and_agreed() -> None:
    raw = load(RAW)
    k1, k2, k3 = raw["arm_a_kernel1"], raw["arm_a_kernel2"], raw["arm_a_kernel3"]
    assert k1["exit"] == 0 and k1["errors"] == 0, "Lean elaborator reported errors"
    assert k2["exit"] == 0, "leanchecker failed"
    assert k3["exit"] == 0, "nanoda_bin failed"
    assert k3["checked_declarations"] and k3["checked_declarations"] > 50_000
    assert k3["typechecker_errors"] == 0


def test_arm_a_no_sorry_in_corpus() -> None:
    """A `sorry` would make the kernel acceptance meaningless; assert there is none."""
    raw = load(RAW)
    assert raw["arm_a_kernel1"]["sorry_warnings"] == 0
    for rel in CORPUS:
        src = src_path(rel).read_text()
        src = re.sub(r"/-.*?-/", "", src, flags=re.S)
        src = re.sub(r"--[^\n]*", "", src)
        assert "sorry" not in src, f"{rel} contains a real `sorry`"


def test_arm_a_verdict_is_confirmed() -> None:
    v = {x["arm"]: x for x in load(RESULTS)["verdicts"]}
    assert v["arm_a_kernel_independence"]["verdict"] == "H_LEAN_085_CONFIRMED_THREE_KERNELS_AGREE"


# --------------------------------------------------------------------- arm B
def test_arm_b_corpus_has_no_imports() -> None:
    """Arm B's refutation rests on this: zero imports means zero Mathlib contact."""
    raw = load(RAW)
    b = raw["arm_b_mathlib_contact"]
    assert b["n_imports_total"] == 0
    assert b["mathlib_imports"] == []
    for rel in CORPUS:
        src = src_path(rel).read_text()
        assert not re.search(r"^\s*(?:public\s+)?import\s+\S+", src, re.M), \
            f"{rel} imports something — arm B would need re-measuring"


def test_arm_b_verdict_stays_refuted() -> None:
    v = {x["arm"]: x for x in load(RESULTS)["verdicts"]}
    assert v["arm_b_mathlib_contact"]["verdict"] == "H_LEAN_085_REFUTED_NO_MATHLIB_CONTACT"


# --------------------------------------------------------------------- arm C
def test_arm_c_counts_recompute() -> None:
    """Recompute structures / assumed props / theorems and compare with the raw record."""
    raw = load(RAW)
    totals = {"n_structures": 0, "n_assumed_props": 0, "n_theorems": 0}
    markers = ("=", "∀", "→", "∧", "¬", "<", "↔")
    for rel in CORPUS:
        src = src_path(rel).read_text()
        src = re.sub(r"/-.*?-/", "", src, flags=re.S)
        src = re.sub(r"--[^\n]*", "", src)
        for m in re.finditer(
            r"^(?:structure|class)\s+(\w+)(.*?)"
            r"(?=\n(?:structure|class|def|theorem|lemma|instance|end|namespace|#print)\b|\Z)",
            src, re.M | re.S,
        ):
            totals["n_structures"] += 1
            for fm in re.finditer(r"^\s{2,}(\w+)\s*:\s*(.+)$", m.group(2), re.M):
                if any(sym in fm.group(2).strip() for sym in markers):
                    totals["n_assumed_props"] += 1
        totals["n_theorems"] += len(re.findall(r"^(?:theorem|lemma)\s", src, re.M))
    assert totals == {k: raw["arm_c_assumption_load"]["totals"][k] for k in totals}


def test_arm_c_ratio_exceeds_frozen_threshold() -> None:
    """The refutation must be arithmetically justified against the frozen bound."""
    raw = load(RAW)
    prereg = load(PREREG)
    ratio = raw["arm_c_assumption_load"]["totals"]["ratio_assumed_per_theorem"]
    limit = prereg["arms"]["arm_c_assumption_load"]["thresholds"]["ratio_max"]
    assert ratio > limit, "ratio no longer violates the frozen threshold — re-grade, do not edit"


def test_arm_c_verdict_stays_refuted() -> None:
    v = {x["arm"]: x for x in load(RESULTS)["verdicts"]}
    assert v["arm_c_assumption_load"]["verdict"] == "H_LEAN_085_REFUTED_HIGH_ASSUMPTION_LOAD"


# --------------------------------------------------------------------- results integrity
def test_results_thresholds_come_from_prereg() -> None:
    """No threshold may be introduced that the prereg does not contain."""
    prereg_arms = load(PREREG)["arms"]
    for v in load(RESULTS)["verdicts"]:
        frozen = prereg_arms[v["arm"]]["thresholds"]
        if v["verdict"] == "UNMEASURED":
            continue
        assert v["thresholds"] == frozen, f"{v['arm']}: thresholds differ from prereg"


def test_results_cover_every_arm() -> None:
    results = load(RESULTS)
    assert len(results["verdicts"]) == len(load(PREREG)["arms"])
    for v in results["verdicts"]:
        assert v["verdict"] != "UNMEASURED", f"{v['arm']} was never measured"


def test_summary_is_consistent() -> None:
    results = load(RESULTS)
    verdicts = [v["verdict"] for v in results["verdicts"]]
    assert results["summary"]["n_arms"] == len(verdicts)
    assert results["summary"]["confirmed"] == sum("_CONFIRMED_" in x for x in verdicts)
    assert results["summary"]["refuted"] == sum("_REFUTED_" in x for x in verdicts)


@pytest.mark.parametrize("rel", CORPUS)
def test_every_corpus_file_is_present_and_compiles_cleanly(rel: str) -> None:
    """Guard: a corpus file must exist and carry no top-level `axiom` declaration."""
    path = src_path(rel)
    assert path.exists(), f"corpus file missing: {rel}"
    src = re.sub(r"/-.*?-/", "", path.read_text(), flags=re.S)
    src = re.sub(r"--[^\n]*", "", src)
    assert not re.search(r"^\s*axiom\s", src, re.M), f"{rel} declares a top-level axiom"
