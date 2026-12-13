/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.
-/
/-
Zeta23/Weil/GaloisProjectorVerified.lean — Π_G is a genuine projector, proved.

WHAT THIS SETTLES
=================
`Zeta23/Weil/Metaplectic.lean` defines

    Π_G = (1 / (q - 1)) • ∑ a : (ZMod q)ˣ, M_a

where `M_a x y = if (a : ZMod q) * y = x then 1 else 0` is dilation by the unit
`a`, and it asserted `galoisProjector * galoisProjector = galoisProjector`
behind a `sorry`. That `sorry` was the last structural gap in the metaplectic
chain: `MasterKernel` and `MasterAssembly` both treat Π_G as a projector, and
the claim itself was never checked.

It is checked here. Π_G is the Reynolds operator of the unit group of `ZMod q`
acting on `ZMod q`, and averaging over a group is idempotent:

    1.  M_a * M_b = M_(a*b)                     (dilation is a homomorphism)
    2.  ∑_b M_(a*b) = ∑_c M_c                   (a * -  is a bijection of units)
    3.  so  S * S = (card units) • S    where  S = ∑_a M_a
    4.  hence (c • S) * (c • S) = (c * c * card) • S, and with c = 1/card the
        scalar collapses to c, i.e. Π_G * Π_G = Π_G.

HOW MUCH IS ACTUALLY NEEDED
---------------------------
The upstream statement assumes `[Fact (Nat.Prime q)]`. Measured, not assumed:
**step 3 needs no primality at all.** `dilationSum_mul_self_general` proves
`S * S = (Fintype.card (ZMod q)ˣ) • S` for every `q` with `[NeZero q]`. What
primality buys is only the reading of two numbers:

    Fintype.card (ZMod q)ˣ = q - 1     (`ZMod.card_units`)
    (q - 1 : ℂ) ≠ 0                    (from `2 ≤ q`)

So the general form is proved first and the exact upstream statement is then
derived from it. If a later reader wonders whether the prime hypothesis is
doing hidden algebraic work, the answer is recorded here: it is arithmetic.

SCOPE
-----
This proves idempotence. It does not prove `stepanov_multiplicity_bound_exact`
from the same file, whose statement involves the operator norm and a limit
`L = √q`; that remains a separate research claim and still carries its `sorry`.
Nothing about the *rank* of Π_G is used or claimed.

Axioms: `[propext, Classical.choice, Quot.sound]`, the Lean standard three.
-/

import Mathlib.LinearAlgebra.Matrix.Diagonal
import Mathlib.Data.ZMod.Basic
import Mathlib.Analysis.Complex.Basic
import Mathlib.Tactic

noncomputable section

open Matrix Finset
open scoped BigOperators

namespace Zeta23.Weil.GaloisProjectorVerified

/-! ### The general form: no primality required -/

section General

variable {q : ℕ} [NeZero q]

/-- Dilation by a unit: `M_a x y = 1` iff `a * y = x`.

Note the orientation: `a * y = x` rather than `x = a * y`. Both say the same
thing, but the `a * y`-on-the-left form is what `Finset.sum_ite_eq` rewrites,
which collapses the double sum to a single index in one step. This is
`modularDilationMatrix` from `Metaplectic.lean`, restated so this module does
not import the `sorry`-carrying file. -/
def dilation (a : (ZMod q)ˣ) : Matrix (ZMod q) (ZMod q) ℂ :=
  fun x y => if (a : ZMod q) * y = x then 1 else 0

/-- The sum of all dilations, `S = ∑_a M_a`. -/
def dilationSum : Matrix (ZMod q) (ZMod q) ℂ :=
  ∑ a : (ZMod q)ˣ, dilation (q := q) a

/-- `M_a * M_b = M_(a*b)`. Both sides are `1` exactly where `a * (b * y) = x`
and `0` elsewhere; the only content is associativity. -/
theorem dilation_mul (a b : (ZMod q)ˣ) :
    dilation (q := q) a * dilation (q := q) b = dilation (q := q) (a * b) := by
  ext x y
  simp only [dilation, Matrix.mul_apply, mul_ite, mul_one, mul_zero]
  -- The sum over the middle index collapses onto `b * y`.
  rw [Finset.sum_ite_eq]
  simp only [Finset.mem_univ, ite_true]
  rw [Units.val_mul, mul_assoc]

/-- `∑_b M_(a*b) = ∑_c M_c`: left multiplication by `a` permutes the units, so
reindexing changes nothing. This is where the group structure enters. -/
theorem sum_dilation_mul (a : (ZMod q)ˣ) :
    (∑ b : (ZMod q)ˣ, dilation (q := q) (a * b))
      = ∑ c : (ZMod q)ˣ, dilation (q := q) c := by
  refine Fintype.sum_equiv (Equiv.mulLeft a) _ _ ?_
  intro b
  rfl

/-- **The central computation, in full generality.** `S * S` is `(card units)`
times `S`, for any `q` with `ZMod q` non-trivial. No primality is used.

Expanding the product gives a double sum; each inner sum is `S` by
`dilation_mul` and `sum_dilation_mul`, so the outer sum is `(card units) • S`. -/
theorem dilationSum_mul_self_general :
    dilationSum (q := q) * dilationSum (q := q)
      = ((Fintype.card (ZMod q)ˣ : ℕ) : ℂ) • dilationSum (q := q) := by
  have hexp : dilationSum (q := q) * dilationSum (q := q)
      = ∑ a : (ZMod q)ˣ, ∑ b : (ZMod q)ˣ,
          dilation (q := q) a * dilation (q := q) b := by
    rw [dilationSum, Finset.sum_mul_sum]
  rw [hexp]
  have hinner : ∀ a : (ZMod q)ˣ,
      (∑ b : (ZMod q)ˣ, dilation (q := q) a * dilation (q := q) b)
        = dilationSum (q := q) := by
    intro a
    simp_rw [dilation_mul]
    exact sum_dilation_mul a
  simp_rw [hinner]
  rw [Finset.sum_const, Finset.card_univ]
  rw [Nat.cast_smul_eq_nsmul]

end General

/-! ### The upstream statement, with primality -/

section Prime

variable {q : ℕ} [Fact (Nat.Prime q)]

/-- The Galois orbit projector, exactly as in `Metaplectic.lean`. -/
def galoisProjector : Matrix (ZMod q) (ZMod q) ℂ :=
  (1 / ((q - 1 : ℝ) : ℂ)) • dilationSum (q := q)

/-- Primality gives `q ≥ 2`, so `q - 1` casts to something non-zero in `ℂ`. -/
theorem q_sub_one_ne_zero : ((q - 1 : ℝ) : ℂ) ≠ 0 := by
  have h2 : 2 ≤ q := (Fact.out : Nat.Prime q).two_le
  have hpos : (0 : ℝ) < (q - 1 : ℝ) := by
    have h1 : (1 : ℝ) < (q : ℝ) := by exact_mod_cast h2
    linarith
  exact_mod_cast ne_of_gt hpos

/-- The units of `ZMod q` for prime `q` number `q - 1`. -/
theorem card_units : ((Fintype.card (ZMod q)ˣ : ℕ) : ℂ) = ((q - 1 : ℝ) : ℂ) := by
  rw [ZMod.card_units]
  have h2 : 2 ≤ q := (Fact.out : Nat.Prime q).two_le
  -- `q - 1` casts through `ℕ → ℂ` and through `ℕ → ℝ → ℂ` to the same value.
  rw [Nat.cast_sub (by omega : 1 ≤ q)]
  push_cast
  ring

/-- `S * S = (q-1) • S` in the prime case — the specialisation of the general
form, recorded separately because it is the shape the upstream file uses. -/
theorem dilationSum_mul_self :
    dilationSum (q := q) * dilationSum (q := q)
      = ((q - 1 : ℕ) : ℂ) • dilationSum (q := q) := by
  rw [dilationSum_mul_self_general, ZMod.card_units]

/-- `Π_G * Π_G = Π_G`.

With `c = 1/(q-1)` and `S * S = (q-1) • S`:

    (c • S) * (c • S) = c • (S * (c • S)) = c • (c • (S * S))
                      = c • (c • ((q-1) • S)) = (c * c * (q-1)) • S
                      = c • S                since c * (q-1) = 1.

The last step is the scalar identity `c * c * (q-1) = c`, which holds because
`q - 1 ≠ 0`. -/
theorem galoisProjector_mul_self :
    galoisProjector (q := q) * galoisProjector (q := q) = galoisProjector (q := q) := by
  have hc : ((q - 1 : ℝ) : ℂ) ≠ 0 := q_sub_one_ne_zero (q := q)
  -- `q - 1` as a natural and as a real agree inside `ℂ`, for `q ≥ 2`.
  have hnat : ((q - 1 : ℕ) : ℂ) = ((q - 1 : ℝ) : ℂ) := by
    rw [Nat.cast_sub (by
      have h2 : 2 ≤ q := (Fact.out : Nat.Prime q).two_le
      omega)]
    push_cast
    ring
  rw [galoisProjector, Matrix.smul_mul, Matrix.mul_smul, dilationSum_mul_self, hnat]
  rw [smul_smul, smul_smul]
  have hsc : (1 / ((q - 1 : ℝ) : ℂ)) * (1 / ((q - 1 : ℝ) : ℂ)) * ((q - 1 : ℝ) : ℂ)
      = 1 / ((q - 1 : ℝ) : ℂ) := by field_simp
  rw [hsc]

end Prime

end Zeta23.Weil.GaloisProjectorVerified
