/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.

Zeta23/Statement/RHMultiplicity.lean — Fork Corollaries Consuming Mathlib's `RiemannHypothesis`.

As noted in `exp086_mathlib_audit.md` (§B.1), `Mathlib.NumberTheory.LSeries.RiemannZeta` defines
`RiemannHypothesis` with zero downstream Mathlib consumers. This module provides explicit
fork-side consumers combining `Zeta23.two_thirds_on_critical_line` (unconditional) with
`Zeta23.RH_implies_all_on_line`: under `RiemannHypothesis`, `N₀* = N_d` and `N₀ = N`, reducing
the unconditional `2/3` bound `N₀* ≥ (2/3 - ε) N` to a bound on distinct-zero multiplicity
concentration `N_d ≥ (2/3 - ε) N`.

Zero `sorry`, zero new `axiom` declarations, verified at the Lean kernel.
-/
import Zeta23.Unconditional

namespace Zeta23

/-- Under Mathlib's `RiemannHypothesis`, on-line zero counts collapse to full-strip counts both
with and without multiplicity (`N₀ = N` and `N₀* = N_d`). -/
theorem rh_count_collapse (hRH : RiemannHypothesis) (T₁ T₂ : ℝ) :
    N0star T₁ T₂ = Ndist T₁ T₂ ∧ N0 T₁ T₂ = Ncount T₁ T₂ :=
  ⟨(RH_implies_all_on_line hRH T₁ T₂).2, (RH_implies_all_on_line hRH T₁ T₂).1⟩

/-- Conditional on Mathlib's `RiemannHypothesis`, `two_thirds_on_critical_line` collapses to the
distinctness/multiplicity bound `N_d(T, 2T) ≥ (2/3 - ε) · N(T, 2T)` (note that unconditionally
Theorem C already delivers the stronger `3/4` ratio for `N_d`). -/
theorem rh_two_thirds_reduces_to_multiplicity (hRH : RiemannHypothesis) :
    ∀ ε > 0, ∃ T₀ : ℝ, ∀ T ≥ T₀, (2 / 3 - ε) * (Ncount T (2 * T) : ℝ) ≤ (Ndist T (2 * T) : ℝ) := by
  intro ε hε
  obtain ⟨T₀, hT₀⟩ := two_thirds_on_critical_line ε hε
  refine ⟨T₀, fun T hT => ?_⟩
  have hcol := (rh_count_collapse hRH T (2 * T)).1
  rw [← hcol]
  exact hT₀ T hT

/-- Cumulative form of `rh_two_thirds_reduces_to_multiplicity`. -/
theorem rh_two_thirds_reduces_to_multiplicity_cumulative (hRH : RiemannHypothesis) :
    ∀ ε > 0, ∃ T₀ : ℝ, ∀ T ≥ T₀, (2 / 3 - ε) * (Ncount 0 T : ℝ) ≤ (Ndist 0 T : ℝ) := by
  intro ε hε
  obtain ⟨T₀, hT₀⟩ := two_thirds_on_critical_line_cumulative ε hε
  refine ⟨T₀, fun T hT => ?_⟩
  have hcol := (rh_count_collapse hRH 0 T).1
  rw [← hcol]
  exact hT₀ T hT

/-- Under `RiemannHypothesis`, simple-on-line counts (`N₀ˢ`) likewise equal total simple-zero
counts (`Nˢ`) in every dyadic window, linking Theorem B (`1/2`) directly to total simplicity. -/
theorem rh_simple_count_collapse (hRH : RiemannHypothesis) (T₁ T₂ : ℝ) :
    N0simple T₁ T₂ = Nsimple T₁ T₂ := by
  have hset : zerosIn T₁ T₂ ∩ {ρ | ρ.re = 1 / 2} = zerosIn T₁ T₂ := by
    ext ρ
    simp only [Set.mem_inter_iff, Set.mem_ofPred_eq, and_iff_left_iff_imp]
    exact fun hρ => RH_implies_on_line hRH hρ.1
  unfold N0simple Nsimple
  rw [hset]

#print axioms rh_count_collapse
#print axioms rh_two_thirds_reduces_to_multiplicity
#print axioms rh_two_thirds_reduces_to_multiplicity_cumulative
#print axioms rh_simple_count_collapse

end Zeta23
