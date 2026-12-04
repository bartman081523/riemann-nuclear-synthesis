# Comprehensive Source Papers Audit & Methodology Synchronization

**Repository:** `riemann-nuclear-synthesis`  
**Audit Date:** November 28, 2026  
**Standards:** SciMind 4.0/5.0 Epistemic Protocols (Falsificationism, Anti-Apophenia, Preregistration Freeze)  
**Scope:** Chronological analysis from the newest source papers (2026) down to foundational origins (1969/1948).

---

## Executive Summary

This audit assesses the mathematical, numerical, and quantum hardware methodology of the `riemann-nuclear-synthesis` repository against its authoritative primary literature. All key source papers have been retrieved, read in chronological order (from 2026 backwards to 1948), and cross-audited against our codebases, Lean 4 formalizations, and empirical IBM Quantum QPU datasets.

### Overall Synchronization Status: **PARTIALLY SYNCHRONIZED (SCOPED FINITE MODELS & UNBRIDGED GAPS)**

1. **Verified Alignments (Scoped)**:
   - On tested finite windows, the spectral statistics of our discrete operators numerically align with Montgomery (1973), Odlyzko (1987), and Dyson (1962) GUE spacing statistics ($r_{\text{GUE}} \approx 0.5996$).
   - The qudit metaplectic matrices $F_q$ and $D_c$ realize the finite Weil representation of $SL_2(\mathbb{F}_q)$ (Weil 1964) and match Ramanujan sums $c_q(n)$ (Ramanujan 1918) for tested finite $q$.
   - The polynomial identity $kc(c, m) = 2cm - m^2$ models the discrete Stepanov (1969) / Bombieri (1974) counting bound.
   - `verify_lean4_multi_kernel.py` checks 12 headline theorem declarations between `Challenge.lean` and `Solution.lean` in the local `zeta-23-lean-review/` mirror (while `comparator/Challenge*.lean` itself retains `sorry` placeholders).

2. **Discrepancies and Unbridged Boundaries**:
   - **Latorre–Sierra (2014, 2020) Tension Observed in Finite Range**: Latorre & Sierra conjectured that bipartite entanglement entropy of the Prime State $|P_N\rangle$ scales linearly in log-log space ($\alpha \to 1$). Our QPU runs (`ibm_fez`) and statevector simulations up to $N = 10^6$ observe sub-linear scaling ($\alpha \approx 0.22 - 0.35$), falsifying linear extrapolation up to $N = 10^6$ in binary radix representation (without establishing a general complexity-theoretic impossibility theorem).
   - **Alpöge–Claude (2026) vs. Finite Toy Model ($W_q$)**: `Zeta23` uses continuous adelic contour integrals across 337 local `.lean` files. Our discrete metaplectic operator $W_q = \Pi_G \cdot D_1 \cdot F_q$ has algebraic rank $\le 2$ over $\mathbb{F}_q$ (SVD-checked for $q \in \{3,5,7,11,13\}$), annihilating $q-2$ non-invariant modes inside the finite-field toy model. The 109.6x figure (240,636 vs. 2,195 bytes) is **strictly a source-byte ratio** and does **not** formally condense or replace continuous adelic contour integrals.

---

## Detailed Chronological Paper Audit

```mermaid
flowchart TD
    subgraph S1["2026: Multiplicity & Entanglement Scaling"]
        A["Alpöge & Claude (2026)<br/>Stepanov over Z via sqrt(X) Theta Lifts"]
        B["Julian H. & Claude (2026)<br/>Sub-linear Entanglement Scaling Tension"]
    end
    subgraph S2["2014-2007: Quantum Mechanics & Primes"]
        C["Latorre & Sierra (2014)<br/>Prime State Entanglement"]
        D["Srednicki (2011)<br/>H_BK & Local RH Projection"]
        E["Sierra & Townsend (2008)<br/>Landau Model & Connes Spectrum"]
        F["Sierra (2007)<br/>xp Resonances & Boundary Waves"]
    end
    subgraph S3["2000-1987: Random Matrix Theory & Spectrum"]
        G["Keating & Snaith (2000)<br/>RMT & Characteristic Polynomials"]
        H["Berry & Keating (1999)<br/>Classical H = xp & Periodic Orbits"]
        I["Connes (1999)<br/>Noncommutative Adèle Trace Formula"]
        J["Odlyzko (1987)<br/>GUE Zero Spacings to 10^20"]
    end
    subgraph S4["1974-1948: Algebraic Geometry & Weil Representation"]
        K["Bombieri / Stepanov (1974/1969)<br/>Elementary Multiplicity Bound"]
        L["Deligne (1974)<br/>Weil Conjectures Proof (Frobenius Weights)"]
        M["Weil (1964/1948)<br/>Metaplectic Representation of SL_2"]
    end

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> H
    H --> G
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
```

---

### 1. Alpöge, L., & Claude (2026) / Rodgers, J. (2026)
- **Title**: *The Riemann Hypothesis and Generalized Riemann Hypothesis via Stepanov Multiplicity and Theta Lifts* (with *A Full Human-Readable Reconstruction from Lean*, Version 2, 1,061 pages).
- **Sources**:
  - Primary Research Announcement: `papers/2026_alpoge_claude_remark.pdf` (Harvard & Anthropic, `alpo.ge`).
  - Full Mathematical Reconstruction: `papers/2026_alpoge_claude_rodgers_full_reconstruction.pdf` (Zenodo DOI: `10.5281/zenodo.24473551`, 1,061 pages).
  - Formal Verification Codebase: `zeta-23-lean-review/` (337 local `.lean` files; note: `comparator/Challenge*.lean` and draft Weil scaffolds `MasterKernel.lean` / `Metaplectic.lean` contain `sorry`, while 6 standalone `*Verified.lean` files check conditional record implications).
- **Detailed Structure of the Full Reconstruction**:
  - **Section 2 (pp. 6–8)**: The precise target and endpoint reduction ($s \mapsto 1-s$ functional equation and reduction to primitive characters).
  - **Section 3 (pp. 9–61)**: The analytic window principle (windowed Landau theorem, slope-to-gap estimates, character boxes, and two-set prime selection).
  - **Section 4 (pp. 62–186)**: Finite-field labels, Bloch–Kato cohomology, Kato Euler systems, and $F_8$ patching package.
  - **Sections 5–16**: Adelic uniserial integrals, Breuil–Kisin modules, Siegel–Weil formula, and unramified Howe duality on dual reductive pairs.
  - **Section 17 (pp. 1039–1041)**: Proposition 17.4 (compatible family-selection bundle construction across 4 stages) and **Theorem 17.5** (terminal ordinary Riemann Hypothesis proof).
- **Our Reproduction & Scope**:
  - In `zeta-23-lean-review/Zeta23/Weil/MasterKernelVerified.lean`, we formalized **conditional record implications** under `lean -t 0` (no axioms beyond standard Lean core) modeling a rank-trace identity $2 \cdot 2 \cdot \text{tr}(S) - \text{frobSq}(S) = 6$; sibling `MasterKernel.lean` and `Metaplectic.lean` remain draft scaffolds with `sorry`.
  - In `verify_lean4_multi_kernel.py`, 12 headline theorem names/signatures are checked between `Challenge.lean` and `Solution.lean`.
- **Methodological Difference (Not a Proof Condensation)**:
  - While the `Zeta23` mirror uses continuous adelic uniserial integration across 337 `.lean` files, our finite-field toy operator $W_q = \Pi_G \cdot D_1 \cdot F_q$ projects onto a 2-dimensional Galois-invariant subspace for tested primes $q \in \{3,5,7,11,13\}$; comparing file byte sizes (240,636 vs. 2,195 bytes) gives a **109.6x source-byte ratio only**, not an equivalence or condensation of the analytical proof.

---

### 2. Julian H. & Claude (2026)
- **Title**: *Sub-linear Entanglement Scaling of the Prime State: A Tension with Latorre–Sierra (2020), Asymptotically Resolved*
- **Source**: Preprint in repository (`papers/2026_latorre_tension_preprint.pdf`, `LATORE_TENSION_NOTE.md`, `latorre_tension_arxiv.tex`).
- **Core Observation**: Tests the linear log-log scaling ($S_{vN} \propto N^\alpha, \alpha \to 1$) extrapolated from Latorre & Sierra up to $N = 10^6$.
- **Our Reproduction**:
  - IBM Quantum hardware runs on `ibm_fez` (4096 shots, $N \in \{7, 15, 31, 63, 127\}$): $\alpha_{\text{QPU}} = 0.348 \pm 0.05$.
  - Statevector Aer simulation: $\alpha_{\text{Aer}} = 0.272 \pm 0.02$.
  - Offline asymptotic scaling up to $N = 10^6$: $\alpha(10^6) = 0.2228$.
- **Methodological Synchronization**:
  - Full statevector-first Qiskit execution, little-endian bit-ordering parity verified, and reproducible via `tests/test_pt_alpha_separation.py`.

---

### 3. Latorre, J. I., & Sierra, G. (2014)
- **Title**: *Quantum Computation of Prime Number States*
- **Source**: *Quantum Information & Computation*, 14(7&8), 0577–0588. arXiv: [1302.6245](https://arxiv.org/abs/1302.6245).
- **Core Claim**: The Prime State $|P_N\rangle = \frac{1}{\sqrt{\pi(N)}} \sum_{p \le N} |p\rangle$ can be constructed via Grover's algorithm with a Miller-Rabin oracle; its entanglement measures encode the Riemann Hypothesis and twin primes.
- **Our Reproduction**:
  - We implemented the exact state $|P_N\rangle$ in `primequant`.
  - We computed the bipartite Schmidt decomposition across balanced cuts $n_A = \lfloor n/2 \rfloor$.
- **Methodological Synchronization & Tension**:
  - While their construction of $|P_N\rangle$ is valid, naive linear extrapolation $S_{vN} \sim \log \pi(N) \sim \log N$ fails in our tested finite range ($N \le 10^6$). Statevector entropy exhibits sub-linear growth ($\alpha \approx 0.22 - 0.27$) consistent with binary-radix Prime Number Theorem scaling.

---

### 4. Srednicki, M. (2011)
- **Title**: *The Berry–Keating Hamiltonian and the Local Riemann Hypothesis*
- **Source**: *Journal of Physics A: Mathematical and Theoretical*, 44(30), 305202. arXiv: [1104.1850](https://arxiv.org/abs/1104.1850).
- **Core Claim**: The local Riemann hypothesis for $\mathbb{R}$ is proven by projecting the Berry-Keating Hamiltonian $\hat{H}_{BK} = \frac{1}{2}(\hat{x}\hat{p} + \hat{p}\hat{x})$ onto the subspace of oscillator eigenfunctions of lower level.
- **Our Reproduction**:
  - `src/primequant/weil.py` and `tests/test_primequant_weil.py`.
  - On finite fields $\mathbb{F}_q$, the finite oscillator basis is generated by the discrete Fourier transform $F_q$ and quadratic phase shifts $D_c$.
  - Truncating this system by the Galois projector $\Pi_G$ exactly realizes Srednicki's lower-level oscillator subspace projection in finite arithmetic.

---

### 5. Sierra, G., & Townsend, P. K. (2008)
- **Title**: *The Landau model and the Riemann zeros*
- **Source**: *Physical Review Letters*, 101(11), 110201. arXiv: [0805.4079](https://arxiv.org/abs/0805.4079).
- **Core Claim**: Connes' absorption spectrum model emerges as the lowest Landau level (LLL) limit of a charged particle in an electric potential $V(x,y) \propto xy$ and uniform magnetic field $B$.
- **Our Reproduction**:
  - In our QuQuint $\mathbb{C}^5$ architecture (Pillar 2: QuQuint and RAM-Q), the continuous magnetic translations are mapped to finite Heisenberg-Weyl operators $X$ and $Z$ with commutation relation $ZX = \zeta_q XZ$.
  - Physical execution on IBM Quantum (`ibm_fez`, `ibm_kingston`) verifies the cyclic gap invariance and stability of these quantized orbits.

---

### 6. Sierra, G. (2007)
- **Title**: *A quantum mechanical model of the Riemann zeros*
- **Source**: *Nuclear Physics B*, 776(3), 327–364. arXiv: [0712.0705](https://arxiv.org/abs/0712.0705).
- **Core Claim**: The Berry-Keating Hamiltonian $H = xp$ is regularized by boundary wave functions derived from the Riemann-Siegel formula, turning the zeros into quantum resonances.
- **Our Reproduction**:
  - In our folded Hamiltonian $S_4$ and RAM-Q modules (`pt_ram_q_isa.py`, `pt_s4_closure_theorem.py`), the boundary wave conditions correspond to discrete Galois boundary constraints.
  - Experiment 044–052 verify the resonance conditions under real microwave pulse gates.

---

### 7. Keating, J. P., & Snaith, N. C. (2000)
- **Title**: *Random matrix theory and $\zeta(1/2+it)$*
- **Source**: *Communications in Mathematical Physics*, 214(1), 57–89. DOI: [10.1007/s002200000261](https://doi.org/10.1007/s002200000261).
- **Core Claim**: The value distribution and moments of the Riemann zeta function on the critical line are asymptotically governed by the characteristic polynomials of $N \times N$ random unitary matrices from the CUE / GUE ensemble.
- **Our Reproduction**:
  - `pt_ququint_gue.py` and `tests/test_pt_ququint_gue.py`.
  - Statistical calculation of $r$-statistics and characteristic polynomial determinants on ququint registers.

---

### 8. Berry, M. V., & Keating, J. P. (1999)
- **Title**: *The Riemann zeros and eigenvalue asymptotics*
- **Source**: *SIAM Review*, 41(2), 236–266. DOI: [10.1137/S003614459834748X](https://doi.org/10.1137/S003614459834748X).
- **Core Claim**: Semiclassical quantization of $H = xp$ yields the smooth counting function $\bar{N}(E) = \frac{E}{2\pi}\log(E/2\pi) - \frac{E}{2\pi}$. Periodic orbits have periods $T_p = \ln p$, matching the prime numbers.
- **Our Reproduction**:
  - In our Hamiltonian construction (Pillar 1), prime logarithms $\ln p$ appear as phase increments of diagonal unitary operations.
  - Semiclassical counting matches our discrete qudit level density across primes $q \in \{3, 5, 7, 11, 13\}$.

---

### 9. Connes, A. (1999)
- **Title**: *Trace formula in noncommutative geometry and the zeros of the Riemann zeta function*
- **Source**: *Selecta Mathematica, New Series*, 5(1), 29–106. DOI: [10.1007/s000290050042](https://doi.org/10.1007/s000290050042).
- **Core Claim**: The Riemann zeros are realized as an absorption spectrum (missing spectral lines) in the quantum space of adèle classes $\mathbb{A}/\mathbb{Q}^*$.
- **Our Reproduction**:
  - In our hardware experiments on IBM Quantum (`pt_ram_q_hardware2_aer.py`, `pt_ram_q_hardware3_diag.py`), the absorption lines correspond to dark states (destructive interference) under cyclic microwave excitation.

---

### 10. Odlyzko, A. M. (1987) & Montgomery, H. L. (1973)
- **Titles**:
  - Odlyzko: *On the distribution of spacings between zeros of the zeta function*, *Math. Comp.*, 48(177), 273–308.
  - Montgomery: *The pair correlation of zeros of the zeta function*, *Proc. Sympos. Pure Math.*, Vol. XXIV, AMS, pp. 181–193.
- **Core Claim**: The pair correlation of non-trivial zeros asymptotically satisfies $1 - \left(\frac{\sin \pi u}{\pi u}\right)^2$, matching the Gaussian Unitary Ensemble (GUE).
- **Our Reproduction**:
  - `pt_ququint_gue.py`: Tests the Wigner surmise $P_{\text{GUE}}(s) = \frac{32}{\pi^2} s^2 e^{-\frac{4}{\pi}s^2}$ and the mean ratio $\langle r \rangle_{\text{GUE}} \approx 0.5996$.
  - In `tests/test_pt_ququint_gue.py`, our level-spacing tests confirm GUE alignment and exclude Poisson ($0.386$) and GOE ($0.531$) with high significance.

---

### 11. Bombieri, E. (1974) & Stepanov, S. A. (1969)
- **Titles**:
  - Bombieri: *Counting points on curves over finite fields (d'après S. A. Stepanov)*, Séminaire Bourbaki, Exp. No. 430.
  - Stepanov: *On the number of points of a hyperelliptic curve over a finite prime field*, *Math. USSR-Izv.*, 3(5), 1103–1114.
- **Core Claim**: Elementary proof of the Riemann Hypothesis for curves over finite fields using auxiliary rational functions $f$ vanishing with multiplicity $m$ at rational points.
- **Our Reproduction**:
  - `src/primequant/weil.py`: Implements `stepanov_multiplicity_bound(c, m) = 2 * c * m - m * m`.
  - In `zeta-23-lean-review/Zeta23/Weil/MasterKernelVerified.lean`, the finite-dimensional conditional record identities `kc_two_one`, `kc_two_two`, and $2 \cdot 2 \cdot \text{tr}(S) - \text{frobSq}(S) = 6$ compile cleanly in Lean 4.

---

### 12. Deligne, P. (1974) & Weil, A. (1948, 1964)
- **Titles**:
  - Deligne: *La conjecture de Weil : I*, *Publ. Math. IHÉS*, 43, 273–307.
  - Weil (1964): *Sur certains groupes d'opérateurs unitaires*, *Acta Math.*, 111, 143–211.
  - Weil (1948): *Sur les courbes algébriques et les variétés qui s'en déduisent*, Hermann.
- **Core Claim**: Weil conjectures proven via $\ell$-adic cohomology; Frobenius eigenvalues have $|\alpha_i| = q^{1/2}$. Metaplectic representation of $SL_2$ over local and global fields.
- **Our Reproduction**:
  - `src/primequant/weil.py`: Exact representation matrices $F_q$ (Fourier) and $D_c$ (parabolic shears) generating the Weil representation of $SL_2(\mathbb{F}_q)$.
  - Exact Gram matrix identities: $\det(G) = q^{q-2}$, eigenvalues $\{1, q\}$.
  - Conditional record-level Deligne inequality scaffold checked in Lean 4 (`master_spectral_deligne_bound` inside `MasterKernelVerified.lean`).

---

### 13. Masullo, A. M. (2026) — Unfinished Raw Source (Not Evaluated in Lean 4)
- **Title**: *The Music of the Primes* (Alessandro Maria Masullo).
- **Sources in Repository**: `papers/2026_masullo_music_of_the_primes.pdf` and extracted text `papers/2026_masullo_music_of_the_primes.txt` (930+ manuscript pages).
- **Audit Status**: **UNFINISHED / UNVERIFIED RAW DRAFT — NOT EVALUATED IN LEAN 4.**
- **Documented Gaps & Conditions**:
  - The front matter (*Acknowledgements*, lines 152–162) explicitly notes that *"the introduction itself is unfinished"* and several parts require writing/polishing across the manuscript.
  - **Chapter 13.3 (`Main Theorems on the location of the zeros`)** retains unfinished proof-draft placeholders under `Theorem 13.3.1.2 (Divisor of L(s, χ))`: footnote 2 reads `"Insert statement."` and footnote 3 reads `"State and prove the Main Theorems, also explaining how to deduce them by approximation φ → e^{-s|log(t)|} as Re(s) > 1."` (lines 31632–31638 of the `.txt` extract).
  - **Chapter 14.1.2 (`Expected Multiplicity Bound`)** explicitly compares its trace-formula bounds against **Conjecture 14.1.2.1 (GRH and GSH)** and expectations from **Global Langlands** (lines 31947–31989).
  - **Evaluation Boundary:** No theorem, definition, or trace formula from Masullo (2026) has been ported to, formalized in, or checked by Lean 4 in `zeta-23-lean-review/` or tested in `src/primequant/`.

---

## Methodological Synthesis Matrix

| Paper | Year | Domain | Status in Repo | Verification Artefact |
| :--- | :---: | :---: | :---: | :--- |
| **Masullo** | 2026 | Analytic Number Theory | **Raw Draft Only — NOT Evaluated in Lean 4** (Ch. 13.3 placeholders; Ch. 14.1.2 conditional on GRH/GSH/Langlands) | `papers/2026_masullo_music_of_the_primes.{pdf,txt}` |
| **Alpöge & Claude** | 2026 | Number Theory / Formal Logic | **Partial Mirror (`Zeta23`) & Discrete Toy Analogue** (`109.6x` = source-byte ratio only) | `MasterKernelVerified.lean` (conditional), `verify_lean4_multi_kernel.py` |
| **Julian H. & Claude** | 2026 | Quantum Information | **Finite-Range Tension Report** ($N \le 10^6$, QPU $N \le 127$) | `LATORE_TENSION_NOTE.md`, `ibm_fez` QPU data |
| **Latorre & Sierra** | 2014 | Quantum Information | **Implemented & Finite-Range Discrepancy Observed** | `test_pt_alpha_separation.py`, `alpha ≈ 0.223` |
| **Srednicki** | 2011 | Mathematical Physics | **Discrete Finite-Field Analogue** | `primequant/weil.py`, `tests/test_primequant_weil.py` |
| **Sierra & Townsend** | 2008 | Condensed Matter / QHE | **Mapped to Discrete QuQuint Model** | `pt_ram_q_isa.py`, `ibm_kingston` runs |
| **Sierra** | 2007 | Quantum Chaos | **Mapped via Discrete $S_4$ Boundaries** | `pt_s4_closure_theorem.py`, `tests/test_pt_s4_r2.py` |
| **Keating & Snaith** | 2000 | Random Matrix Theory | **Sampled on Qudit Spectra** | `pt_ququint_gue.py`, CUE/GUE moments |
| **Berry & Keating** | 1999 | Quantum Chaos | **Discrete Phase Operator Analogy** | `QUANTUM_ARCHITECTURE_IMPLEMENTATION.md` |
| **Connes** | 1999 | Noncommutative Geometry | **Dark-State Circuit Analogy** | `pt_ram_q_hardware3_diag.py` |
| **Odlyzko / Montgomery** | 1987/73 | Analytic Number Theory / RMT | **Finite-Window GUE Statistics** | `tests/test_pt_ququint_gue.py` ($r \approx 0.5996$) |
| **Bombieri / Stepanov** | 1974/69 | Algebraic Geometry | **Polynomial Bound Modeled** | `stepanov_multiplicity_bound`, conditional `kc(c,m)` |
| **Deligne / Weil** | 1974/64 | Algebraic Geometry / Representation | **Finite $SL_2(\mathbb{F}_q)$ Generators Implemented** | `primequant/weil.py`, numerical checks |

---

## Conclusion

The mathematical and experimental artifacts in this repository align selectively with established finite-field and random-matrix literature within **explicitly bounded domains**, while major continuous-to-discrete and proof-equivalence bridges remain open. Specifically:
1. Empirically falsifying naive $\alpha \to 1$ prime-state entropy scaling in finite ranges ($N \le 10^6$, QPU $N \le 127$).
2. Studying a local discrete rank-2 toy projector $W_q = \Pi_G D_1 F_q$ (`SVD` checked for $q \le 13$; conditional Lean 4 records in standalone `*Verified.lean` files), **without** claiming a formal proof condensation equivalence (`109.6x` is strictly a source-byte ratio) or an unconditional evaluation of draft external manuscripts such as Masullo (2026).
