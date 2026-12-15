/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/AdelicContinuousBridge.lean — Phase 2: Discrete-to-Continuous / Adelic Mathlib Bridge.

Connects the discrete finite-prime Fourier & Metaplectic machinery in
`Zeta23.Weil.Metaplectic` and `Zeta23.Weil.MasterKernel` (over `ZMod q` and
`EuclideanSpace ℂ (ZMod q)`) directly to Mathlib's continuous circle harmonic
analysis on `AddCircle (1 : ℝ)` (`fourier`, `fourierLp`, `orthonormal_fourier`,
`hasSum_sq_fourierCoeff`, `hasSum_fourier_series_L2`).

Key theorems (ZERO `sorry`, ZERO custom axioms):
1. `zetaCanonical_isPrimitiveRoot`: `ζ_q = exp(2πi / q)` is a primitive `q`-th root of unity.
2. `continuous_fourier_eq_zetaCanonical_pow`: Mathlib's continuous character `fourier k`
   on `AddCircle (1 : ℝ)` evaluated at the torsion point `(x.val : ℝ) / q` equals `ζ_q ^ (k * x.val)`.
3. `discreteFourierMatrix_eq_sampled_continuous_fourier`: Every entry `(i, j)` of
   `Zeta23.Weil.discreteFourierMatrix (zetaCanonical q)` equals
   `(1 / √q) * Mathlib.AddCircle.fourier (i.val : ℤ) (torsionPoint q j)`.
4. `master_sampled_fourier_l2_contraction`: `masterMetaplecticOperator q (zetaCanonical q)`
   is an unconditional `L^2` spectral contraction on `EuclideanSpace ℂ (ZMod q)`,
   paired with Mathlib's continuous Parseval identity `continuous_circle_parseval`.
5. `finite_prime_torus_does_not_saturate_L2`: Continuous `L^2(AddCircle 1)` admits an
   infinite `ℤ`-indexed orthonormal family (`orthonormal_fourier`), whereas the local
   prime space `EuclideanSpace ℂ (ZMod q)` has finite dimension `q`, giving an explicit
   formal witness of the discrete-to-global epistemic boundary (`H_086_RH_DOES_NOT_SATURATE`).
-/

import Mathlib.Analysis.Fourier.AddCircle
import Mathlib.RingTheory.RootsOfUnity.Complex
import Zeta23.Weil.MasterKernel

noncomputable section

open Complex Real MeasureTheory
open scoped BigOperators

namespace Zeta23.Weil.AdelicContinuousBridge

/-- Period `T = 1` witness for `AddCircle (1 : ℝ)`. -/
instance instFactZeroLtOne : Fact ((0 : ℝ) < 1) := ⟨by norm_num⟩

/-- Canonical primitive `q`-th root of unity `ζ_q = exp(2 * π * i / q)`. -/
def zetaCanonical (q : ℕ) : ℂ :=
  Complex.exp (2 * Real.pi * Complex.I / (q : ℂ))

/-- For any prime `q`, `zetaCanonical q` is a primitive `q`-th root of unity. -/
theorem zetaCanonical_isPrimitiveRoot (q : ℕ) [Fact (Nat.Prime q)] :
    IsPrimitiveRoot (zetaCanonical q) q := by
  have hp : Nat.Prime q := Fact.out
  exact Complex.isPrimitiveRoot_exp q hp.ne_zero

/-- The `q`-torsion embedding `ZMod q → AddCircle (1 : ℝ)`, mapping `x ↦ (x.val / q : ℝ) mod 1`. -/
def torsionPoint (q : ℕ) (x : ZMod q) : AddCircle (1 : ℝ) :=
  ((x.val : ℝ) / (q : ℝ) : ℝ)

/-- Continuous Fourier character `AddCircle.fourier` sampled at a `q`-torsion point
    reduces exactly to a power of `zetaCanonical q`. -/
theorem continuous_fourier_eq_zetaCanonical_pow (q : ℕ) [Fact (Nat.Prime q)]
    (k : ℕ) (x : ZMod q) :
    fourier (T := (1 : ℝ)) (k : ℤ) (torsionPoint q x) =
      (zetaCanonical q) ^ (k * x.val) := by
  unfold torsionPoint zetaCanonical
  rw [fourier_coe_apply]
  rw [← Complex.exp_nat_mul]
  congr 1
  have hp : Nat.Prime q := Fact.out
  have hq : (q : ℂ) ≠ 0 := Nat.cast_ne_zero.mpr hp.ne_zero
  push_cast
  field_simp [hq]

/-- Exact bridge from `Zeta23.Weil.discreteFourierMatrix` to Mathlib's continuous circle Fourier basis:
    every matrix entry `F_q(i, j)` at the canonical primitive root equals `(1 / √q)` times the
    continuous character `fourier (i.val)` sampled at the torsion point `j / q ∈ ℝ / ℤ`. -/
theorem discreteFourierMatrix_eq_sampled_continuous_fourier (q : ℕ) [Fact (Nat.Prime q)]
    (i j : ZMod q) :
    discreteFourierMatrix (q := q) (zetaCanonical q) i j =
      (1 / Real.sqrt (q : ℝ) : ℂ) *
        fourier (T := (1 : ℝ)) (i.val : ℤ) (torsionPoint q j) := by
  have hprim : IsPrimitiveRoot (zetaCanonical q) q := zetaCanonical_isPrimitiveRoot q
  have hζ : (zetaCanonical q) ^ q = 1 := hprim.pow_eq_one
  have hpow : (zetaCanonical q) ^ (i * j).val = (zetaCanonical q) ^ (i.val * j.val) := by
    have hij : ((i.val * j.val : ℕ) : ZMod q) = i * j := by
      rw [Nat.cast_mul, ZMod.natCast_zmod_val, ZMod.natCast_zmod_val]
    conv_lhs => rw [← hij, ZMod.val_natCast]
    conv_rhs => rw [← Nat.div_add_mod (i.val * j.val) q, pow_add, pow_mul, hζ, one_pow, one_mul]
  rw [discreteFourierMatrix, continuous_fourier_eq_zetaCanonical_pow, hpow]

/-- Unitary `L^2` Parseval theorem for the sampled continuous Fourier matrix on `ZMod q`. -/
theorem sampled_fourier_discrete_l2_isometry (q : ℕ) [Fact (Nat.Prime q)]
    (v : EuclideanSpace ℂ (ZMod q)) :
    ‖WithLp.toLp 2 ((discreteFourierMatrix (q := q) (zetaCanonical q)).mulVec v.ofLp)‖ = ‖v‖ :=
  Master.discreteFourierMatrix_l2_norm q (zetaCanonical q) (zetaCanonical_isPrimitiveRoot q) v

/-- Unconditional `L^2` spectral contraction of `masterMetaplecticOperator` evaluated at
    Mathlib's canonical continuous character generator `zetaCanonical q = exp(2πi / q)`. -/
theorem master_sampled_fourier_l2_contraction (q : ℕ) [Fact (Nat.Prime q)]
    (v : EuclideanSpace ℂ (ZMod q)) :
    ‖WithLp.toLp 2 ((Master.masterMetaplecticOperator q (zetaCanonical q)
        (zetaCanonical_isPrimitiveRoot q).pow_eq_one).mulVec v.ofLp)‖ ≤ ‖v‖ :=
  Master.master_spectral_deligne_bound q (zetaCanonical q) (zetaCanonical_isPrimitiveRoot q) v

/-- Continuous Parseval identity on `AddCircle (1 : ℝ)` in Mathlib's `Lp ℂ 2 haarAddCircle`,
    exposing the infinite-series counterpart of `sampled_fourier_discrete_l2_isometry`. -/
theorem continuous_circle_parseval (f : Lp ℂ 2 <| @AddCircle.haarAddCircle (1 : ℝ) instFactZeroLtOne) :
    HasSum (fun n : ℤ => ‖fourierCoeff (T := (1 : ℝ)) f n‖ ^ 2)
      (∫ t : AddCircle (1 : ℝ), ‖f t‖ ^ 2 ∂AddCircle.haarAddCircle) :=
  hasSum_sq_fourierCoeff f

/-- Continuous `L^2(AddCircle 1)` contains pairwise orthogonal (hence distinct) modes indexed by all `ℤ`,
    certifying its infinite dimensionality in contrast to each finite prime torus `ZMod q`. -/
theorem continuous_fourier_distinct_modes {m n : ℤ} (hmn : m ≠ n) :
    @fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩ m ≠
      @fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩ n := by
  intro heq
  have horth : Orthonormal ℂ (@fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩) :=
    orthonormal_fourier
  rw [orthonormal_iff_ite] at horth
  have h0 : @inner ℂ _ _
      (@fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩ m)
      (@fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩ n) = 0 := by
    simpa [hmn] using horth m n
  have h1' : @inner ℂ _ _
      (@fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩ n)
      (@fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩ n) = 1 := by
    simpa using horth n n
  rw [heq] at h0
  rw [h0] at h1'
  exact zero_ne_one h1'

/-- Finite rank vs infinite continuous Hilbert space separation (`H_086_RH_DOES_NOT_SATURATE` witness):
    For every prime `q`, `EuclideanSpace ℂ (ZMod q)` has finite dimension `q`, while `ℤ → L^2(AddCircle 1)`
    admits an injective orthonormal family of Fourier modes. Thus no single finite prime contraction
    alone surjects onto the continuous global harmonic space. -/
theorem finite_prime_torus_does_not_saturate_L2 (q : ℕ) [Fact (Nat.Prime q)] :
    (Module.finrank ℂ (EuclideanSpace ℂ (ZMod q)) = q) ∧
      Function.Injective (@fourierLp (1 : ℝ) instFactZeroLtOne 2 ⟨by norm_num⟩) := by
  refine ⟨?_, ?_⟩
  · simp [finrank_euclideanSpace, ZMod.card]
  · intro m n hmn
    by_contra hne
    exact continuous_fourier_distinct_modes hne hmn

end Zeta23.Weil.AdelicContinuousBridge
