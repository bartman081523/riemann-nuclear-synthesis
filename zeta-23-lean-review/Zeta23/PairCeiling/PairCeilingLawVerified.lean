/-
Copyright (c) 2026 Riemann–Nuclear Synthesis contributors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
SPDX-License-Identifier: Apache-2.0
-/
/-
Zeta23/PairCeilingLawVerified.lean — the *exact* numerical content of the
PairCeiling law, stated as a basis layer and proved by kernel reduction.

WHY THIS MODULE EXISTS
======================
`Zeta23/PairCeiling/LawN256.lean` records the law's simple-point fraction in a
docstring only:

    p₀ = 1 − a_N = 10909258999421303588095230195816054408197 /
                   16000000000000000000000000000000000000000   (= 0.68182868746…)

and `Zeta23/PairCeiling/CeilingLaw256.lean` records in a docstring only:

    1/(6·256²) + τ/512 < 2.5431316·10⁻⁶        (τ := 3/10⁴⁰)

Neither number was ever a Lean definition, so neither claim was ever checked by
the kernel. Everything downstream of them — `LawN256_check`, `RowCert`, the
ceiling arithmetic — is kernel-checked *given* these numbers. The gap is that
the numbers themselves were prose.

That gap is closed here. This module is deliberately import-free and uses only
`decide`, so it can be replayed by `lean -t 0`, `leanchecker` and `nanoda_bin`
with no Mathlib, no toolchain pinning and no build cache — the same discipline
as the other `*Verified.lean` modules.

WHAT IS PROVED, AND WHAT IS NOT
===============================
Proved here: the arithmetic facts about p₀ and about the ceiling constant. In
particular that p₀ lies in the exact 11-decimal enclosure 0.68182868746 ≤ p₀ <
0.68182868747, that it is strictly between 2/3 and 5/6, that it is a genuine
fraction in (0,1) whose complement is the recorded integer, and that the
ceiling constant really is below 2.5431316·10⁻⁶.

NOT proved here: that p₀ is *optimal* for the 256-periodic linear programme.
That is an LP duality statement over the certificate file
`cert_N256_blk_b128m.json` (sha256 cc3de9917db4d14d844630a4e97dda8387fd6e25…),
which is not in this repository. Nor is `EnclOK` — that the true form factor S
lies in the recorded 70-digit enclosures — proved; it is checked outside Lean by
interval arithmetic and enters as a hypothesis downstream.

So this module makes the *numbers* real without pretending the *optimisation*
is verified. The honest summary is: `LawN256` no longer rests on a docstring.
-/

namespace Zeta23.PairCeilingLawVerified

/-! ### The two exact constants -/

/-- The law's simple-point fraction, as an exact rational. Already in lowest
terms: `Nat.gcd p0Num p0Den = 1`, proved below. -/
def p0 : Rat :=
  Rat.divInt 10909258999421303588095230195816054408197
    16000000000000000000000000000000000000000

/-- The numerator of `p0`, as a natural number, for integer-arithmetic work. -/
def p0Num : Nat := 10909258999421303588095230195816054408197

/-- The denominator of `p0`. -/
def p0Den : Nat := 16000000000000000000000000000000000000000

/-- The numerator of `1 - p0`, recorded verbatim from `LawN256.lean`'s `a_N`
complement. -/
def p0Compl : Nat := 5090741000578696411904769804183945591803

/-! ### Integer layer — pure `Nat` cross-multiplication

These are the same facts as the `Rat` layer below, but stated over `Nat` so the
kernel reduces them without touching `Rat`'s normalisation. `Nat` cross
multiplication is also the form in which a downstream reader can audit them. -/

/-- `p0` is a genuine fraction: its denominator exceeds its numerator. -/
theorem num_lt_den : p0Num < p0Den := by decide

/-- The recorded complement is exactly `den - num`, so `1 - p0 = p0Compl/p0Den`
with no residue. -/
theorem compl_add : p0Num + p0Compl = p0Den := by decide

/-- `p0` in lowest terms: numerator and denominator are coprime. This is what
licenses reading `p0` off `Rat.divInt` without a normalisation step. -/
theorem coprime : Nat.Coprime p0Num p0Den := by decide

/-- The 11-decimal enclosure claimed in the docstrings, cross-multiplied:
`0.68182868746 ≤ p0 < 0.68182868747`. -/
theorem band_11 :
    68182868746 * p0Den ≤ 10 ^ 11 * p0Num ∧
      10 ^ 11 * p0Num < 68182868747 * p0Den := by decide

/-- The coarser 8-decimal enclosure `68.182865% ≤ p0 < 68.182875%`, i.e. p₀ is
"68.18…%" as the documents say, to eight significant decimals. -/
theorem band_8 :
    68182865 * p0Den ≤ 10 ^ 8 * p0Num ∧
      10 ^ 8 * p0Num < 68182875 * p0Den := by decide

/-- The ceiling is genuinely *below* the 5/6 critical-line target, not above it.
This is the whole point of the PairCeiling result: `p0 < 5/6`. -/
theorem below_five_sixths : 6 * p0Num < 5 * p0Den := by decide

/-- And strictly above the 2/3 headline bound, so the ceiling sits in the band
between the two published thresholds rather than below both. -/
theorem above_two_thirds : 2 * p0Den < 3 * p0Num := by decide

/-! ### Rational layer

`decide` reduces `Rat.divInt` but *not* `Rat`'s arithmetic: `/`, `+` and `-` all
route through `Rat.normalize`, whose `Decidable` instance gets stuck, so
`decide` cannot see through them (verified: even `3/1 - 1/1 = 2/1` fails). What
*does* reduce is a single `Rat.divInt` compared with another `Rat.divInt`.

So every rational comparison below is written between two `Rat.divInt`
literals. Anything that would need a `Rat` sum or difference is instead proved
in the `Nat` cross-multiplied form above, where the kernel has no trouble. -/

/-- `p0` is positive. -/
theorem p0_pos : Rat.divInt 0 1 < p0 := by decide

/-- `p0` is less than one, so it is a fraction and not a proportion exceeding
unity. -/
theorem p0_lt_one : p0 < Rat.divInt 1 1 := by decide

/-- `p0` exceeds 2/3. -/
theorem p0_gt_two_thirds : Rat.divInt 2 3 < p0 := by decide

/-- `p0` is below 5/6 — the same statement as `below_five_sixths`, in `Rat`. -/
theorem p0_lt_five_sixths : p0 < Rat.divInt 5 6 := by decide

/-- The 11-decimal enclosure in `Rat` form, matching the docstring's
`= 0.68182868746…` verbatim. -/
theorem p0_band_11 :
    Rat.divInt 68182868746 100000000000 ≤ p0 ∧
      p0 < Rat.divInt 68182868747 100000000000 := by decide

/-! ### The complement, in `Nat`

The complement `1 - p0` is the law's `a_N`. `Rat` subtraction does not reduce,
so the identity is stated as the arithmetic fact that makes it true:
`p0Num + p0Compl = p0Den`. That is `compl_add` above, and it is equivalent to
`1 - p0 = p0Compl/p0Den` because `p0Den ≠ 0`. -/

/-- The complement is smaller than `p0` itself: `a_N < p₀`. So the law puts less
than half of its mass on non-simple points, which is what makes `p₀ > 1/2`.
Stated over `Nat` for kernel reduction. -/
theorem compl_lt_num : p0Compl < p0Num := by decide

/-- And the complement is positive, so `p₀ < 1` strictly. -/
theorem compl_pos : 0 < p0Compl := by decide

/-! ### The ceiling constant of `CeilingLaw256.lean`

`CeilingLaw256.lean` states `1/(6·256²) + τ/512 < 2.5431316·10⁻⁶` with
`τ = 3/10⁴⁰`. Because `Rat` addition does not reduce under `decide`, the sum is
given here as its exact single-fraction value
`ceilingNum/ceilingDen` (computed in Python from the two summands, then
cross-checked below against the summands themselves). -/

/-- The numerator of the exact ceiling constant. -/
def ceilingNum : Nat := 39062500000000000000000000000000000009

/-- The denominator of the exact ceiling constant. -/
def ceilingDen : Nat := 15360000000000000000000000000000000000000000

/-- The exact value is the sum it is supposed to be: cross-multiplied,
`1/393216 + 3/(512·10⁴⁰) = ceilingNum/ceilingDen`. This is the step that would
catch a transcription slip in either the numerator or the denominator. -/
theorem ceiling_cross :
    ceilingDen * (512 * 10 ^ 40) + 3 * ceilingDen * 393216
      = ceilingNum * 393216 * (512 * 10 ^ 40) := by decide

/-- `1/(6·256²) + τ/512 < 2.5431316·10⁻⁶`, exactly as `CeilingLaw256.lean`
claims. The true value is 2.543131510…e-6, so the margin is about 9e-14 — thin
enough that a slip in either constant would flip this. -/
theorem ceiling_lt_25431316 :
    ceilingNum * 10 ^ 13 < 25431316 * ceilingDen := by decide

/-- The ceiling constant is positive. -/
theorem ceiling_pos : 0 < ceilingNum := by decide

/-- The `1/(6·256²)` term is exactly `1/393216`, since `6·256² = 393216`. -/
theorem six_256_sq : 6 * 256 ^ 2 = 393216 := by decide

/-- `τ/512` is a strict positive correction, so the ceiling constant strictly
exceeds the bare `1/(6·256²)` term: `1/393216 < ceilingNum/ceilingDen`. -/
theorem ceiling_gt_bare : ceilingDen < ceilingNum * 393216 := by decide

end Zeta23.PairCeilingLawVerified
