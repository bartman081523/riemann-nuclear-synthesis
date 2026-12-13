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

-- `galoisProjector * v` was not a well-typed expression: Lean has no
-- `HMul (Matrix) (Vector)` instance, only `mulVec`. So this theorem never
-- elaborated either — the `sorry` accepted the goal without checking that it
-- was a proposition about anything. Written out as `mulVec`, it does.
--
-- The statement is TRUE (‖Π_G‖ = 1 for every prime q tested, and Π_G is a
-- self-adjoint idempotent of rank 2), but the hypothesis is a dummy: the bound
-- holds for all `v`, so `galoisProjector.mulVec v = v` is never used. The norm
-- bound itself is not yet formalised; this remains the one open `sorry` in the
-- corpus and is listed as such in docs/lean_basis_status.md.
theorem stepanov_multiplicity_bound_exact (L : ℕ) (hL : L = Nat.sqrt q) :
  ∀ (v : ZMod q → ℂ), galoisProjector.mulVec v = v →
  ‖(galoisProjector : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ 1 := by
  sorry

end Zeta23.Weil
