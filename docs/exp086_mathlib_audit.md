# EXP 086 — Vollständiger Mathlib-Kontakt- & Zirkularitäts-Audit des Lean-Korpus

**Erstmessung (Snapshot `e93a016`):** 2026-12-13 (328 Dateien) · **Aktueller Korpus-Stand (`e574d90`):** 2026-12-14 (335 Dateien)  
**Mathlib-Pin (CI):** `51e6992efd06` (`leanprover/lean4:v4.33.0-rc2`)  
**Scanner & Guards:** [`tools/exp086_mathlib_contact.py`](../tools/exp086_mathlib_contact.py) · [`tests/test_exp086_mathlib_contact.py`](../tests/test_exp086_mathlib_contact.py)

> [!IMPORTANT]
> **Prereg-Status, offen deklariert:** EXP 086 wurde als **explorative Korpus-Messung ohne eigene Präregistrierung** durchgeführt. Die Orientierungsschwellen (`min_imports ≥ 1`, `ratio ≤ 0.1`) wurden von EXP 085 übernommen; die vorab formulierte Zirkularitätsfrage (`H_086_CHAIN_NOT_CIRCULAR`) wurde als Ja/Nein-Prüfung beantwortet.

---

## 1. Kernbefund: EXP 085 hatte nur eine 7-Datei-Auswahl gemessen

EXP 085 ([`docs/lean_corpus_audit_085_ledger.md`](lean_corpus_audit_085_ledger.md)) untersuchte sieben hartkodierte Standalone-`*Verified.lean`-Module und meldete `0` Mathlib-Importe sowie Ratio `0.336`. Der Verzeichnis-Scan über ganz `Zeta23/**/*.lean` korrigiert dieses Bild fundamental:

| Messgröße | EXP 085 (7 Dateien) | EXP 086 Erst-Scan (`e93a016`) | Aktueller Stand nach EXP 087/SimHyp/088 (`e574d90`) |
|---|---:|---:|---:|
| Untersuchte `.lean`-Dateien | 7 | **328** | **335** |
| Importe gesamt | 0 | — | **1 128** |
| Mathlib-Importe | 0 | **305** (in 114 Dateien) | **309** (in 118 Dateien) |
| Verschiedene Mathlib-Module | 0 | **161** | **161** |
| Theoreme / Lemmata | 149 | **4 746** | **4 788** |
| Definitionen | — | 731 | **765** |
| Lokale Strukturen / angenommene Props | 13 / 50 | — / **298** | 88 / **298** |
| Ratio (`assumed_props / theorems`) | `0.336` | **`0.063`** | **`0.0622`** (`0.0622389…`) |
| `sorry` / `axiom` | `0` / `0` | `2` / **`0`** | `2` / **`0`** |
| `.olean` auf Disk (`zeta23-lake`) | 7 | **328 / 328** | **335 / 335** |

> [!WARNING]
> **Einstufung der Zahlen:**  
> 1. **EXP 085 Arm B (`REFUTED_NO_MATHLIB_CONTACT`) ist überholt.** Der Korpus baut aktiv über Mathlibs `riemannZeta` und berührt 161 Mathlib-Module.  
> 2. **Ratio `0.0622` vs. `0.336` ist kein „weggezauberter“ Annahmeabbau, sondern primär ein Nenner-Effekt** (`4 788` Theoreme statt `149`; die absolute Zahl der Prop-Felder stieg von 50 auf 298). Die vollständige Auflösung aller 298 Felder erfolgte erst durch die Buchführung in [EXP 087](exp087_mathlib_bridges_ledger.md).

Meistgenutzte Mathlib-Module im Korpus (Stand 335 Dateien):

| Mathlib-Modul | Dateien |
|---|---:|
| `Mathlib.Analysis.SpecialFunctions.Integrals.Basic` | 14 |
| `Mathlib.Analysis.Complex.CauchyIntegral` | 12 |
| `Mathlib` | 10 |
| `Mathlib.Analysis.Real.Pi.Bounds` | 7 |
| `Mathlib.Analysis.SpecialFunctions.Log.Basic` | 6 |
| `Mathlib.Analysis.Complex.Basic` | 6 |
| `Mathlib.NumberTheory.LSeries.RiemannZeta` | 5 |
| `Mathlib.Analysis.SpecialFunctions.Gamma.Deligne` | 5 |

---

## 2. Zirkularitätsprüfung: `H_086_CHAIN_NOT_CIRCULAR`

**Prüffrage:** Restatiert `TracesBounds` die kritische Zielschranke $N_0^* \ge (\frac{2}{3} - \varepsilon) N$, oder handelt es sich um eine echte Spur-Schranke?

**Ergebnis:** **Keine Zirkularität (`H_086_CHAIN_NOT_CIRCULAR`).**
- [`PrimeSideTemp.lean`](../zeta-23-lean-review/Zeta23/PrimeSideTemp.lean) definiert `TracesBounds` über `trG`, `trG2` und `Ncnt` ($= N(T,2T)$). Die Bezeichner `N0star`, `N0simple`, `Ndist` und `N0s ` kommen in `PrimeSideTemp.lean` **nicht vor** (als automatischer Regression-Guard in `tests/test_exp086_mathlib_contact.py::test_no_circularity_in_traces` fest verdrahtet).
- Der Konstantenfaktor $2/3$ entsteht nicht in den Primzahl-Spuren, sondern in der Matrixalgebra (`rank_trace_ineq_two` mit erzwungenem Parameter $c = 2$ wegen $4/c = 2 \land 8/c = 4$, kombiniert mit `N0star_lower_explicit` und `frobSq`, Grenzwert $\lim_{\lambda \to 1^-} (2 - 1/\lambda - \lambda/3) = 2/3$).
- **Alle sieben Headline-Theoreme und zehn Eingabebausteine** hängen ausschließlich von Standard-Lean-Axiomen `[propext, Classical.choice, Quot.sound]` ab (kein `sorryAx`, kein eigenes `axiom`).

---

## 3. Verbleibende zwei `sorry`-Stellen & Mathlib-RH-Befund

### 3.1 Die einzigen zwei `sorry` im gesamten 335-Datei-Korpus
| Datei : Zeile | Aussage | Audit-Befund |
|---|---|---|
| [`Zeta23/Weil/MasterKernel.lean:44`](../zeta-23-lean-review/Zeta23/Weil/MasterKernel.lean#L44) | Normschranke `‖W_p v‖ ≤ 1` für `∑ v = 0` | Hypothese `∑ v = 0` unbenutzt; Aussage gilt unformalisiert für das konkrete endliche Modell |
| [`Zeta23/Weil/Metaplectic.lean:107`](../zeta-23-lean-review/Zeta23/Weil/Metaplectic.lean#L107) | Projektor-Norm `‖Π_G‖ ≤ 1` | Hypothese unbenutzt; beide Dateien sind explizite Entwurfsmodule außerhalb der `*Verified.lean`-Kette |

### 3.2 Mathlibs `RiemannHypothesis` & falsifizierte eigene Erwartung (`H_086_RH_DOES_NOT_SATURATE`)
1. **Verwaiste Mathlib-Definition:** Im gepinnten Mathlib (`NumberTheory/LSeries/RiemannZeta.lean`) erscheint `RiemannHypothesis` in ganz `Mathlib/` **genau 1×** (an seiner eigenen Definitionszeile) mit **0 Konsumenten** und **0 Nullstellen-Zählfunktionen** (`Ncount`, `N0star`, `zerosIn`). Abgesichert als Test `test_mathlib_riemann_hypothesis_is_orphan`.
2. **Eigene Hypothese widerlegt (`REFUTED`):** Die Vermutung, dass unter `RiemannHypothesis` die `2/3`-Schranke auf `(1 - ε) N` saturiert, ist falsch: RH erzwingt `N0star = Ndist` (alle Nullstellen auf $\text{Re}(s) = 1/2$), kontrolliert aber nicht die Multiplizität (`Ndist ≤ Ncount`). Dieses negative Resultat wurde anschließend in EXP 087 formal in [`Zeta23/Statement/RHMultiplicity.lean`](../zeta-23-lean-review/Zeta23/Statement/RHMultiplicity.lean) ausgearbeitet.

---

## 4. Verdicts (EXP 086)

| ID | Aussage | Status |
|---|---|---|
| `H_086_MATHLIB_CONTACT_CONFIRMED` | 309 Mathlib-Importe in 118/335 Dateien (urspr. 305 in 114/328), 161 Module | **MEASURED** |
| `H_085_ARM_B_SUPERSEDED` | EXP 085s „0 Mathlib-Kontakt“ war ein Auswahl-Artefakt über 7 Dateien | **MEASURED** |
| `H_086_ASSUMPTION_LOAD_0p0622` | Ratio `0.0622` (`298/4788`, urspr. `0.063`), Nenner-Effekt; Aufschlüsselung in EXP 087 | **MEASURED** |
| `H_086_CHAIN_NOT_CIRCULAR` | `TracesBounds` enthält kein `N0star`/`N0simple`/`Ndist`; `c = 2` erzwungen | **VERIFIED** |
| `H_086_RH_DOES_NOT_SATURATE` | RH saturiert die `2/3`-Schranke nicht (Multiplizität statt Lage) | **REFUTED** |
| `H_086_MATHLIB_RH_ORPHAN` | `Mathlib.RiemannHypothesis` hat 0 Downstream-Konsumenten in Mathlib | **VERIFIED** |
