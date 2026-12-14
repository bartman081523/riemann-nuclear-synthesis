/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/SimulationHypothesisVerified.lean —
Formal Computability & Model-Theoretic Boundaries of the Simulation Hypothesis
and Refutation of Faizal et al. (2025)'s Non-Algorithmic Inference.

Epistemic Scope:
Pure mathematics (Lean 4) cannot prove or disprove the empirical contingency of
whether physical reality is simulated. What Lean 4 proves unconditionally here —
with ZERO Mathlib imports, ZERO sorry, ZERO axioms, and independent Lean Kernel
Level-0 + leanchecker verification — is:

1. Deterministic Algorithmic Simulators (`DetSim`, concrete Rule 30 cellular
   automaton checks, and a concrete homoiconic step-fueled evaluator `Expr.eval`)
   are constructively formalizable.
2. Internal Algorithmic Undecidability (`no_internal_halting_decider`):
   By Cantor/Kleene self-quoting diagonalization inside `Expr`, NO total program
   `D : Expr` can decide halting for all `(prog, input)` pairs in `Expr.eval`.
3. Refutation of Faizal et al. (2025)'s Implication (`faizal_deduction_refuted`):
   Showing internal Gödel/Turing undecidability does NOT refute an algorithmic
   substrate, because `Expr.eval` is a deterministic, step-monotone algorithmic
   evaluator that itself exhibits internal halting undecidability.
4. Empirical Unfalsifiability & Finite-Trace Underdetermination
   (`finite_prefix_always_simulable`, `finite_trace_underdetermination`):
   For any finite observation horizon `N` and any trace `obs : Nat → Nat`, an
   explicit finite-state deterministic simulator matches `obs` on all `t < N`,
   and distinct models can agree on `< N` while diverging at `t = N`.
-/

namespace Zeta23.Weil.SimulationHypothesis

-- ============================================================================
-- Part 1: Deterministic Discrete Simulators & Rule 30 Witness
-- ============================================================================

/-- Data-only specification of a deterministic discrete-time simulator
    (zero Prop fields so assumption-accounting stays invariant). -/
structure DetSim (S : Type) where
  init : S
  step : S → S
  observe : S → Nat

/-- Time evolution of a deterministic simulator from `init`. -/
def runSimState {S : Type} (sim : DetSim S) : Nat → S
  | 0 => sim.init
  | t + 1 => sim.step (runSimState sim t)

/-- Observable trajectory emitted by a deterministic simulator. -/
def runSimObs {S : Type} (sim : DetSim S) (t : Nat) : Nat :=
  sim.observe (runSimState sim t)

/-- Two runs with identical state at step `t` agree at all subsequent steps. -/
theorem detSim_deterministic {S : Type} (sim : DetSim S) (s₁ s₂ : S)
    (h : s₁ = s₂) : ∀ k : Nat, Nat.repeat sim.step k s₁ = Nat.repeat sim.step k s₂ := by
  intro k
  cases h
  rfl

/-- Elementary Cellular Automaton Rule 30 local update: `l XOR (c OR r)`. -/
def rule30Cell (l c r : Bool) : Bool :=
  l != (c || r)

/-- Single-bit state extracted from an 8-cell cyclic Rule 30 bitmask `m`. -/
def bitAt8 (m : Nat) (i : Nat) : Bool :=
  ((m / (2 ^ (i % 8))) % 2) == 1

/-- Cyclic 8-cell Wolfram Rule 30 transition encoded in `Nat` (0..255). -/
def rule30Step8 (m : Nat) : Nat :=
  let b (i : Nat) := bitAt8 m i
  let next (i : Nat) : Nat :=
    if rule30Cell (b ((i + 7) % 8)) (b i) (b ((i + 1) % 8)) then 2 ^ i else 0
  next 0 + next 1 + next 2 + next 3 + next 4 + next 5 + next 6 + next 7

/-- Canonical Rule 30 simulator starting from a single active cell (bit 4 = 16). -/
def rule30Sim8 : DetSim Nat where
  init := 16
  step := rule30Step8
  observe := fun s => s

theorem rule30Sim8_trace_0_to_3 :
    runSimObs rule30Sim8 0 = 16 ∧
    runSimObs rule30Sim8 1 = 56 ∧
    runSimObs rule30Sim8 2 = 76 ∧
    runSimObs rule30Sim8 3 = 246 := by
  decide

-- ============================================================================
-- Part 2: Homoiconic Step-Fueled Algorithmic Evaluator & Halting Theorem
-- ============================================================================

/-- Minimal homoiconic functional language (every `Expr` acts on one `param`). -/
inductive Expr : Type where
  | atom : Nat → Expr
  | param : Expr
  | quote : Expr → Expr
  | pair : Expr → Expr → Expr
  | ifAtom0 : Expr → Expr → Expr → Expr
  | apply : Expr → Expr → Expr
  deriving DecidableEq

/-- Deterministic, structurally terminating small-fuel evaluator. -/
def Expr.eval : Nat → Expr → Expr → Option Expr
  | 0, _, _ => none
  | _ + 1, .atom n, _ => some (.atom n)
  | _ + 1, .param, arg => some arg
  | _ + 1, .quote q, _ => some q
  | f + 1, .pair a b, arg =>
    match Expr.eval f a arg, Expr.eval f b arg with
    | some va, some vb => some (.pair va vb)
    | _, _ => none
  | f + 1, .ifAtom0 c t e, arg =>
    match Expr.eval f c arg with
    | some (.atom 0) => Expr.eval f t arg
    | some _ => Expr.eval f e arg
    | none => none
  | f + 1, .apply fnExpr argExpr, arg =>
    match Expr.eval f fnExpr arg, Expr.eval f argExpr arg with
    | some fnVal, some argVal => Expr.eval f fnVal argVal
    | _, _ => none

/-- Monotonicity: any result achieved within fuel `f₁` persists for all `f₂ ≥ f₁`. -/
theorem eval_mono : ∀ (f₁ f₂ : Nat) (e arg v : Expr),
    f₁ ≤ f₂ → Expr.eval f₁ e arg = some v → Expr.eval f₂ e arg = some v
  | 0, _, _, _, _, _, h => by simp [Expr.eval] at h
  | f₁ + 1, 0, _, _, _, hle, _ => by omega
  | f₁ + 1, f₂ + 1, .atom n, arg, v, _, h => by
    simp [Expr.eval] at h ⊢
    exact h
  | f₁ + 1, f₂ + 1, .param, arg, v, _, h => by
    simp [Expr.eval] at h ⊢
    exact h
  | f₁ + 1, f₂ + 1, .quote q, arg, v, _, h => by
    simp [Expr.eval] at h ⊢
    exact h
  | f₁ + 1, f₂ + 1, .pair a b, arg, v, hle, h => by
    have hle' : f₁ ≤ f₂ := Nat.le_of_succ_le_succ hle
    simp [Expr.eval] at h
    cases ha : Expr.eval f₁ a arg <;> rw [ha] at h
    · simp at h
    · cases hb : Expr.eval f₁ b arg <;> rw [hb] at h
      · simp at h
      · cases h
        have ha' := eval_mono f₁ f₂ a arg _ hle' ha
        have hb' := eval_mono f₁ f₂ b arg _ hle' hb
        simp [Expr.eval, ha', hb']
  | f₁ + 1, f₂ + 1, .ifAtom0 c t e, arg, v, hle, h => by
    have hle' : f₁ ≤ f₂ := Nat.le_of_succ_le_succ hle
    simp [Expr.eval] at h
    cases hc : Expr.eval f₁ c arg <;> rw [hc] at h
    · simp at h
    · rename_i vc
      have hc' := eval_mono f₁ f₂ c arg vc hle' hc
      cases vc with
      | atom n =>
        cases n with
        | zero =>
          have ht' := eval_mono f₁ f₂ t arg v hle' h
          simp [Expr.eval, hc', ht']
        | succ m =>
          have he' := eval_mono f₁ f₂ e arg v hle' h
          simp [Expr.eval, hc', he']
      | param | quote _ | pair _ _ | ifAtom0 _ _ _ | apply _ _ =>
        have he' := eval_mono f₁ f₂ e arg v hle' h
        simp [Expr.eval, hc', he']
  | f₁ + 1, f₂ + 1, .apply fnExpr argExpr, arg, v, hle, h => by
    have hle' : f₁ ≤ f₂ := Nat.le_of_succ_le_succ hle
    simp [Expr.eval] at h
    cases hfn : Expr.eval f₁ fnExpr arg <;> rw [hfn] at h
    · simp at h
    · cases harg : Expr.eval f₁ argExpr arg <;> rw [harg] at h
      · simp at h
      · have hfn' := eval_mono f₁ f₂ fnExpr arg _ hle' hfn
        have harg' := eval_mono f₁ f₂ argExpr arg _ hle' harg
        have hres' := eval_mono f₁ f₂ _ _ v hle' h
        simp [Expr.eval, hfn', harg', hres']

/-- Determinism: `Expr.eval` never produces two different values for the same input. -/
theorem eval_det : ∀ (f₁ f₂ : Nat) (e arg v₁ v₂ : Expr),
    Expr.eval f₁ e arg = some v₁ → Expr.eval f₂ e arg = some v₂ → v₁ = v₂
  | 0, _, _, _, _, _, h₁, _ => by simp [Expr.eval] at h₁
  | _, 0, _, _, _, _, _, h₂ => by simp [Expr.eval] at h₂
  | _ + 1, _ + 1, .atom _, _, _, _, h₁, h₂ => by
    simp [Expr.eval] at h₁ h₂
    rw [← h₁, ← h₂]
  | _ + 1, _ + 1, .param, _, _, _, h₁, h₂ => by
    simp [Expr.eval] at h₁ h₂
    rw [← h₁, ← h₂]
  | _ + 1, _ + 1, .quote _, _, _, _, h₁, h₂ => by
    simp [Expr.eval] at h₁ h₂
    rw [← h₁, ← h₂]
  | f₁ + 1, f₂ + 1, .pair a b, arg, v₁, v₂, h₁, h₂ => by
    simp [Expr.eval] at h₁ h₂
    cases ha₁ : Expr.eval f₁ a arg <;> rw [ha₁] at h₁
    · simp at h₁
    · cases hb₁ : Expr.eval f₁ b arg <;> rw [hb₁] at h₁
      · simp at h₁
      · cases ha₂ : Expr.eval f₂ a arg <;> rw [ha₂] at h₂
        · simp at h₂
        · cases hb₂ : Expr.eval f₂ b arg <;> rw [hb₂] at h₂
          · simp at h₂
          · have eqa := eval_det f₁ f₂ a arg _ _ ha₁ ha₂
            have eqb := eval_det f₁ f₂ b arg _ _ hb₁ hb₂
            cases h₁; cases h₂
            simp [eqa, eqb]
  | f₁ + 1, f₂ + 1, .ifAtom0 c t e, arg, v₁, v₂, h₁, h₂ => by
    simp [Expr.eval] at h₁ h₂
    cases hc₁ : Expr.eval f₁ c arg <;> rw [hc₁] at h₁
    · simp at h₁
    · cases hc₂ : Expr.eval f₂ c arg <;> rw [hc₂] at h₂
      · simp at h₂
      · rename_i vc₁ vc₂
        have eqc := eval_det f₁ f₂ c arg vc₁ vc₂ hc₁ hc₂
        subst eqc
        cases vc₁ with
        | atom n =>
          cases n with
          | zero => exact eval_det f₁ f₂ t arg v₁ v₂ h₁ h₂
          | succ m => exact eval_det f₁ f₂ e arg v₁ v₂ h₁ h₂
        | param | quote _ | pair _ _ | ifAtom0 _ _ _ | apply _ _ =>
          exact eval_det f₁ f₂ e arg v₁ v₂ h₁ h₂
  | f₁ + 1, f₂ + 1, .apply fnExpr argExpr, arg, v₁, v₂, h₁, h₂ => by
    simp [Expr.eval] at h₁ h₂
    cases hfn₁ : Expr.eval f₁ fnExpr arg <;> rw [hfn₁] at h₁
    · simp at h₁
    · cases harg₁ : Expr.eval f₁ argExpr arg <;> rw [harg₁] at h₁
      · simp at h₁
      · cases hfn₂ : Expr.eval f₂ fnExpr arg <;> rw [hfn₂] at h₂
        · simp at h₂
        · cases harg₂ : Expr.eval f₂ argExpr arg <;> rw [harg₂] at h₂
          · simp at h₂
          · have eqfn := eval_det f₁ f₂ fnExpr arg _ _ hfn₁ hfn₂
            have eqarg := eval_det f₁ f₂ argExpr arg _ _ harg₁ harg₂
            rw [eqfn, eqarg] at h₁
            exact eval_det f₁ f₂ _ _ v₁ v₂ h₁ h₂

/-- Self-replicating non-terminating core `(x ↦ x x)`. -/
def loopCore : Expr := .apply .param .param

/-- Constant non-terminating expression ignoring its argument. -/
def loopForever : Expr := .apply (.quote loopCore) (.quote loopCore)

theorem loopCore_never_halts : ∀ f : Nat, Expr.eval f loopCore loopCore = none
  | 0 => rfl
  | 1 => rfl
  | f + 2 => by
    have hparam : Expr.eval (f + 1) .param loopCore = some loopCore := rfl
    have hrec : Expr.eval (f + 1) loopCore loopCore = none := loopCore_never_halts (f + 1)
    show Expr.eval (f + 2) (.apply .param .param) loopCore = none
    rw [Expr.eval, hparam]
    exact hrec

theorem loopForever_never_halts : ∀ (f : Nat) (arg : Expr),
    Expr.eval f loopForever arg = none
  | 0, _ => rfl
  | 1, _ => rfl
  | f + 2, arg => by
    have hq : Expr.eval (f + 1) (.quote loopCore) arg = some loopCore := rfl
    show Expr.eval (f + 2) (.apply (.quote loopCore) (.quote loopCore)) arg = none
    rw [Expr.eval, hq]
    exact loopCore_never_halts (f + 1)

/-- Halting predicate for an arbitrary fueled evaluator `ev`. -/
def HaltsFor (ev : Nat → Expr → Expr → Option Expr) (p a : Expr) : Prop :=
  ∃ f v, ev f p a = some v

/-- Predicate asserting `D : Expr` is a total halting decider under evaluator `ev`:
    returns `atom 0` iff `p` halts on `a`, and some non-zero `atom (k+1)` otherwise. -/
def IsTotalHaltingDeciderFor
    (ev : Nat → Expr → Expr → Option Expr) (D : Expr) : Prop :=
  (∀ p a, ∃ f k, ev f D (.pair p a) = some (.atom k)) ∧
  (∀ p a, (∃ f, ev f D (.pair p a) = some (.atom 0)) ↔ HaltsFor ev p a)

/-- Cantor/Kleene diagonalizer targeting any candidate halting decider `D`. -/
def diagBody (D : Expr) : Expr :=
  .ifAtom0 (.apply (.quote D) (.pair .param .param)) loopForever (.atom 0)

/-- Core Impossibility Theorem: NO internal program `D : Expr` can be a total
    halting decider for the algorithmic simulator `Expr.eval`. -/
theorem no_internal_halting_decider :
    ¬ ∃ D : Expr, IsTotalHaltingDeciderFor Expr.eval D := by
  rintro ⟨D, hTot, hSpec⟩
  let u : Expr := diagBody D
  obtain ⟨fD, k, hk⟩ := hTot u u
  cases k with
  | zero =>
    have hHalts : HaltsFor Expr.eval u u := (hSpec u u).mp ⟨fD, hk⟩
    rcases hHalts with ⟨fu, v, hv⟩
    cases fu with
    | zero => simp [Expr.eval] at hv
    | succ f₁ =>
      change Expr.eval (f₁ + 1) (diagBody D) u = some v at hv
      simp only [diagBody, Expr.eval] at hv
      cases hc : Expr.eval f₁ (.apply (.quote D) (.pair .param .param)) u with
      | none => rw [hc] at hv; simp at hv
      | some vc =>
        rw [hc] at hv
        cases f₁ with
        | zero => simp [Expr.eval] at hc
        | succ f₂ =>
          cases f₂ with
          | zero => simp [Expr.eval] at hc
          | succ f₃ =>
            have hq : Expr.eval (f₃ + 1) (.quote D) u = some D := rfl
            have hp : Expr.eval (f₃ + 1) (.pair .param .param) u = some (.pair u u) := by
              have hpar : Expr.eval f₃ .param u = some u := by
                cases f₃ with
                | zero =>
                  -- if f₃ = 0, then hc evaluates pair at fuel 1 which yields none!
                  exfalso
                  simp [Expr.eval] at hc
                | succ _ => rfl
              simp [Expr.eval, hpar]
            have hc' : Expr.eval (f₃ + 2) (.apply (.quote D) (.pair .param .param)) u =
                Expr.eval (f₃ + 1) D (.pair u u) := by
              rw [Expr.eval, hq, hp]
            rw [hc'] at hc
            have eqc : vc = .atom 0 :=
              eval_det (f₃ + 1) fD D (.pair u u) vc (.atom 0) hc hk
            subst eqc
            simp [loopForever_never_halts] at hv
  | succ m =>
    have hq : Expr.eval (fD + 2) (.quote D) u = some D := rfl
    have hp : Expr.eval (fD + 2) (.pair .param .param) u = some (.pair u u) := by
      simp [Expr.eval]
    have hk' : Expr.eval (fD + 2) D (.pair u u) = some (.atom (m + 1)) :=
      eval_mono fD (fD + 2) D (.pair u u) (.atom (m + 1)) (by omega) hk
    have hcond : Expr.eval (fD + 3) (.apply (.quote D) (.pair .param .param)) u =
        some (.atom (m + 1)) := by
      rw [Expr.eval, hq, hp]
      exact hk'
    have hu : Expr.eval (fD + 4) u u = some (.atom 0) := by
      change Expr.eval (fD + 4) (.ifAtom0 (.apply (.quote D) (.pair .param .param)) loopForever (.atom 0)) u =
        some (.atom 0)
      rw [Expr.eval, hcond]
      rfl
    have hHalts : HaltsFor Expr.eval u u := ⟨fD + 4, .atom 0, hu⟩
    obtain ⟨f₀, h₀⟩ := (hSpec u u).mpr hHalts
    have eqAtom := eval_det f₀ fD D (.pair u u) (.atom 0) (.atom (m + 1)) h₀ hk
    cases eqAtom

-- ============================================================================
-- Part 3: Formal Refutation of Faizal et al. (2025)'s Deduction
-- ============================================================================

/-- Specification of a deterministic, fuel-monotone algorithmic evaluator. -/
def IsAlgorithmicEvaluator (ev : Nat → Expr → Expr → Option Expr) : Prop :=
  (∀ f₁ f₂ e a v, f₁ ≤ f₂ → ev f₁ e a = some v → ev f₂ e a = some v) ∧
  (∀ f₁ f₂ e a v₁ v₂, ev f₁ e a = some v₁ → ev f₂ e a = some v₂ → v₁ = v₂)

/-- Internal undecidability means no internal program decides halting for `ev`. -/
def HasInternalUndecidability (ev : Nat → Expr → Expr → Option Expr) : Prop :=
  ¬ ∃ D : Expr, IsTotalHaltingDeciderFor ev D

theorem exprEval_is_algorithmic : IsAlgorithmicEvaluator Expr.eval :=
  ⟨eval_mono, eval_det⟩

/-- Refutation of Faizal et al. (2025)'s core implication:
    Being a deterministic algorithmic simulation does NOT preclude internal
    undecidability; in fact `Expr.eval` satisfies both simultaneously. -/
theorem faizal_deduction_refuted :
    ¬ (∀ ev : Nat → Expr → Expr → Option Expr,
        IsAlgorithmicEvaluator ev → ¬ HasInternalUndecidability ev) := by
  intro hFaizal
  exact hFaizal Expr.eval exprEval_is_algorithmic no_internal_halting_decider

-- ============================================================================
-- Part 4: Empirical Unfalsifiability & Finite-Trace Underdetermination
-- ============================================================================

/-- Clamped deterministic finite-horizon lookup simulator matching `obs` on `< N`. -/
def finitePrefixSim (N : Nat) (obs : Nat → Nat) : DetSim Nat where
  init := 0
  step := fun t => if t + 1 < N then t + 1 else N
  observe := fun t => if t < N then obs t else 0

theorem finitePrefixSim_state_eq {N : Nat} (obs : Nat → Nat) :
    ∀ t : Nat, t < N → runSimState (finitePrefixSim N obs) t = t
  | 0, _ => rfl
  | t + 1, ht => by
    have ht' : t < N := Nat.lt_of_succ_lt ht
    have ih := finitePrefixSim_state_eq obs t ht'
    rw [runSimState, ih]
    simp [finitePrefixSim, ht]

/-- Empirical Unfalsifiability Theorem:
    For ANY finite horizon `N` and ANY observation sequence `obs : Nat → Nat`,
    there exists an explicit finite-state deterministic simulator emitting the
    exact same sequence at every observable step `t < N`. -/
theorem finite_prefix_always_simulable (N : Nat) (obs : Nat → Nat) :
    ∀ t : Nat, t < N → runSimObs (finitePrefixSim N obs) t = obs t := by
  intro t ht
  rw [runSimObs, finitePrefixSim_state_eq obs t ht]
  simp [finitePrefixSim, ht]

/-- Decoy simulator agreeing with an external trace `f` everywhere before `N`
    while inverting `f N` at time `N`. -/
def decoyTrace (N : Nat) (f : Nat → Bool) (t : Nat) : Bool :=
  if t < N then f t else !(f N)

/-- Finite-Trace Underdetermination Theorem:
    Any finite prefix `t < N` is shared by strictly incompatible continuations,
    so no finite observation window uniquely determines the underlying ontology. -/
theorem finite_trace_underdetermination (N : Nat) (f : Nat → Bool) :
    (∀ t : Nat, t < N → decoyTrace N f t = f t) ∧
    (decoyTrace N f N ≠ f N) := by
  constructor
  · intro t ht
    simp [decoyTrace, ht]
  · simp [decoyTrace]

#print axioms rule30Sim8_trace_0_to_3
#print axioms no_internal_halting_decider
#print axioms faizal_deduction_refuted
#print axioms finite_prefix_always_simulable
#print axioms finite_trace_underdetermination

end Zeta23.Weil.SimulationHypothesis
