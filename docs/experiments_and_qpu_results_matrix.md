# Master Inventory: Mapping All Experiments to Physical IBM Quantum QPU Results

**Date:** November 22, 2026 (Updated December 14, 2026)  
**Epistemic Status:** Fully Verified Data Cross-Reference (SciMind 4.0/5.0, ExperimentLedgerMind)  
**Quota Consumption:** **~30 s** QPU runtime for EXP-082, **~9.8 s** for EXP-084, plus Dual-QPU run EXP-088 (`ibm_fez` + `ibm_kingston`, ~42 s wall-clock each). All other rows are local Lean/Mathlib audits or classical/Aer checks.

---

## 1. Inventory of Linked Experiments & QPU Jobs

| Exp ID | Name / Hypothesis | Backend | Token | Job ID | Status | Raw Data Path | Evaluation Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EXP-032** | QUQUINT F4 (QuQuint State Verification) | `ibm_fez` | TOKEN1 | `daua5hahcrkc73dv9eh0` | DONE | [`scratches/pt_ququint_f4_fez_raw.json`](../scratches/pt_ququint_f4_fez_raw.json) | `REFUTED` (`f0_qu=0.3540`, `f0_q=0.4286`, `leak=0.2585`) |
| **EXP-032** | QUQUINT F4 (Marrakesh Port) | `ibm_marrakesh` | TOKEN2 | `db8t3rob3g5c73eguc50` | DONE | [`scratches/pt_ququint_f4_marrakesh_raw.json`](../scratches/pt_ququint_f4_marrakesh_raw.json) | `RULE_HOLDS_FALSE` (`confound=0.0726 > 0.05`) |
| **EXP-044** | H-RAM-Q (Kingston D1) | `ibm_kingston` | TOKEN2 | `davf0ns92g1c7398pfv0` | DONE | [`pt_ram_q6_kingston_raw.json`](../pt_ram_q6_kingston_raw.json) | `KINGSTON_D1` |
| **EXP-044** | H-RAM-Q (Kingston K2) | `ibm_kingston` | TOKEN2 | `davfridj371s73dmqstg` | DONE | [`pt_ram_q6_k2_raw.json`](../pt_ram_q6_k2_raw.json) | `KINGSTON_K2` |
| **EXP-044** | H-RAM-Q (Fez Session 1) | `ibm_fez` | TOKEN1 | `darq1stvr3kc73ej96ig` | DONE | [`pt_ram_q_hardware_raw.json`](../pt_ram_q_hardware_raw.json) | `FEZ_S1` |
| **EXP-044** | H-RAM-Q (Fez Session 2) | `ibm_fez` | TOKEN1 | `dartdg5vr3kc73ejcrgg` | DONE | [`pt_ram_q_hardware2_raw.json`](../pt_ram_q_hardware2_raw.json) | `FEZ_S2` |
| **EXP-044** | H-RAM-Q (Fez Session 3) | `ibm_fez` | TOKEN1 | `dat1o6qhcrkc73dtgo60` | DONE | [`pt_ram_q_hardware3_raw.json`](../pt_ram_q_hardware3_raw.json) | `FEZ_S3` |
| **EXP-046** | H-V5 Kingston Leg | `ibm_kingston` | TOKEN2 | `dat3brihcrkc73dtjbgg` | DONE | [`pt_v5_kingston_rep_kingston_raw.json`](../pt_v5_kingston_rep_kingston_raw.json) | `H-V5_CONFIRMED_KINGSTON_NEUTRAL_BAND` (bias $-0.0137$, $-2.22\sigma$) |
| **EXP-046** | H-V5 Fez Leg | `ibm_fez` | TOKEN1 | `dauassrojkfs738rrcsg` | DONE | [`pt_v5_kingston_rep_fez_raw.json`](../pt_v5_kingston_rep_fez_raw.json) | `H-V5_MITTEL_EIN_OBSERVABLE_AUSSEN` (bias $+0.0113$, $+1.84\sigma$) |
| **EXP-046** | H-V5 Marrakesh Leg | `ibm_marrakesh` | TOKEN2 | `db8t450b3g5c73egucg0` | DONE | [`scratches/pt_v5_kingston_rep_marrakesh_raw.json`](../scratches/pt_v5_kingston_rep_marrakesh_raw.json) | `MARRAKESH_V5` |
| **EXP-047** | Fez Hardware3 Rep | `ibm_fez` | TOKEN1 | `dat3gpqhcrkc73dtjmt0` | DONE | [`pt_ram_q_hardware3_raw_rep.json`](../pt_ram_q_hardware3_raw_rep.json) | `FEZ_REP_DONE` |
| **EXP-055** | FP48 Fez (160 Circuits) | `ibm_fez` | TOKEN1 | `db0m71qvog1s73fh15og` | DONE | [`pt_ram_q_prio48_raw.json`](../pt_ram_q_prio48_raw.json) | `UNDETERMINED (REFIT_INVALID_KAPPA)` (`SA-H9-5 REMAINS`) |
| **EXP-055** | FP48 Marrakesh (160 Circuits) | `ibm_marrakesh` | TOKEN2 | `db8tqp5ckpjs73b1mdr0` | DONE | [`scratches/pt_ram_q_prio48_marrakesh_raw.json`](../scratches/pt_ram_q_prio48_marrakesh_raw.json) | `MIXED_PARTIAL (REFIT_OK)` |
| **EXP-059** | H-REM59-Q (Ramanujan Fez) | `ibm_fez` | TOKEN1 | `db8sdv0b3g5c73egt2u0` | DONE | [`scratches/pt_rem59_qpu_raw.json`](../scratches/pt_rem59_qpu_raw.json) | `H-REM59-Q_REFUTED` (`mass_32 = 0.1012` vs predicted 0.2666) |
| **EXP-059** | H-REM59-Q (Marrakesh) | `ibm_marrakesh` | TOKEN2 | `db8t34ob3g5c73egub5g` | DONE | [`scratches/pt_rem59_qpu_marrakesh_raw.json`](../scratches/pt_rem59_qpu_marrakesh_raw.json) | `H-REM59-Q_REFUTED` (`mass_32 = 0.0618` vs predicted 0.2666) |
| **EXP-060** | Weil–Theta Lift / Stepanov | Statevector (G2) | 0 QPU | - | DONE | [`pt_weil_theta_060_raw.json`](../pt_weil_theta_060_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** (H-WT-1..4 bit-exact & robust) |
| **EXP-061** | Path Quadrics & Weil Saturation | Statevector (0 QPU) | 0 QPU | - | DONE | [`pt_path_quadric_061_raw.json`](../pt_path_quadric_061_raw.json) | `MIXED` (H-PQ-1,2,4 `CONFIRMED`; H-PQ-3 `REFUTED` swap entanglement) |
| **EXP-062** | Von Mangoldt State & GRH Decay | Statevector (0 QPU) | 0 QPU | - | DONE | [`pt_grh_decay_062_raw.json`](../pt_grh_decay_062_raw.json) | `REFUTED` (Prime-race fluctuations $\sim O(\ln^2 X / X)$ instead of naive $O(1/X)$) |
| **EXP-063** | Frugal 2-Qubit Clifford–Weil Walk | `ibm_fez` | TOKEN1 | `dc1f7ids2omc738ahl0g` | DONE | [`pt_clifford_weil_063_raw.json`](../pt_clifford_weil_063_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** ($P_{L=2}(q_0=0)=\mathbf{98.08\%}$, $\Delta P=\mathbf{48.34\%}$, 10.49s QPU) |
| **EXP-064** | Artin–Schreier & Deligne–Weil Bounds | Statevector (G2) | 0 QPU | - | DONE | [`pt_artin_schreier_064_raw.json`](../pt_artin_schreier_064_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** (H-ASD-1..4 bit-exact, Deligne ratio $\le 0.9554$) |
| **EXP-065** | Logarithmic Entropy Asymptotics | Statevector (SVD) | 0 QPU | - | DONE | [`pt_entanglement_log_065_raw.json`](../pt_entanglement_log_065_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** ($R^2=\mathbf{0.9955}$, $\alpha_{\text{eff}}=\mathbf{0.2081}$, Latorre–Sierra tension resolved) |
| **EXP-066** | Wigner Semicircle & Sato–Tate Emergence | Statevector ($q \le 1009$) | 0 QPU | - | DONE | [`pt_wigner_sato_tate_066_raw.json`](../pt_wigner_sato_tate_066_raw.json) | `MIXED` ($m_2, m_4, m_6$ `CONFIRMED` Catalan moments; KS test detects $\mu_3$ ramification at $q \equiv 1 \pmod 3$) |
| **EXP-067** | Frobenius–Bell Interferometer | `ibm_fez` | TOKEN1 | `dc1kabqnj2vs73dffch0` | DONE | [`pt_frobenius_bell_067_raw.json`](../pt_frobenius_bell_067_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** (Dev. $P_{00}(2,3)$ only $\mathbf{0.38\%}$, $P_{00}(4,2)$ only $\mathbf{0.07\%}$, $\Delta P=\mathbf{19.32\%}$, 10.50s QPU) |
| **EXP-068** | Frobenius Monodromy Pair Correlation | Statevector ($q \le 20000$) | 0 QPU | - | DONE | [`pt_frobenius_pair_corr_068_raw.json`](../pt_frobenius_pair_corr_068_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** (GUE level repulsion $P(s<0.2)=0.012$, Montgomery curve match) |
| **EXP-069** | Jacobi–Frobenius Symplectic Asymptotics | Statevector ($\text{USp}(2g)$) | 0 QPU | - | DONE | [`pt_jacobi_frobenius_069_raw.json`](../pt_jacobi_frobenius_069_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** (Quadratic level repulsion in $\text{USp}(2g)$, $P(s<0.2)=0.74\%$) |
| **EXP-070** | CUE Wigner Surmise Synthesis | Statevector ($N=1000$) | 0 QPU | - | DONE | **`CONFIRMED_ALL_HYPOTHESES`** (Wigner surmise RMSD ratio $0.0435$ vs Poisson baseline) |
| **EXP-071** | Prime-GUE Spectral Duality | Statevector & Numerical | 0 QPU | - | DONE | [`pt_prime_gue_071_raw.json`](../pt_prime_gue_071_raw.json) | **`CONFIRMED_ALL_HYPOTHESES`** (Zeta zeros repulsion $P(s<0.2)=0.00$, prime cross-correlation $C=1.491$) |
| **EXP-072** | Metaplectic Simplification Toy Study | Statevector & Symbolic | 0 QPU | - | DONE | [`pt_metaplectic_simplification_072_raw.json`](../pt_metaplectic_simplification_072_raw.json) | `MIXED_PARTIAL` (H-MSP-1,2,3 `CONFIRMED` within finite scope; 29.08x source-byte ratio vs comparison target) |
| **EXP-073** | Ultra-Compression Master Kernel | Statevector & SVD | 0 QPU | - | DONE | [`pt_ultra_compression_073_raw.json`](../pt_ultra_compression_073_raw.json) | **`CONFIRMED_WITHIN_FINITE_SCOPE`** (Master operator rank-2 on tested $q \in \{3, 5, 7, 11, 13\}$; **109.6x raw source-byte ratio**, `240,636` vs `2,195` bytes) |
| **EXP-074** | H-PQC-074 Gap-Statistik vs. Größenkontrolle | Klassisch (Sieb + Fermat) | 0 QPU | - | DONE | [`pt_pqc_rsa_attack_074_raw.json`](../pt_pqc_rsa_attack_074_raw.json) | `H_PQC_074_REFUTED_NO_SIGNAL` ($\Delta r \le 1.38\sigma$ auf 32/40/48 Bit) |
| **EXP-075** | H-PQC-075 Fermat-Kosten-Vorhersage | Klassisch (Spearman) | 0 QPU | - | DONE | dito | `H_PQC_075_REFUTED_NOT_PREDICTABLE` (max $\lvert\rho\rvert = 0.191$, Schwelle 0.30) |
| **EXP-076** | H-PQC-076 $p-1$-Glätte-Diskrimination | Klassisch (AUC + Bootstrap) | 0 QPU | - | DONE | dito | `H_PQC_076_REFUTED_NOT_DISCRIMINABLE` (AUC 0.356 / 0.437) |
| **EXP-077** | H-PQC-077 Wurzelstruktur / volle NTT | Exakt arithmetisch | 0 QPU | - | DONE | [`pt_pqc_rsa_attack_074_results.json`](../pt_pqc_rsa_attack_074_results.json) | **`H_PQC_077_PROVEN_FULL_NTT_AT_D1_ONLY`** (ML-KEM-768: $\mathrm{ord}_{2n}(q)=2 \Rightarrow 128$ quadratische Blöcke; ML-DSA-65: $\mathrm{ord}=1 \Rightarrow 256$ linear) |
| **EXP-078** | H-PQC-078 Whitening-Dispersion vs. Secret-Gewicht | Klassisch (Ring-LWE) | 0 QPU | - | DONE | dito | `H_PQC_078_REFUTED_NOT_SEPARABLE` (AUC 0.485–0.540, Schwelle 0.75) |
| **EXP-079** | H-PQC-079 Dichte NTT-freundlicher Moduli | Klassisch (Sieb bis 2^32) | 0 QPU | - | DONE | [`pt_pqc_ntt_frontier_079_raw.json`](../pt_pqc_ntt_frontier_079_raw.json) | **`H_PQC_079_CONFIRMED_DENSITY_ONE_OVER_N`** (Dichte = 1/n, Ratio 0.99918–1.00000 über 203 280 221 Primzahlen) |
| **EXP-080** | H-PQC-080 Kostengesetz der Blockzerlegung | Exakt (Karatsuba-Zählung) | 0 QPU | - | DONE | dito | `H_PQC_080_REFUTED_COST_LAW_DIFFERS` (**Registrierungsdefekt**: Total-Exponent trifft log₂3−1 auf 15 Stellen; ML-KEM 1.5× vs. Zufall 11.4×) |
| **EXP-081** | H-PQC-081 Natural-Proofs-Largeness | Klassisch (Zufallskontrolle) | 0 QPU | - | DONE | dito | **`H_PQC_081_WITNESSED_LARGE_AND_USELESS`** (Ratio 1.04–1.08: Prädikat groß und nutzlos → erklärt EXP-078 strukturell) |
| **EXP-082** | H-QPU-082 Shor-Orakel auf echter Hardware | **`ibm_fez`** | TOKEN1 | **`dc9te6i47qes73bk779g`** | DONE | [`pt_qpu_shor_082_raw.json`](../pt_qpu_shor_082_raw.json) | **`H-QPU-082_SIGNAL_PRESENT_BAND_MISSED`** (Peak-Masse **0,9060**, $z=\mathbf{149{,}4\sigma}$, TV 0,0940; registriertes Band `[0,20; 0,60]` verfehlt, Falsifier nicht ausgelöst; **kein RSA-Angriff**) |
| **EXP-083A** | H-QPU-083A Rotationsidentität | Exakt (Permutationsgruppe) | 0 QPU | - | DONE | [`pt_qpu_depth_083_raw.json`](../pt_qpu_depth_083_raw.json) | **`CONFIRMED_ROTATION_IFF_POWER_OF_TWO`** ($x\mapsto ax$ ist Bit-Rotation $\iff a\in\langle 2\rangle=\{1,2,4,8\}$, 7/7 Basen) |
| **EXP-083B** | H-QPU-083B Tiefenreduktion | Transpiler (`ibm_fez`) | 0 QPU | - | DONE | dito | **`CONFIRMED_UNDER_COHERENCE_BUDGET`** (a=4: **298 Layer / 183 CZ** gegen 1 221 Budget, 5,1× flacher als dicht) |
| **EXP-083C** | H-QPU-083C Mersenne-Grenze | Exakt (N = 21/35/39) | 0 QPU | - | DONE | dito | **`CONFIRMED_MERSENNE_ONLY`** (keine Rotationsbasis für Nicht-Mersenne-Moduli → **kein RSA-Angriff**) |
| **EXP-084** | H-QPU-084 Kauft Tiefenreduktion Signal? | **`ibm_fez`** | TOKEN1 | **`dc9ug4q47qes73bk8dn0`** | DONE | [`pt_qpu_shor_084_raw.json`](../pt_qpu_shor_084_raw.json) | **`CONFIRMED_DEPTH_BUYS_SIGNAL`** (255/93 CZ → **0,9187** vs. 1543/452 CZ → 0,7963; Δ = +0,1224, $z = \mathbf{15{,}90}$; Gewinn gegen 082 nur $z=2{,}01$; Fehlmasse **sublinear**) |
| **EXP-085** | Lean-Korpus Multi-Kernel-Audit (7 Standalone-Module) | Lean 4 / `leanchecker` / `nanoda_bin` | 0 QPU | - | DONE | [`pt_lean_audit_085_raw.json`](../pt_lean_audit_085_raw.json) | **`MIXED_AUDIT`** (Arm A bestätigt: 3 Kernel `0` Fehler, `59 963` Decl.; Arm B/C über 7-Datei-Subset widerlegt; siehe [`lean_corpus_audit_085_ledger.md`](lean_corpus_audit_085_ledger.md)) |
| **EXP-086** | Gesamtkorpus Mathlib-Kontakt & Zirkularität | Lean 4 / Statischer AST-Scan | 0 QPU | - | DONE | [`scratch/exp086_mathlib_contact.json`](../scratch/exp086_mathlib_contact.json) | **`H_086_CHAIN_NOT_CIRCULAR`** (`335` Dateien, `309` Mathlib-Imports in `118` Dateien, `4 788` Theoreme, Ratio `0,0622`; `H_086_RH_DOES_NOT_SATURATE` `REFUTED`; siehe [`exp086_mathlib_audit.md`](exp086_mathlib_audit.md)) |
| **EXP-087** | Mathlib-Brücken, 298/298-Accounting & `RHMultiplicity` | Lean 4 + Mathlib (`v4.33.0-rc2` / CI) | 0 QPU | - | DONE | [`scratch/exp087_assumption_accounting.json`](../scratch/exp087_assumption_accounting.json) | **`298_OF_298_ACCOUNTED`** (`49` Korpus/`259` + `9` Weil/`39`, `0` unerklärt, 3 Brücken + `RHMultiplicity.lean` + CI-Guard; siehe [`exp087_mathlib_bridges_ledger.md`](exp087_mathlib_bridges_ledger.md)) |
| **SimHyp** | `SimulationHypothesisVerified`: Halting & Faizal-Refutation | Lean 4 + `leanchecker` (import-frei) | 0 QPU | - | DONE | [`SimulationHypothesisVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/SimulationHypothesisVerified.lean) | **`VERIFIED_DUAL_KERNEL`** (`12` Theoreme, `0 sorry`/`0` Axiome: Rule-30 `[16,56,76,246]`, `no_internal_halting_decider`, `faizal_deduction_refuted`, `finite_trace_underdetermination`; siehe [`simulation_hypothesis_faizal_refutation_report.md`](simulation_hypothesis_faizal_refutation_report.md)) |
| **EXP-088** | Proof-Carrying Quantum ($N=31$ + `IsStarProjection`) — Fez | **`ibm_fez`** + Lean/Mathlib | TOKEN2 | **`dcg4rnism80s73drlma0`** | DONE | [`pt_qpu_proof_carrying_088_raw_fez.json`](../pt_qpu_proof_carrying_088_raw_fez.json) | **`MIXED_DUAL_QPU`** (`H_088_B1/B2/anchor` **bestätigt**: `starproj` `0,93025` vs `0,89925` Δ=`+0,031`, $N=15$ `0,9045` $z=149{,}07$; $N=31$ `354 CZ` `0,18125` $z=+4{,}35$ → `H_088_A1/A2` `False`) |
| **EXP-088** | Proof-Carrying Quantum ($N=31$ + `IsStarProjection`) — Kingston | **`ibm_kingston`** + Lean/Mathlib | TOKEN2 | **`dcg4rtg51mas73dh0seg`** | DONE | [`pt_qpu_proof_carrying_088_raw_kingston.json`](../pt_qpu_proof_carrying_088_raw_kingston.json) | **`MIXED_DUAL_QPU`** (`H_088_B1/B2/anchor` **bestätigt**: `starproj` `0,89625` vs `0,87625` Δ=`+0,020`, $N=15$ `0,9150` $z=151{,}08$; $N=31$ `0,1480` $z=-1{,}44$ → `NoiseModel`-Prognose falsifiziert; siehe [`qpu_proof_carrying_088_ledger.md`](qpu_proof_carrying_088_ledger.md)) |
| **EXP-089** | Non-Markovian DD/Twirl + $q=31$ Galois Walk + Deutsch CTC — Fez | **`ibm_fez`** + Lean/Mathlib | TOKEN2 | **`dcgek9ism80s73ds2ih0`** / **`dcgek9oo52fc7383s6j0`** | DONE | [`pt_qpu_nonmarkovian_089_raw_fez.json`](../pt_qpu_nonmarkovian_089_raw_fez.json) | **`MIXED_H089_FEZ`** (`H_089_nm_sim_closer_to_088` `False`: Δ=0,04375<0,08; `H_089_dd_twirl` **base 0,17075 → XY4+Twirl+RO 0,19262** $z=6{,}23/6{,}33$; Galois sep **0,4865**; Deutsch CTC **0,99375** vs klassisch **0,03175**; siehe [`exp089_nonmarkovian_goedel_ledger.md`](exp089_nonmarkovian_goedel_ledger.md)) |
| **EXP-089** | Non-Markovian DD/Twirl + $q=31$ Galois Walk + Deutsch CTC — Kingston | **`ibm_kingston`** + Lean/Mathlib | TOKEN2 | **`dcgfq6lq9bcs73a96hig`** / **`dcgfq6o51mas73dhfdjg`** | DONE | [`pt_qpu_nonmarkovian_089_raw_kingston.json`](../pt_qpu_nonmarkovian_089_raw_kingston.json) | **`MIXED_H089_KINGSTON`** (`H_089_nm_sim_closer_to_088` `False`: Δ=0,03975<0,08; `H_089_dd_twirl` **base 0,20850 → XY4+Twirl+RO 0,26383** $z=18{,}03/18{,}74$; Galois sep **0,6080**; Deutsch CTC **0,98850** vs klassisch **0,02525**; siehe [`exp089_nonmarkovian_goedel_ledger.md`](exp089_nonmarkovian_goedel_ledger.md)) |

---

## 2. Key Findings from QPU Harvests

### A. Experiment 055 (FP48-COMBINED on `ibm_fez` & `ibm_marrakesh`)
- **Fez (`db0m71qvog1s73fh15og`):**  
  The 160-circuit job was fully analyzed. Under evaluation against the frozen preregistration (`pt_ram_q_prio48_eval.py`), 8 out of 37 union rows fell below the $\kappa$ threshold $0.81$ ($\kappa_{\text{low}} = 8/37$). The registered safeguard triggered:
  $$\text{refit\_status} = \text{REFIT\_INVALID\_KAPPA} \implies \text{Verdict: UNDETERMINED}$$
  F-row-8 (OLS decomposition): $\text{resid\_sd} = 0.0772 \ge 0.01 \implies$ **SA-H9-5 REMAINS**.
- **Marrakesh (`db8tqp5ckpjs73b1mdr0`):**  
  On Marrakesh, all $\kappa$ bounds held ($\text{refit\_status} = \text{REFIT\_OK}$). The overall verdict is **`MIXED_PARTIAL`**.

### B. Experiment 032 (QUQUINT F4 on `ibm_fez`)
- **Job `daua5hahcrkc73dv9eh0`:**  
  Evaluated in sibling workspace `/run/media/julian/ML4/ququint` via `ququint_f4_recollect.py`:
  - $f_0(\text{QuQuint}) = 0.3540$
  - $f_0(\text{Qubit}) = 0.4286$
  - Leakage = $0.2585$
  - Verdict: **`REFUTED`** (`rule_holds = False`).

### C. Experiment 059 (Ramanujan Resonance on `ibm_fez` & `ibm_marrakesh`)
- **Fez (`db8sdv0b3g5c73egt2u0`):**  
  Counts in bin 32 ($a=32$, bitstring `100000`): 829 out of 8192 shots ($10.12\,\%$). The registered interval was $[21.33\,\%, 33.33\,\%]$.
  - Verdict: **`H-REM59-Q_REFUTED`**.
- **Marrakesh (`db8t34ob3g5c73egub5g`):**  
  Counts in bin 32: 506 out of 8192 shots ($6.18\,\%$).
  - Verdict: **`H-REM59-Q_REFUTED`**.
- **Interpretation:** The isolated single-bin signal is attenuated by gate depolarization into the thermal floor on both backends. This directly motivated the **Stepanov resonance architecture in EXP-060**, creating robust, multidimensional amplification across $L=\lfloor\sqrt{q}\rfloor$ steps.

---

## 3. Epistemic Status & Synthesis
1. **Zero Open / Lost QPU Jobs:**  
   Every job submitted to IBM Quantum across all project phases has been catalogued, with raw data persisted locally and evaluations evaluated against frozen preregistrations.
2. **Quota Conservation:**  
   The harvest required **0 seconds** of monthly QPU runtime.
3. **Rigorous Foundation for Hardware Validation:**  
   With the historical QPU results established, the frugal spot-check designs for EXPERIMENT 063 (Clifford–Weil walk) and EXPERIMENT 067 (Frobenius–Bell spectroscopy) demonstrated near-theoretical fidelities ($98.08\%$ and $99.62\%$) on `ibm_fez`.
