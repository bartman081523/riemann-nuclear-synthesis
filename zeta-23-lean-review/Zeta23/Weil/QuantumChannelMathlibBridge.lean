/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/QuantumChannelMathlibBridge.lean — Mathlib Quantum Channel & Matrix
Unitarity Certificates for EXP 088.

Bridges `StarProjectionConjMathlibBridge` and `MasterKernelMathlibBridge` to:
1. Exact trace invariance under unitary conjugation (`Tr(U * P * star U) = Tr(P)`).
2. Preservation of `IsStarProjection` and trace along arbitrary finite unitary
   conjugation sequences `List (Matrix n n ℂ)`.
3. CPTP Kraus channel self-adjointness and trace conservation for Hermitian observables.
4. Permutation matrix unitarity (`σ.permMatrix ℂ ∈ unitary (Matrix n n ℂ)`), tying
   classical bit-rotation circuits (`N=15`, `N=31`) directly to unitary star-projection
   preservation.

Zero `sorry`, zero new `axiom` declarations, verified at the Lean kernel.
-/
import Mathlib
import Zeta23.Weil.StarProjectionConjMathlibBridge

namespace Zeta23.Weil.QuantumChannelMathlibBridge

open Matrix
open Zeta23.Weil.StarProjectionConjMathlibBridge

/-- Trace invariance of any complex matrix under unitary conjugation `U * P * star U`. -/
theorem matrix_unitary_conj_trace {n : Type} [Fintype n] [DecidableEq n]
    (P U : Matrix n n ℂ) (hU : U ∈ unitary (Matrix n n ℂ)) :
    Matrix.trace (U * P * star U) = Matrix.trace P := by
  rw [Matrix.trace_mul_cycle, Unitary.star_mul_self_of_mem hU, Matrix.one_mul]

/-- Spectral & star-projection invariance theorem: both `IsStarProjection` and `Matrix.trace`
    are preserved identically under `U * P * star U` for any unitary `U`. -/
theorem matrix_starProj_unitary_invariant {n : Type} [Fintype n] [DecidableEq n]
    (P U : Matrix n n ℂ) (hU : U ∈ unitary (Matrix n n ℂ)) (hP : IsStarProjection P) :
    IsStarProjection (U * P * star U) ∧
      Matrix.trace (U * P * star U) = Matrix.trace P :=
  ⟨isStarProjection_unitary_conj (Matrix n n ℂ) hU hP,
   matrix_unitary_conj_trace P U hU⟩

/-- Recursive conjugation by a sequence of unitary circuit layers preserves both
    `IsStarProjection` and `Matrix.trace`. -/
def applyUnitaryLayers {n : Type} [Fintype n] [DecidableEq n]
    (P : Matrix n n ℂ) : List (Matrix n n ℂ) → Matrix n n ℂ
  | [] => P
  | U :: Us => applyUnitaryLayers (U * P * star U) Us

theorem matrix_starProj_conj_chain {n : Type} [Fintype n] [DecidableEq n]
    (Us : List (Matrix n n ℂ)) (hUs : ∀ U ∈ Us, U ∈ unitary (Matrix n n ℂ))
    (P : Matrix n n ℂ) (hP : IsStarProjection P) :
    IsStarProjection (applyUnitaryLayers P Us) ∧
      Matrix.trace (applyUnitaryLayers P Us) = Matrix.trace P := by
  induction Us generalizing P with
  | nil => exact ⟨hP, rfl⟩
  | cons U Us ih =>
    have hU : U ∈ unitary (Matrix n n ℂ) := hUs U List.mem_cons_self
    have hRest : ∀ V ∈ Us, V ∈ unitary (Matrix n n ℂ) :=
      fun V hV => hUs V (List.mem_cons_of_mem U hV)
    obtain ⟨hP', hTr'⟩ := matrix_starProj_unitary_invariant P U hU hP
    obtain ⟨hPfinal, hTrFinal⟩ := ih hRest (U * P * star U) hP'
    exact ⟨hPfinal, hTrFinal.trans hTr'⟩

/-- Kraus channel action `∑ k, E k * P * star (E k)` on a matrix `P`. -/
def krausChannel {n κ : Type} [Fintype n] [DecidableEq n] [Fintype κ]
    (E : κ → Matrix n n ℂ) (P : Matrix n n ℂ) : Matrix n n ℂ :=
  ∑ k, E k * P * star (E k)

/-- Any Kraus channel preserves self-adjointness of Hermitian / star-projection inputs. -/
theorem kraus_conj_selfAdjoint {n κ : Type} [Fintype n] [DecidableEq n] [Fintype κ]
    (E : κ → Matrix n n ℂ) (P : Matrix n n ℂ) (hP : IsSelfAdjoint P) :
    IsSelfAdjoint (krausChannel E P) := by
  unfold krausChannel IsSelfAdjoint
  rw [star_sum]
  refine Finset.sum_congr rfl fun k _ => ?_
  rw [mul_assoc, star_mul, star_mul, star_star, hP.star_eq, mul_assoc]

/-- Trace-preserving Kraus condition `∑ k, star (E k) * E k = 1` implies exact
    trace conservation `Tr(krausChannel E P) = Tr(P)`. -/
theorem kraus_cptp_trace_preserve {n κ : Type} [Fintype n] [DecidableEq n] [Fintype κ]
    (E : κ → Matrix n n ℂ) (P : Matrix n n ℂ)
    (hTP : ∑ k, star (E k) * E k = (1 : Matrix n n ℂ)) :
    Matrix.trace (krausChannel E P) = Matrix.trace P := by
  unfold krausChannel
  rw [Matrix.trace_sum]
  have hterm : ∀ k : κ,
      Matrix.trace (E k * P * star (E k)) = Matrix.trace ((star (E k) * E k) * P) := by
    intro k
    rw [Matrix.trace_mul_cycle, Matrix.mul_assoc]
  simp_rw [hterm, ← Matrix.trace_sum, ← Finset.sum_mul, hTP, Matrix.one_mul]

/-- Every finite permutation `σ : Equiv.Perm n` defines a unitary permutation matrix,
    certifying that reversible bit-permutation oracles (e.g. Mersenne 15 & 31 rotations)
    preserve all star-projection observables under conjugation. -/
theorem perm_matrix_mem_unitary {n : Type} [Fintype n] [DecidableEq n]
    (σ : Equiv.Perm n) :
    Equiv.Perm.permMatrix ℂ σ ∈ unitary (Matrix n n ℂ) := by
  rw [Unitary.mem_iff]
  constructor
  · ext i j
    simp [Matrix.mul_apply, Matrix.one_apply, Matrix.star_apply, Equiv.Perm.permMatrix]
    symm
    rw [Finset.sum_eq_single (σ.symm j)]
    · simp [eq_comm]
    · intro x _ hx
      rw [if_neg]
      intro h
      exact hx (by rw [← h, σ.symm_apply_apply])
    · intro hmem
      exact absurd (Finset.mem_univ (σ.symm j)) hmem
  · ext i j
    simp [Matrix.mul_apply, Matrix.one_apply, Matrix.star_apply, Equiv.Perm.permMatrix]

#print axioms matrix_unitary_conj_trace
#print axioms matrix_starProj_unitary_invariant
#print axioms matrix_starProj_conj_chain
#print axioms kraus_conj_selfAdjoint
#print axioms kraus_cptp_trace_preserve
#print axioms perm_matrix_mem_unitary

end Zeta23.Weil.QuantumChannelMathlibBridge
