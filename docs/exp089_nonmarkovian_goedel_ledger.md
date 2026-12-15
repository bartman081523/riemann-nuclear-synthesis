# EXP 089 & Phase 1–3 Ledger: Zero-`sorry` Corpus, Adelic Continuous Bridge, Gödel Universe, and Dual-QPU Non-Markovian Mitigation

**Date:** December 15, 2026  
**Epistemic Status:** Fully Verified Data Cross-Reference (SciMind 4.0/5.0, ExperimentLedgerMind)  
**Status:** Frozen Prereg (`sha256=ee3998764a8922d7af39a22d671e9be1c3cc9cae59431e4ee8f0f06d33de05fb`), Dual-QPU Completed (`ibm_fez` + `ibm_kingston`), Raw-First Persisted.

---

## 1. Phase 1: Zero-`sorry` Corpus Closure

The two final `sorry` placeholders in `zeta-23-lean-review/Zeta23/Weil/MasterKernel.lean` (`discreteFourierMatrix_linfty_opNorm_le_sqrt`, `master_linfty_opNorm_gt_one_at_3`) were replaced with complete Mathlib-backed proofs in `Zeta23/Weil/MasterKernel.lean` (together with the previously completed `Metaplectic.lean`).

- **Corpus build (`lake build`):** exit `0`, `9010` jobs (`0` errors, `0` `sorry`).
- **EXP 086 contact audit (`tools/exp086_mathlib_contact.py`):**
  - `n_files = 338`, `olen_count = 338`
  - `n_imports = 1138`, `n_mathlib_imports = 317`, `n_files_with_mathlib = 120`, `distinct_mathlib_modules = 167`
  - `n_local_structs = 88`, `n_assumed_props = 298`
  - `n_theorems = 4828`, `n_defs = 776`
  - `n_sorries = 0`, `n_axioms = 0`, `ratio_assumed_per_theorem = 0.061723`
- **CI & pytest enforcement (`0 sorry` across all `338` corpus files):**
  - `.github/workflows/ci.yml` (`lean-mathlib` and `lean` jobs), `tests/test_zeta23_corpus_build.py`, `tests/test_galois_projector_verified.py`, and `tests/test_exp086_mathlib_contact.py` now enforce `n_sorries == 0` and `expected = []` across all `338` files, while keeping frozen EXP 085 `*Verified.lean` files untouched.

---

## 2. Phase 2: Adelic / Discrete-to-Continuous Mathlib Bridge

Created [`Zeta23/Weil/AdelicContinuousBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/AdelicContinuousBridge.lean) (`0 sorry`, `0 axiom`, verified by `lake build`):

1. `zetaCanonical_isPrimitiveRoot`: `ζ_q = exp(2πi / q)` is a primitive `q`-th root of unity for prime `q`.
2. `continuous_fourier_eq_zetaCanonical_pow`: Mathlib's continuous character `fourier (T := 1) k` on `AddCircle (1 : ℝ)` evaluated at torsion points `x / q` equals `(zetaCanonical q) ^ (k * x.val)`.
3. `discreteFourierMatrix_eq_sampled_continuous_fourier`: every entry of `Zeta23.Weil.discreteFourierMatrix (zetaCanonical q)` equals `(1 / √q) * fourier i.val (j .val / q)`.
4. `sampled_fourier_discrete_l2_isometry` & `master_sampled_fourier_l2_contraction`: discrete `L²` isometry and unconditional spectral contraction of `masterMetaplecticOperator q (zetaCanonical q)` on `EuclideanSpace ℂ (ZMod q)`.
5. `continuous_circle_parseval`: exact parseval identity on `AddCircle (1 : ℝ)` in `Lp ℂ 2 haarAddCircle`.
6. `finite_prime_torus_does_not_saturate_L2`: formal witness of `H_086_RH_DOES_NOT_SATURATE`: `EuclideanSpace ℂ (ZMod q)` has finite dimension `q`, whereas `ℤ → L²(AddCircle 1)` admits an injective orthonormal family (`fourierLp`).

---

## 3. Gödel Rotating Universe: Formal Verification & Epistemic Scope

The user question — *"können wir mit unseren Mathlib-Erweiterungen auch etwas über das ggf. rotierende Gödel-Universum sagen?"* — is answered strictly in two layers:

### 3.1 What Lean 4 + Mathlib Prove Unconditionally (`0 sorry`, `0 axiom`)
- **Trust-Level-0 module [`GoedelUniverseVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/GoedelUniverseVerified.lean)** (import-free, verified by `lean -t 0` and `leanchecker`):
  - `goedelBlockDet_eq` / `goedelBlockDet_neg_at_witnesses`: the `(t, φ)` metric determinant `-(s²(1+s²))` stays strictly negative for `s ≠ 0` (Lorentzian signature preserved across the chronology horizon).
  - `goedel_ctc_horizon_int`: `g_φφ(s) < 0 ↔ 1 < s²`.
  - `classical_ctc_not_impossible` & `classical_odd_ctc_unsolvable`: deterministic classical odd-cycle NOT has no fixed point (`¬ ∃ b : Bool, b = !b`, `iterNot (2k+1) b ≠ b`).
  - `novikov_even_ctc_consistent`, `novikov_period_two_consistent`, `novikov_fixed_point_equiv`: discrete Novikov self-consistency on finite state spaces.
- **Mathlib module [`GoedelUniverseMathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/GoedelUniverseMathlibBridge.lean)** (`0 sorry`, `0 axiom`):
  - `goedel_metric_block_det`: `det = -(sinh² r * cosh² r)`, strict Lorentzian non-degeneracy `goedel_metric_lorentzian_nonzero` for all `r ≠ 0`.
  - `goedel_ctc_radius_iff`: `g_φφ(r) < 0 ↔ Real.arsinh 1 < r` (`r > ln(1 + √2)`).
  - `pauliX_mem_unitary`, `plusProj_isStarProjection_and_trace`, `deutsch_ctc_pauliX_pure_fixed_point`: within the Deutsch quantum CTC model, unitary `pauliX` fixes the pure rank-1 `IsStarProjection` fixed point `|+⟩⟨+|` of trace `1`.
  - `deutsch_ctc_maximally_mixed_fixed_point`: every unitary `U ∈ U(n)` fixes `ρ = (1/n) • I`.

### 3.2 Epistemic Boundary (What Is NOT Claimed)
Pure mathematics / Lean formalizations do **not** determine empirically whether our physical universe rotates or hosts CTCs. Cosmological observations constrain global rotation/vorticity far below Gödel's 1949 density–rotation balance (`a = 1/√(8πGρ)`), and no physical CTC has been observed. What our lean extension formalizes is:
1. The exact hyperbolic/metric chronology-horizon threshold of Gödel's solution, and
2. The exact mathematical contrast between classical grandfather-paradox no-go (`Bool` NOT) and quantum unitary consistency (`pauliX |+⟩⟨+| = |+⟩⟨+|`), which we also test on quantum hardware in Track C below.

---

## 4. EXP 089: Non-Markovian Noise Mitigation, `q=31` Galois Sector Walk & Deutsch CTC on Dual QPU

### 4.1 Frozen Preregistration & Layout Calibration
- **Script:** [`pt_qpu_nonmarkovian_089.py`](../pt_qpu_nonmarkovian_089.py)
- **Frozen Prereg:** [`pt_qpu_nonmarkovian_089_prereg.json`](../pt_qpu_nonmarkovian_089_prereg.json) (`sha256 = ee3998764a8922d7af39a22d671e9be1c3cc9cae59431e4ee8f0f06d33de05fb`)
- **Layout Optimization (12 seeds scanned):**
  - `ibm_fez`: `best_seed = 6`, `arm0` = **`337 CZ`**, depth **`942`** (down from `354 CZ` in EXP 088), `sum_2q_err = 0.6726`, `sum_ro_err = 0.1071`.
  - `ibm_kingston`: `best_seed = 6`, `arm0` = **`337 CZ`**, depth **`944`**, `sum_2q_err = 0.4081`, `sum_ro_err = 0.1080`.
- **Offline Aer Non-Markovian Simulator Benchmark (`arm0` `exact5_mass` / `ro_mit` | `gal_sep` | `deutsch_p0`):**
  - `ibm_fez`:
    - Markovian `NoiseModel`: `0.4195 / 0.43079` | `0.7200` | `0.9920`
    - Correlated Non-Markovian unmitigated: `0.37575 / 0.38492` | `0.6820` | `0.9915`
    - Correlated Non-Markovian twirled+RO: `0.3670 / 0.37594` | `0.6790` | `0.99275`
    - Δ(Markovian − Non-Markovian) = **`0.04375 < 0.08`** → `H_089_nm_sim_closer_to_088 = False`.
  - `ibm_kingston`:
    - Markovian `NoiseModel`: `0.50225 / 0.52477` | `0.7445` | `0.99025`
    - Correlated Non-Markovian unmitigated: `0.4625 / 0.48225` | `0.7370` | `0.9885`
    - Correlated Non-Markovian twirled+RO: `0.4260 / 0.44347` | `0.7172` | `0.99125`
    - Δ(Markovian − Non-Markovian) = **`0.03975 < 0.08`** → `H_089_nm_sim_closer_to_088 = False`.

### 4.2 Live Dual-QPU Execution & Raw Results
Protocol: Batch 1 (Unmitigated baseline, all 8 circuits incl. calibration + classical odd-NOT) and Batch 2 (Native `XY4` Dynamical Decoupling + `Pauli Twirling` + iterative Bayesian readout unfolding), `4000` shots each, `opt_level = 3`.

- **`ibm_fez` Jobs:** baseline `dcgek9ism80s73ds2ih0`, mitigated `dcgek9oo52fc7383s6j0`
- **`ibm_kingston` Jobs:** baseline `dcgfq6lq9bcs73a96hig`, mitigated `dcgfq6o51mas73dhfdjg`

| Track / Metric | `ibm_fez` Baseline | `ibm_fez` XY4+Twirl+RO | `ibm_kingston` Baseline | `ibm_kingston` XY4+Twirl+RO |
|:---|---:|---:|---:|---:|
| **Track A (`N=31`, `arm0`) exact5 (raw)** | `0.17075` (`z=2.53`) | **`0.19200`** (`z=6.23`) | `0.20850` (`z=9.10`) | **`0.25975`** (`z=18.03`) |
| **Track A (`N=31`, `arm0`) exact5 + RO** | `0.16946` (`z=2.30`) | **`0.19262`** (`z=6.33`) | `0.20976` (`z=9.32`) | **`0.26383`** (`z=18.74`) |
| **Track A (`arm1` neg ctrl) bin0** | `0.75900` | `0.71475` | `0.75775` | `0.80025` |
| **Track B (`q=31` Galois) `p0_inv` (`k=0`)** | `0.82400` | **`0.78400`** | `0.86975` | **`0.85075`** |
| **Track B (`q=31` Galois) `p0_ortho` (`k=2`)** | `0.22125` | **`0.29750`** | `0.15950` | **`0.24275`** |
| **Track B Galois separation (`inv - ortho`)** | `0.60275` | **`0.48650`** | `0.71025` | **`0.60800`** |
| **Track C (Deutsch CTC) `P0(|+⟩)`** | **`0.99375`** | **`0.97800`** | **`0.98850`** | **`0.97750`** |
| **Track C (Classical odd-NOT) `P0`** | **`0.03175`** | — | **`0.02525`** | — |

### 4.3 Preregistered Verdicts (Both Backends)
- **`H_089_nm_sim_closer_to_088`:** **`False`** on both `ibm_fez` and `ibm_kingston` (Aer drop `0.04375` / `0.03975` < `0.08`).
- **`H_089_dd_twirl_beats_baseline_raw`:** **`True`** on both (`fez`: `+0.02125`, `kingston`: `+0.05125`).
- **`H_089_dd_twirl_beats_baseline_ro`:** **`True`** on both (`0.19262 > 0.17075`, `0.26383 > 0.20850`).
- **`H_089_dd_twirl_n31_z_above_3`:** **`True`** on both (`z = 6.23` / `18.03` raw; `6.33` / `18.74` RO).
- **`H_089_galois_sector_separation`:** **`True`** on both (`fez`: `0.4865`, `kingston`: `0.6080`; both `P0_inv > 0.70`, `P0_ortho < 0.30`, `sep > 0.45`).
- **`H_089_deutsch_ctc_fixed_point`:** **`True`** on both (`P0_plus = 0.99375` / `0.98850` > `0.85`; classical odd-NOT `P0 = 0.03175` / `0.02525` < `0.15`).

### 4.4 Honest Scientific Interpretation
1. **Native XY4 DD + Pauli Twirling yielded a real, statistically significant improvement on Track A (`N=31`)** on both chips (`+0.02125` on Fez; `+0.05125` on Kingston), yet the absolute `exact5` (`0.1926` / `0.2638`) remains far below the Markovian `NoiseModel` prediction (`0.4195` / `0.5023`). Thus real-feature non-Markovian / multi-qubit spectator noise still dominates the deep `N=31` QPE circuit (~942–944 depth).
2. **Track B (`q=31` Galois sector walk) and Track C (Deutsch D-CTC)** are shallow, high-signal tests (`separation = 0.4865..0.6080`, `P0_plus = 0.9775..0.99375`), demonstrating clean hardware separation between invariant (`k=0`) and orthogonal (`k=2`) Galois orbits and between quantum unitary fixed points and classical odd-NOT inconsistency.
