# Proposal for Formal Preregistration & Collaborative Proof Simplification

**To:** Levent Alpöge & The Anthropic Formal Mathematics Team  
**From:** The `riemann-nuclear-synthesis` Research Consortium  
**Date:** November 25, 2026  
**Subject:** Collaborative Simplification of the Zeta23 Theta Chain via Discrete Metaplectic Factorization  
**Permanent Repository Reference:** [`https://github.com/bartman081523/riemann-nuclear-synthesis`](https://github.com/bartman081523/riemann-nuclear-synthesis)  
**Lean Formalization Prototype:** [`zeta-23-lean-review/Zeta23/Weil/Metaplectic.lean`](zeta-23-lean-review/Zeta23/Weil/Metaplectic.lean)  
**Empirical Evidence Ledger:** [`pt_universal_all_experiments_master_ledger.json`](pt_universal_all_experiments_master_ledger.json) (89 registered experiments)

---

## 1. Executive Summary

In your announcement note (`remark.pdf`), you rightly observe:
> *"In Stepanov’s argument resolving Riemann over function fields one uses a divisor involving multiplicity. This argument is a descendant of Stepanov’s, but multiplicity is hard to find over the integers, corresponding to something like differentiating whole numbers... Claude’s suggested length of chain of theta lifts, in view of each mimicking multiplicity, was $\sqrt{X}$... My intuition insists it will be massively simplified, likely immediately."*

The local `zeta-23-lean-review/` snapshot contains 316 core `Zeta23` modules across 337 `.lean` files formalizing critical-line zero-density bounds (`>2/3`, `>5/6`) rather than a full proof of RH/GRH. Its scale reflects automated proof engineering of automorphic theta lifts, continuous adelic contour estimates, and local remainder tracking.

We outline an **exploratory modular simplification hypothesis** informed by our numerical and finite-field experiments:
By modeling the local Weil representation $Mp_2(\mathbb{F}_p)$ on finite-dimensional cyclotomic spaces $\mathbb{Z}[\zeta_p]$ and discrete 2-register coupled walks, we investigate whether local analytic estimates could be factored through **finite algebraic matrix identities** (not yet proved equivalent to `Zeta23`'s global theorems).

---

## 2. Key Components of the Proposed Simplification

```mermaid
flowchart LR
    subgraph Current["Current Zeta23 Architecture (Adelic Continuum)"]
        A1["Adelic Theta Lift over GL₂(𝔸_ℚ)"]
        A2["Manual p-adic Contour Integrations<br/>(PrimeSideA, PrimeSideB)"]
        A3["Continuous Mollifier Bounding<br/>(PairCeiling, 68.18% barrier)"]
    end

    subgraph Proposed["Proposed Metaplectic Factorization (Modular Architecture)"]
        B1["Local Metaplectic Weil Factorization<br/>Mp₂(𝔽_p) over ZMod p"]
        B2["Discrete Stepanov Multiplicity Walk<br/>L = ⌊√p⌋ via Modular Addition C_ADD"]
        B3["Tight Lemma R Integration<br/>ZeroSide.TightMult (Pure Linear Algebra)"]
    end

    Current ==>|Discrete Factorization| Proposed
```

### 2.1 Direct Elimination of Analytic Clutter
1. **Algebraic Local Factors:**  
   In `Zeta23/PrimeSideA/` and `Zeta23/PrimeSideB/`, thousands of lines are devoted to estimating oscillatory integrals against local prime characters.  
   *Exploratory Prototype:* In `Zeta23/Weil/Metaplectic.lean` (work-in-progress draft with `sorry`) and standalone conditional record modules (`*Verified.lean`), we sketch the local factorization using discrete Fourier $F_p$, quadratic Gauss phases $D_t$, and Galois projector $\Pi_G = \frac{1}{p-1} \sum_{a \in \mathbb{F}_p^*} M_a$; finishing non-`sorry` Mathlib proofs over concrete `ZMod p` matrices remains open.
2. **Comparing Continuous Ceilings with Discrete Walk Models:**  
   The $68.18\%$ ceiling in `Zeta23/PairCeiling/` applies to continuous bandwidth-1 $L^2$-mollifiers. On tested finite moduli, our 2-register discrete walk $W = \Pi_G \cdot C_{\text{ADD}} \cdot U$ shows $42.72\%$ concentration in the trivial sector at $L = \lfloor\sqrt{p}\rfloor$, suggesting an independent discrete toy model whose analytic connection to `PairCeiling/` remains open.
3. **Candidate Interface with Lemma R:**  
   We explore whether finite projector outputs could interface with `Zeta23.ZeroSide.TightMult.lemmaR_tight`:
   $$2c \cdot \text{Tr}(P+Q) - \|P+Q\|_F^2 = \sum_j k_c(m_j) + c^2 b.$$

---

## 3. Scoped Empirical & Hardware Pre-Validation (Chain of Custody)

Our discrete finite models were tested in scoped numeric and QPU experiments:
- **Cyclotomic Layer:** Tested bit-exact in `primequant` on small prime moduli ($q \in \{2, 3, 5, 7, 11\}$), avoiding floating-point drift on those cases.
- **Quantum Hardware Verification:** Executed 2-qubit Clifford-Weil circuits on IBM Quantum's `ibm_fez` (Jobs `dc1f7ids2omc738ahl0g` and `dc1kabqnj2vs73dffch0`), yielding `$98.08\%$` target-state concentration in `EXP-063` and close Bell-modulation agreement in `EXP-067`.
- **Spectral GUE Convergence:** Unfolded finite spacing benchmarks approach the GUE Wigner Surmise $p(s) = \frac{32}{\pi^2} s^2 e^{-4s^2/\pi}$ within $4.4\%$ relative to the Poisson baseline at $N=200$ (Exp 070).

---

## 4. Exploratory Roadmap for Lean 4 Integration

We invite Levent Alpöge and the Anthropic team to inspect the draft prototype and discuss whether a joint formal bridge is viable:
1. **Complete Draft Proofs:** Replace remaining `sorry` placeholders in `Zeta23/Weil/Metaplectic.lean` and `MasterKernel.lean` with concrete `ZMod p` matrix proofs.
2. **Bridge Lemma (Open):** Investigate whether a rigorous homomorphism relates the adelic Schwartz–Bruhat kernel at place $p$ to the discrete matrix $\Pi_G \in \text{End}(\mathbb{C}^p)$.
3. **Refactoring Hypothesis:** Test whether any components of `PrimeSideA`, `PrimeSideB`, or `PairCeiling` can actually be simplified via finite-place interfaces without losing global rigor.
