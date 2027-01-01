# EXP 092 — Kreatives GTW-Netzwerk-Transfer-Experiment (Wortnetz ↔ uni_286-Anker ↔ neuestes SymPy↔Zitat-Transfer-JSON)

**Date:** December 21, 2026  
**Epistemic Status:** Preregistered (`sha256=46e57da542dc3e466ba0cd4bff9225512a3c2818d4ecb5dddd6e56ce33bad325`), Raw-First Persisted, kreatives Explorations-/Zuordnungsexperiment, `quoteHeuristic` only (kein `kernelCertified`, kein zirkulärer Beweis, kein RH-/GRH-/Millennium-Beweis, kein QPU-/Quantenanspruch)  
**Frozen Prereg:** [`pt_gtw_network_transfer_092_prereg.json`](../pt_gtw_network_transfer_092_prereg.json)

---

## 1. Was hier bewiesen wird — und was ausdrücklich NICHT

Dieses Ledger dokumentiert ein **kreatives, deterministisches Netzwerk-Transfer-Experiment** auf dem Gödel–Turing–Wittgenstein-(GTW)-Wort-/Konstrukt-Netzwerk (`uni_267_lexicon.json`), dem semantischen Konzeptnetz-Anker-Mapping (`uni_286_total_semantic_conceptnet.json`) und dem **neuesten geupgradeten SymPy-Formeln↔philosophische-Zitate-Transfer-JSON** (2241 Einträge, `qnn-backup/uni_272_clarified_lexicon_poly.json`).

| Seite | Was sie ist | Evidenzstufe | Was sie nicht ist |
|:---|:---|:---|:---|
| **Formale Seite** | Unveränderter Lean-4-Zeta23-Korpus: 340 Dateien, 4876 Theoreme, 298 assumed Props, 0 `sorry`, 0 Axiome; 18 ausgewählte Beweis-Knoten `S01`–`S18` (Hilfslemmas, Assembly-/Zertifikatskette, Teilbeweise **A–E** zur kritischen Linie) | `kernelCertified` nur für die formalen Lean-Statements | **Kein Beweis der vollen Riemann-Hypothese, GRH oder von Millennium-Problemen**; die Zeta23-Theoreme sind Teilbeweise der kritischen Linie |
| **Netzwerk-/Transfer-Seite** | Deterministische Auflösung der 31 Zeta23-Atome über 17 `uni_286`-Anker in das neue 2241-Transfer-JSON (direkt / Formelgleichheit / 1-Hop-Graphnachbar), Union-Ableitungsbaum samt symbolischer und numerischer Formelidentitäten, kreative 1:1-Zuordnung von 18 Knoten zu 18 verschiedenen Transfer-Schlüsseln | **`quoteHeuristic` — niemals `kernelCertified`** | Keine Semantik-, Wahrheits-, Beweis- oder physikalische Kausalitätsbehauptung; kein zirkulärer Beweis |
| **Upgrade-Kontrolle** | Vergleich altes 2081-Einträge-JSON (`group3_p2_5_machine`) gegen neuestes 2241-Einträge-JSON (`qnn-backup`): +160 neue Einträge, 8964/8964 Perspektivensätze exakt in den vier Rohkorpora | rein methodische Provenienz-/Upgrade-Kontrolle | Keine Gleichsetzung von GTW-Formeln/Signalen mit Quantenschaltkreisen oder QPU-Hardware |

**Ausdrücklich kein zirkulärer Beweis und kein Quantenanspruch:** Es wird weder versucht noch behauptet, RH/GRH/Millennium-Probleme aus philosophischen Zitaten herzuleiten. Das Experiment prüft eine deterministische, reproduzierbare **kreative Netzwerk-Transfer-Heuristik**; die formale Gültigkeit bleibt allein im Lean-4-Korpus. Die symbolische/numerische Kantenprüfung prüft die GTW-Formelregeln (`PRODUCT`, `MERGE`, `CONTRAST`), keine Quantenphysik.

---

## 2. Prereg, Rohdaten und Ergebnis (5/5 Arme bestätigt)

- **Prereg:** [`pt_gtw_network_transfer_092_prereg.json`](../pt_gtw_network_transfer_092_prereg.json), Freeze `sha256=46e57da542dc3e466ba0cd4bff9225512a3c2818d4ecb5dddd6e56ce33bad325` ([`.sha256`](../pt_gtw_network_transfer_092_prereg.sha256)).
- **Messskript (entscheidet nichts):** [`pt_gtw_network_transfer_092.py`](../pt_gtw_network_transfer_092.py) → [`pt_gtw_network_transfer_092_raw.json`](../pt_gtw_network_transfer_092_raw.json).
- **Evaluator (liest Schwellen nur aus dem Prereg; fehlende Messung → `UNMEASURED`):** [`pt_gtw_network_transfer_092_evaluate.py`](../pt_gtw_network_transfer_092_evaluate.py) → [`pt_gtw_network_transfer_092_results.json`](../pt_gtw_network_transfer_092_results.json).
- **Ergebnis:** **`5/5 CONFIRMED`, `0 REFUTED`, `0 UNMEASURED`**.

| Arm | Verdict | Gemessene Werte (Schwellen) |
|:---|:---|:---|
| **A — Quellen-/Netzwerkintegrität** | `H_092_SOURCE_NETWORK_INTEGRITY_CONFIRMED` | 4/4 Rohkorpora vorhanden und SHA-256-exakt, 4/4 gepinnte Quellen exakt; `uni_267`: **2116** Einträge, **2110** eindeutige Namen, **2087** kanonische Kanten, **2091** Kantenvorkommen, **3** Duplikatnamen (`CPT_CFCD20`×5, `GEOMETRY`×2, `INFORMATION`×2), **1** gerichteter Zyklus (`CPT_9EAB4E↔CPT_CFCD20`, 2 Zykluskanten), **1** fehlende Referenz (`CPT_A494DF`); Replay unter umgekehrter Reihenfolge **identisch** (0 Mismatches). |
| **B — Netzwerk-Ableitungsreichweite** | `H_092_NETWORK_DERIVATION_REACHABILITY_CONFIRMED` | **31/31** Atome exakt in `uni_286` (0 Misses), **31/31** Atom-Anker-Formelgleichheiten mit `uni_267`, **17** Anker, **17/17** im neuen Transfer-JSON auflösbar (**14** direkt, **1** Formel `SIMPLICITY→CPT_2EBEC7`, **2** 1-Hop `FLOW→CPT_6A7245`, `ONE→CPT_9C8A34`); Union-Baum: **101** kanonische Knoten (+1 Platzhalter `CPT_A494DF` = **102**), **178** gerichtete Kanten, **13** Blätter (**12** auflösbar, **1** fehlend `CPT_A494DF`), **2** Zykluskanten, **1** Kante zu fehlendem Kind; **88/88** vollständige Eltern-Formelidentitäten symbolisch (`diff==0`, deckt **176** Kanten) und numerisch (0 Fehler), **2** Kanten wegen fehlendem Kind übersprungen; **18/18** zugeordnete Schlüssel formelgleich zu `uni_267`. |
| **C — Kreative 1:1-Netzwerkzuordnung** | `H_092_CREATIVE_NETWORK_TRANSFER_ASSIGNMENT_CONFIRMED` | **18/18** Knoten auf **18/18** paarweise verschiedene Transfer-Schlüssel (Wiederverwendung 1), mittlere Atomabdeckung **`0.2958994709`** (`≥ 0.29`), minimale **`1/6 = 0.1666667`** (`≥ 0.16`); Distanzen **6** direkt/Formel, **12** 1-Hop; uniforme Kandidaten-Null **`0.2208451631`** (`≤ 0.23`), Max **`0.3761904762`** (`≤ 0.38`), Gap **`0.0750543078`** (`≥ 0.07`); ehrlich: **10** verschiedene `best_match`-Sätze, **37** eindeutige Perspektivensätze (72 Paare, je Philosoph 18), nur **2** vertretene `best_philosopher` (Spinoza 9 / Plato 9), **9** verschiedene Top-1-Schlüssel (Kollisionen, u. a. `CPT_6A7245` 7×), Top-1 erhalten **8/18**, Dist0-only-Baseline nur **11/18**; **18/18** `quoteHeuristic`, **0** `kernelCertified`. |
| **D — Transfer-Upgrade- & Provenienzkontrolle** | `H_092_TRANSFER_UPGRADE_PROVENANCE_CONFIRMED` | Neu: **2241** Einträge / **8964** Perspektivenpaare / **2743** eindeutige Sätze (Ratio `1.2240/Entry`), 2241/2241 mit allen 4 Philosophen, **8964/8964** Perspektivensätze exakt im jeweiligen Rohkorpus (0 Mismatches). Alt: **2081** / **8324** / **243** (Ratio `0.1168/Entry`). Upgrade: **+160** neue Einträge (`SCIMIND 85`, `LEGACY 54`, `DREAM 12`, `CPT 9`), **0** old-only, **2081** Overlap, **933** geänderte Overlap-Einträge (**933** `perspectives`, **927** `best_match`, **0** Formel/Score/Philosoph). **14/14** direkte Anker alt=neu identisch. Ehrliche `best_match`-Diagnose: **1765/2241** exakt im Rohkorpus, **246** nur Case-Abweichung, **230** synthetische/nicht-rohe Sätze. |
| **E — Epistemic Discipline & Lean-Provenienz** | `H_092_EPISTEMIC_DISCIPLINE_LEAN_PROVENANCE_CONFIRMED` | **18/18** Lean-Deklarationen und Statement-Probes vorhanden; Korpus unverändert **340** Dateien, **4876** Theoreme, **298** assumed Props, **0** `sorry`, **0** Axiome; **0** `kernelCertified`-Zitatbehauptungen, **18/18** `quoteHeuristic`, **0** zirkuläre Beweisbehauptungen, **0** reale Quanten-/QPU-Behauptungen. |

---

## 3. Die kreative 18-Knoten-Netzwerkzuordnung (deterministisch)

Jede Zuordnung entsteht aus: Atom → `uni_286`-Anker → erreichbarer Transfer-Schlüssel (direkt / exakte Formelgleichheit / 1-Hop-Nachbar im kanonischen `uni_267`-Graphen). Gierige 1:1-Rangfolge: `(-Atomabdeckung, -best_score, min_dist, -Σ Resonanz r, Schlüssel, Knotenindex)`. Alle 18 Schlüssel sind paarweise verschieden und formelgleich zu `uni_267`.

| Knoten | Transfer-Schlüssel | Abdeckung | Dist | `best_score` | `best_phil` | `best_match`-Zitat (gekürzt) |
|:---|:---|:---:|:---:|:---:|:---|:---|
| `S01_chebyshev` | `CPT_83B9A8` | 1/4 (0.250) | 1 | 0.9365 | Spinoza | „If we further conceive a third kind of individuals composed of individuals of this second…“ |
| `S02_explicit_formula` | `CPT_85297F` | 1/5 (0.200) | 0 | 0.9473 | Plato | „Though incapable of induction or generalization in the modern sense, they caught an…“ |
| `S03_rvm` | `CPT_52A9D5` | 2/5 (0.400) | 0 | 0.9275 | Spinoza | „For will, like the rest, stands in need of a cause, by which it is conditioned to exist and…“ |
| `S04_mv` | `CPT_FCB40C` | 1/5 (0.200) | 1 | 0.9372 | Plato | „Though incapable of induction or generalization in the modern sense, they caught an…“ |
| `S05_trivial_chain` | `CPT_24C3D6` | 1/3 (0.333) | 1 | 0.9250 | Plato | „But now a third kind is required, which I shall call the receptacle or nurse of…“ |
| `S06_lemmaR` | `CPT_6BB5FE` | 1/3 (0.333) | 0 | 0.9301 | Plato | „Though incapable of induction or generalization in the modern sense, they caught an…“ |
| `S07_master_assembly` | `CPT_F064C9` | 1/6 (0.167) | 1 | 0.9074 | Spinoza | „The knowledge of an effect depends on and involves the knowledge of a cause.“ |
| `S08_traces` | `CPT_7DF3A8` | 1/5 (0.200) | 1 | 0.9203 | Plato | „But now a third kind is required, which I shall call the receptacle or nurse of…“ |
| `S09_certificate` | `CPT_3A505C` | 1/5 (0.200) | 0 | 0.9152 | Spinoza | „The knowledge of an effect depends on and involves the knowledge of a cause.“ |
| `S10_seam_mult2` | `CPT_2201CC` | 1/3 (0.333) | 1 | 0.1901 | Spinoza | „By body I mean a mode which expresses in a certain determinate manner the essence of God…“ |
| `S11_seam_mult3` | `CPT_7C5F02` | 1/6 (0.167) | 1 | 0.9053 | Spinoza | „Proof.—If the human body has once been affected by two bodies at once, whenever…“ |
| `S12_kfun` | `CPT_F9FE9C` | 2/5 (0.400) | 1 | 0.6895 | Plato | „But when he goes on to speak of the Essence which is compounded out of both, the track…“ |
| `S13_Gfun` | `CPT_9A101B` | 1/6 (0.167) | 0 | 0.9436 | Plato | „Though incapable of induction or generalization in the modern sense, they caught an…“ |
| `S14_thmA` | `CPT_1604E3` | 3/7 (0.429) | 1 | 0.7928 | Spinoza | „For will, like the rest, stands in need of a cause, by which it is conditioned to exist and…“ |
| `S15_thmB_mult` | `CPT_639FD6` | 1/3 (0.333) | 1 | 0.6861 | Spinoza | „Again, we dream that we are concealing something, and we seem to act from the same decision…“ |
| `S16_thmC_mult` | `CPT_6A7245` | 1/2 (0.500) | 1 | 0.9361 | Spinoza | „If we further conceive a third kind of individuals composed of individuals of this second…“ |
| `S17_thmD` | `CPT_440637` | 2/7 (0.286) | 0 | 0.8663 | Plato | „Between fire and earth, the two extremes, he remarks that there are introduced, not one…“ |
| `S18_thmE` | `CPT_7C31A5` | 3/7 (0.429) | 1 | 0.6901 | Plato | „But when he goes on to speak of the Essence which is compounded out of both, the track…“ |

---

## 4. Ehrliche Grenzen und Diagnosen

- **Reine Heuristik:** Die Zuordnung maximiert Atomabdeckung + `best_score` + Graphnähe im GTW-Netzwerk. Sie misst weder mathematische Wahrheit noch philosophische Intention noch Beweisführung; alle 18 Einträge tragen ausschließlich `quoteHeuristic`, `kernel_certified=False`.
- **Moderate Abdeckung & Diversität:** Mittlere Abdeckung `0.2959` (Minimum `1/6`), Gap zur uniformen Kandidaten-Null `0.0751` (Null `0.2208`, Max `0.3762`). Nur **10** verschiedene `best_match`-Sätze und **37** eindeutige Perspektivensätze (von 72 Paaren); `best_philosopher` nur Spinoza (9) und Plato (9), **0** Leibniz/Wittgenstein. `S10_seam_mult2` hat mit `CPT_2201CC` zwar 1/3-Abdeckung, aber nur `best_score=0.1901`.
- **Top-1-Kollisionen:** Einzelknoten-Top-1 liefert nur **9** verschiedene Schlüssel (`CPT_6A7245` 7×, `CPT_83B9A8` 3×, `CPT_FCB40C` 2×); die gierige 1:1-Zuordnung erhält Top-1 nur bei **8/18**. Die Dist0-only-Baseline (ohne 1-Hop-Netzwerkknoten) ordnet nur **11/18** Knoten zu und zeigt, dass die Netzwerk-Kante für volle Abdeckung nötig ist.
- **Strukturelle Defekte des GTW-Graphen (nicht geglättet):** `uni_267` enthält genau einen Zyklus `CPT_9EAB4E↔CPT_CFCD20` (2 Kanten, in 6 Ankerbäumen sichtbar), drei Duplikatnamen (`CPT_CFCD20`×5 mit unterschiedlichen `desc`-Kanten, `GEOMETRY`×2, `INFORMATION`×2) und einen fehlenden referenzierten Knoten `CPT_A494DF` (aus `CPT_FEDA0E: MERGE(CPT_920744,CPT_A494DF)`). Deshalb bleiben **1 von 13** Baum-Blättern (`CPT_A494DF`) unaufgelöst, **2 von 178** Kanten unverifiziert und **1** Elternknoten (`CPT_FEDA0E`) unvollständig; alle **176** übrigen Kanten (88 vollständige Eltern) sind symbolisch `diff==0` und an zwei Punkten numerisch verifiziert.
- **Transfer-Upgrade & `best_match`-Provenienz:** Das neue 2241-JSON verbessert Eindeutigkeit dramatisch (2743 vs 243 Sätze; 1.224 vs 0.117 Sätze/Entry) und alle 14 direkten Anker bleiben identisch zu `uni_267`. Dennoch: **476** `best_match`-Texte stehen nicht exakt im jeweiligen Rohkorpus (**246** Case-Varianten, **230** zwei synthetische Sätze), und die neu hinzugekommenen Schlüssel sind fast ausschließlich andere Namensräume (`SCIMIND`, `LEGACY`, `DREAM`, `CPT`), keine neuen Wort-Knoten. Die 8964 Perspektivensätze sind dagegen **8964/8964** exakt.
- **Formale Reichweite:** Alle 18 Lean-Knoten sind unverändert im Korpus (340 Dateien / 4876 Theoreme / 298 assumed Props / 0 `sorry` / 0 Axiome); die bewiesenen Theorem-Seiten (A/B/C/D/E etc.) sind Zeta23-Teilbeweise der kritischen Linie, kein Beweis von RH/GRH/Millennium-Problemen.

---

## 5. Reproduktion & Provenienz

- **Prereg-Freeze:** `sha256sum pt_gtw_network_transfer_092_prereg.json` = `46e57da542dc3e466ba0cd4bff9225512a3c2818d4ecb5dddd6e56ce33bad325`.
- **Offizieller Lauf:** `./venv/bin/python pt_gtw_network_transfer_092.py && ./venv/bin/python pt_gtw_network_transfer_092_evaluate.py` → `5/5 CONFIRMED`, `assignment=18/18 distinct=18`, `mean_cov=0.295899`, `null=0.220845`, `gap=0.075054`, `tree canonical=101 (+1 placeholder)/edges=178/leaves=13 (resolved 12)`, `symbolic=88`, `numeric=88`.
- **Testsuite:** [`tests/test_gtw_network_transfer_092.py`](../tests/test_gtw_network_transfer_092.py) (23 neue Tests); Gesamt-Suite `2286 tests collected`, [`presentation/claims.py`](../presentation/claims.py) `test_count = 2286`.
- **Quell-SHA-256 (gepinnt, extern unter `.../group3_p2_5_machine` bzw. `qnn-backup`):**
  - `leibniz_monadology.txt` `d6b2b505581ca6f3e1c92d428d0dc645bd3590d683365e50455f6bc596a2e01b`
  - `plato_timaeus.txt` `149ad25c3a8a72e9d41457b953cf8fb0f3a88a7b312bf2d90f849ce66755abe4`
  - `spinoza_ethics.txt` `5839e85a9e142c5709ce579a43b5929b2c56d86e82030ac5f279b73e5fd12fe0`
  - `wittgenstein_tractatus.txt` `c732aaf8029096bb08835a8f4fb9aaa88117e40a6e049cd863ea325d8b8b6b6f`
  - `uni_267_lexicon.json` `2102a71d764944124e365abdcd58118a7e6c89588d2aa79fdb1e543f10c00db4`
  - `uni_286_total_semantic_conceptnet.json` `6dc89964ac0afcee41d69c1d43a12ef8e1d75b8e5002ba24b38fbe0605cb0228`
  - `qnn-backup/uni_272_clarified_lexicon_poly.json` (neueste 2241) `3ba74ebb7b458600b45716fca7ed696e90441b39a79c4d6184aba61e4b4a9d74`
  - `group3_p2_5_machine/uni_272_clarified_lexicon_poly.json` (alt 2081) `90b8d05f26917b0fe9da4fca9a7af4216c5a2cd65ed556fb02e842273a17129d`
- **Lean-Knoten-Provenienz:** Alle 18 Deklarationen und Statement-Probes in `pt_gtw_network_transfer_092_raw.json` unter `lean_provenance.nodes` (Datei, Zeile, Deklarations-Excerpt, Datei-SHA-256); 18/18 vorhanden und passend.
