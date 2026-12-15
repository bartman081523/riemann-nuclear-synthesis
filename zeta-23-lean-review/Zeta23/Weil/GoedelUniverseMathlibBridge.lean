/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/GoedelUniverseMathlibBridge.lean —
Mathlib Bridge for Gödel Rotating Spacetime & Quantum D-CTC Fixed-Point Consistency.

Connects Mathlib's real hyperbolic analysis (`Real.cosh_sq_sub_sinh_sq`, `Real.sinh_arsinh`,
`Real.sinh_strictMono`) and `Zeta23.Weil.QuantumChannelMathlibBridge` (`IsStarProjection`,
`unitary (Matrix n n ℂ)`, `Matrix.trace`) to prove:
1. `goedel_metric_block_det`: For the `(t, φ)` block of Gödel's (1949) rotating metric
   (`g_tt = -1`, `g_tφ = -√2 sinh² r`, `g_φφ = sinh² r (1 - sinh² r)`),
   `det = -(sinh² r * cosh² r)`, remaining strictly negative (Lorentzian) for all `r ≠ 0`.
2. `goedel_ctc_radius_iff`: For `r > 0`, closed circular trajectories turn timelike
   (`g_φφ r < 0`) iff `r > Real.arsinh 1` (the exact Gödel chronology horizon `ln(1 + √2)`).
3. `deutsch_ctc_pauliX_pure_fixed_point`: While classical `Bool` NOT admits no CTC fixed
   point (`GoedelUniverseVerified.classical_ctc_not_impossible`), the unitary Pauli-X gate
   on `ℂ²` admits the pure rank-1 `IsStarProjection` fixed point `|+⟩⟨+|` of trace `1`.
4. `deutsch_ctc_maximally_mixed_fixed_point`: Every finite-dimensional unitary CTC gate
   `U ∈ U(n)` admits the self-adjoint trace-1 invariant state `ρ = (1 / n) • 1`.

Zero `sorry`, zero custom axioms.
-/

import Mathlib.Analysis.SpecialFunctions.Arsinh
import Mathlib.Analysis.SpecialFunctions.Trigonometric.DerivHyp
import Zeta23.Weil.QuantumChannelMathlibBridge

noncomputable section

open Complex Real Matrix
open Zeta23.Weil.QuantumChannelMathlibBridge

namespace Zeta23.Weil.GoedelUniverseMathlibBridge

-- ============================================================================
-- Part 1: Gödel (1949) Metric Hyperbolic Geometry & Chronology Horizon
-- ============================================================================

/-- Time-time metric coefficient `g_tt = -1` (in units `a = 1`). -/
def goedelGtt : ℝ := -1

/-- Frame-dragging cross-term `g_tφ(r) = -√2 * sinh² r`. -/
def goedelGtPhi (r : ℝ) : ℝ := -Real.sqrt 2 * (Real.sinh r) ^ 2

/-- Azimuthal metric component `g_φφ(r) = sinh² r * (1 - sinh² r)`. -/
def goedelGPhiPhiReal (r : ℝ) : ℝ := (Real.sinh r) ^ 2 * (1 - (Real.sinh r) ^ 2)

/-- Exact determinant of the `(t, φ)` metric block in Gödel's spacetime:
    `det = -(sinh² r * cosh² r)` (no signature degeneracy across the CTC horizon). -/
theorem goedel_metric_block_det (r : ℝ) :
    goedelGtt * goedelGPhiPhiReal r - (goedelGtPhi r) ^ 2 =
      -((Real.sinh r) ^ 2 * (Real.cosh r) ^ 2) := by
  unfold goedelGtt goedelGtPhi goedelGPhiPhiReal
  have hsq2 : (Real.sqrt 2) ^ 2 = 2 := Real.sq_sqrt (by norm_num)
  have hhyp : (Real.cosh r) ^ 2 = 1 + (Real.sinh r) ^ 2 := by
    linarith [Real.cosh_sq_sub_sinh_sq r]
  calc (-1 : ℝ) * ((Real.sinh r) ^ 2 * (1 - (Real.sinh r) ^ 2)) -
        (-Real.sqrt 2 * (Real.sinh r) ^ 2) ^ 2
      = -((Real.sinh r) ^ 2 - (Real.sinh r) ^ 4) -
          (Real.sqrt 2) ^ 2 * (Real.sinh r) ^ 4 := by ring
    _ = -((Real.sinh r) ^ 2 * (1 + (Real.sinh r) ^ 2)) := by
          rw [hsq2]; ring
    _ = -((Real.sinh r) ^ 2 * (Real.cosh r) ^ 2) := by
          rw [hhyp]

/-- The `(t, φ)` metric determinant is strictly negative (Lorentzian) for all `r ≠ 0`. -/
theorem goedel_metric_lorentzian_nonzero {r : ℝ} (hr : r ≠ 0) :
    goedelGtt * goedelGPhiPhiReal r - (goedelGtPhi r) ^ 2 < 0 := by
  rw [goedel_metric_block_det]
  have hs0 : Real.sinh r ≠ 0 := by
    intro hs
    exact hr (Real.sinh_strictMono.injective (hs.trans Real.sinh_zero.symm))
  have hs2 : 0 < (Real.sinh r) ^ 2 := sq_pos_of_ne_zero hs0
  have hc2 : 0 < (Real.cosh r) ^ 2 := sq_pos_of_ne_zero (Real.cosh_pos r).ne'
  linarith [mul_pos hs2 hc2]

/-- Exact chronology horizon characterization: for `r > 0`, `g_φφ(r) < 0 ↔ Real.arsinh 1 < r`. -/
theorem goedel_ctc_radius_iff {r : ℝ} (hr : 0 < r) :
    goedelGPhiPhiReal r < 0 ↔ Real.arsinh 1 < r := by
  unfold goedelGPhiPhiReal
  have hsinh_pos : 0 < Real.sinh r := by
    simpa [Real.sinh_zero] using Real.sinh_strictMono hr
  have hs2_pos : 0 < (Real.sinh r) ^ 2 := pow_pos hsinh_pos 2
  have h1 : Real.arsinh 1 < r ↔ 1 < Real.sinh r := by
    constructor
    · intro h
      simpa [Real.sinh_arsinh] using Real.sinh_strictMono h
    · intro h
      have h' : Real.sinh (Real.arsinh 1) < Real.sinh r := by
        simpa [Real.sinh_arsinh] using h
      exact Real.sinh_strictMono.lt_iff_lt.mp h'
  rw [h1]
  constructor
  · intro hneg
    have hmul : 1 - (Real.sinh r) ^ 2 < 0 := (mul_neg_iff.mp hneg).elim
      (fun h => h.2)
      (fun h => absurd h.1 (not_lt.mpr hs2_pos.le))
    nlinarith
  · intro hgt
    have hneg : 1 - (Real.sinh r) ^ 2 < 0 := by nlinarith
    exact mul_neg_of_pos_of_neg hs2_pos hneg

-- ============================================================================
-- Part 2: Deutsch Quantum CTC Fixed Points via QuantumChannelMathlibBridge
-- ============================================================================

/-- Qubit Pauli-X (quantum NOT) matrix on `ℂ²`. -/
def pauliX : Matrix (Fin 2) (Fin 2) ℂ := !![0, 1; 1, 0]

/-- Pure `|+⟩⟨+|` density projector `½ (|0⟩ + |1⟩)(⟨0| + ⟨1|)`. -/
def plusProj : Matrix (Fin 2) (Fin 2) ℂ := (1 / 2 : ℂ) • !![1, 1; 1, 1]

/-- `pauliX` is unitary (`pauliX ∈ unitary (Matrix (Fin 2) (Fin 2) ℂ)`). -/
theorem pauliX_mem_unitary : pauliX ∈ unitary (Matrix (Fin 2) (Fin 2) ℂ) := by
  rw [Unitary.mem_iff]
  have hstar : star pauliX = pauliX := by
    ext i j
    fin_cases i <;> fin_cases j <;> simp [pauliX]
  rw [hstar]
  constructor <;>
  · ext i j
    fin_cases i <;> fin_cases j <;> simp [pauliX, Matrix.mul_apply, Fin.sum_univ_two]

/-- `plusProj` is a Mathlib `IsStarProjection` (self-adjoint idempotent) of trace `1`. -/
theorem plusProj_isStarProjection_and_trace :
    IsStarProjection plusProj ∧ Matrix.trace plusProj = 1 := by
  constructor
  · constructor
    · rw [IsIdempotentElem]
      ext i j
      fin_cases i <;> fin_cases j <;>
        simp [plusProj, Matrix.mul_apply, Fin.sum_univ_two] <;> norm_num
    · rw [IsSelfAdjoint]
      ext i j
      fin_cases i <;> fin_cases j <;> simp [plusProj]
  · simp [plusProj, Matrix.trace, Fin.sum_univ_two]
    norm_num

/-- **Deutsch Quantum CTC Resolution of the Grandfather Paradox:**
    While `GoedelUniverseVerified.classical_ctc_not_impossible` forbids any deterministic
    classical fixed point `b = !b`, the unitary quantum NOT gate `pauliX` fixes the pure
    rank-1 `IsStarProjection` state `plusProj = |+⟩⟨+|` identically. -/
theorem deutsch_ctc_pauliX_pure_fixed_point :
    pauliX * plusProj * star pauliX = plusProj ∧
      IsStarProjection (pauliX * plusProj * star pauliX) ∧
        Matrix.trace (pauliX * plusProj * star pauliX) = 1 := by
  have hconj : pauliX * plusProj * star pauliX = plusProj := by
    have hstar : star pauliX = pauliX := by
      ext i j
      fin_cases i <;> fin_cases j <;> simp [pauliX]
    rw [hstar]
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [pauliX, plusProj, Matrix.mul_apply, Fin.sum_univ_two]
  have ⟨hsp, htr⟩ := plusProj_isStarProjection_and_trace
  refine ⟨hconj, ?_, ?_⟩
  · simpa [hconj] using hsp
  · simpa [hconj] using htr

/-- **Universal Unitary D-CTC Consistency:**
    Every unitary gate `U ∈ unitary (Matrix (Fin n) (Fin n) ℂ)` on a non-empty finite
    Hilbert space `ℂⁿ` fixes the self-adjoint unit-trace state `ρ = (1 / n) • I`. -/
theorem deutsch_ctc_maximally_mixed_fixed_point {n : ℕ} (hn : 0 < n)
    (U : Matrix (Fin n) (Fin n) ℂ) (hU : U ∈ unitary (Matrix (Fin n) (Fin n) ℂ)) :
    let ρ : Matrix (Fin n) (Fin n) ℂ := (1 / (n : ℂ)) • (1 : Matrix (Fin n) (Fin n) ℂ)
    IsSelfAdjoint ρ ∧ Matrix.trace ρ = 1 ∧ U * ρ * star U = ρ := by
  intro ρ
  have hnC : (n : ℂ) ≠ 0 := Nat.cast_ne_zero.mpr hn.ne'
  refine ⟨?_, ?_, ?_⟩
  · rw [IsSelfAdjoint]
    dsimp only [ρ]
    rw [star_smul, star_one]
    congr 1
    simp
  · simp [ρ, Matrix.trace, hnC]
  · dsimp only [ρ]
    rw [Matrix.mul_smul, Matrix.smul_mul, Matrix.mul_one]
    congr 1
    exact Unitary.mul_star_self_of_mem hU

end Zeta23.Weil.GoedelUniverseMathlibBridge
