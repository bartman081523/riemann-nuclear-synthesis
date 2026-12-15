# Lean 4 Formalisierung: Simulationshypothese, Halte-Diagonalisierung & Widerlegung von Faizal et al. (2025)

**Commit:** `0d50b18` · **Datum:** 2026-12-14 · **CI-Run:** `49367410061` (alle 3 Jobs `success`)  
**Lean-Modul:** [`zeta-23-lean-review/Zeta23/Weil/SimulationHypothesisVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/SimulationHypothesisVerified.lean) (419 Zeilen)  
**Test-Suite:** [`tests/test_simulation_hypothesis_verified.py`](../tests/test_simulation_hypothesis_verified.py) (6 Tests, `PASSED`)

> [!IMPORTANT]
> **Epistemische Abgrenzung:** Reine Mathematik in Lean 4 kann und soll **nicht** empirisch entscheiden, ob unsere physische Realität eine Simulation ist. Bewiesen wird hier **unbedingt** — mit **0 Mathlib-Importen**, **0 `sorry`** und **0 eigenen Axiomen** — welche Schlüsse *aus Computability- und Gödel-/Turing-Argumenten* logisch gültig bzw. nachweislich ungültig sind.

---

## 1. Dual-Kernel-Verifikation & Accounting-Invarianz

- **Stand-alone & Clean:** `SimulationHypothesisVerified.lean` besitzt keinerlei `import`-Anweisung und keine `Prop`-Felder in `DetSim`, sodass das 298/298-Annahmen-Accounting aus EXP 087 unverändert bleibt.
- **Zwei Kernel:** Verifiziert sowohl gegen `lean -t 0` als auch über `lean -o` + unabhängigen Replayer `leanchecker` sowie in CI (`lean verified modules (two kernels, import-free)`).
- **12 geprüfte Theoreme:** alle mit `#print axioms` ausschließlich auf Lean-Kern-Basis (ohne `sorryAx`, ohne benutzerdefinierte Axiome).

---

## 2. Formalisierte Architektur in vier Teilen

### Teil 1 — Deterministische diskrete Simulatoren & Rule-30-Zeuge
- `DetSim (S : Type)`: rein datentypische Spezifikation (`init`, `step`, `observe`), mit Zeitevolution `runSimState`, Observablenbahn `runSimObs` und `detSim_deterministic`.
- Konkreter zellulärer Automat `rule30Sim8` (8-Zell-zyklische Wolfram-Regel 30 `l != (c || r)`):
  - `rule30Sim8_trace_0_to_3` beweist per Kernel-Reduktion (`decide`) den exakten Orbit **`[16, 56, 76, 246]`** (`t = 0..3`).
  - Unabhängig gegengeprüft in `test_rule30_python_independent_cross_check`.

### Teil 2 — Homoikonische Schritt-Sprache & internes Halteproblem
- Minimale homoikonische Sprache `Expr` (`atom`, `param`, `quote`, `pair`, `ifAtom0`, `apply`) mit schritt-begrenztem deterministischem Evaluator `Expr.eval : Nat → Expr → Expr → Option Expr`.
- Bewiesene Semantik-Eigenschaften:
  - `eval_mono`: Monotonie in der Schrittzahl (`Fuel`).
  - `eval_det`: Eindeutigkeit der Auswertung (`some v₁` und `some v₂` erzwingen `v₁ = v₂`).
  - `loopCore` / `loopForever` mit `loopCore_never_halts` und `loopForever_never_halts`.
- Cantor/Kleene-Selbstzitat-Diagonalisierer `diagBody D` beweist:
  - **`no_internal_halting_decider`**: `¬ ∃ D : Expr, IsTotalHaltingDeciderFor Expr.eval D` — kein internes Programm kann das Halteproblem von `Expr.eval` total entscheiden.

### Teil 3 — Formale Widerlegung der Implikation von Faizal et al. (2025)
- `IsAlgorithmicEvaluator ev` (Monotonie + Determinismus) und `HasInternalUndecidability ev` (`¬ ∃ D, IsTotalHaltingDeciderFor ev D`).
- `exprEval_is_algorithmic` beweist `IsAlgorithmicEvaluator Expr.eval`.
- **`faizal_deduction_refuted`**:
  ```lean
  theorem faizal_deduction_refuted :
      ¬ (∀ ev : Nat → Expr → Expr → Option Expr,
          IsAlgorithmicEvaluator ev → ¬ HasInternalUndecidability ev)
  ```
  Damit ist maschinengeprüft widerlegt, dass interne Gödel-/Turing-Unentscheidbarkeit eine algorithmische Simulation ausschließt: `Expr.eval` erfüllt beide Prädikate **zugleich**.

### Teil 4 — Empirische Unfalsifizierbarkeit & endliche Unterbestimmtheit
- **`finite_prefix_always_simulable`**: Für jeden endlichen Beobachtungshorizont `N : Nat` und jede beliebige Spur `obs : Nat → Nat` stimmt `finitePrefixSim N obs` auf jedem Schritt `t < N` exakt mit `obs t` überein.
- **`finite_trace_underdetermination`**: Über `decoyTrace N f` existieren zu jedem endlichen Präfix `< N` strikt inkompatible Fortsetzungen bei `t = N`. Kein endliches Beobachtungsfenster legt die zugrundeliegende Ontologie eindeutig fest.

---

## 3. Vollständige Theorem-Inventarliste (12 Theoreme)

`detSim_deterministic`, `rule30Sim8_trace_0_to_3`, `eval_mono`, `eval_det`, `loopCore_never_halts`, `loopForever_never_halts`, `no_internal_halting_decider`, `exprEval_is_algorithmic`, `faizal_deduction_refuted`, `finitePrefixSim_state_eq`, `finite_prefix_always_simulable`, `finite_trace_underdetermination`.
