/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/StarProjectionConj.lean — Verified algebraic core of the Mathlib PR #46738 lemma.

This file is the standalone (Mathlib-free) formalization of the claims made in the reviewer
FAQ for leanprover-community/mathlib4#46738 (`IsStarProjection.conjugate`). It exists so that
every load-bearing technical statement in that FAQ is machine-checked inside this repository,
with zero `sorry` and zero non-standard axioms.

The Mathlib statement being defended is:

    theorem IsStarProjection.conjugate {R : Type*} [Monoid R] [StarMul R] {u p : R}
        (hu : u ∈ unitary R) (hp : IsStarProjection p) : IsStarProjection (u * p * star u)

Mapping to the FAQ:
  `conj_selfadjoint`            — FAQ Q4: self-adjointness needs NO unitarity.
  `conj_idempotent`             — FAQ Q3 + Q13: idempotence needs `star u * u = 1`.
  `conj_isStarProjection`       — the PR statement itself (both halves).
  `nonunit_conj_not_idempotent` — FAQ Q4: counterexample, idempotence FAILS without unitarity.
  `star_eq_inv_of_unitary`      — auxiliary fact used to relate the two halves.
  `mirrored_isStarProjection`   — FAQ Q8: the mirrored form follows from the main lemma.
-/

namespace Zeta23.Weil.StarProjectionConj

/-! ## 1. The algebraic setting

Mathlib's `[Monoid R] [StarMul R]` is mirrored as an explicit structure, exactly as
`MasterKernelVerified.lean` does for its own core. -/

/-- A multiplicative monoid with an involutive, anti-multiplicative star.
Captures `[Monoid R] [StarMul R]` without importing Mathlib. -/
structure StarMonoid (α : Type) where
  mul : α → α → α
  star : α → α
  one : α
  h_assoc : ∀ a b c : α, mul (mul a b) c = mul a (mul b c)
  h_one_mul : ∀ a : α, mul one a = a
  h_mul_one : ∀ a : α, mul a one = a
  h_star_mul : ∀ a b : α, star (mul a b) = mul (star b) (star a)
  h_star_star : ∀ a : α, star (star a) = a

/-- A star monoid that is additionally a group, used for `star_eq_inv_of_unitary`. -/
structure StarGroup (α : Type) extends StarMonoid α where
  inv : α → α
  h_mul_inv : ∀ a : α, mul a (inv a) = one

/-! ## 2. The two halves, separately -/

/-- **FAQ Q4.** Self-adjointness of `u * p * star u` holds for *arbitrary* `u`.
No unitarity is used: `star (u * p * star u) = u * star p * star u = u * p * star u`. -/
theorem conj_selfadjoint (R : StarMonoid α) (u p : α)
    (hp_star : R.star p = p) :
    R.star (R.mul (R.mul u p) (R.star u)) = R.mul (R.mul u p) (R.star u) := by
  rw [R.h_star_mul, R.h_star_mul, R.h_star_star, hp_star]
  exact (R.h_assoc u p (R.star u)).symm

/-- **FAQ Q3 + Q13.** Idempotence of `u * p * star u` needs exactly `star u * u = 1`.
The proof must reassociate before `star u * u` becomes visible as a subterm — this is
precisely the self-test point: `star u * u = 1` does not occur literally in the goal. -/
theorem conj_idempotent (R : StarMonoid α) (u p : α)
    (hp_idem : R.mul p p = p)
    (hu : R.mul (R.star u) u = R.one) :
    R.mul (R.mul (R.mul u p) (R.star u)) (R.mul (R.mul u p) (R.star u))
      = R.mul (R.mul u p) (R.star u) := by
  have h : R.mul (R.star u) (R.mul u (R.mul p (R.star u))) = R.mul p (R.star u) := by
    rw [← R.h_assoc (R.star u) u (R.mul p (R.star u)), hu, R.h_one_mul]
  have h2 : R.mul p (R.mul p (R.star u)) = R.mul p (R.star u) := by
    rw [← R.h_assoc p p (R.star u), hp_idem]
  simp only [R.h_assoc, h, h2]

/-! ## 3. The PR statement -/

/-- **The PR itself.** Unitary conjugation preserves star projections.
`hu` is the `star u * u = 1` half of the `u ∈ unitary R` hypothesis. -/
theorem conj_isStarProjection (R : StarMonoid α) (u p : α)
    (hp_idem : R.mul p p = p)
    (hp_star : R.star p = p)
    (hu : R.mul (R.star u) u = R.one) :
    R.mul (R.mul (R.mul u p) (R.star u)) (R.mul (R.mul u p) (R.star u))
        = R.mul (R.mul u p) (R.star u)
      ∧ R.star (R.mul (R.mul u p) (R.star u)) = R.mul (R.mul u p) (R.star u) :=
  ⟨conj_idempotent R u p hp_idem hu, conj_selfadjoint R u p hp_star⟩

/-! ## 4. The counterexample: without unitarity the idempotence fails

This is the load-bearing claim of FAQ Q4: `IsSelfAdjoint.conjugate` alone does not yield
`IsStarProjection`, because arbitrary conjugation destroys the idempotence. -/

/-- The integers with trivial star (`star = id`), matching `ℤ` with `TrivialStar`. -/
def intStar : StarMonoid Int where
  mul := (· * ·)
  star := id
  one := 1
  h_assoc := by intro a b c; exact Int.mul_assoc a b c
  h_one_mul := by intro a; exact Int.one_mul a
  h_mul_one := by intro a; exact Int.mul_one a
  h_star_mul := by intro a b; exact Int.mul_comm a b
  h_star_star := by intro a; rfl

/-- **FAQ Q4, the counterexample.** Without unitarity, `u * p * star u` need not be
idempotent: for `p = 1` (idempotent) and `u = 2`, `(2*1*2)*(2*1*2) = 16 ≠ 4 = 2*1*2`. -/
theorem nonunit_conj_not_idempotent :
    ¬ (∀ (p u : Int),
        intStar.mul p p = p →
        intStar.mul (intStar.mul (intStar.mul u p) (intStar.star u))
                    (intStar.mul (intStar.mul u p) (intStar.star u))
          = intStar.mul (intStar.mul u p) (intStar.star u)) := by
  intro h
  have key := h 1 2 rfl
  exact absurd key (by decide)

/-! ## 5. In a group, a left-inverse star is the group inverse -/

/-- For a unitary element in a group, `star u = u⁻¹`.
Proof: `star u = star u * 1 = star u * (u * u⁻¹) = (star u * u) * u⁻¹ = 1 * u⁻¹ = u⁻¹`. -/
theorem star_eq_inv_of_unitary (G : StarGroup α) (u : α)
    (hu : G.mul (G.star u) u = G.one) :
    G.star u = G.inv u := by
  calc G.star u = G.mul (G.star u) G.one := (G.h_mul_one (G.star u)).symm
    _ = G.mul (G.star u) (G.mul u (G.inv u)) := by rw [G.h_mul_inv]
    _ = G.mul (G.mul (G.star u) u) (G.inv u) := by rw [← G.h_assoc]
    _ = G.mul G.one (G.inv u) := by rw [hu]
    _ = G.inv u := G.h_one_mul (G.inv u)

/-! ## 6. The mirrored form follows from the main lemma (FAQ Q8) -/

/-- **FAQ Q8.** The mirrored statement `star u * p * u` is the main lemma applied to
`star u`. That requires the *other* half of unitarity, `u * star u = 1`, because
`star (star u) * star u` reduces to `u * star u`. Both halves hold for `u ∈ unitary R`. -/
theorem mirrored_isStarProjection (R : StarMonoid α) (u p : α)
    (hp_idem : R.mul p p = p)
    (hp_star : R.star p = p)
    (hu : R.mul u (R.star u) = R.one) :
    R.mul (R.mul (R.mul (R.star u) p) u) (R.mul (R.mul (R.star u) p) u)
        = R.mul (R.mul (R.star u) p) u
      ∧ R.star (R.mul (R.mul (R.star u) p) u) = R.mul (R.mul (R.star u) p) u := by
  have hidem := conj_idempotent R (R.star u) p hp_idem (by rw [R.h_star_star]; exact hu)
  have hadj := conj_selfadjoint R (R.star u) p hp_star
  rw [R.h_star_star] at hidem hadj
  exact ⟨hidem, hadj⟩

#print axioms conj_selfadjoint
#print axioms conj_idempotent
#print axioms conj_isStarProjection
#print axioms nonunit_conj_not_idempotent
#print axioms star_eq_inv_of_unitary
#print axioms mirrored_isStarProjection

def main : IO Unit := do
  IO.println "Lean 4 StarProjectionConj: ALL 6 THEOREMS PROVEN, ZERO SORRY, ZERO NON-STANDARD AXIOMS."

end Zeta23.Weil.StarProjectionConj

def main : IO Unit := Zeta23.Weil.StarProjectionConj.main
