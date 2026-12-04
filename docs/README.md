# Research and Experiment Documentation (Alpöge–Claude Proof Synthesis)

This directory contains the structured documentation, comparative analyses, and results matrices for the Riemann Hypothesis quantum synthesis aligned with the Alpöge–Claude Lean 4 proof standard (Stepanov method, Weil bounds, and algebraic theta chains).

## Document Index

1. **[The Simplified Riemann Compendium: Discrete Metaplectic Toy Model & Exploratory Synthesis](simplified_riemann_proof_compendium.md)**
   - Architectural walkthrough of our exploratory metaplectic reduction and finite-modulus spectral experiments.
   - Details the rank-2 master operator $W_q = \Pi_G \cdot D_1 \cdot F_q$ tested for $q \in \{3, 5, 7, 11, 13\}$, finite Weil-representation toy models, and the 109.6x source-byte ratio (`240,636` vs `2,195` bytes).
   - German reference edition: [`simplified_riemann_proof_compendium_de.md`](simplified_riemann_proof_compendium_de.md).

2. **[Alpöge–Claude `Zeta23` Guide: Architecture & Mathematical Walkthrough](alpoge_claude_riemann_proof_guide.md)**
   - Architectural deconstruction of the upstream 337-file Lean 4 `zeta-23-lean-review` formalization (`remark.pdf` and `Zeta23` critical-line zero-density bounds, not a full RH/GRH proof).
   - Detailed chapter-by-chapter mapping of Theorems A–E, Lemma R, the $\sqrt{X}$ theta-lift multiplicity mechanism, and the Pair Ceiling.
   - German reference edition: [`alpoge_claude_riemann_proof_guide_de.md`](alpoge_claude_riemann_proof_guide_de.md).

3. **[Anthropic Preregistration Proposal: Lean 4 Proof Simplification](alpoge_anthropic_prereg_proposal.md)**
   - Formal collaborative preregistration proposal to Levent Alpöge and Anthropic.
   - Proposes replacing continuous Euler–Maclaurin contour integrals with the verified rank-2 discrete metaplectic kernel in Mathlib.

4. **[Alpöge–Claude vs. Riemann Synthesis Comparative Analysis](comparison_alpoge_riemann_synthesis.md)**
   - Comprehensive comparison between the 4 pillars of the Lean 4 proof and their quantum-mechanical realizations in `primequant`.
   - Structural translation table: Stepanov multiplicity $\leftrightarrow$ walk depth $L = \lfloor\sqrt{q}\rfloor$, Weil Gauss sums $\leftrightarrow$ quadratic phases $e_q(h Q(x))$, Deligne bound $\leftrightarrow$ GGP spectral gap.
   - German reference edition: [`comparison_alpoge_riemann_synthesis_de.md`](comparison_alpoge_riemann_synthesis_de.md).

5. **[Strategic Memorandum: Lean 4 Transfer & Exploratory Simplification](strategic_lean4_alpoge_synthesis.md)**
   - Architectural assessment of transferring finite-modulus Weil structures to Lean 4.
   - Outlines 3 exploratory refactoring levers for modularizing the 337-file `Zeta23` critical-line codebase.
   - German reference edition: [`strategic_lean4_alpoge_synthesis_de.md`](strategic_lean4_alpoge_synthesis_de.md).

6. **[Preregistration Sharpening Plan: Weil–Theta Lift](prereg_sharpening_weil_theta.md)**
   - Mathematical definition of the Weil representation $Mp_2(\mathbb{F}_q)$ over cyclotomic rings $\mathbb{Z}[\zeta_q]$.
   - Galois projector $\Pi_G$, trace-gram matrices, and quantitative falsification criteria.
   - German reference edition: [`prereg_sharpening_weil_theta_de.md`](prereg_sharpening_weil_theta_de.md).

7. **[Master Inventory: Experiments & Physical QPU Results Matrix](experiments_and_qpu_results_matrix.md)**
   - Complete record linking all historical and contemporary IBM Quantum jobs (backends, job IDs, tokens, raw data, and evaluation verdicts).
   - Covers 160-circuit jobs (EXP-055), Ramanujan resonance (EXP-059), and the synthesis series EXP-060 through EXP-073.

8. **[Universal Master Experiment Ledger & Report](universal_all_experiments_master_report.md)**
   - Master report generated across all 91 registered experiments in the repository with exact SHA-256 hashes and verdicts.

9. **[Proof Ladder & Verification Task Tracker](task_alpoge_proof_ladder.md)**
   - Detailed milestone and task progression log tracking all implementation, verification, and hardware validation phases.

10. **[Multi-Kernel Lean 4 Verification Report](lean4_multi_kernel_verification_report.md)**
    - Scoped 6-kernel verification report certifying our standalone conditional record theorems and finite-range checks across:
      1. Lean 4 Native Kernel (`lean -t 0`, 55 conditional record theorems across 6 standalone `*Verified.lean` files; draft files `MasterKernel.lean` and `Metaplectic.lean` still retain `sorry`)
      2. Lean FRO Official Kernel Replayer (`leanchecker`, exit code 0 on compiled `.olean` artifacts)
      3. Nanoda Rust Independent Typechecker (`nanoda_bin`, 59,470 declarations verified with 0 errors across the compiled `.olean` export)
      4. Comparator Headline Theorem Audit (12 algebraic record properties & signature checks across `comparator/`)
      5. Exact Discrete Metaplectic SVD & Fluctuation Annihilation (strict rank-2 for tested small prime moduli $q \in \{3, 5, 7, 11, 13\}$)
      6. High-Throughput Prime-Sieve Arithmetic Sweep to $10^{10}$ (455,052,511 primes counted in pure arithmetic, external to Lean 4).

11. **[Source Papers Audit & Methodology Synchronization](source_papers_methodology_audit.md)**
   - Chronological cross-audit of source papers against our mathematical models, Lean 4 formalization sketches, and IBM Quantum QPU data.
   - Documents synchronization points, the empirical Latorre–Sierra check, the 109.6x source-byte ratio comparison, and Masullo (2026) documented as an unfinished, non-Lean-evaluated raw draft.

12. **[Storage Architecture & Streaming Engine for 455 Million Primes ($10^{10}$)](primes_10e10_storage_architecture.md)**
   - Comprehensive format benchmark across ASCII (4.95 GB), uint64 (3.64 GB), Bitset (625 MB), and Half-Gap Delta (455 MB).
   - Details GitHub's 100 MB hard limit and why committing raw binary datasets $> 100\text{ MB}$ to Git breaks pushes.
   - Provides the deterministic OpenMP C code-as-data generator, zero-copy memory-mapped Python API (`PrimeTable10e10`), and checksum verification.

13. **[Anthropic / Alpöge Collaborative Submission Dossier](alpoge_anthropic_collaborative_submission_dossier.md)**
   - Draft collaborative Mathlib integration proposal and pull-request blueprint aligned with Levent Alpöge and the Anthropic formal math team.
   - Synthesizes the 6 standalone `*Verified.lean` record modules (55 conditional record theorems; core `MasterKernel.lean` / `Metaplectic.lean` remain drafts with `sorry`), multi-kernel `.olean` checks, and the 4-step upstream Mathlib PR plan.

14. **[Reviewer FAQ: `IsStarProjection.conjugate` (mathlib4 PR #46738)](star_projection_conjugate_reviewer_faq.md)**
   - Empirical evaluation of 10 comparable Mathlib PRs (#35898, #35997, #40513, #40516, #45485, #45488, #45489, #45491, #45966, #46687) and the 20 recurring reviewer question types.
   - 14 answered questions for the upstream PR, each technical claim machine-checked in [`StarProjectionConj.lean`](../zeta-23-lean-review/Zeta23/Weil/StarProjectionConj.lean).
   - Includes an honest weak-point assessment and a four-question self-test on AI-provenance obligations.

---

## Synthesis of the EXP-060 to EXP-073 Experiment Series

| Experiment | Designation | Method / Backend | Status / Verdict | Key Result |
|---|---|---|---|---|
| **EXP-060** | Weil–Theta Lift / Stepanov Resonance | Statevector ($q \in \{2,3,5,7,11\}$) | **`CONFIRMED_ALL_HYPOTHESES`** | Exact trace-gram invariance, resonant peak at $L=\lfloor\sqrt{q}\rfloor$, entanglement robust against noise. |
| **EXP-061** | Path Quadrics & Weil Saturation | Statevector / Clifford Chain | `MIXED` | Bit-exact equality of Ramanujan sums with Deligne character sums ($|G|^2 = q^k$); inversion swap detected. |
| **EXP-062** | Von Mangoldt State & GRH Decay | Statevector / Exact Arithmetic | `REFUTED` (Popperian) | Chebyshev bias / prime-race fluctuations identified: scaling follows $O(\ln^2 X / X)$ instead of naive $O(1/X)$. |
| **EXP-063** | Clifford–Weil Walk on Real Hardware | Real QPU (`ibm_fez`, Job `dc1f7ids2omc738ahl0g`) | **`CONFIRMED_ALL_HYPOTHESES`** | Hardware extinction resonance $P_{L=2}(q_0=0) = \mathbf{98.08\%}$ using only $10.49\text{ s}$ QPU quota. |
| **EXP-064** | Artin–Schreier & Deligne Bounds | Statevector / $\mathbb{Z}[\zeta_q]$ ($q \le 19$) | **`CONFIRMED_ALL_HYPOTHESES`** | Exact Gauss saturation $|S|^2 = q \cdot 1$; Deligne bound $\le 4q$ for cubic forms verified across all Galois embeddings. |
| **EXP-065** | Logarithmic Entropy Asymptotics | Statevector ($N \le 16383$) | **`CONFIRMED_ALL_HYPOTHESES`** | Latorre–Sierra tension resolved: $S_{vN} = 0.5967 \ln(N) - 0.8972$ with $R^2=0.9955$; $\alpha \to 1$ refuted. |
| **EXP-066** | Wigner Semicircle & Sato–Tate Emergence | Statevector ($q \le 1009$) | `MIXED` | Moments $m_2=1/4, m_4=1/8, m_6=5/64$ confirm Catalan numbers; KS test detects $\mu_3$ ramification at $q \equiv 1 \pmod 3$. |
| **EXP-067** | Frobenius–Bell Spectroscopy | Real QPU (`ibm_fez`, Job `dc1kabqnj2vs73dffch0`) | **`CONFIRMED_ALL_HYPOTHESES`** | Artin–Schreier Frobenius eigenangles over $\mathbb{F}_5$ verified within $0.07\%$ to $0.38\%$ on physical QPU ($10.50\text{ s}$ quota). |
| **EXP-068** | Frobenius Monodromy Pair Correlation | Statevector ($q \le 20000$) | **`CONFIRMED_ALL_HYPOTHESES`** | Confirmed Montgomery–Odlyzko GUE repulsion ($P(s<0.2)=0.012$) over finite fields. |
| **EXP-069** | Jacobi–Frobenius Symplectic Asymptotics | Statevector ($\text{USp}(2g)$) | **`CONFIRMED_ALL_HYPOTHESES`** | Quadratic level repulsion in $\text{USp}(2g)$ verified ($P(s<0.2)=0.74\%$). |
| **EXP-070** | CUE Wigner Surmise Synthesis | Statevector ($N=1000$) | **`CONFIRMED_ALL_HYPOTHESES`** | Spacing convergence ratio $0.0435$ against Poisson baseline confirmed. |
| **EXP-071** | Prime-GUE Spectral Duality | Statevector & Numerical | **`CONFIRMED_ALL_HYPOTHESES`** | Genuine non-trivial Riemann zeros exhibit zero-spacing suppression ($P(s<0.2)=0.00$) and Weil–Cramer resonance ($C=1.491$). |
| **EXP-072** | Metaplectic Simplification Toy Study | Statevector & Symbolic | `MIXED_PARTIAL` | Finite-modulus projector idempotence tested; 29.08x source-byte ratio vs comparison target. |
| **EXP-073** | Ultra-Compression Master Kernel | Statevector & SVD | **`CONFIRMED_WITHIN_FINITE_SCOPE`** | Master operator $W_q = \Pi_G \cdot D_1 \cdot F_q$ observed strictly rank-2 for tested $q \in \{3, 5, 7, 11, 13\}$, with **109.6x source-byte ratio** (`240,636` vs `2,195` bytes). |
