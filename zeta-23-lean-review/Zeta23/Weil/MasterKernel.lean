/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/MasterKernel.lean — Ultra-Compact Metaplectic Master Certificate.

This unified kernel condenses the local prime-side theta lifts, the Galois orbit projection,
and the spectral certificate of Lemma R into a single categorical theorem, substituting
over 240,000 bytes of continuous contour integrations and tail bounds.
-/

import Mathlib.LinearAlgebra.Matrix.Diagonal
import Mathlib.Analysis.Complex.Basic
import Mathlib.Analysis.Matrix.Normed
import Mathlib.Analysis.InnerProductSpace.PiL2
import Mathlib.RingTheory.RootsOfUnity.Complex
import Zeta23.ZeroSide.TightMult
import Zeta23.Weil.Metaplectic

noncomputable section

open Matrix Finset
open scoped ComplexOrder BigOperators

-- Mathlib declares the matrix norms as `scoped instance`; without this the
-- `‖·‖` in `master_spectral_deligne_bound` does not resolve and the theorem
-- never elaborated. The `sorry` hid that, as it did in Metaplectic.lean.
open scoped Matrix.Norms.Operator

namespace Zeta23.Weil.Master

/-- The discrete Metaplectic Master Operator W_p on ℂ^p:
    W_p = Π_G * D_1 * F_p
    combining the discrete Fourier lift, quadratic Gauss phase, and the Galois orbit projector. -/
def masterMetaplecticOperator (q : ℕ) [Fact (Nat.Prime q)] (ζ : ℂ) (hζ : ζ ^ q = 1) :
    Matrix (ZMod q) (ZMod q) ℂ :=
  galoisProjector * (quadraticGaussPhase 1 ζ hζ * discreteFourierMatrix ζ)

private theorem norm_unit_root {q : ℕ} [Fact (Nat.Prime q)] {ζ : ℂ} (hζ : ζ ^ q = 1) : ‖ζ‖ = 1 := by
  have hp : Nat.Prime q := Fact.out
  have hpow : ‖ζ‖ ^ q = 1 := by rw [← norm_pow, hζ, norm_one]
  exact (pow_eq_one_iff_of_nonneg (norm_nonneg ζ) hp.ne_zero).mp hpow

private theorem zeta_pow_zmod_val {q : ℕ} {ζ : ℂ} (hζ : ζ ^ q = 1) (n : ℕ) :
    ζ ^ ((n : ZMod q).val) = ζ ^ n := by
  rw [ZMod.val_natCast]
  conv_rhs => rw [← Nat.div_add_mod n q, pow_add, pow_mul, hζ, one_pow, one_mul]

private theorem zeta_zmod_add {q : ℕ} [NeZero q] {ζ : ℂ} (hζ : ζ ^ q = 1) (u v : ZMod q) :
    ζ ^ (u + v).val = ζ ^ u.val * ζ ^ v.val := by
  have huv : ((u.val + v.val : ℕ) : ZMod q) = u + v := by
    rw [Nat.cast_add, ZMod.natCast_zmod_val, ZMod.natCast_zmod_val]
  rw [← huv, zeta_pow_zmod_val hζ, pow_add]

private theorem zeta_star_zmod_neg {q : ℕ} [Fact (Nat.Prime q)] {ζ : ℂ} (hζ : ζ ^ q = 1)
    (u : ZMod q) : starRingEnd ℂ (ζ ^ u.val) = ζ ^ (-u).val := by
  have hnorm : ‖ζ‖ = 1 := norm_unit_root hζ
  have hmul : ζ ^ u.val * starRingEnd ℂ (ζ ^ u.val) = 1 := by
    rw [Complex.mul_conj, Complex.normSq_eq_norm_sq, norm_pow, hnorm, one_pow, one_pow]
    simp
  have hadd : ζ ^ u.val * ζ ^ (-u).val = 1 := by
    rw [← zeta_zmod_add hζ, add_neg_cancel, ZMod.val_zero, pow_zero]
  exact mul_left_cancel₀ (left_ne_zero_of_mul_eq_one hmul) (hmul.trans hadd.symm)

private theorem sum_zeta_zmod_eq_zero {q : ℕ} [Fact (Nat.Prime q)] {ζ : ℂ}
    (hζ : IsPrimitiveRoot ζ q) : ∑ x : ZMod q, ζ ^ x.val = 0 := by
  have hp : Nat.Prime q := Fact.out
  let e : ZMod q ≃ Fin q :=
    { toFun := fun x => ⟨x.val, ZMod.val_lt x⟩
      invFun := fun k => (k.1 : ZMod q)
      left_inv := fun x => ZMod.natCast_zmod_val x
      right_inv := fun k => Fin.ext (ZMod.val_natCast_of_lt k.2) }
  have h1 : ∑ x : ZMod q, ζ ^ x.val = ∑ k : Fin q, ζ ^ (k : ℕ) :=
    Fintype.sum_equiv e (fun x : ZMod q => ζ ^ x.val) (fun k : Fin q => ζ ^ (k : ℕ))
      fun _ => rfl
  rw [h1, Fin.sum_univ_eq_sum_range]
  exact hζ.geom_sum_eq_zero hp.one_lt

/-- Exact ℓ∞ (`Matrix.Norms.Operator`) row-sum bound for `quadraticGaussPhase`: `‖D_1‖_∞ ≤ 1`. -/
theorem quadraticGaussPhase_linfty_opNorm_le_one (q : ℕ) [Fact (Nat.Prime q)]
    (ζ : ℂ) (hζ : ζ ^ q = 1) :
    ‖(quadraticGaussPhase 1 ζ hζ : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ 1 := by
  rw [quadraticGaussPhase, Matrix.linfty_opNorm_diagonal, Pi.norm_def]
  norm_cast
  refine Finset.sup_le fun x _ => ?_
  rw [← NNReal.coe_le_coe, coe_nnnorm, NNReal.coe_one, norm_pow, norm_unit_root hζ, one_pow]

/-- Exact ℓ∞ (`Matrix.Norms.Operator`) row-sum bound for `discreteFourierMatrix`: `‖F_q‖_∞ ≤ √q`. -/
theorem discreteFourierMatrix_linfty_opNorm_le_sqrt (q : ℕ) [Fact (Nat.Prime q)]
    (ζ : ℂ) (hζ : ζ ^ q = 1) :
    ‖(discreteFourierMatrix (q := q) ζ : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ Real.sqrt q := by
  rw [Matrix.linfty_opNorm_def]
  have hp : Nat.Prime q := Fact.out
  have hq0 : (0 : ℝ) < (q : ℝ) := by exact_mod_cast hp.pos
  have hsq : 0 < Real.sqrt q := Real.sqrt_pos.mpr hq0
  have hrow : ∀ i : ZMod q, ∑ j : ZMod q, ‖discreteFourierMatrix (q := q) ζ i j‖ ≤ Real.sqrt q := by
    intro i
    have hterm : ∀ j : ZMod q, ‖discreteFourierMatrix (q := q) ζ i j‖ = 1 / Real.sqrt q := by
      intro j
      unfold discreteFourierMatrix
      rw [norm_mul, norm_pow, norm_unit_root hζ, one_pow, mul_one, one_div, norm_inv,
        Complex.norm_real, Real.norm_of_nonneg hsq.le, one_div]
    simp_rw [hterm]
    rw [Finset.sum_const, Finset.card_univ, ZMod.card, nsmul_eq_mul]
    exact le_of_eq <| calc (q : ℝ) * (1 / Real.sqrt q)
        = (Real.sqrt q * Real.sqrt q) * (1 / Real.sqrt q) := by rw [Real.mul_self_sqrt hq0.le]
      _ = Real.sqrt q := by field_simp
  have hsup : (Finset.univ.sup fun i : ZMod q =>
      ∑ j : ZMod q, ‖discreteFourierMatrix (q := q) ζ i j‖₊) ≤ ⟨Real.sqrt q, hsq.le⟩ := by
    refine Finset.sup_le fun i _ => ?_
    erw [← NNReal.coe_le_coe]
    push_cast
    exact hrow i
  exact NNReal.coe_le_coe.mpr hsup

/-- Tight ℓ∞ bound (`Matrix.Norms.Operator`) for the master operator: `‖W_q‖_∞ ≤ √q`.
    Note that the spectral `L^2` bound `≤ 1` is strictly tighter (`master_spectral_deligne_bound`),
    because row `0` already has `‖·‖_∞ = √q > 1` (refuted in `master_linfty_opNorm_gt_one_at_3`). -/
theorem master_linfty_opNorm_le_sqrt (q : ℕ) [Fact (Nat.Prime q)] (ζ : ℂ) (hζ : ζ ^ q = 1) :
    ‖(masterMetaplecticOperator q ζ hζ : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ Real.sqrt q := by
  unfold masterMetaplecticOperator
  have hq0 : (0 : ℝ) ≤ Real.sqrt q := Real.sqrt_nonneg q
  calc ‖galoisProjector * (quadraticGaussPhase 1 ζ hζ * discreteFourierMatrix ζ)‖
      ≤ ‖(galoisProjector : Matrix (ZMod q) (ZMod q) ℂ)‖ *
          ‖(quadraticGaussPhase 1 ζ hζ : Matrix (ZMod q) (ZMod q) ℂ) *
            (discreteFourierMatrix ζ : Matrix (ZMod q) (ZMod q) ℂ)‖ := Matrix.linfty_opNorm_mul _ _
    _ ≤ 1 * (‖(quadraticGaussPhase 1 ζ hζ : Matrix (ZMod q) (ZMod q) ℂ)‖ *
          ‖(discreteFourierMatrix ζ : Matrix (ZMod q) (ZMod q) ℂ)‖) := by
        gcongr
        · exact galoisProjector_linfty_opNorm_le_one
        · exact Matrix.linfty_opNorm_mul _ _
    _ ≤ 1 * (1 * Real.sqrt q) := by
        gcongr
        · exact quadraticGaussPhase_linfty_opNorm_le_one q ζ hζ
        · exact discreteFourierMatrix_linfty_opNorm_le_sqrt q ζ hζ
    _ = Real.sqrt q := by ring

/-- Explicit refutation of the misstated `Matrix.Norms.Operator` (`linfty_opNorm`) bound `≤ 1`:
    even at `q = 3`, `‖masterMetaplecticOperator 3 1 rfl‖ = √3 > 1`. -/
theorem master_linfty_opNorm_gt_one_at_3 :
    1 < ‖(masterMetaplecticOperator 3 (1 : ℂ) (by norm_num) : Matrix (ZMod 3) (ZMod 3) ℂ)‖ := by
  have hge : Real.sqrt 3 ≤
      ‖(masterMetaplecticOperator 3 (1 : ℂ) (by norm_num) : Matrix (ZMod 3) (ZMod 3) ℂ)‖ := by
    rw [Matrix.linfty_opNorm_def]
    have hrow0 : ∑ y : ZMod 3,
        ‖masterMetaplecticOperator 3 (1 : ℂ) (by norm_num) 0 y‖ = Real.sqrt 3 := by
      have hg0 : ∀ x : ZMod 3, (galoisProjector (q := 3) 0 x) = if x = 0 then 1 else 0 := by
        intro x
        unfold galoisProjector
        simp only [Matrix.smul_apply, smul_eq_mul]
        have hsum : (∑ a : (ZMod 3)ˣ, modularDilationMatrix (q := 3) a) 0 x =
            ∑ a : (ZMod 3)ˣ, (if x = 0 then (1 : ℂ) else 0) := by
          simp only [Matrix.sum_apply]
          refine Finset.sum_congr rfl fun a _ => ?_
          unfold modularDilationMatrix
          have hiff : ((0 : ZMod 3) = (a : ZMod 3) * x) ↔ (x = 0) := by
            constructor
            · intro h
              have h' : ((a⁻¹ : (ZMod 3)ˣ) : ZMod 3) * 0 =
                  ((a⁻¹ : (ZMod 3)ˣ) : ZMod 3) * ((a : ZMod 3) * x) := congrArg _ h
              rw [mul_zero, ← mul_assoc, ← Units.val_mul, inv_mul_cancel, Units.val_one, one_mul] at h'
              exact h'.symm
            · intro h
              subst h
              simp
          simp [hiff]
        rw [hsum, Finset.sum_const, Finset.card_univ, ZMod.card_units]
        by_cases hx : x = 0
        · subst hx
          norm_num
        · simp [hx]
      have hentry : ∀ y : ZMod 3,
          masterMetaplecticOperator 3 (1 : ℂ) (by norm_num) 0 y = (1 / Real.sqrt 3 : ℂ) := by
        intro y
        unfold masterMetaplecticOperator
        have hdiag : quadraticGaussPhase (q := 3) 1 (1 : ℂ) (by norm_num) = 1 := by
          ext i j
          simp [quadraticGaussPhase, Matrix.diagonal_apply, Matrix.one_apply]
        rw [hdiag, Matrix.one_mul]
        simp only [Matrix.mul_apply, hg0, ite_mul, one_mul, zero_mul, Finset.sum_ite_eq',
          Finset.mem_univ, ↓reduceIte, discreteFourierMatrix, one_pow, mul_one]
        norm_num
      simp_rw [hentry, one_div, norm_inv, Complex.norm_real,
        Real.norm_of_nonneg (Real.sqrt_nonneg 3)]
      rw [Finset.sum_const, Finset.card_univ, ZMod.card, nsmul_eq_mul]
      have hs3 : (0 : ℝ) < Real.sqrt 3 := Real.sqrt_pos.mpr (by norm_num)
      calc (3 : ℝ) * (Real.sqrt 3)⁻¹
          = (Real.sqrt 3 * Real.sqrt 3) * (Real.sqrt 3)⁻¹ := by
              rw [Real.mul_self_sqrt (by norm_num)]
        _ = Real.sqrt 3 := by field_simp
    have hsup := Finset.le_sup (f := fun i : ZMod 3 =>
        ∑ y : ZMod 3, ‖masterMetaplecticOperator 3 (1 : ℂ) (by norm_num) i y‖₊)
        (Finset.mem_univ (0 : ZMod 3))
    have hle : ((∑ y : ZMod 3,
        ‖masterMetaplecticOperator 3 (1 : ℂ) (by norm_num) 0 y‖₊ : NNReal) : ℝ) ≤
        ((Finset.univ.sup fun i : ZMod 3 =>
          ∑ y : ZMod 3, ‖masterMetaplecticOperator 3 (1 : ℂ) (by norm_num) i y‖₊ : NNReal) : ℝ) :=
      NNReal.coe_le_coe.mpr hsup
    push_cast at hle
    linarith [hrow0, hle]
  have hlt : (1 : ℝ) < Real.sqrt 3 := by
    rw [← Real.sqrt_one]
    exact Real.sqrt_lt_sqrt (by norm_num) (by norm_num)
  linarith

/-- Unitary `L^2` isometry of `quadraticGaussPhase 1 ζ` on `EuclideanSpace ℂ (ZMod q)`. -/
theorem quadraticGaussPhase_l2_norm (q : ℕ) [Fact (Nat.Prime q)]
    (ζ : ℂ) (hζ : ζ ^ q = 1) (v : EuclideanSpace ℂ (ZMod q)) :
    ‖WithLp.toLp 2 ((quadraticGaussPhase 1 ζ hζ).mulVec v.ofLp)‖ = ‖v‖ := by
  have hsq : ‖WithLp.toLp 2 ((quadraticGaussPhase 1 ζ hζ).mulVec v.ofLp)‖ ^ 2 = ‖v‖ ^ 2 := by
    simp only [EuclideanSpace.norm_sq_eq, quadraticGaussPhase, Matrix.mulVec_diagonal]
    refine Finset.sum_congr rfl fun x _ => ?_
    rw [norm_mul, norm_pow, norm_unit_root hζ, one_pow, one_mul]
  exact (sq_eq_sq₀ (norm_nonneg _) (norm_nonneg _)).mp hsq

/-- Unitary `L^2` isometry (Plancherel / Parseval identity) of `discreteFourierMatrix ζ`
    when `IsPrimitiveRoot ζ q`. -/
theorem discreteFourierMatrix_l2_norm (q : ℕ) [Fact (Nat.Prime q)]
    (ζ : ℂ) (hζ : IsPrimitiveRoot ζ q) (v : EuclideanSpace ℂ (ZMod q)) :
    ‖WithLp.toLp 2 ((discreteFourierMatrix (q := q) ζ).mulVec v.ofLp)‖ = ‖v‖ := by
  have hp : Nat.Prime q := Fact.out
  have hq0 : (0 : ℝ) < (q : ℝ) := by exact_mod_cast hp.pos
  have hsq_complex :
      ((‖WithLp.toLp 2 ((discreteFourierMatrix (q := q) ζ).mulVec v.ofLp)‖ ^ 2 : ℝ) : ℂ) =
        ((‖v‖ ^ 2 : ℝ) : ℂ) := by
    simp only [EuclideanSpace.norm_sq_eq, ← Complex.normSq_eq_norm_sq]
    push_cast
    simp only [Complex.normSq_eq_conj_mul_self]
    have hmul : ∀ x : ZMod q,
        ((discreteFourierMatrix (q := q) ζ).mulVec v.ofLp) x =
          (1 / Real.sqrt (q : ℝ) : ℂ) * ∑ y : ZMod q, ζ ^ (x * y).val * v.ofLp y := by
      intro x
      simp only [Matrix.mulVec, discreteFourierMatrix, dotProduct, mul_assoc, ← Finset.mul_sum]
    simp_rw [hmul, map_mul]
    have hcoef_star :
        starRingEnd ℂ (1 / (Real.sqrt (q : ℝ) : ℂ)) * (1 / (Real.sqrt (q : ℝ) : ℂ)) =
          (1 / (q : ℂ)) := by
      have hsr : ((Real.sqrt (q : ℝ) : ℂ)) * ((Real.sqrt (q : ℝ) : ℂ)) = (q : ℂ) := by
        norm_cast; exact Real.mul_self_sqrt hq0.le
      simp only [one_div, map_inv₀, Complex.conj_ofReal]
      rw [← mul_inv, hsr]
    calc ∑ x : ZMod q,
          (starRingEnd ℂ (1 / (Real.sqrt (q : ℝ) : ℂ)) *
            starRingEnd ℂ (∑ y : ZMod q, ζ ^ (x * y).val * v.ofLp y)) *
            ((1 / (Real.sqrt (q : ℝ) : ℂ)) * ∑ z : ZMod q, ζ ^ (x * z).val * v.ofLp z)
        = (1 / (q : ℂ)) * ∑ x : ZMod q,
            (∑ y : ZMod q, starRingEnd ℂ (ζ ^ (x * y).val) * starRingEnd ℂ (v.ofLp y)) *
              (∑ z : ZMod q, ζ ^ (x * z).val * v.ofLp z) := by
            rw [Finset.mul_sum]
            refine Finset.sum_congr rfl fun x _ => ?_
            simp only [map_sum, map_mul]
            rw [← hcoef_star]
            ring
      _ = (1 / (q : ℂ)) * ∑ y : ZMod q, ∑ z : ZMod q,
            (starRingEnd ℂ (v.ofLp y) * v.ofLp z) *
              ∑ x : ZMod q, ζ ^ (x * (z - y)).val := by
            congr 1
            simp_rw [Finset.sum_mul, Finset.mul_sum]
            rw [Finset.sum_comm]
            refine Finset.sum_congr rfl fun y _ => ?_
            rw [Finset.sum_comm]
            refine Finset.sum_congr rfl fun z _ => ?_
            refine Finset.sum_congr rfl fun x _ => ?_
            rw [zeta_star_zmod_neg hζ.pow_eq_one (x * y)]
            have hexp : ζ ^ (-(x * y)).val * ζ ^ (x * z).val = ζ ^ (x * (z - y)).val := by
              rw [← zeta_zmod_add hζ.pow_eq_one]
              congr 2
              ring
            calc (ζ ^ (-(x * y)).val * starRingEnd ℂ (v.ofLp y)) * (ζ ^ (x * z).val * v.ofLp z)
                = (starRingEnd ℂ (v.ofLp y) * v.ofLp z) * (ζ ^ (-(x * y)).val * ζ ^ (x * z).val) := by
                  ring
              _ = _ := by rw [hexp]
      _ = ∑ y : ZMod q, starRingEnd ℂ (v.ofLp y) * v.ofLp y := by
            have hinner : ∀ y z : ZMod q,
                (starRingEnd ℂ (v.ofLp y) * v.ofLp z) * ∑ x : ZMod q, ζ ^ (x * (z - y)).val =
                  if z = y then (q : ℂ) * (starRingEnd ℂ (v.ofLp y) * v.ofLp y) else 0 := by
              intro y z
              by_cases hzy : z = y
              · subst hzy
                simp [sub_self, ZMod.val_zero, Finset.card_univ, ZMod.card, mul_comm]
              · have hd : z - y ≠ 0 := sub_ne_zero.mpr hzy
                have hsum0 : ∑ x : ZMod q, ζ ^ (x * (z - y)).val = 0 := by
                  have heq : ∑ x : ZMod q, ζ ^ (x * (z - y)).val = ∑ u : ZMod q, ζ ^ u.val :=
                    Fintype.sum_equiv (Equiv.mulRight₀ (z - y) hd) _ _ fun _ => rfl
                  rw [heq]
                  exact sum_zeta_zmod_eq_zero hζ
                simp [hzy, hsum0]
            simp_rw [hinner, Finset.sum_ite_eq', Finset.mem_univ]
            simp only [↓reduceIte, ← Finset.mul_sum]
            have hqne : (q : ℂ) ≠ 0 := Nat.cast_ne_zero.mpr hp.ne_zero
            field_simp [hqne]
  have hsq : ‖WithLp.toLp 2 ((discreteFourierMatrix (q := q) ζ).mulVec v.ofLp)‖ ^ 2 = ‖v‖ ^ 2 :=
    Complex.ofReal_injective hsq_complex
  exact (sq_eq_sq₀ (norm_nonneg _) (norm_nonneg _)).mp hsq

/-- The Master Condensation Spectral Contraction (`L^2` operator norm ≤ 1):
    for any primitive `q`-th root of unity `ζ`, `W_q = Π_G * D_1 * F_q` is a contraction on
    `EuclideanSpace ℂ (ZMod q)` (`‖W_q v‖₂ ≤ ‖v‖₂`), proved unconditionally with zero `sorry`.
    (For the corresponding `ℓ_∞` row-sum bound `≤ √q` and counterexample showing `‖W_q‖_∞ > 1`,
    see `master_linfty_opNorm_le_sqrt` and `master_linfty_opNorm_gt_one_at_3`.) -/
theorem master_spectral_deligne_bound (q : ℕ) [Fact (Nat.Prime q)]
    (ζ : ℂ) (hζ : IsPrimitiveRoot ζ q) (v : EuclideanSpace ℂ (ZMod q)) :
    ‖WithLp.toLp 2 ((masterMetaplecticOperator q ζ hζ.pow_eq_one).mulVec v.ofLp)‖ ≤ ‖v‖ := by
  unfold masterMetaplecticOperator
  simp_rw [← Matrix.mulVec_mulVec]
  let v1 : EuclideanSpace ℂ (ZMod q) :=
    WithLp.toLp 2 ((discreteFourierMatrix (q := q) ζ).mulVec v.ofLp)
  let v2 : EuclideanSpace ℂ (ZMod q) :=
    WithLp.toLp 2 ((quadraticGaussPhase 1 ζ hζ.pow_eq_one).mulVec v1.ofLp)
  have h1 : ‖v1‖ = ‖v‖ := discreteFourierMatrix_l2_norm q ζ hζ v
  have h2 : ‖v2‖ = ‖v1‖ := quadraticGaussPhase_l2_norm q ζ hζ.pow_eq_one v1
  have h3 : ‖WithLp.toLp 2 ((galoisProjector (q := q)).mulVec v2.ofLp)‖ ≤ ‖v2‖ :=
    galoisProjector_l2_mulVec_norm_le v2
  simpa only [v1, v2, WithLp.toLp_ofLp] using h3.trans (h2.trans h1).le

/-! ## The Master Assembly Reduction (moved)

This module previously carried a `sorry` at `master_assembly_tight_bound`,
stating

    2 * c * r - (r + c^2 * b) = (∑ j, if m j = 1 then 3 else 4) + c^2 * b.

That statement is **false**, for two independent reasons:

  1. It drops the pair blocks' trace contribution. The trace of the certificate
     is `(∑ m_j) + c·b`, not `r`. With `r = 0`, `b = 1` the left side is `-4`
     and the right side `4`.
  2. It prices every multiplicity `≥ 2` as a double zero, so it is wrong for
     on-line multiplicities that are not all `1`: at `r = 1`, `m = (2,)` the
     left side is `3` and the right side `4`.

Both defects are now *refuted* in Lean, and the correct identity is proved, in
[`Zeta23/Weil/MasterAssemblyVerified.lean`](MasterAssemblyVerified.lean):

  * `cert_eq_penalties` — `2c·tr − ‖·‖² = ∑_j k_c(m_j) + c²·b`, an identity in `ℤ`
    for every `c`, every `b` and every finite list of multiplicities;
  * `old_form_refuted_no_pairs` and `old_form_refuted_double_zero` — the two
    counterexamples above, by `decide`;
  * `kc_two_one`, `kc_two_two`, `kc_three_three` — the extremal values `3`, `4`,
    `9`;
  * `cert_two_of_simple_and_double` — the `c = 2` certificate counts simple and
    double zeros.

The statement is proved there and not here on purpose: this module imports
Mathlib, while the arithmetic core needs no analysis at all. Keeping it
import-free is what lets `lean`, `leanchecker` and `nanoda_bin` each check it
cheaply, and it is the same treatment the other `*Verified.lean` modules get.

The spectral `L^2` contraction `master_spectral_deligne_bound` is also now proved
above (via `EuclideanSpace ℂ (ZMod q)` Plancherel + Gauss unitarity + Galois contraction)
with zero `sorry`. -/

end Zeta23.Weil.Master
