"""The cited and refuted papers behind the synthesis, as structured data.

Every entry is anchored to a line in ``docs/source_papers_methodology_audit.md``
(the committed audit). ``tests/test_paper_theses.py`` verifies that each author,
year and thesis snippet really occurs near that line, so this module cannot
silently drift from the document it claims to summarise.

The intro video reads its narration from here. Roles:

    foundation  — the mathematics we build on directly
    cited       — reproduced in this repository
    refuted     — reproduced, but the paper's own asymptotic claim is refuted
    target      — the 2026 formal proof we condense
    ours        — this repository's own thesis
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_DOC = "docs/source_papers_methodology_audit.md"


@dataclass(frozen=True)
class Paper:
    key: str
    authors: str
    year_label: str          # e.g. "1948 / 1964" — a label, not a computed value
    thesis: str              # one-sentence claim, as we understand it
    role: str                # foundation | cited | refuted | target | ours
    doc_line: int            # anchor line inside AUDIT_DOC
    anchor: str              # substring that must appear near doc_line
    narration: str = ""      # what the narrator says for this paper
    verified_by: Tuple[str, ...] = field(default_factory=tuple)


# Ordered so that telling them in sequence builds the argument.
PAPERS: Tuple[Paper, ...] = (
    Paper(
        key="weil",
        authors="Weil",
        year_label="1948 / 1964",
        thesis="The symplectic group acts on functions by a metaplectic "
               "representation, built from a Fourier transform and quadratic "
               "phase shears.",
        role="foundation",
        doc_line=197,
        anchor="Metaplectic representation of",
        narration="Weil, in the middle of the last century, described a "
                  "representation of the symplectic group. It is built from "
                  "exactly two ingredients: a Fourier transform, and a "
                  "quadratic phase.",
        verified_by=("src/primequant/weil.py",),
    ),
    Paper(
        key="stepanov",
        authors="Stepanov / Bombieri",
        year_label="1969 / 1974",
        thesis="The Riemann hypothesis for curves over finite fields follows "
               "elementarily, by counting points where an auxiliary function "
               "vanishes with multiplicity.",
        role="foundation",
        doc_line=186,
        anchor="Elementary proof of the Riemann Hypothesis for curves",
        narration="Then came Stepanov, and Bombieri's exposition of it. Over a "
                  "finite field, you can prove the Riemann hypothesis for curves "
                  "with an elementary trick: build an auxiliary function that "
                  "vanishes to high multiplicity.",
        verified_by=("src/primequant/weil.py",),
    ),
    Paper(
        key="deligne",
        authors="Deligne",
        year_label="1974",
        thesis="The Weil conjectures: in etale cohomology the Frobenius "
               "eigenvalues all have absolute value the square root of q.",
        role="foundation",
        doc_line=197,
        anchor="Frobenius eigenvalues have",
        narration="Deligne then proved the Weil conjectures. In etale "
                  "cohomology, every Frobenius eigenvalue sits on a circle of "
                  "radius root q. That is the arithmetic Riemann hypothesis.",
        verified_by=("src/primequant/weil.py",),
    ),
    Paper(
        key="montgomery_odlyzko",
        authors="Montgomery / Odlyzko",
        year_label="1973 / 1987",
        thesis="The pair correlation of the non-trivial zeros matches the "
               "Gaussian unitary ensemble, not a Poisson process.",
        role="foundation",
        doc_line=175,
        anchor="Odlyzko",
        narration="Montgomery predicted, and Odlyzko confirmed numerically, "
                  "that the spacings between zeros repel each other. They "
                  "follow the Gaussian unitary ensemble.",
        verified_by=("tests/test_pt_ququint_gue.py",),
    ),
    Paper(
        key="connes",
        authors="Connes",
        year_label="1999",
        thesis="The zeros appear as the absorption spectrum — missing spectral "
               "lines — of a noncommutative space of adele classes.",
        role="cited",
        doc_line=166,
        anchor="absorption spectrum",
        narration="Connes reframed the zeros entirely: they are not eigenvalues "
                  "you see, they are spectral lines you do not see. An "
                  "absorption spectrum in a noncommutative space.",
        verified_by=("pt_ram_q_hardware3_diag.py",),
    ),
    Paper(
        key="berry_keating",
        authors="Berry / Keating",
        year_label="1999",
        thesis="Semiclassical quantisation of the Hamiltonian x times p yields "
               "the smooth zero-counting law, with periodic orbits of period "
               "log p for each prime.",
        role="cited",
        doc_line=156,
        anchor="Periodic orbits have periods",
        narration="Berry and Keating took a Hamiltonian that looks absurd: x "
                  "times p. Its periodic orbits have periods equal to the "
                  "logarithms of the primes.",
        verified_by=("QUANTUM_ARCHITECTURE_IMPLEMENTATION.md",),
    ),
    Paper(
        key="keating_snaith",
        authors="Keating / Snaith",
        year_label="2000",
        thesis="The moments of zeta on the critical line are governed "
               "asymptotically by characteristic polynomials of random unitary "
               "matrices.",
        role="cited",
        doc_line=146,
        anchor="characteristic polynomials",
        narration="Keating and Snaith went further and matched the moments of "
                  "zeta to characteristic polynomials of random unitary "
                  "matrices.",
        verified_by=("pt_ququint_gue.py",),
    ),
    Paper(
        key="sierra_2007",
        authors="Sierra",
        year_label="2007",
        thesis="The x times p Hamiltonian is regularised by boundary wave "
               "functions from the Riemann-Siegel formula, turning the zeros "
               "into quantum resonances.",
        role="cited",
        doc_line=136,
        anchor="boundary wave functions",
        narration="Sierra then made the x times p model well defined, using "
                  "boundary waves from the Riemann-Siegel formula. The zeros "
                  "become resonances.",
        verified_by=("pt_s4_closure_theorem.py",),
    ),
    Paper(
        key="sierra_townsend",
        authors="Sierra / Townsend",
        year_label="2008",
        thesis="Connes' absorption spectrum emerges as the lowest Landau level "
               "of a charged particle in a crossed electric and magnetic field.",
        role="cited",
        doc_line=126,
        anchor="lowest Landau level",
        narration="And with Townsend, that picture appeared as a Landau "
                  "problem: a charged particle in crossed fields, restricted to "
                  "the lowest level.",
        verified_by=("pt_ram_q_isa.py",),
    ),
    Paper(
        key="srednicki",
        authors="Srednicki",
        year_label="2011",
        thesis="A local Riemann hypothesis follows by projecting the "
               "Berry-Keating Hamiltonian onto the lower oscillator "
               "eigenfunctions.",
        role="cited",
        doc_line=115,
        anchor="Local Riemann Hypothesis",
        narration="Srednicki proved a local version by projecting the "
                  "Berry-Keating Hamiltonian onto the lower oscillator levels.",
        verified_by=("tests/test_primequant_weil.py",),
    ),
    Paper(
        key="latorre_sierra",
        authors="Latorre / Sierra",
        year_label="2014",
        thesis="The prime state is preparable with a Miller-Rabin oracle, and "
               "its von Neumann entropy is conjectured to grow like log N.",
        role="refuted",
        doc_line=103,
        anchor="Quantum Computation of Prime Number States",
        narration="Latorre and Sierra built a state supported only on prime "
                  "positions, and conjectured that its entanglement grows "
                  "logarithmically. We reproduced the state. The conjecture "
                  "does not survive.",
        verified_by=("tests/test_pt_alpha_separation.py",),
    ),
    Paper(
        key="alpoge",
        authors="Alpöge / Claude",
        year_label="2026",
        thesis="Announces lifting Stepanov's multiplicity over the integers via "
               "theta lifts of length root X; released Lean 4 code proves "
               "critical-line density bounds (>= 2/3).",
        role="target",
        doc_line=70,
        anchor="Stepanov",
        narration="Levent Alpöge and Claude announced lifting Stepanov's "
                  "multiplicity with root X theta lifts. Their released Lean "
                  "four code checks critical-line density bounds, and it is enormous.",
        verified_by=("zeta-23-lean-review/",),
    ),
    Paper(
        key="ours",
        authors="this repository",
        year_label="2026",
        thesis="At finite prime places F_q, a single discrete metaplectic "
               "operator W_q has rank two and annihilates the q-2 non-trivial "
               "fluctuation modes; global adelic equivalence stays open.",
        role="ours",
        doc_line=90,
        anchor="Sub-linear Entanglement Scaling",
        narration="Our claim is narrow and checkable. At finite prime places, "
                  "that operator has rank two. Non-trivial modes cancel on the "
                  "tested primes. Global equivalence remains an open hypothesis.",
        verified_by=("zeta-23-lean-review/Zeta23/Weil/MasterKernelVerified.lean",),
    ),
)

ROLE_ORDER = ("foundation", "cited", "refuted", "target", "ours")


def by_role(role: str) -> Tuple[Paper, ...]:
    return tuple(p for p in PAPERS if p.role == role)


def counts() -> dict:
    return {r: len(by_role(r)) for r in ROLE_ORDER}


def audit_lines() -> list:
    return (REPO_ROOT / AUDIT_DOC).read_text(encoding="utf-8").splitlines()


if __name__ == "__main__":
    c = counts()
    print(f"{len(PAPERS)} entries: " + ", ".join(f"{k}={v}" for k, v in c.items()))
    for p in PAPERS:
        print(f"  [{p.role:10}] {p.authors:22} {p.year_label:14} {p.thesis[:60]}")
