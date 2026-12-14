/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.

Zeta23/Weil/StarProjectionConjMathlibBridge.lean — Mathlib Bridge for StarProjectionConj.

Connects the standalone `StarMonoid` and `StarGroup` bundles in `StarProjectionConj.lean`
to Mathlib's `[Monoid α] [StarMul α]`, `[Group α] [StarMul α]`, `IsStarProjection`, and
`unitary α` (`Mathlib.Algebra.Star.StarProjection` & `Mathlib.Algebra.Star.Unitary`).

Zero `sorry`, zero new `axiom` declarations, verified at the Lean kernel.
-/
import Mathlib
import Zeta23.Weil.StarProjectionConj

namespace Zeta23.Weil.StarProjectionConjMathlibBridge

open Zeta23.Weil.StarProjectionConj

/-- Canonical bridge from Mathlib's `[Monoid α] [StarMul α]` to
`StarProjectionConj.StarMonoid α`. -/
def starMonoidOfMathlib (α : Type) [Monoid α] [StarMul α] : StarMonoid α where
  mul := (· * ·)
  star := star
  one := 1
  h_assoc := _root_.mul_assoc
  h_one_mul := _root_.one_mul
  h_mul_one := _root_.mul_one
  h_star_mul := fun a b => star_mul a b
  h_star_star := fun a => star_star a

/-- Canonical bridge from Mathlib's `[Group α] [StarMul α]` to
`StarProjectionConj.StarGroup α`. -/
def starGroupOfMathlib (α : Type) [Group α] [StarMul α] : StarGroup α where
  toStarMonoid := starMonoidOfMathlib α
  inv := Inv.inv
  h_mul_inv := _root_.mul_inv_cancel

/-- Direct Mathlib derivation of `IsStarProjection (u * p * star u)` from
`StarProjectionConj.conj_isStarProjection`. -/
theorem isStarProjection_unitary_conj (α : Type) [Monoid α] [StarMul α]
    {u p : α} (hu : u ∈ unitary α) (hp : IsStarProjection p) :
    IsStarProjection (u * p * star u) := by
  have h := conj_isStarProjection (starMonoidOfMathlib α) u p
    hp.isIdempotentElem.eq hp.isSelfAdjoint.star_eq (Unitary.star_mul_self_of_mem hu)
  exact ⟨h.1, h.2⟩

/-- Direct Mathlib derivation of `IsStarProjection (star u * p * u)` from
`StarProjectionConj.mirrored_isStarProjection`. -/
theorem isStarProjection_unitary_conj' (α : Type) [Monoid α] [StarMul α]
    {u p : α} (hu : u ∈ unitary α) (hp : IsStarProjection p) :
    IsStarProjection (star u * p * u) := by
  have h := mirrored_isStarProjection (starMonoidOfMathlib α) u p
    hp.isIdempotentElem.eq hp.isSelfAdjoint.star_eq (Unitary.mul_star_self_of_mem hu)
  exact ⟨h.1, h.2⟩

/-- Direct Mathlib derivation of `star u = u⁻¹` for unitary elements in a `Group` with `StarMul`,
backed by `StarProjectionConj.star_eq_inv_of_unitary`. -/
theorem unitary_star_eq_inv (α : Type) [Group α] [StarMul α]
    {u : α} (hu : u ∈ unitary α) :
    star u = u⁻¹ :=
  star_eq_inv_of_unitary (starGroupOfMathlib α) u (Unitary.star_mul_self_of_mem hu)

#print axioms starMonoidOfMathlib
#print axioms starGroupOfMathlib
#print axioms isStarProjection_unitary_conj
#print axioms isStarProjection_unitary_conj'
#print axioms unitary_star_eq_inv

end Zeta23.Weil.StarProjectionConjMathlibBridge
