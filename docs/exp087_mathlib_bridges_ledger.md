# EXP 087 — Mathlib-Typklassenbrücken, 298/298-Annahmen-Buchführung & RH-Multiplizität

**Commit:** `068008d` · **Datum:** 2026-12-14  
**Auditor & Guards:** [`tools/exp087_assumption_accounting.py`](../tools/exp087_assumption_accounting.py) · [`tests/test_exp087_typeclass_bridges_and_accounting.py`](../tests/test_exp087_typeclass_bridges_and_accounting.py) · [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)

> [!IMPORTANT]
> **Ziel & Nicht-Anspruch:** EXP 087 beweist nicht RH und verändert keine SHA-256-eingefrorenen EXP-085-`*Verified.lean`-Dateien. Es weist **100 % aller 298 Prop-tragenden Strukturfelder** im gesamten Lean-Korpus auf Datei- und Symbolebene nach, schließt die 39 selbstgebauten Weil-Typklassenfelder an echtes Mathlib an und fügt die fehlenden Fork-Konsumenten für Mathlibs verwaistes `RiemannHypothesis` hinzu.

---

## 1. Lückenlose 298/298-Annahmen-Buchführung

Im Anschluss an [EXP 086](exp086_mathlib_audit.md) prüft `tools/exp087_assumption_accounting.audit()` jede vom Scanner gemeldete `structure` mit `Prop`-Feldern gegen eine vollständige `WITNESS_REGISTRY`:

| Kategorie | Strukturen | `Prop`-Felder | Nachweis |
|---|---:|---:|---|
| `corpus_discharged` | **49** | **259** | Konkrete Konstruktoren / Theoreme in `Zeta23/` (0 offene Beweispflicht) |
| `mathlib_bridged_weil` | **9** | **39** | Gebrückt in 3 neuen `*MathlibBridge.lean`-Modulen (`0 sorry`, `0 axiom`) |
| **Unaccounted (`missing` / `stale` / Fehler)** | **0** | **0** | **`298 / 298` (100 %) nachgewiesen** |

Ausgewählte Entladungs-Beispiele in `corpus_discharged`:
- `Defs.ZeroConfig` (5 Felder) $\to$ `Statement/SeamClosed.lean::zetaZeroConfig` (unbedingt für `riemannZeta`)
- `Defs.TaperProfile` (2 Felder) $\to$ `Defs/Profile.lean::{taperProfile_smoothTransition, taperProfile_stdProfile}`
- `FromPNTPlus/Sobolev.W1` (1 Feld) $\to$ `W1.of_Schwartz`
- `Hypotheses.GammaFacts` (2 Felder) $\to$ `GammaFacts/Complete.lean::gammaFacts`
- `MV/Spacing.Adm` (2 Felder) $\to$ `MV/Duality.lean::norm_form_le`
- `PrimeSideA/Basic.{LocalHyps, LocalHypsCore, LocalHypsCoreW}` (81 Felder) $\to$ `PrimeSideA/Bridge.lean::localHyps_concrete`

---

## 2. Drei neue Mathlib-Brückenmodule (ohne Bruch des EXP-085-Freeze)

Um die SHA-256-Prüfsummen in `tests/test_pt_lean_audit_085.py` unberührt zu lassen, wurden die 9 Strukturen (`39` Felder) der eigenständigen Weil-Dateien über drei neue Module an Mathlib (`[CommRing]`, `[StarRing]`, `[Monoid]`, `[Group]`, `[StarMul]`, `IsStarProjection`, `unitary`) angeschlossen:

| Bridge-Modul | Überbrückte Strukturen | Zentrale Deklarationen |
|---|---|---|
| [`Kernel7MathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/Kernel7MathlibBridge.lean) | `CommStarRing`, `InvolutiveAlgebra`, `Kernel7Params`, `PermutationCycleTrace`, `CRTTraceSystem` | `commStarRingOfMathlib`, `involutiveAlgebraOfMathlib`, `mathlib_gram_projection`, `kernel7ParamsComplex` (für alle $q \ge 2$ auf `ℂ`), `kernel7_complex_gram_eq_P`, `kernel7_complex_gauss_norm_sq_odd`, `kernel7_complex_trace_eq_det_odd`, `permutationCycleTraceCanonical`, `crtTraceSystemOfProduct` |
| [`MasterKernelMathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/MasterKernelMathlibBridge.lean) | `InvolutiveRing`, `InvolutiveAlgebra`, `MasterOperatorSpectrum` | `involutiveRingOfMathlib`, `involutiveRingEquivInvolutiveAlgebra` (explizites `Equiv`, das die 7-Feld-Identität beider Strukturen beweist), `gram_projection_matches_googol`, `matrix_gram_projection` (auf `Matrix n n ℂ`), `canonical_master_spectrum_rank_two` |
| [`StarProjectionConjMathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/StarProjectionConjMathlibBridge.lean) | `StarMonoid`, `StarGroup` | `starMonoidOfMathlib`, `starGroupOfMathlib`, `isStarProjection_unitary_conj`, `isStarProjection_unitary_conj'`, `unitary_star_eq_inv` |

Alle drei Module enthalten `0 sorry`, `0` eigene Axiome und hängen ausschließlich von `[propext, Classical.choice, Quot.sound]` ab.

---

## 3. Fork-Konsumenten für Mathlibs `RiemannHypothesis` & CI-Schutz

In [`Zeta23/Statement/RHMultiplicity.lean`](../zeta-23-lean-review/Zeta23/Statement/RHMultiplicity.lean) werden vier Korollare bereitgestellt, die `Mathlib.NumberTheory.LSeries.RiemannZeta.RiemannHypothesis` direkt mit `Zeta23.Unconditional` verbinden:

1. `rh_count_collapse`: Unter `RiemannHypothesis` gilt `N0star T₁ T₂ = Ndist T₁ T₂ ∧ N0 T₁ T₂ = Ncount T₁ T₂`.
2. `rh_two_thirds_reduces_to_multiplicity`: Unter `RiemannHypothesis` kollabiert die unbedingte `2/3`-Schranke (`two_thirds_on_critical_line`) zur Multiplizitäts-Konzentrationsschranke `N_d(T, 2T) ≥ (2/3 - ε) N(T, 2T)`.
3. `rh_two_thirds_reduces_to_multiplicity_cumulative`: Kumulative Variante auf `(0, T)`.
4. `rh_simple_count_collapse`: Unter `RiemannHypothesis` gilt `N0simple T₁ T₂ = Nsimple T₁ T₂`.

Zudem erzwingt sowohl `.github/workflows/ci.yml` (`Verify Mathlib RiemannHypothesis has no consumers` im Job `lean-mathlib`) als auch `test_mathlib_riemann_hypothesis_is_orphan`, dass ein künftiges Upstream-Mathlib-Update, das eigene Konsumenten von `RiemannHypothesis` einführt, sofort gemeldet wird. Alle vier neuen EXP-087-Module enden absichtlich nicht auf `*Verified.lean`, sodass `tools/uncovered_modules.py` sie automatisch in CI via `lake build $mods` mitbaut.
