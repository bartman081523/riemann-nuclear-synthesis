# EXP 090 & Transferdisziplin-Ledger: GTW-/Zitat-Audit, geerbte Phänomene und Lean-4-Kernaussagen

**Date:** December 20, 2026  
**Epistemic Status:** Preregistered, Raw-First Persisted, Dual-Kernel Lean 4 Verified (`0 sorry`, `0 axiom`)  
**Frozen Prereg:** [`pt_gtw_transfer_090_prereg.json`](../pt_gtw_transfer_090_prereg.json) (`sha256=8f272e8c814d56f390812837694862f16f76fb4ec2c4c3ef281e77e2f6bfdd87`)

---

## 1. Erkenntnistheoretische Trennung (kein zirkulärer Beweis)

Dieses Ledger hält die **konstruktive, saubere Trennung** zwischen heuristischer Generierung (Gödel–Turing–Wittgenstein-Maschine, philosophische Zitate, Lexika) und formaler Zertifikation (Lean 4 + Mathlib) fest:

| Evidenzstufe | Bedeutung | Darf als Beweis gelten? |
|:---|:---|:---|
| `quoteHeuristic` | Getrieben durch Zitat-/Lookup-Token, endliche Präfixe oder lexikalische Heuristiken | **Nein** |
| `formalConjecture` | Formale Vermutung ohne vollständige Kernel-/Unabhängigkeitsprüfung | **Nein** |
| `kernelCertified` | Definitional gegründet, `0 sorry`, `0` Custom-Axiom, Kernel-akzeptiert, unabhängig numerisch geprüft | **Ja, nur für das formale Statement** |
| `kernelRefuted` | Kernel-Counterexample / Widerlegung | Gilt als Widerlegung des formalen Statements |

**Ausdrücklich kein zirkulärer Beweis:** Es wird weder behauptet noch versucht, die Riemann-Hypothese oder andere Millennium-Probleme aus philosophischen Zitaten oder GTW-Formeln „herzuleiten“. Die GTW-Pipeline bleibt ein **Hypothesengenerator**; formale Brüche zwischen GTW und riemann bleiben bewusst offen. Die bestehende formale Basis (2/3- und 5/6-Zeta-Theoreme, 340-Dateien-Korpus, `0 sorry`/`0 axiom`) bleibt unberührt. „Quantenfähig“ wird ausschließlich für echte Schaltkreise/QPU-Läufe (`uni_q_205..210`, IBMQ `ibm_fez`/`ibm_kingston`) verwendet, nie für SymPy-Symbolik.

---

## 2. Neue Lean-4-Module (Trust-Level-0 + Mathlib)

### 2.1 Import-freies Modul: [`Zeta23/Weil/TransferDisciplineVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/TransferDisciplineVerified.lean)

`lean -t 0` exit `0`, `leanchecker` exit `0`, **0 `sorry`**, **0 `axiom`**, **33 Theoreme**, **6 Defs**. `TransferGates` ist reines Daten-Objekt (`Bool`-Felder, **0 Prop-Felder**), sodass die EXP 087-Annahmenbuchführung (`298/298`) unverändert bleibt.

| Kern-Theorem | Aussage | Axiome |
|:---|:---|:---|
| `certify` / `certified_implies_all_gates` | `kernelCertified` impliziert alle 7 Gates | `[propext]` |
| `quote_token_never_kernel_certified` | Quote-Token → niemals `kernelCertified` | `[propext]` |
| `lookup_token_never_kernel_certified` | Lookup-Token → niemals `kernelCertified` | `[propext]` |
| `missing_kernel_never_certified` | fehlende Kernel-Akzeptanz → kein Zertifikat | `[propext]` |
| `sorry_never_certified` / `custom_axiom_never_certified` | `sorry` oder Custom-Axiom → kein Zertifikat | `[propext]` |
| `nonumeric_never_certified` / `ungrounded_never_certified` | fehlende Zahlprüfung/Definitionstreue → kein Zertifikat | `[propext]` |
| `certify_eq_quoteHeuristic_of_usesQuote` / `...Lookup` | Token → explizit `quoteHeuristic` | `[propext]` |
| `witness_clean_certified`, `witness_quote_downgraded`, `witness_lookup_downgraded`, `witness_missing_kernel_formal` | konkrete Entscheidungszeugen | keine |
| `finite_prefix_heuristic_blind` | jede Präfix-Heuristik kann `f` und `prefixDecoy N f` nicht trennen | `[propext, Quot.sound]` |
| `hereticWins_iff_linear` | `hereticWins ↔ r * (P*k − C*h) < b − a` | `[propext, Classical.choice, Quot.sound]` |
| `hereticWins_monotone_tolerance` | sinkendes `r` (mehr Toleranz) erhält Häretiker-Sieg bei `P*k ≥ C*h` | Standard |
| `heretic_wins_full_tolerance` | bei `r = 0` gewinnt `a < b` lokal | `[propext]` |
| `inquiry23_phase2_threshold_iff` | bei Inquiry-23-Parametern: Sieg `↔ r * 199 < 3000` (d. h. nur `r ≤ 15`) | Standard |
| `inquiry23_phase1_tol0_heretic_loses`, `inquiry23_phase2_tol0/15/50_heretic_loses`, `inquiry23_phase2_full_tolerance_heretic_wins`, `inquiry23_threshold_15_wins`, `inquiry23_threshold_16_loses` | skalierte Inquiry-23-Zeugen | teils keine |

### 2.2 Mathlib-Modul: [`Zeta23/Weil/InheritedPhenomenaVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/InheritedPhenomenaVerified.lean)

`import Mathlib`, **0 `sorry`**, **0 `axiom`**, **15 Theoreme**, **5 Defs**; `lake build` erfolgreich (`8698` Jobs), `lake env lean -t 0` gegen den gepinnten Mathlib-Rev `51e6992efd06126df61a496bebf8f49482a4e129` exit `0`. Alle Theoreme verwenden nur `[propext, Classical.choice, Quot.sound]`.

| Kern-Theorem | Aussage | Quell-Phänomen |
|:---|:---|:---|
| `wick_boltzmann_identity` | `exp(-i·E·(-i·τ)/ħ) = exp(-(τ·E/ħ))` | Wick-Rotation (`uni-229`) |
| `schrodinger_unit_modulus` | `‖exp(-i·E·t)‖ = 1` (in `ħ=1`) | freie Schrödinger-Phase |
| `wick_rotation_to_boost_det` | `c² − (i·sh)² = c² + sh²` | Lorentz-→-Euklid-Vorzeichen |
| `shadow_suppression_force` | `−dV/dφ = λ·(χ − φ)` für `V = (λ/2)(φ−χ)²` | Ego/Schatten-Modell A (`126a`) |
| `shadow_resonance_force` | `−dV/dφ = −λ·sin(φ − χ)` für `V = −λ·cos(φ−χ)` | Modell C |
| `shadow_repression_force` | `−dV/dφ = 2·λ·(φ−χ)·exp(−(φ−χ)²)` für `V = λ·exp(−(φ−χ)²)` | Modell B |
| `shadow_attention_force` | `−dV/dφ = −λ·sin(φ−χ)·exp(−|g|)` (punktweise bei festem `g`) | Modell D |
| `shadow_attention_factor_bounded`, `shadow_attention_factor_at_calm`, `shadow_resonance_force_bounded` | `0 < exp(−|g|) ≤ 1`, `exp(0) = 1`, `|λ·sin| ≤ |λ|` | Aufmerksamkeits-/Kraftgrenzen |
| `shSymbol_le_r`, `shSymbol_symm`, `shSymbol_eq_r_iff`, `shSymbol_max_at_k1`, `sh_unstable_band` | `r − (1−k²)² ≤ r`; Maximum genau bei `k = ±1`; instabil `↔ (k²−1)² < r` | Swift–Hohenberg-Zebramuster (`99`) |

### 2.3 Aktualisierte Korpus-Zählung

Nach Anlage der zwei Module (vorher `338`/`4828`/`317`/`120`):

- `n_files = 340`, `n_imports = 1139`, `n_mathlib_imports = 318`, `n_files_with_mathlib = 121`, `distinct_mathlib_modules = 167`
- `n_local_structs = 89`, `n_assumed_props = 298` (**unverändert**), `n_theorems = 4876`, `n_defs = 787`
- `n_sorries = 0`, `n_axioms = 0`, `ratio_assumed_per_theorem = 0.061116`, `olean_count = 340`
- `tools/exp086_mathlib_contact.py` und `tools/exp087_assumption_accounting.py`: alle 298 Props weiterhin 100 % gebucht (49 korpus-entladen + 9 Weil-gebrickt), keine Beanstandungen.

---

## 3. EXP 090: Preregistrierter GTW-/Zitat- und Phänomen-Audit

Die Schwellen in [`pt_gtw_transfer_090_prereg.json`](../pt_gtw_transfer_090_prereg.json) wurden vor dem offiziellen Lauf fixiert (`sha256 = 8f272e8c814d56f390812837694862f16f76fb4ec2c4c3ef281e77e2f6bfdd87`). Rohdaten: [`pt_gtw_transfer_090_raw.json`](../pt_gtw_transfer_090_raw.json); Auswertung: [`pt_gtw_transfer_090_results.json`](../pt_gtw_transfer_090_results.json). Skripte: [`pt_gtw_transfer_090.py`](../pt_gtw_transfer_090.py), [`pt_gtw_transfer_090_evaluate.py`](../pt_gtw_transfer_090_evaluate.py).

**Ergebnis aller fünf Arme: bestätigt** (`5/5 CONFIRMED`, `0 UNMEASURED`).

| Arm | Verdict | Gemessene Werte |
|:---|:---|:---|
| **A — GTW-Lexikon-Kollaps** | `H_090_GTW_LEXICON_COLLAPSE_CONFIRMED` | **uni_272:** 2081 Einträge, 2081 Formeln, 8324 Perspektivenpaare, nur **243 eindeutige Sätze** (Ratio `0.1168`, Schwelle `≤ 0.20`); Top-Satz (Buchkopf „Title: Ethics …“) `927×` pro Philosoph (`0.4455`); Leibniz/Plato/Spinoza/Wittgenstein: 43/65/65/70 eindeutige Sätze. **uni_277:** 5000 Einträge, nur **31 eindeutige Definitionen** (`≤ 100`), Top-Definition `1853×` (`0.3706`, Schwelle `≥ 0.30`); Philosophen Plato 3261, Spinoza 1182, Wittgenstein 557. **uni_267:** 5 Level, 31 Wort-Einträge (29 eindeutige Namen) + 2085 Konstrukt-Einträge (2081 eindeutige) = 2116 Einträge, 2104 eindeutige Formeln; 10 Nullformel-Einträge; 6 beförderte Wörter, davon **5 Nullformeln** (`DISINFORMATION`, `STUDY_OF_SHAPES`, `CHRONOGEOMETRY`, `HYPERGEOMETRY`, `PARAGRAPH`). |
| **B — Kein Quanten-/Zeta-Kanal in GTW** | `H_090_GTW_HEURISTIC_ONLY_CONFIRMED` | 24 feste GTW-Skripte geprüft (alle mit SHA-256 im Raw): **0** Qiskit-Importzeilen, **0** Quanten-/QPU-Token (`qiskit`, `QuantumCircuit`, `Statevector`, `AerSimulator`, `ibmq`, `IBMQ`, `qpu`), **0** Zeta-/Riemann-Token (`zeta`, `riemann`, `von_mangoldt`, `dirichlet`, `mobius`, `nontrivial zero`). |
| **C — 8D-Dimensionsresonanz ist Layout-Artefakt** | `H_090_8D_LAYOUT_ARTIFACT_CONFIRMED` | `DimensionalResonance.test_dimensions` exakt nachgebaut (400 Seeds, 800 Werte). **iid normal:** 8D gewinnt `84/400 = 0.21` (4D 184, 6D 132; Schwelle `≤ 0.35`). **Permutiertes `linspace(0,1,800)`:** 8D `116/400 = 0.29` (4D 160, 6D 124; `≤ 0.35`). **Zeilen-aligned 8D-Zustandshistorie** der `uni_241`-Dynamik: 8D gewinnt `383/400 = 0.9575` (Schwelle `≥ 0.90`). `uni_241` enthält die festverdrahtete Regel `if has_conservation and best_dim == 8:` → `grade = "A"` (1×), im Log 4D `12.7960`, 6D `3.9284`, 8D `1274.8592`. |
| **D — Gemischter/schwacher Log-Status** | `H_090_INHERITED_STATUS_MIXED_CONFIRMED` | **Inquiry 23** (Notebook `algo-universe.ipynb` Zelle 50, hash `15f31752…`): Innovation Inquisition `0.01`, Liberalism `0.01`, Instability Phase 1 Permissive `0.01`, **`RESULT: FALSIFIED.`** → `3` Logs `FALSIFIED`/`AMBIGUOUS` (Inquiry 23 + `125_ego_genesis` + `161_binding_problem`; Schwelle `≥ 3`). `13_galileo_test` `CORROBORATED` Grade A p=0.0 (Null 0.7385 vs Alt 0.9877) belegt Modellabhängigkeit statt eines universellen Gesetzes. `125_ego_genesis`: `FALSIFIED` Grade B p=0.00181. `161_binding_problem`: `AMBIGUOUS` Grade A p=0.0 (Kohärenz 0.99456 vs 0.99928). `99_swift_hohenberg`: `CORROBORATED` Grade A gegen schwache Drift-Null (Varianz `0.005012` vs `0.283797`). **„Psychomotorik“**: `0` Treffer in 1211 gescannten `.py`/`.log.txt`-Dateien der Experiment-Bäume. **`126a`**: `score = 10` 1× hartkodiert, `-sp.diff(V, phi)` 1×; Kraftgesetze symbolisch korrekt, aber Gewinner D nicht data-derived. |
| **E — Lean-Transferdisziplin** | `H_090_LEAN_TRANSFER_DISCIPLINE_CONFIRMED` | 2 neue `*Verified.lean`-Module, **0 `sorry`**, **0 `axiom`**, 33 Transfer-Theoreme + 15 geerbte Phänomen-Theoreme; Korpus 340 Dateien, 4876 Theoreme, 298 assumed Props (**max** `≤ 298`, unverändert), `0` neue Prop-Felder; `lean -t 0` + `leanchecker` (import-frei) bzw. `lake env lean -t 0` gegen gepinntes Mathlib (Mathlib-Modul) erfolgreich. |

---

## 4. Was die geerbten Phänomene wirklich hergeben (und was nicht)

- **Wick-Rotation:** Der formale Kern ist trivial und sauber — `t = −iτ` macht `exp(−iE t/ħ)` zu `exp(−Eτ/ħ)` (Boltzmann) und `c² − (i·sh)²` zu `c² + sh²`. Die GTW-Skripte (`uni_278`, `uni_270`/`268a`) verwenden „Wick“ jedoch als deterministischen Phasen-/`entropy_drive`-Heurismus, nicht als physikalische analytische Fortsetzung.
- **Jungian Shadow / Selbstbildung:** Die Kraftgesetze der vier Potenziale (Unterdrückung, Verdrängung, Resonanz, Aufmerksamkeit) sind in Lean-4+Mathlib algebraisch verifiziert. `126a` wählt den Gewinner D jedoch per manueller `score = 10`-Zuweisung; die geerbten Logs (`125` FALSIFIED, `161` AMBIGUOUS) stützen keine empirische Psychologie. Der Begriff „Psychomotorik“ kommt in den Quellen nicht vor.
- **Zebramuster (Swift–Hohenberg):** Die lineare Dispersionsstruktur (`shSymbol = r − (1−k²)²`, Maximum bei `k=1`, instabiles Band) ist formal zertifiziert. Der historische Log `99_swift_hohenberg.py` bestätigt nur gegen eine schwache Zufalls-Drift-Null (`u += N(0,0.01); u *= 0.99`), nicht gegen eine abgestimmte Reaktions-Diffusions-Kontrolle.
- **Herekiker/Toleranz (Inquiry 23):** Das 40×40-Gitter mit 300 Generationen, Shift bei `t=100`, Bestrafung `2.5·(1−tol)`, Kosten `0.1·(1−tol)` wurde im Notebook mit `RESULT: FALSIFIED.` (Innovationsrate `0.01`) gespeichert. Der Lean-Beweis `inquiry23_phase2_threshold_iff` zeigt für 8 orthodoxe Nachbarn `h=1` exakt `r·199 < 3000` (nur `r ≤ 15`, Toleranz `> 84 %`), erklärt also diesen Log rein arithmetisch. Das getrennte Modell `13_galileo_test` (100 Agenten, binäre Imitation, Toleranz `0.1` vs `1.0`) liefert `CORROBORATED` — die Aussage ist **modellabhängig**, kein universelles Gesetz.
- **GTW/Zitate → Mathematik:** Die Lexika kollabieren semantisch (243 Sätze für 2084 Einträge, 31 Definitionen für 5000 Einträge, 5/6 beförderte Nullformeln), und die 24 GTW-Skripte enthalten 0 Quanten-/Zeta-Kanäle. GTW bleibt ein heuristischer Ideas-Topf; eine Ansage „Millennium-Probleme aus Zitaten in Quantenfunktionen herleiten“ ist nach den vorliegenden Messungen **nicht** wissenschaftlich haltbar und wird hier ausdrücklich ausgeschlossen.

---

## 5. Verifikation & Reproduktion

- **Prereg-Freeze:** `sha256sum pt_gtw_transfer_090_prereg.json` = `8f272e8c814d56f390812837694862f16f76fb4ec2c4c3ef281e77e2f6bfdd87`.
- **Lean (import-frei):** `cd zeta-23-lean-review && ~/.elan/bin/lean -t 0 Zeta23/Weil/TransferDisciplineVerified.lean` → exit `0`, keine `sorry`-Warnung; `leanchecker Zeta23.Weil.TransferDisciplineVerified` → exit `0`.
- **Lean (Mathlib):** `cd /home/julian/mathlib-pinned && lake env lean -t 0 /run/media/julian/ML4/riemann/zeta-23-lean-review/Zeta23/Weil/InheritedPhenomenaVerified.lean` → exit `0`; `cd zeta-23-lean-review && lake build Zeta23.Weil.TransferDisciplineVerified Zeta23.Weil.InheritedPhenomenaVerified` → `Build completed successfully (8698 jobs)`.
- **Python:** `./venv/bin/python pt_gtw_transfer_090.py && ./venv/bin/python pt_gtw_transfer_090_evaluate.py`; Testsuite [`tests/test_gtw_transfer_discipline_090.py`](../tests/test_gtw_transfer_discipline_090.py) (28 neue Tests) + Gesamt-Suite `2240 tests collected`.
- **Korpus-/Claims-Guards:** [`tests/test_zeta23_corpus_build.py`](../tests/test_zeta23_corpus_build.py) (`340` Module, `0 sorry`), [`tests/test_exp086_mathlib_contact.py`](../tests/test_exp086_mathlib_contact.py) (`340` Dateien, `318` Mathlib-Importe in `121` Dateien, `4876` Theoreme, `298` Props, `0` Axiome/`0` `sorry`), [`presentation/claims.py`](../presentation/claims.py) (`test_count = 2240`).
