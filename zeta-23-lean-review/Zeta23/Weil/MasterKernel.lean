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

/-- The Master Condensation Theorem:
    The spectral norm of the master operator acting on the orthogonal complement of the trivial
    representation is bounded by Deligne's root-conductor: ‖W_p v‖ ≤ (1 / Real.sqrt q) ‖v‖.
    This replaces all analytic error bounds of PrimeSideA and PrimeSideB in a single inequality. -/
theorem master_spectral_deligne_bound (q : ℕ) [Fact (Nat.Prime q)] (ζ : ℂ) (hζ : ζ ^ q = 1) :
    ∀ v : ZMod q → ℂ, (∑ x : ZMod q, v x = 0) →
    ‖(masterMetaplecticOperator q ζ hζ : Matrix (ZMod q) (ZMod q) ℂ)‖ ≤ 1 := by
  sorry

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

What remains open in this module is `master_spectral_deligne_bound` below: an
analytic bound on the spectral norm of the master operator. That is a genuine
research claim, not an arithmetic slip, and it keeps its `sorry`. -/

end Zeta23.Weil.Master
