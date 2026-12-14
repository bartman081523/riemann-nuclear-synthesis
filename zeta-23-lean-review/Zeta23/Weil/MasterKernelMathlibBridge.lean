/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.

Zeta23/Weil/MasterKernelMathlibBridge.lean — Mathlib Bridge for MasterKernelVerified &
GoogolScaleVerified Involutive Structures.

Bridges Mathlib's `[Monoid α] [StarMul α]` directly to `VerifiedMaster.InvolutiveRing α`,
proves an explicit equivalence (`Equiv`) showing `VerifiedMaster.InvolutiveRing α` and
`GoogolScale.InvolutiveAlgebra α` are structurally identical, and instantiates
`gram_projection_identity` on unitary complex matrices (`Matrix n n ℂ`).

Zero `sorry`, zero new `axiom` declarations, verified at the Lean kernel.
-/
import Mathlib
import Zeta23.Weil.MasterKernelVerified
import Zeta23.Weil.GoogolScaleVerified

namespace Zeta23.Weil.MasterKernelMathlibBridge

open Zeta23.Weil.VerifiedMaster
open Zeta23.Weil.GoogolScale

/-- Canonical bridge from Mathlib's `[Monoid α] [StarMul α]` to
`VerifiedMaster.InvolutiveRing α`. -/
def involutiveRingOfMathlib (α : Type) [Monoid α] [StarMul α] : InvolutiveRing α where
  mul := (· * ·)
  star := star
  one := 1
  h_mul_assoc := _root_.mul_assoc
  h_one_mul := _root_.one_mul
  h_mul_one := _root_.mul_one
  h_star_mul := fun a b => star_mul a b

/-- Explicit equivalence proving that `VerifiedMaster.InvolutiveRing α` and
`GoogolScale.InvolutiveAlgebra α` carry identical algebraic structure. -/
def involutiveRingEquivInvolutiveAlgebra (α : Type) :
    InvolutiveRing α ≃ InvolutiveAlgebra α where
  toFun R :=
    { mul := R.mul
      star := R.star
      one := R.one
      h_mul_assoc := R.h_mul_assoc
      h_one_mul := R.h_one_mul
      h_mul_one := R.h_mul_one
      h_star_mul := R.h_star_mul }
  invFun A :=
    { mul := A.mul
      star := A.star
      one := A.one
      h_mul_assoc := A.h_mul_assoc
      h_one_mul := A.h_one_mul
      h_mul_one := A.h_mul_one
      h_star_mul := A.h_star_mul }
  left_inv _ := rfl
  right_inv _ := rfl

/-- Transfer of `gram_projection_identity` into `googol_gram_projection` under the
structural equivalence `involutiveRingEquivInvolutiveAlgebra`. -/
theorem gram_projection_matches_googol (α : Type) (R : InvolutiveRing α) (P U : α)
    (h_unitary : R.mul U (R.star U) = R.one)
    (h_proj_idem : R.mul P P = P)
    (h_proj_star : R.star P = P) :
    (involutiveRingEquivInvolutiveAlgebra α R).mul (R.mul P U)
        ((involutiveRingEquivInvolutiveAlgebra α R).star (R.mul P U)) = P :=
  googol_gram_projection α (involutiveRingEquivInvolutiveAlgebra α R) P U
    h_unitary h_proj_idem h_proj_star

/-- Instantiation of `VerifiedMaster.gram_projection_identity` on concrete `n × n`
complex matrices with unitary `U` and star projection `P`. -/
theorem matrix_gram_projection {n : Type} [Fintype n] [DecidableEq n]
    (P U : Matrix n n ℂ)
    (hU : U ∈ unitary (Matrix n n ℂ))
    (hP : IsStarProjection P) :
    (P * U) * star (P * U) = P :=
  gram_projection_identity (Matrix n n ℂ) (involutiveRingOfMathlib (Matrix n n ℂ)) P U
    (Unitary.mul_star_self_of_mem hU) hP.isIdempotentElem.eq hP.isSelfAdjoint.star_eq

/-- Confirmation that `canonicalMasterSpectrum` provides a concrete inhabitant of
`MasterOperatorSpectrum` satisfying `rank = 2` and `sigma_0 = sigma_1 = 1`. -/
theorem canonical_master_spectrum_rank_two :
    canonicalMasterSpectrum.rank = 2 ∧
      canonicalMasterSpectrum.sigma_0 = 1 ∧
      canonicalMasterSpectrum.sigma_1 = 1 :=
  ⟨rfl, rfl, rfl⟩

#print axioms involutiveRingOfMathlib
#print axioms involutiveRingEquivInvolutiveAlgebra
#print axioms gram_projection_matches_googol
#print axioms matrix_gram_projection
#print axioms canonical_master_spectrum_rank_two

end Zeta23.Weil.MasterKernelMathlibBridge
