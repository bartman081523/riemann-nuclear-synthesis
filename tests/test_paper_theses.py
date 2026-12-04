"""Tests pinning the intro provenance data to the committed audit document.

The intro video states, on screen and in narration, which papers it builds on.
That is a factual claim about our own documentation, so it is tested rather
than trusted: every entry's anchor must really occur near the line it names.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_DIR = REPO_ROOT / "presentation"
if str(PRESENTATION_DIR) not in sys.path:
    sys.path.insert(0, str(PRESENTATION_DIR))

import paper_theses as theses  # noqa: E402


def test_audit_document_exists():
    assert (REPO_ROOT / theses.AUDIT_DOC).is_file()


def test_papers_present():
    assert len(theses.PAPERS) >= 10, "intro should cover the cited corpus"


@pytest.mark.parametrize("paper", theses.PAPERS, ids=[p.key for p in theses.PAPERS])
def test_anchor_occurs_near_documented_line(paper):
    """The claim we narrate must be traceable to the audit document."""
    lines = theses.audit_lines()
    lo = max(0, paper.doc_line - 41)
    hi = min(len(lines), paper.doc_line + 40)
    window = "\n".join(lines[lo:hi])
    assert paper.anchor in window, (
        f"{paper.key}: anchor {paper.anchor!r} not within ±40 lines of "
        f"{theses.AUDIT_DOC}:{paper.doc_line}")


@pytest.mark.parametrize("paper", theses.PAPERS, ids=[p.key for p in theses.PAPERS])
def test_role_is_known(paper):
    assert paper.role in theses.ROLE_ORDER


@pytest.mark.parametrize("paper", theses.PAPERS, ids=[p.key for p in theses.PAPERS])
def test_thesis_and_narration_nonempty(paper):
    assert paper.thesis.strip(), f"{paper.key}: empty thesis"
    assert paper.narration.strip(), f"{paper.key}: empty narration"


def test_every_role_has_at_least_one_paper():
    counts = theses.counts()
    for role in theses.ROLE_ORDER:
        assert counts[role] >= 1, f"role {role} is empty in the intro"


def test_refutation_is_present():
    """The intro promises a refuted paper; there must be exactly one."""
    assert len(theses.by_role("refuted")) == 1


def test_counts_match_total():
    assert sum(theses.counts().values()) == len(theses.PAPERS)


def test_sources_cited_by_the_intro_exist():
    """Files the intro claims as verification artefacts must be on disk."""
    missing = []
    for paper in theses.PAPERS:
        for rel in paper.verified_by:
            if not (REPO_ROOT / rel).exists():
                missing.append(f"{paper.key}: {rel}")
    # Riemann/Weil cross-references live in the sibling checkout, so only
    # report paths inside this repository.
    assert not [m for m in missing if not m.split(": ")[1].startswith(
        ("zeta-23-lean-review/",))], missing


def test_narration_script_covers_every_role():
    """build_intro.script() must produce one utterance per scene role."""
    from build_intro import script

    # Scene slugs are plural in two cases; the role names are singular.
    role_to_slug = {
        "foundation": "foundations",
        "cited": "reproduced",
        "refuted": "refuted",
        "target": "target",
        "ours": "ours",
    }

    items = script()
    slugs = [s for s, _ in items]
    assert slugs[0] == "prologue"
    assert slugs[-1] == "handoff"
    for role in theses.ROLE_ORDER:
        expected = role_to_slug[role]
        assert expected in slugs, (
            f"role {role!r} has no scene in the narration script "
            f"(expected slug {expected!r}, got {slugs})")
    for slug, text in items:
        assert len(text.split()) >= 20, f"{slug}: narration too short"
