/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.

Zeta23/Weil/Kernel7MathlibBridge.lean — Mathlib Bridge for Kernel-7, Googol-Scale,
and Shor-Weil Typeclass Bundles.

Because EXP 085 cryptographically freezes the standalone `*Verified.lean` files under
SHA-256 (`tests/test_pt_lean_audit_085.py`), this non-`*Verified.lean` module bridges
Mathlib's standard algebraic hierarchy (`[CommRing α] [StarRing α]`,
`[Monoid α] [StarMul α]`) directly into the standalone `Zeta23.Weil.*` structures:
  * `CommStarRing.ofMathlib` (`Kernel7UniversalVerified.CommStarRing`)
  * `Kernel7Params.complex` (`Kernel7UniversalVerified.Kernel7Params` over `ℂ` for all `q ≥ 2`)
  * `InvolutiveAlgebra.ofMathlib` (`GoogolScaleVerified.InvolutiveAlgebra`)
  * `permutationCycleTraceCanonical` / `crtTraceSystemOfProduct` (`ShorWeilVerified`)

Zero `sorry`, zero new `axiom` declarations, verified at the Lean kernel.
-/
import Mathlib
import Zeta23.Weil.Kernel7UniversalVerified
import Zeta23.Weil.GoogolScaleVerified
import Zeta23.Weil.ShorWeilVerified

namespace Zeta23.Weil.Kernel7MathlibBridge

open Zeta23.Weil.Kernel7Universal
open Zeta23.Weil.GoogolScale
open Zeta23.Weil.ShorWeil

/-! ## 1. Bridging `[CommRing α] [StarRing α]` to `CommStarRing α` -/

/-- Canonical bridge from Mathlib's `[CommRing α] [StarRing α]` to `CommStarRing α`. -/
def commStarRingOfMathlib (α : Type) [CommRing α] [StarRing α] : CommStarRing α where
  zero := 0
  one := 1
  add := (· + ·)
  neg := (- ·)
  mul := (· * ·)
  star := star
  h_add_assoc := _root_.add_assoc
  h_add_comm := _root_.add_comm
  h_zero_add := _root_.zero_add
  h_add_neg := _root_.add_neg_cancel
  h_mul_assoc := _root_.mul_assoc
  h_mul_comm := _root_.mul_comm
  h_one_mul := _root_.one_mul
  h_left_distrib := _root_.mul_add
  h_star_star := fun a => star_star a
  h_star_add := fun a b => star_add a b
  h_star_mul := fun a b => star_mul a b

lemma commStarRingOfMathlib_sub (α : Type) [CommRing α] [StarRing α] (a b : α) :
    CommStarRing.sub (commStarRingOfMathlib α) a b = a - b :=
  (sub_eq_add_neg a b).symm

lemma commStarRingOfMathlib_pow (α : Type) [CommRing α] [StarRing α] (a : α) :
    ∀ n : ℕ, CommStarRing.pow (commStarRingOfMathlib α) a n = a ^ n
  | 0 => (pow_zero a).symm
  | n + 1 => by
      simp only [CommStarRing.pow, commStarRingOfMathlib_pow α a n, pow_succ]
      rfl

lemma commStarRingOfMathlib_nsmul (α : Type) [CommRing α] [StarRing α] (a : α) :
    ∀ n : ℕ, CommStarRing.nsmul (commStarRingOfMathlib α) n a = (n : α) * a
  | 0 => by simp [CommStarRing.nsmul, commStarRingOfMathlib]
  | n + 1 => by
      simp only [CommStarRing.nsmul, commStarRingOfMathlib_nsmul α a n, Nat.cast_add, Nat.cast_one]
      change (n : α) * a + a = ((n : α) + 1) * a
      ring

/-! ## 2. Bridging `[Monoid α] [StarMul α]` to `GoogolScale.InvolutiveAlgebra α` -/

/-- Canonical bridge from Mathlib's `[Monoid α] [StarMul α]` to `InvolutiveAlgebra α`. -/
def involutiveAlgebraOfMathlib (α : Type) [Monoid α] [StarMul α] : InvolutiveAlgebra α where
  mul := (· * ·)
  star := star
  one := 1
  h_mul_assoc := _root_.mul_assoc
  h_one_mul := _root_.one_mul
  h_mul_one := _root_.mul_one
  h_star_mul := fun a b => star_mul a b

/-- Specialization of `googol_gram_projection` directly for Mathlib `[Monoid α] [StarMul α]`
and `unitary` / `IsStarProjection`-style hypotheses. -/
theorem mathlib_gram_projection (α : Type) [Monoid α] [StarMul α]
    (P U : α) (hU : U ∈ unitary α) (hP_idem : IsIdempotentElem P) (hP_star : IsSelfAdjoint P) :
    (P * U) * star (P * U) = P :=
  googol_gram_projection α (involutiveAlgebraOfMathlib α) P U
    (Unitary.mul_star_self_of_mem hU) hP_idem.eq hP_star.star_eq

/-! ## 3. Concrete Complex `Kernel7Params` for ALL `q ≥ 2` -/

noncomputable section ComplexKernel7

/-- Explicit complex primitive `q`-th root of unity and scaling witnesses inhabiting
`Kernel7Params (commStarRingOfMathlib ℂ) q` for every integer `q ≥ 2`. -/
noncomputable def kernel7ParamsComplex (q : ℕ) (hq : q ≥ 2) :
    Kernel7Params (commStarRingOfMathlib ℂ) q where
  hq := hq
  omega := Complex.exp (2 * Real.pi * Complex.I * ((1 : ℕ) / (q : ℕ)))
  h_omega_pow := by
    have hq0 : q ≠ 0 := by omega
    have hroot : IsPrimitiveRoot (Complex.exp (2 * Real.pi * Complex.I * ((1 : ℕ) / (q : ℕ)))) q :=
      Complex.isPrimitiveRoot_exp_of_coprime 1 q hq0 (Nat.coprime_one_left q)
    rw [commStarRingOfMathlib_pow]
    exact hroot.pow_eq_one
  h_omega_unit := by
    have h_norm : ‖Complex.exp (2 * Real.pi * Complex.I * ((1 : ℕ) / (q : ℕ)))‖ = 1 := by
      have harg : (2 * Real.pi * Complex.I * ((1 : ℕ) / (q : ℕ)) : ℂ) =
          (((2 * Real.pi / (q : ℝ) : ℝ)) : ℂ) * Complex.I := by
        push_cast
        ring
      rw [harg]
      exact Complex.norm_exp_ofReal_mul_I _
    change star (Complex.exp _) * Complex.exp _ = (1 : ℂ)
    rw [Complex.star_def, Complex.conj_mul', h_norm]
    norm_num
  h_omega_prim := by
    intro d hd1 hdq x hx
    have hq0 : q ≠ 0 := by omega
    have hroot : IsPrimitiveRoot (Complex.exp (2 * Real.pi * Complex.I * ((1 : ℕ) / (q : ℕ)))) q :=
      Complex.isPrimitiveRoot_exp_of_coprime 1 q hq0 (Nat.coprime_one_left q)
    have hne1 : (Complex.exp (2 * Real.pi * Complex.I * ((1 : ℕ) / (q : ℕ)))) ^ d ≠ 1 :=
      hroot.pow_ne_one_of_pos_of_lt (by omega) hdq
    have hsub : CommStarRing.sub (commStarRingOfMathlib ℂ) (commStarRingOfMathlib ℂ).one
        (CommStarRing.pow (commStarRingOfMathlib ℂ)
          (Complex.exp (2 * Real.pi * Complex.I * ((1 : ℕ) / (q : ℕ)))) d) ≠ 0 := by
      rw [commStarRingOfMathlib_sub, commStarRingOfMathlib_pow]
      exact sub_ne_zero.mpr (Ne.symm hne1)
    change (_ : ℂ) * x = 0 at hx
    exact (mul_eq_zero.mp hx).resolve_left hsub
  inv_sqrt_q := (((Real.sqrt (q : ℝ))⁻¹ : ℝ) : ℂ)
  h_sq_star := Complex.conj_ofReal _
  h_sq_inv := by
    rw [commStarRingOfMathlib_nsmul]
    change (q : ℂ) * ((((Real.sqrt (q : ℝ))⁻¹ : ℝ) : ℂ) * (((Real.sqrt (q : ℝ))⁻¹ : ℝ) : ℂ)) = 1
    have hqpos : (0 : ℝ) < (q : ℝ) := Nat.cast_pos.mpr (by omega)
    rw [← Complex.ofReal_mul, ← Complex.ofReal_natCast, ← Complex.ofReal_mul, ← Complex.ofReal_one]
    congr 1
    rw [← mul_inv, Real.mul_self_sqrt hqpos.le, mul_inv_cancel₀ hqpos.ne']
  inv_sqrt_qm1 := (((Real.sqrt ((q - 1 : ℕ) : ℝ))⁻¹ : ℝ) : ℂ)
  h_sqm1_star := Complex.conj_ofReal _
  h_sqm1_inv := by
    rw [commStarRingOfMathlib_nsmul]
    change (((q - 1 : ℕ) : ℝ) : ℂ) *
      ((((Real.sqrt ((q - 1 : ℕ) : ℝ))⁻¹ : ℝ) : ℂ) *
        (((Real.sqrt ((q - 1 : ℕ) : ℝ))⁻¹ : ℝ) : ℂ)) = 1
    have hqm1pos : (0 : ℝ) < ((q - 1 : ℕ) : ℝ) := Nat.cast_pos.mpr (by omega)
    rw [← Complex.ofReal_mul, ← Complex.ofReal_mul, ← Complex.ofReal_one]
    congr 1
    rw [← mul_inv, Real.mul_self_sqrt hqm1pos.le, mul_inv_cancel₀ hqm1pos.ne']

/-- Unconditional complex specialization of `Kernel7.W_q_gram_eq_P_q` for all `q ≥ 2`. -/
theorem kernel7_complex_gram_eq_P (q : ℕ) (hq : q ≥ 2) {a b : ℕ} (ha : a < q) (hb : b < q) :
    Kernel7.matMul (commStarRingOfMathlib ℂ) q
        (Kernel7.W_q (kernel7ParamsComplex q hq))
        (Kernel7.matAdj (commStarRingOfMathlib ℂ) (Kernel7.W_q (kernel7ParamsComplex q hq))) a b =
      Kernel7.P_q (kernel7ParamsComplex q hq) a b :=
  Kernel7.W_q_gram_eq_P_q (kernel7ParamsComplex q hq) ha hb

/-- Unconditional complex specialization of `Kernel7.gauss_sum_norm_sq_odd` for all odd `q ≥ 3`. -/
theorem kernel7_complex_gauss_norm_sq_odd (q : ℕ) (hq : q ≥ 2) (hq_odd : q % 2 = 1) :
    (commStarRingOfMathlib ℂ).mul
        (Kernel7.G_q (kernel7ParamsComplex q hq))
        ((commStarRingOfMathlib ℂ).star (Kernel7.G_q (kernel7ParamsComplex q hq))) =
      (q : ℂ) := by
  have h := Kernel7.gauss_sum_norm_sq_odd (kernel7ParamsComplex q hq) hq_odd
  rwa [commStarRingOfMathlib_nsmul,
    show (commStarRingOfMathlib ℂ).one = (1 : ℂ) from rfl, _root_.mul_one] at h

/-- Unconditional complex specialization of `Kernel7.trace_norm_sq_eq_det_norm_sq_odd` for odd `q ≥ 3`. -/
theorem kernel7_complex_trace_eq_det_odd (q : ℕ) (hq : q ≥ 2) (hq_odd : q % 2 = 1) :
    let K := kernel7ParamsComplex q hq
    (commStarRingOfMathlib ℂ).mul (Kernel7.matTrace (commStarRingOfMathlib ℂ) q (Kernel7.W_q K))
        ((commStarRingOfMathlib ℂ).star (Kernel7.matTrace (commStarRingOfMathlib ℂ) q (Kernel7.W_q K))) =
      (commStarRingOfMathlib ℂ).mul (Kernel7.mat2Det (commStarRingOfMathlib ℂ) (Kernel7.compressed2x2 K))
        ((commStarRingOfMathlib ℂ).star (Kernel7.mat2Det (commStarRingOfMathlib ℂ) (Kernel7.compressed2x2 K))) :=
  Kernel7.trace_norm_sq_eq_det_norm_sq_odd (kernel7ParamsComplex q hq) hq_odd

end ComplexKernel7

/-! ## 4. Canonical Witnesses for `ShorWeilVerified` -/

/-- Canonical inhabitant of `PermutationCycleTrace N` for any period/dimension `N`. -/
def permutationCycleTraceCanonical (N : ℕ) : PermutationCycleTrace N where
  cycle_sum := N
  h_sum := rfl
  order := 1
  h_order_pos := Nat.one_pos

/-- General inhabitant of `CRTTraceSystem` from coprime tensor factors. -/
def crtTraceSystemOfProduct (tr_p tr_q : ℕ) : CRTTraceSystem where
  tr_p := tr_p
  tr_q := tr_q
  tr_pq := tr_p * tr_q
  h_crt := rfl

#print axioms commStarRingOfMathlib
#print axioms involutiveAlgebraOfMathlib
#print axioms mathlib_gram_projection
#print axioms kernel7ParamsComplex
#print axioms kernel7_complex_gram_eq_P
#print axioms kernel7_complex_gauss_norm_sq_odd
#print axioms kernel7_complex_trace_eq_det_odd
#print axioms permutationCycleTraceCanonical
#print axioms crtTraceSystemOfProduct

end Zeta23.Weil.Kernel7MathlibBridge
