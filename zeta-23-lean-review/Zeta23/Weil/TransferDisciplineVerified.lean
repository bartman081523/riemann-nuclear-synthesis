/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/TransferDisciplineVerified.lean —
Transfer Discipline Gates for Heuristic-to-Formal Claims (GTW / Quote-Lexicon Audit).

ZERO imports (`lean -t 0` + `leanchecker` verified, ZERO `sorry`, ZERO `axiom`).

Epistemic Scope:
This module formalizes the boundary between heuristic/quote-driven generation
(Gödel–Turing–Wittgenstein lexical prototypes, philosophical-quote projections,
and finite-prefix evidence) and kernel-certified derivation:

1. Evidence-Tier Gate (`EvidenceTier`, `TransferGates`, `certify`):
   Any pipeline that uses quote tokens or external lookup tokens is NEVER
   classified `kernelCertified`; missing kernel acceptance, missing independent
   numeric checks, a `sorry`, or a custom axiom also block certification.
   `TransferGates` is intentionally data-only (Bool fields, zero Prop fields),
   so the EXP 087 assumption accounting (298/298) stays invariant.

2. Finite-Prefix Heuristic Blindness (`finite_prefix_heuristic_blind`):
   For any finite observation horizon `N` and any trace `f`, the decoy trace
   `prefixDecoy N f` agrees with `f` on every `t < N` and diverges at `t = N`.
   Any heuristic that sees only the finite prefix cannot distinguish them.

3. Heretic / Orthodox Payoff Model (`hereticWins`, Inquiry 23 arithmetic):
   A clean integer-scaled abstraction of the spatial tolerance model in
   `Causal-Integrity/algo-universe.ipynb` cell 50 (Inquiry 23):
     - heretic fitness: `b - P * r * k` (k = orthodox neighbors, r = enforcement)
     - orthodox fitness: `a - C * r * h` (h = heretic neighbors)
   We prove the linear win criterion, monotonicity of heretic survival when
   tolerance increases (r decreases) whenever punishment exceeds policing cost,
   and the exact scaled Phase-2 threshold for the Inquiry 23 parameters with
   8 orthodox neighbors: `hereticWins ... ↔ r * 199 < 3000`, i.e. heretics lose
   for every enforcement level `r ≥ 16` (tolerance ≤ 84 %). This explains the
   stored notebook output `RESULT: FALSIFIED.` (innovation rate 0.01) without
   claiming a universal sociological law: the separate binary-imitation
   experiment `13_galileo_test.py` reports CORROBORATED with different rules.
-/

namespace Zeta23.Weil.TransferDisciplineVerified

-- ============================================================================
-- Part 1: Evidence Tiers & Transfer Gates (Quote / Lookup Tokens Blocked)
-- ============================================================================

/-- Four strictly separated epistemic tiers for a claimed derivation. -/
inductive EvidenceTier : Type
  | quoteHeuristic      -- driven by quote / lookup / finite-prefix heuristics
  | formalConjecture    -- formal statement without complete kernel certificate
  | kernelCertified     -- axiom-clean, kernel-accepted, independently checked
  | kernelRefuted       -- kernel-level counterexample / refutation
  deriving DecidableEq

/-- Data-only gate record (zero Prop-valued fields so EXP 087 accounting is untouched). -/
structure TransferGates where
  definitionalGrounding : Bool
  kernelAccepted : Bool
  independentNumeric : Bool
  zeroSorry : Bool
  zeroCustomAxiom : Bool
  usesQuoteToken : Bool
  usesLookupToken : Bool
  deriving DecidableEq

/-- Certification rule: `kernelCertified` requires every gate and forbids
    quote/lookup tokens. Token usage downgrades to `quoteHeuristic`. -/
def certify (g : TransferGates) : EvidenceTier :=
  if g.definitionalGrounding && g.kernelAccepted && g.independentNumeric &&
     g.zeroSorry && g.zeroCustomAxiom &&
     !g.usesQuoteToken && !g.usesLookupToken then
    EvidenceTier.kernelCertified
  else if g.usesQuoteToken || g.usesLookupToken then
    EvidenceTier.quoteHeuristic
  else
    EvidenceTier.formalConjecture

/-- Any `kernelCertified` record satisfies all seven gates. -/
theorem certified_implies_all_gates (g : TransferGates)
    (h : certify g = EvidenceTier.kernelCertified) :
    g.definitionalGrounding = true ∧ g.kernelAccepted = true ∧
    g.independentNumeric = true ∧ g.zeroSorry = true ∧
    g.zeroCustomAxiom = true ∧ g.usesQuoteToken = false ∧
    g.usesLookupToken = false := by
  unfold certify at h
  split at h
  · rename_i hcond
    simp only [Bool.and_eq_true, Bool.not_eq_true'] at hcond
    exact ⟨hcond.1.1.1.1.1.1, hcond.1.1.1.1.1.2, hcond.1.1.1.1.2,
      hcond.1.1.1.2, hcond.1.1.2, hcond.1.2, hcond.2⟩
  · split at h
    · simp at h
    · simp at h

/-- A quote-token pipeline can never reach `kernelCertified`. -/
theorem quote_token_never_kernel_certified (g : TransferGates)
    (hq : g.usesQuoteToken = true) : certify g ≠ EvidenceTier.kernelCertified := by
  intro h
  have hg := certified_implies_all_gates g h
  rw [hg.2.2.2.2.2.1] at hq
  contradiction

/-- A lookup-token pipeline can never reach `kernelCertified`. -/
theorem lookup_token_never_kernel_certified (g : TransferGates)
    (hl : g.usesLookupToken = true) : certify g ≠ EvidenceTier.kernelCertified := by
  intro h
  have hg := certified_implies_all_gates g h
  rw [hg.2.2.2.2.2.2] at hl
  contradiction

/-- Missing kernel acceptance can never reach `kernelCertified`. -/
theorem missing_kernel_never_certified (g : TransferGates)
    (hk : g.kernelAccepted = false) : certify g ≠ EvidenceTier.kernelCertified := by
  intro h
  have hg := certified_implies_all_gates g h
  rw [hg.2.1] at hk
  contradiction

/-- A `sorry` can never reach `kernelCertified`. -/
theorem sorry_never_certified (g : TransferGates)
    (hs : g.zeroSorry = false) : certify g ≠ EvidenceTier.kernelCertified := by
  intro h
  have hg := certified_implies_all_gates g h
  rw [hg.2.2.2.1] at hs
  contradiction

/-- A custom axiom can never reach `kernelCertified`. -/
theorem custom_axiom_never_certified (g : TransferGates)
    (ha : g.zeroCustomAxiom = false) : certify g ≠ EvidenceTier.kernelCertified := by
  intro h
  have hg := certified_implies_all_gates g h
  rw [hg.2.2.2.2.1] at ha
  contradiction

/-- Missing independent numeric validation blocks certification. -/
theorem nonumeric_never_certified (g : TransferGates)
    (hn : g.independentNumeric = false) : certify g ≠ EvidenceTier.kernelCertified := by
  intro h
  have hg := certified_implies_all_gates g h
  rw [hg.2.2.1] at hn
  contradiction

/-- Missing definitional grounding blocks certification. -/
theorem ungrounded_never_certified (g : TransferGates)
    (hd : g.definitionalGrounding = false) : certify g ≠ EvidenceTier.kernelCertified := by
  intro h
  have hg := certified_implies_all_gates g h
  rw [hg.1] at hd
  contradiction

/-- Any quote-token pipeline is explicitly downgraded to `quoteHeuristic`. -/
theorem certify_eq_quoteHeuristic_of_usesQuote (g : TransferGates)
    (hq : g.usesQuoteToken = true) :
    certify g = EvidenceTier.quoteHeuristic := by
  unfold certify
  simp [hq]

/-- Any lookup-token pipeline is explicitly downgraded to `quoteHeuristic`. -/
theorem certify_eq_quoteHeuristic_of_usesLookup (g : TransferGates)
    (hl : g.usesLookupToken = true) :
    certify g = EvidenceTier.quoteHeuristic := by
  unfold certify
  simp [hl]

/-- Concrete clean witness: all gates pass, no quote/lookup tokens. -/
theorem witness_clean_certified :
    certify ⟨true, true, true, true, true, false, false⟩ =
      EvidenceTier.kernelCertified := by
  decide

/-- Concrete quote-token witness: downgraded. -/
theorem witness_quote_downgraded :
    certify ⟨true, true, true, true, true, true, false⟩ =
      EvidenceTier.quoteHeuristic := by
  decide

/-- Concrete lookup-token witness: downgraded, even with kernel acceptance. -/
theorem witness_lookup_downgraded :
    certify ⟨true, true, true, true, true, false, true⟩ =
      EvidenceTier.quoteHeuristic := by
  decide

/-- Concrete incomplete witness: missing kernel acceptance -> formal conjecture. -/
theorem witness_missing_kernel_formal :
    certify ⟨true, false, true, true, true, false, false⟩ =
      EvidenceTier.formalConjecture := by
  decide

-- ============================================================================
-- Part 2: Finite-Prefix Heuristic Blindness
-- ============================================================================

/-- Finite observation prefix of a Boolean trace up to horizon `N`. -/
def prefixObs (N : Nat) (trace : Nat → Bool) : List Bool :=
  (List.range N).map trace

/-- Two traces agreeing on `t < N` produce identical finite prefixes. -/
theorem prefixObs_eq_of_symm (N : Nat) (f g : Nat → Bool)
    (h : ∀ t, t < N → g t = f t) : prefixObs N f = prefixObs N g := by
  unfold prefixObs
  apply List.map_congr_left
  intro t ht
  exact (h t (List.mem_range.mp ht)).symm

/-- Symmetric form of prefix agreement. -/
theorem prefixObs_eq_of_agree (N : Nat) (f g : Nat → Bool)
    (h : ∀ t, t < N → f t = g t) : prefixObs N f = prefixObs N g :=
  prefixObs_eq_of_symm N f g (fun t ht => (h t ht).symm)

/-- Decoy trace agreeing with `f` for all `t < N` and inverting `f N` at `N`. -/
def prefixDecoy (N : Nat) (f : Nat → Bool) (t : Nat) : Bool :=
  if t < N then f t else !(f N)

/-- The decoy agrees with `f` on the entire finite prefix `t < N`. -/
theorem prefixDecoy_agrees (N : Nat) (f : Nat → Bool) :
    ∀ t, t < N → prefixDecoy N f t = f t := by
  intro t ht
  simp [prefixDecoy, ht]

/-- The decoy diverges from `f` exactly at `t = N`. -/
theorem prefixDecoy_diverges (N : Nat) (f : Nat → Bool) :
    prefixDecoy N f N ≠ f N := by
  simp [prefixDecoy]

/-- Finite-Prefix Heuristic Blindness Theorem:
    any heuristic `decideHeuristic` that only inspects the finite prefix
    `prefixObs N` assigns the same tier to `f` and to its divergent decoy. -/
theorem finite_prefix_heuristic_blind (N : Nat) (f : Nat → Bool)
    (decideHeuristic : List Bool → EvidenceTier) :
    decideHeuristic (prefixObs N f) = decideHeuristic (prefixObs N (prefixDecoy N f)) ∧
      prefixDecoy N f N ≠ f N := by
  constructor
  · rw [prefixObs_eq_of_symm N f (prefixDecoy N f) (prefixDecoy_agrees N f)]
  · exact prefixDecoy_diverges N f

-- ============================================================================
-- Part 3: Heretic / Orthodox Payoff Model (Inquiry 23 Arithmetic Witnesses)
-- ============================================================================

/-- Scaled orthodox fitness: base payoff `a`, policing cost `C` per heretic
    neighbor `h`, enforcement level `r` (0 = full tolerance, 100 = zero tolerance). -/
def orthodoxFit (a C r h : Int) : Int :=
  a - C * r * h

/-- Scaled heretic fitness: base payoff `b`, punishment `P` per orthodox
    neighbor `k`, enforcement level `r`. -/
def hereticFit (b P r k : Int) : Int :=
  b - P * r * k

/-- Boolean predicate: heretic strategy strictly out-fits orthodox strategy. -/
def hereticWins (a b C P r k h : Int) : Bool :=
  decide (orthodoxFit a C r h < hereticFit b P r k)

/-- Unfolded Boolean characterization of `hereticWins`. -/
theorem hereticWins_iff_lt (a b C P r k h : Int) :
    hereticWins a b C P r k h = true ↔
      orthodoxFit a C r h < hereticFit b P r k := by
  unfold hereticWins
  simp

/-- Linearized win criterion: heretic wins iff enforcement times the net
    neighbor differential is smaller than the payoff advantage `b - a`. -/
theorem hereticWins_iff_linear (a b C P r k h : Int) :
    hereticWins a b C P r k h = true ↔
      r * (P * k - C * h) < b - a := by
  rw [hereticWins_iff_lt]
  unfold orthodoxFit hereticFit
  have hP : P * r * k = r * (P * k) := by
    rw [Int.mul_comm P r, Int.mul_assoc]
  have hC : C * r * h = r * (C * h) := by
    rw [Int.mul_comm C r, Int.mul_assoc]
  rw [hP, hC, Int.mul_sub]
  omega

/-- Tolerance monotonicity: if a heretic already wins at enforcement `r₁`,
    decreasing enforcement to `r₂ ≤ r₁` (increasing tolerance) preserves the
    win whenever punishment per neighbor is at least policing cost. -/
theorem hereticWins_monotone_tolerance {a b C P r₁ r₂ k h : Int}
    (hr : r₂ ≤ r₁) (hX : 0 ≤ P * k - C * h)
    (hwin : hereticWins a b C P r₁ k h = true) :
    hereticWins a b C P r₂ k h = true := by
  rw [hereticWins_iff_linear] at hwin ⊢
  have hmul : r₂ * (P * k - C * h) ≤ r₁ * (P * k - C * h) :=
    Int.mul_le_mul_of_nonneg_right hr hX
  omega

/-- At full tolerance (`r = 0`) a strictly better innovation (`a < b`) always
    wins locally regardless of punishment, policing cost, or neighbor counts. -/
theorem heretic_wins_full_tolerance {a b C P k h : Int} (hba : a < b) :
    hereticWins a b C P 0 k h = true := by
  rw [hereticWins_iff_lt]
  simp [orthodoxFit, hereticFit, hba]

/-- Sufficient saturation condition: if enforcement times the net neighbor
    differential already covers `b - a`, the heretic loses. -/
theorem heretic_loses_if_enforcement_saturates {a b C P r k h : Int}
    (hge : b - a ≤ r * (P * k - C * h)) :
    ¬ (hereticWins a b C P r k h = true) := by
  intro hwin
  rw [hereticWins_iff_linear] at hwin
  omega

-- Concrete Inquiry 23 witnesses (scaled by 1000; r = 100 * (1 - tolerance)).
-- Phase 1 payoffs A=1.0, B=0.8; Phase 2 payoffs A=1.0, B=4.0; P=2.5, C=0.1
-- => a=1000, b₁=800, b₂=4000, C=1, P=25; k=8 orthodox neighbors, h=1 heretic.

/-- Phase 1, Inquisition (tol=0, r=100): heretic loses. -/
theorem inquiry23_phase1_tol0_heretic_loses :
    hereticWins 1000 800 1 25 100 8 1 = false := by
  decide

/-- Phase 1, full tolerance (r=0): even then B=0.8 < A=1.0. -/
theorem inquiry23_phase1_full_tolerance_heretic_loses :
    hereticWins 1000 800 1 25 0 8 1 = false := by
  decide

/-- Phase 2, Inquisition (tol=0, r=100): innovative heretic loses. -/
theorem inquiry23_phase2_tol0_heretic_loses :
    hereticWins 1000 4000 1 25 100 8 1 = false := by
  decide

/-- Phase 2, Liberalism (tol=0.15, r=85): innovative heretic still loses. -/
theorem inquiry23_phase2_tol15_heretic_loses :
    hereticWins 1000 4000 1 25 85 8 1 = false := by
  decide

/-- Phase 2, Permissive (tol=0.5, r=50): innovative heretic still loses. -/
theorem inquiry23_phase2_tol50_heretic_loses :
    hereticWins 1000 4000 1 25 50 8 1 = false := by
  decide

/-- Phase 2, full tolerance (r=0): innovative heretic wins. -/
theorem inquiry23_phase2_full_tolerance_heretic_wins :
    hereticWins 1000 4000 1 25 0 8 1 = true := by
  decide

/-- Exact Phase-2 threshold at 8 orthodox neighbors and h=1:
    heretic wins iff `r * 199 < 3000`, i.e. only for `r ≤ 15`
    (tolerance strictly above 84 %). -/
theorem inquiry23_phase2_threshold_iff (r : Int) :
    hereticWins 1000 4000 1 25 r 8 1 = true ↔ r * 199 < 3000 := by
  rw [hereticWins_iff_linear]
  change r * 199 < 3000 ↔ r * 199 < 3000
  exact Iff.rfl

/-- Boundary witness: r=15 (tol=0.85) still wins. -/
theorem inquiry23_threshold_15_wins :
    hereticWins 1000 4000 1 25 15 8 1 = true := by
  decide

/-- Boundary witness: r=16 (tol=0.84) already loses. -/
theorem inquiry23_threshold_16_loses :
    hereticWins 1000 4000 1 25 16 8 1 = false := by
  decide

#print axioms certified_implies_all_gates
#print axioms quote_token_never_kernel_certified
#print axioms lookup_token_never_kernel_certified
#print axioms missing_kernel_never_certified
#print axioms sorry_never_certified
#print axioms custom_axiom_never_certified
#print axioms nonumeric_never_certified
#print axioms ungrounded_never_certified
#print axioms certify_eq_quoteHeuristic_of_usesQuote
#print axioms certify_eq_quoteHeuristic_of_usesLookup
#print axioms witness_clean_certified
#print axioms witness_quote_downgraded
#print axioms witness_lookup_downgraded
#print axioms witness_missing_kernel_formal
#print axioms prefixObs_eq_of_symm
#print axioms prefixObs_eq_of_agree
#print axioms prefixDecoy_agrees
#print axioms prefixDecoy_diverges
#print axioms finite_prefix_heuristic_blind
#print axioms hereticWins_iff_lt
#print axioms hereticWins_iff_linear
#print axioms hereticWins_monotone_tolerance
#print axioms heretic_wins_full_tolerance
#print axioms heretic_loses_if_enforcement_saturates
#print axioms inquiry23_phase1_tol0_heretic_loses
#print axioms inquiry23_phase1_full_tolerance_heretic_loses
#print axioms inquiry23_phase2_tol0_heretic_loses
#print axioms inquiry23_phase2_tol15_heretic_loses
#print axioms inquiry23_phase2_tol50_heretic_loses
#print axioms inquiry23_phase2_full_tolerance_heretic_wins
#print axioms inquiry23_phase2_threshold_iff
#print axioms inquiry23_threshold_15_wins
#print axioms inquiry23_threshold_16_loses

end Zeta23.Weil.TransferDisciplineVerified
