/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/InheritedPhenomenaVerified.lean —
Mathlib Verification of Inherited Algebraic/Analytic Phenomena Kernels.

`import Mathlib`, zero `sorry`, zero custom `axiom`.

Epistemic Scope:
These theorems certify the *analytic kernels* of phenomena inherited from
earlier exploratory work (symbolic disk dumps and toy PDEs), NOT empirical
claims about consciousness, cosmology, or society:

1. Wick Rotation & Schrödinger Phase (from `uni-229` / `126a` symbolic search):
   - `wick_boltzmann_identity`: Euclidean continuation `t = -i τ` maps the
     oscillatory factor `exp(-i E t / ħ)` to the real Boltzmann factor
     `exp(-τ E / ħ)`.
   - `schrodinger_unit_modulus`: in units `ħ = 1`, the free phase factor
     `exp(-i E t)` has modulus exactly `1`.
   - `wick_rotation_to_boost_det`: the substitution `x_M = I * x_E` flips the
     Lorentzian difference `c² − x_M²` into the positive-definite sum
     `c² + x_E²`.

2. Jungian Ego/Shadow Potentials (from `Causal-Integrity/126a.py.txt.py`):
   With `φ` the ego phase, `χ` the shadow phase, coupling `lam`, and fixed
   attention gradient magnitude `g` (a scalar parameter in the pointwise
   statement, not a varying field):
   - `shadow_suppression_force`: `V = (lam/2)(φ−χ)²` gives Hooke force
     `−dV/dφ = lam*(χ−φ)`.
   - `shadow_repression_force`: `V = lam * exp(−(φ−χ)²)` gives
     `−dV/dφ = 2*lam*(φ−χ)*exp(−(φ−χ)²)`.
   - `shadow_resonance_force`: `V = −lam*cos(φ−χ)` gives
     `−dV/dφ = −lam*sin(φ−χ)`.
   - `shadow_attention_force`: `V = −lam*cos(φ−χ)*exp(−|g|)` gives
     `−dV/dφ = −lam*sin(φ−χ)*exp(−|g|)`.
   - Bounds: the attention gate lies in `(0, 1]`, equals `1` at calm `g=0`,
     and the resonance force is bounded by `|lam|`.
   NOTE: Which potential is "best" for consciousness in `126a` was selected by
   hardcoded manual scores (`score = 10` for D), not derived from data. These
   theorems only certify the force algebra.

3. Swift–Hohenberg Linear Dispersion Symbol (zebra pattern selection):
   `shSymbol r k = r − (1 − k²)²`:
   - `shSymbol_le_r`: linear growth rate is at most `r`;
   - `shSymbol_symm` & `shSymbol_eq_r_iff`: equality holds iff `k = ±1`;
   - `shSymbol_max_at_k1`: the band maximum sits at `k = 1` (the selected
     zebra wavenumber);
   - `sh_unstable_band`: positive modes satisfy `(k² − 1)² < r`.
   This certifies the standard linear instability band of the Swift–Hohenberg
   operator; it does not turn the weak random-noise null of `99_swift_hohenberg.py`
   into a strong test of pattern formation.
-/

import Mathlib

noncomputable section
open Complex Real

namespace Zeta23.Weil.InheritedPhenomenaVerified

-- ============================================================================
-- Part 1: Wick Rotation, Schrödinger Modulus & Lorentz/Euclidean Sign
-- ============================================================================

/-- Euclidean continuation `t = -i τ` maps the oscillatory factor
    `exp(-i E t / ħ)` to the real Boltzmann factor `exp(-τ E / ħ)`. -/
theorem wick_boltzmann_identity (E τ ħ : ℝ) :
    Complex.exp (-Complex.I * (E : ℂ) * (-Complex.I * (τ : ℂ)) / (ħ : ℂ)) =
      Complex.exp (-((τ * E / ħ : ℝ) : ℂ)) := by
  congr 1
  have hI : Complex.I * Complex.I = -1 := Complex.I_mul_I
  push_cast
  ring_nf
  calc Complex.I ^ 2 * ↑E * ↑τ * (↑ħ)⁻¹
      = (-1 : ℂ) * ↑E * ↑τ * (↑ħ)⁻¹ := by rw [pow_two, hI]
    _ = -(↑E * ↑τ * (↑ħ)⁻¹) := by ring

/-- In units `ħ = 1`, the free Schrödinger phase factor has modulus `1`. -/
theorem schrodinger_unit_modulus (E t : ℝ) :
    ‖Complex.exp (-Complex.I * (E : ℂ) * (t : ℂ))‖ = 1 := by
  rw [Complex.norm_exp]
  simp

/-- Wick substitution `x_M = I * x_E` flips the indefinite Lorentzian
    difference `c² − x_M²` into the positive-definite Euclidean sum `c² + x_E²`. -/
theorem wick_rotation_to_boost_det (c sh : ℝ) :
    (c : ℂ) * (c : ℂ) - (Complex.I * (sh : ℂ)) * (Complex.I * (sh : ℂ)) =
      (c : ℂ) ^ 2 + (sh : ℂ) ^ 2 := by
  have hI : Complex.I * Complex.I = -1 := Complex.I_mul_I
  calc (c : ℂ) * (c : ℂ) - (Complex.I * (sh : ℂ)) * (Complex.I * (sh : ℂ))
      = (c : ℂ) ^ 2 - Complex.I ^ 2 * (sh : ℂ) ^ 2 := by ring
    _ = (c : ℂ) ^ 2 + (sh : ℂ) ^ 2 := by rw [Complex.I_sq]; ring

-- ============================================================================
-- Part 2: Jungian Ego / Shadow Force Laws (pointwise, fixed attention gate)
-- ============================================================================

/-- Suppression potential: quadratic Hooke coupling `(lam / 2) * (φ - χ)^2`. -/
def shadowSuppressionPotential (lam χ φ : ℝ) : ℝ :=
  (lam / 2) * (φ - χ) ^ 2

/-- Suppression force `−dV/dφ = lam * (χ − φ)`. -/
theorem shadow_suppression_force (lam χ φ : ℝ) :
    - deriv (fun x => shadowSuppressionPotential lam χ x) φ = lam * (χ - φ) := by
  have h1 : HasDerivAt (fun x => x - χ) 1 φ := (hasDerivAt_id φ).sub_const χ
  have h2 : HasDerivAt (fun x => (x - χ) ^ 2) (2 * (φ - χ) ^ 1 * 1) φ := h1.pow 2
  have h3 : HasDerivAt (fun x => shadowSuppressionPotential lam χ x)
      (lam / 2 * (2 * (φ - χ) ^ 1 * 1)) φ := h2.const_mul (lam / 2)
  rw [h3.deriv]
  ring

/-- Resonance (Sine-Gordon) potential: `-lam * cos(φ - χ)`. -/
noncomputable def shadowResonancePotential (lam χ φ : ℝ) : ℝ :=
  -lam * Real.cos (φ - χ)

/-- Resonance force `−dV/dφ = -lam * sin(φ - χ)`. -/
theorem shadow_resonance_force (lam χ φ : ℝ) :
    - deriv (shadowResonancePotential lam χ) φ = -lam * Real.sin (φ - χ) := by
  have h1 : HasDerivAt (fun x => x - χ) 1 φ := (hasDerivAt_id φ).sub_const χ
  have hcomp : HasDerivAt (Real.cos ∘ fun x => x - χ) (-Real.sin (φ - χ) * 1) φ :=
    (Real.hasDerivAt_cos (φ - χ)).comp φ h1
  have hcos : HasDerivAt (fun x => Real.cos (x - χ)) (-Real.sin (φ - χ) * 1) φ := hcomp
  have h3 : HasDerivAt (fun x => -lam * Real.cos (x - χ))
      ((-lam) * (-Real.sin (φ - χ) * 1)) φ := hcos.const_mul (-lam)
  have h4 : deriv (shadowResonancePotential lam χ) φ = lam * Real.sin (φ - χ) := by
    unfold shadowResonancePotential
    rw [h3.deriv]; ring
  rw [h4]; ring

/-- Repression (Separation) potential: `lam * exp(-(φ - χ)^2)`. -/
noncomputable def shadowRepressionPotential (lam χ φ : ℝ) : ℝ :=
  lam * Real.exp (-((φ - χ) ^ 2))

/-- Repression force `−dV/dφ = 2 * lam * (φ - χ) * exp(-(φ - χ)^2)`.
    (The force vanishes at large separation, modelling dissociation.) -/
theorem shadow_repression_force (lam χ φ : ℝ) :
    - deriv (shadowRepressionPotential lam χ) φ =
      2 * lam * (φ - χ) * Real.exp (-((φ - χ) ^ 2)) := by
  have h1 : HasDerivAt (fun x => x - χ) 1 φ := (hasDerivAt_id φ).sub_const χ
  have h2 : HasDerivAt (fun x => (x - χ) ^ 2) (2 * (φ - χ) ^ 1 * 1) φ := h1.pow 2
  have h3 : HasDerivAt (fun x => -((x - χ) ^ 2)) (-(2 * (φ - χ) ^ 1 * 1)) φ := h2.neg
  have hcomp : HasDerivAt (Real.exp ∘ fun x => -((x - χ) ^ 2))
      (Real.exp (-((φ - χ) ^ 2)) * -(2 * (φ - χ) ^ 1 * 1)) φ :=
    (Real.hasDerivAt_exp _).comp φ h3
  have h4 : HasDerivAt (fun x => Real.exp (-((x - χ) ^ 2)))
      (Real.exp (-((φ - χ) ^ 2)) * -(2 * (φ - χ) ^ 1 * 1)) φ := hcomp
  have hfun : shadowRepressionPotential lam χ =
      (fun x => lam * Real.exp (-((x - χ) ^ 2))) := by
    funext x; unfold shadowRepressionPotential; rfl
  have h5 : HasDerivAt (shadowRepressionPotential lam χ)
      (lam * (Real.exp (-((φ - χ) ^ 2)) * -(2 * (φ - χ) ^ 1 * 1))) φ := by
    rw [hfun]
    exact h4.const_mul lam
  rw [h5.deriv]
  ring

/-- Attention-gated integration potential (pointwise at fixed `g`):
    `-lam * cos(φ - χ) * exp(-|g|)`. -/
noncomputable def shadowAttentionPotential (lam χ g φ : ℝ) : ℝ :=
  -lam * Real.cos (φ - χ) * Real.exp (-|g|)

/-- Attention-gated force `−dV/dφ = -lam * sin(φ - χ) * exp(-|g|)`. -/
theorem shadow_attention_force (lam χ g φ : ℝ) :
    - deriv (shadowAttentionPotential lam χ g) φ =
      -lam * Real.sin (φ - χ) * Real.exp (-|g|) := by
  have h1 : HasDerivAt (fun x => x - χ) 1 φ := (hasDerivAt_id φ).sub_const χ
  have hcomp : HasDerivAt (Real.cos ∘ fun x => x - χ) (-Real.sin (φ - χ) * 1) φ :=
    (Real.hasDerivAt_cos (φ - χ)).comp φ h1
  have hcos : HasDerivAt (fun x => Real.cos (x - χ)) (-Real.sin (φ - χ)) φ := by
    convert hcomp using 1
    · ext x; rfl
    · ring
  have hcoslam : HasDerivAt (fun x => -lam * Real.cos (x - χ))
      ((-lam) * (-Real.sin (φ - χ))) φ := hcos.const_mul (-lam)
  have hprod : HasDerivAt (fun x => -lam * Real.cos (x - χ) * Real.exp (-|g|))
      (((-lam) * (-Real.sin (φ - χ))) * Real.exp (-|g|)) φ :=
    hcoslam.mul_const (Real.exp (-|g|))
  have hfun : shadowAttentionPotential lam χ g =
      (fun x => -lam * Real.cos (x - χ) * Real.exp (-|g|)) := by
    funext x; unfold shadowAttentionPotential; rfl
  rw [hfun, hprod.deriv]
  ring

/-- The attention gate `exp(-|g|)` lies in `(0, 1]`. -/
theorem shadow_attention_factor_bounded (g : ℝ) :
    0 < Real.exp (-|g|) ∧ Real.exp (-|g|) ≤ 1 := by
  constructor
  · exact Real.exp_pos _
  · rw [Real.exp_le_one_iff]
    linarith [abs_nonneg g]

/-- At a calm ego ground (`g = 0`) the attention gate equals `1`. -/
theorem shadow_attention_factor_at_calm :
    Real.exp (-|(0 : ℝ)|) = 1 := by simp

/-- Resonance force is bounded by the coupling `|lam|`. -/
theorem shadow_resonance_force_bounded (lam χ φ : ℝ) :
    |lam * Real.sin (φ - χ)| ≤ |lam| := by
  rw [abs_mul]
  simpa [mul_one] using
    mul_le_mul_of_nonneg_left (Real.abs_sin_le_one (φ - χ)) (abs_nonneg lam)

-- ============================================================================
-- Part 3: Swift–Hohenberg Dispersion Symbol (Zebra Wavenumber k = 1)
-- ============================================================================

/-- Linear dispersion symbol of Swift–Hohenberg: `r - (1 - k^2)^2`. -/
def shSymbol (r k : ℝ) : ℝ :=
  r - (1 - k ^ 2) ^ 2

/-- Growth rate never exceeds the control parameter `r`. -/
theorem shSymbol_le_r (r k : ℝ) : shSymbol r k ≤ r := by
  unfold shSymbol
  nlinarith [sq_nonneg (1 - k ^ 2)]

/-- Symmetry in the wavenumber: `shSymbol r (-k) = shSymbol r k`. -/
theorem shSymbol_symm (r k : ℝ) : shSymbol r (-k) = shSymbol r k := by
  unfold shSymbol
  ring

/-- Equality `shSymbol r k = r` holds iff `k = 1` or `k = -1`. -/
theorem shSymbol_eq_r_iff (r k : ℝ) : shSymbol r k = r ↔ k = 1 ∨ k = -1 := by
  unfold shSymbol
  constructor
  · intro h
    have hsq : (1 - k ^ 2) ^ 2 = 0 := by linarith
    have h0 : 1 - k ^ 2 = 0 := sq_eq_zero_iff.mp hsq
    have hk : k ^ 2 = 1 := by linarith
    exact sq_eq_one_iff.mp hk
  · rintro (rfl | rfl) <;> norm_num

/-- The dispersion maximum is attained at the critical wavenumber `k = 1`. -/
theorem shSymbol_max_at_k1 (r k : ℝ) : shSymbol r k ≤ shSymbol r 1 := by
  unfold shSymbol
  nlinarith [sq_nonneg (1 - k ^ 2)]

/-- Unstable modes (`shSymbol r k > 0`) obey the band condition `(k^2 - 1)^2 < r`. -/
theorem sh_unstable_band (r k : ℝ) (h : 0 < shSymbol r k) :
    (k ^ 2 - 1) ^ 2 < r := by
  unfold shSymbol at h
  have h' : (k ^ 2 - 1) ^ 2 = (1 - k ^ 2) ^ 2 := by ring
  linarith

#print axioms wick_boltzmann_identity
#print axioms schrodinger_unit_modulus
#print axioms wick_rotation_to_boost_det
#print axioms shadow_suppression_force
#print axioms shadow_resonance_force
#print axioms shadow_repression_force
#print axioms shadow_attention_force
#print axioms shadow_attention_factor_bounded
#print axioms shadow_attention_factor_at_calm
#print axioms shadow_resonance_force_bounded
#print axioms shSymbol_le_r
#print axioms shSymbol_symm
#print axioms shSymbol_eq_r_iff
#print axioms shSymbol_max_at_k1
#print axioms sh_unstable_band

end Zeta23.Weil.InheritedPhenomenaVerified
