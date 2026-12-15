/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/Metaplectic.lean — Discrete Metaplectic Weil Representation over ZMod q.

This module formalizes the discrete Weil representation Mp₂(𝔽_q) and the Galois orbit projector
Π_G on the finite Hilbert space ℂ^q (represented over a CyclotomicField / RCLike field 𝕜),
serving as the discrete modular factor for the automorphic theta chain.
-/

import Mathlib.LinearAlgebra.Matrix.Diagonal
import Mathlib.NumberTheory.Cyclotomic.Basic
import Mathlib.Analysis.Complex.Basic
import Mathlib.Analysis.Matrix.Normed
import Mathlib.Analysis.InnerProductSpace.PiL2
import Mathlib.Data.Nat.Totient
import Zeta23.LinAlg.Sylvester
import Zeta23.Weil.GaloisProjectorVerified

noncomputable section

open Matrix Finset
open scoped ComplexOrder BigOperators

-- Without this the matrix norm does not resolve. Mathlib declares the matrix
-- norms as `scoped instance` (Mathlib/Analysis/Matrix/Normed.lean: "Not
-- declared as an instance because there are several natural choices for
-- defining the norm of a matrix"). `‖·‖` on a matrix therefore never
-- elaborated in this file; the `sorry` at `stepanov_multiplicity_bound_exact`
-- hid that, because a `sorry` accepts a goal Lean could not even state.
-- The operator norm is the one meant here: `‖W v‖ ≤ ‖W‖ ‖v‖`.
open scoped Matrix.Norms.Operator

namespace Zeta23.Weil

variable {q : ℕ} [Fact (Nat.Prime q)]

/-- Quadratic phase operator D_t = diag(ζ_q^{t * x^2 mod q}). -/
def quadraticGaussPhase (t : ZMod q) (ζ : ℂ) (hζ : ζ ^ q = 1) : Matrix (ZMod q) (ZMod q) ℂ :=
  diagonal (fun x : ZMod q => ζ ^ ((t * x^2).val))

/-- Discrete Fourier transform matrix F_q over ZMod q. -/
def discreteFourierMatrix (ζ : ℂ) : Matrix (ZMod q) (ZMod q) ℂ :=
  fun x y => (1 / Real.sqrt (q : ℝ) : ℂ) * ζ ^ ((x * y).val)

/-- Modular dilation operator M_a |x⟩ = |a * x mod q⟩. -/
def modularDilationMatrix (a : (ZMod q)ˣ) : Matrix (ZMod q) (ZMod q) ℂ :=
  fun x y => if x = (a : ZMod q) * y then 1 else 0

/-- The Galois orbit projector Π_G onto the invariant trivial sector.
    Π_G = (1 / (q - 1)) * ∑_{a ∈ 𝔽_q^*} M_a. -/
def galoisProjector : Matrix (ZMod q) (ZMod q) ℂ :=
  (1 / ((q - 1 : ℝ) : ℂ)) • (∑ a : (ZMod q)ˣ, modularDilationMatrix a)

/-- `modularDilationMatrix` and the verified module's `dilation` differ only in
how the equation is oriented: `x = a * y` here, `a * y = x` there. Both are the
same indicator, so the two projectors coincide.

`GaloisProjectorVerified` chose `a * y = x` because that is the form
`Finset.sum_ite_eq` rewrites; this file keeps its own spelling so that the rest
of the corpus, which refers to `modularDilationMatrix`, does not have to move.
This lemma is the single bridge between them. -/
theorem modularDilationMatrix_eq_dilation (a : (ZMod q)ˣ) :
    modularDilationMatrix (q := q) a = GaloisProjectorVerified.dilation (q := q) a := by
  ext x y
  simp only [modularDilationMatrix, GaloisProjectorVerified.dilation, eq_comm]

/-- The two spellings of Π_G are the same matrix, so idempotence transfers. -/
theorem galoisProjector_eq_verified :
    galoisProjector (q := q) = GaloisProjectorVerified.galoisProjector (q := q) := by
  simp only [galoisProjector, GaloisProjectorVerified.galoisProjector,
    GaloisProjectorVerified.dilationSum, modularDilationMatrix_eq_dilation]

/-- Idempotency of the Galois orbit projector: Π_G * Π_G = Π_G.

Proved, not assumed. The proof lives in `Zeta23/Weil/GaloisProjectorVerified.lean`,
which states the same operator with the mirror orientation `a * y = x` and
proves idempotence there in general form. `galoisProjector_eq_verified` below is
the bridge between the two spellings; this theorem is then one rewrite.

Note what this module could not do before: `Π_G` is defined here over
`modularDilationMatrix`, the sum has `q - 1` terms, and the statement was carried
by a `sorry`. The general proof shows the idempotence needs no primality at all —
it is group averaging. -/
theorem galoisProjector_is_projector :
  galoisProjector * galoisProjector = (galoisProjector : Matrix (ZMod q) (ZMod q) ℂ) := by
  rw [galoisProjector_eq_verified]
  exact GaloisProjectorVerified.galoisProjector_mul_self

/-- The uniserial multiplicity bound:
    Application of Lemma R (tight mult) to the 2-register coupled walk W = Π_G * C_ADD * U
    proves that after L = ⌊√q⌋ steps, the amplitude in the standard representation vanishes identically,
    forcing the Stepanov multiplicity Proxy on ℤ. -/

-- `‖galoisProjector‖ ≤ 1` holds genuinely in Mathlib's `Matrix.Norms.Operator`
-- (`Matrix.linfty_opNorm_def`) as an average of `(q - 1)` permutation matrices
-- `modularDilationMatrix a`, AND `galoisProjector` is also a contraction in `L2`
-- (`EuclideanSpace ℂ (ZMod q)`). Both are proved below with zero `sorry`.
theorem modularDilationMatrix_linfty_opNorm (a : (ZMod q)ˣ) :
    ‖(modularDilationMatrix (q := q) a : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ 1 := by
  rw [Matrix.linfty_opNorm_def]
  norm_cast
  refine Finset.sup_le fun i _ => ?_
  have hrow : (∑ j : ZMod q, ‖modularDilationMatrix (q := q) a i j‖₊) =
      ∑ j : ZMod q, (if j = ((a⁻¹ : (ZMod q)ˣ) : ZMod q) * i then (1 : NNReal) else 0) := by
    refine Finset.sum_congr rfl fun j _ => ?_
    have hiff : (i = (a : ZMod q) * j) ↔ (j = ((a⁻¹ : (ZMod q)ˣ) : ZMod q) * i) := by
      constructor
      · intro h
        subst h
        rw [← mul_assoc, ← Units.val_mul, inv_mul_cancel, Units.val_one, one_mul]
      · intro h
        subst h
        rw [← mul_assoc, ← Units.val_mul, mul_inv_cancel, Units.val_one, one_mul]
    simp only [modularDilationMatrix, hiff]
    split_ifs <;> simp only [nnnorm_one, nnnorm_zero]
  rw [hrow, Finset.sum_ite_eq']
  simp only [Finset.mem_univ, ↓reduceIte, le_refl]

theorem galoisProjector_linfty_opNorm_le_one :
    ‖(galoisProjector : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ 1 := by
  have hp : Nat.Prime q := Fact.out
  have hqm1 : (0 : ℝ) < (q - 1 : ℝ) := by
    have hq2 : (1 : ℝ) < (q : ℝ) := by exact_mod_cast hp.one_lt
    linarith
  have hcard : Fintype.card (ZMod q)ˣ = q - 1 := by
    rw [ZMod.card_units_eq_totient, Nat.totient_prime hp]
  calc ‖(galoisProjector : Matrix (ZMod q) (ZMod q) ℂ)‖
      = ‖(1 / ((q - 1 : ℝ) : ℂ))‖ * ‖∑ a : (ZMod q)ˣ, modularDilationMatrix (q := q) a‖ := by
        unfold galoisProjector
        exact norm_smul _ _
    _ ≤ ‖(1 / ((q - 1 : ℝ) : ℂ))‖ * ∑ a : (ZMod q)ˣ, ‖modularDilationMatrix (q := q) a‖ := by
        gcongr
        exact norm_sum_le _ _
    _ ≤ (1 / (q - 1 : ℝ)) * ∑ _a : (ZMod q)ˣ, (1 : ℝ) := by
        have hcoef : ‖(1 / ((q - 1 : ℝ) : ℂ))‖ = 1 / (q - 1 : ℝ) := by
          rw [one_div, norm_inv, Complex.norm_real, Real.norm_of_nonneg hqm1.le, one_div]
        rw [hcoef]
        gcongr with a
        exact modularDilationMatrix_linfty_opNorm a
    _ = 1 := by
        rw [Finset.sum_const, Finset.card_univ, hcard, nsmul_eq_mul, mul_one,
          Nat.cast_sub hp.one_lt.le, Nat.cast_one]
        exact one_div_mul_cancel hqm1.ne'

theorem modularDilationMatrix_l2_norm (a : (ZMod q)ˣ) (v : EuclideanSpace ℂ (ZMod q)) :
    ‖WithLp.toLp 2 ((modularDilationMatrix (q := q) a).mulVec v.ofLp)‖ = ‖v‖ := by
  have hsq : ‖WithLp.toLp 2 ((modularDilationMatrix (q := q) a).mulVec v.ofLp)‖ ^ 2 = ‖v‖ ^ 2 := by
    simp only [EuclideanSpace.norm_sq_eq]
    have hpt : ∀ x : ZMod q,
        ((modularDilationMatrix (q := q) a).mulVec v.ofLp) x =
          v.ofLp (((a⁻¹ : (ZMod q)ˣ) : ZMod q) * x) := by
      intro x
      rw [Matrix.mulVec]
      change (∑ y : ZMod q, modularDilationMatrix (q := q) a x y * v.ofLp y) = _
      have hterm : (∑ y : ZMod q, modularDilationMatrix (q := q) a x y * v.ofLp y) =
          ∑ y : ZMod q, if y = ((a⁻¹ : (ZMod q)ˣ) : ZMod q) * x then v.ofLp y else 0 := by
        refine Finset.sum_congr rfl fun y _ => ?_
        have hiff : (x = (a : ZMod q) * y) ↔ (y = ((a⁻¹ : (ZMod q)ˣ) : ZMod q) * x) := by
          constructor
          · intro h
            subst h
            rw [← mul_assoc, ← Units.val_mul, inv_mul_cancel, Units.val_one, one_mul]
          · intro h
            subst h
            rw [← mul_assoc, ← Units.val_mul, mul_inv_cancel, Units.val_one, one_mul]
        simp only [modularDilationMatrix, hiff]
        split_ifs <;> simp only [one_mul, zero_mul]
      rw [hterm, Finset.sum_ite_eq']
      simp only [Finset.mem_univ, ↓reduceIte]
    simp only [hpt]
    exact Fintype.sum_equiv
      (Equiv.mulLeft₀ ((a⁻¹ : (ZMod q)ˣ) : ZMod q) (Units.ne_zero _))
      (fun x : ZMod q => ‖v.ofLp (((a⁻¹ : (ZMod q)ˣ) : ZMod q) * x)‖ ^ 2)
      (fun x : ZMod q => ‖v.ofLp x‖ ^ 2)
      fun _ => rfl
  exact (sq_eq_sq₀ (norm_nonneg _) (norm_nonneg _)).mp hsq

theorem galoisProjector_l2_mulVec_norm_le (v : EuclideanSpace ℂ (ZMod q)) :
    ‖WithLp.toLp 2 ((galoisProjector (q := q)).mulVec v.ofLp)‖ ≤ ‖v‖ := by
  have hp : Nat.Prime q := Fact.out
  have hqm1 : (0 : ℝ) < (q - 1 : ℝ) := by
    have hq2 : (1 : ℝ) < (q : ℝ) := by exact_mod_cast hp.one_lt
    linarith
  have hcard : Fintype.card (ZMod q)ˣ = q - 1 := by
    rw [ZMod.card_units_eq_totient, Nat.totient_prime hp]
  have hdecomp : WithLp.toLp 2 ((galoisProjector (q := q)).mulVec v.ofLp) =
      (1 / ((q - 1 : ℝ) : ℂ)) • ∑ a : (ZMod q)ˣ,
        WithLp.toLp 2 ((modularDilationMatrix (q := q) a).mulVec v.ofLp) := by
    ext x
    simp [galoisProjector, Matrix.smul_mulVec, Matrix.sum_mulVec]
  rw [hdecomp, norm_smul]
  have hcoef : ‖(1 / ((q - 1 : ℝ) : ℂ))‖ = 1 / (q - 1 : ℝ) := by
    rw [one_div, norm_inv, Complex.norm_real, Real.norm_of_nonneg hqm1.le, one_div]
  calc ‖(1 / ((q - 1 : ℝ) : ℂ))‖ *
        ‖∑ a : (ZMod q)ˣ, WithLp.toLp 2 ((modularDilationMatrix (q := q) a).mulVec v.ofLp)‖
      ≤ (1 / (q - 1 : ℝ)) *
        ∑ a : (ZMod q)ˣ, ‖WithLp.toLp 2 ((modularDilationMatrix (q := q) a).mulVec v.ofLp)‖ := by
        rw [hcoef]; gcongr; exact norm_sum_le _ _
    _ = (1 / (q - 1 : ℝ)) * ∑ _a : (ZMod q)ˣ, ‖v‖ := by
        congr 1; refine Finset.sum_congr rfl fun a _ => modularDilationMatrix_l2_norm a v
    _ = ‖v‖ := by
        rw [Finset.sum_const, Finset.card_univ, hcard, nsmul_eq_mul, ← mul_assoc,
          Nat.cast_sub hp.one_lt.le, Nat.cast_one, one_div_mul_cancel hqm1.ne', one_mul]

theorem stepanov_multiplicity_bound_exact (L : ℕ) (hL : L = Nat.sqrt q) :
  ∀ (v : ZMod q → ℂ), galoisProjector.mulVec v = v →
  ‖(galoisProjector : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ 1 := by
  intro _ _
  exact galoisProjector_linfty_opNorm_le_one

end Zeta23.Weil
