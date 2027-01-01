# EXP 091 — Deterministische Rückübersetzung der Zeta23-Beweis-Leiter auf philosophische Zitate

**Date:** December 20, 2026  
**Epistemic Status:** Preregistered (`sha256=d69020f080b7c50e45f57a60bc627726f666d2409cd0bd2e6238bf84f10d1c7b`), Raw-First Persisted, `quoteHeuristic` only (kein `kernelCertified`, kein zirkulärer Beweis)  
**Frozen Prereg:** [`pt_gtw_backtranslation_091_prereg.json`](../pt_gtw_backtranslation_091_prereg.json)

---

## 1. Was hier bewiesen wird — und was ausdrücklich NICHT

Dieses Ledger dokumentiert die **deterministische Rückübersetzung** der formalen Zeta23-Beweis-Leiter auf philosophische Zitate aus den vier GTW-Rohkorpora (Leibniz, Plato, Spinoza, Wittgenstein).

| Seite | Was sie ist | Evidenzstufe | Was sie nicht ist |
|:---|:---|:---|:---|
| **Formale Seite** | 18 ausgewählte Lean-4-Knoten der Zeta23-Beweis-Leiter zur kritischen Linie: `S01`–`S13` (Hilfslemmas, explizite Formel, RvM, MV, triviale Kette, Lemma R, Master-Assembly, Traces, Zertifikat, Seams `c=2`/`c=3`, `kfun`/`Gfun`) plus die Teilbeweise **A** (`2/3−ε` distinct), **B_mult** (`2/3−ε` simple), **C_mult** (`5/6−ε` distinct), **D** (`HD 1−ε`, Montgomery–Taylor) und **E** (primitive Dirichlet-L-Funktionen: `5/6−ε` distinct / `2/3−ε` simple) | `kernelCertified` nur für die formalen Lean-Statements (unveränderter Korpus: 340 Dateien, 4876 Theoreme, 298 assumed Props, 0 `sorry`, 0 Axiome) | **Kein Beweis der vollen Riemann-Hypothese oder GRH** — die Zeta23-Theoreme sind Teilbeweise der kritischen Linie |
| **Zitatseite** | Deterministische lexikalische Zuordnung: 31 konzeptionelle Atome (EN/DE-Trigger-Tokens), Atomabdeckung primär, Integer-Atom-IDF/Term-IDF-Tie-Breaks, feste Reihenfolge/Filter/Dedupe, 16-Hex-SHA-256-Quote-IDs | `quoteHeuristic` — **niemals `kernelCertified`** | Keine Semantik-, Wahrheits- oder Beweisbehauptung; keine Aussage über physikalische Kausalität |
| **Kontrolle** | Die vier Rohkorpora sind von den kollabierten GTW-Lexika getrennt: 0 Zitate stammen aus `uni_267`/`uni_272`/`uni_277` | rein methodische Kollapskontrolle | Keine Gleichsetzung von Symbolik mit Quantenschaltkreisen/QPU |

**Ausdrücklich kein zirkulärer Beweis:** Es wird weder versucht noch behauptet, RH oder Millennium-Probleme aus Zitaten „herzuleiten“. Die Rückübersetzung ist eine deterministische, reproduzierbare **lexikalische Rückwärtsprojektion formaler Beweisknoten auf Zitatkandidaten** (`quoteHeuristic`), während die formale Gültigkeit allein im Lean-4-Korpus zertifiziert bleibt. Reale Quantenaussagen bleiben ausschließlich den Schaltkreis-/QPU-Artefakten vorbehalten.

**Ehrliche Offenlegung der Explorationsphase:** Die Schwellen wurden vor dem offiziellen Lauf eingefroren; die vorherige explorative Sondierung (inkl. Prototyp-Kennzahlen) ist im Feld `known_prior_exposure` des Preregs vollständig dokumentiert. Die Prereg-Prosa nennt dort „30 konzeptionelle Atome“; die tatsächlich eingefrorene, unveränderte Atomtabelle im Skript und Raw enthält **31** Atome (Off-by-one im Prosa-Text, keine nachträgliche Regeländerung). Die Tie-Break-Regeln entsprechen exakt dem Prototyp.

---

## 2. Prereg, Rohdaten und Ergebnis (5/5 Arme bestätigt)

- **Prereg:** [`pt_gtw_backtranslation_091_prereg.json`](../pt_gtw_backtranslation_091_prereg.json), Freeze `sha256=d69020f080b7c50e45f57a60bc627726f666d2409cd0bd2e6238bf84f10d1c7b` ([`.sha256`](../pt_gtw_backtranslation_091_prereg.sha256)).
- **Messskript (entscheidet nichts):** [`pt_gtw_backtranslation_091.py`](../pt_gtw_backtranslation_091.py) → [`pt_gtw_backtranslation_091_raw.json`](../pt_gtw_backtranslation_091_raw.json).
- **Evaluator (liest Schwellen nur aus dem Prereg; fehlende Messung → `UNMEASURED`):** [`pt_gtw_backtranslation_091_evaluate.py`](../pt_gtw_backtranslation_091_evaluate.py) → [`pt_gtw_backtranslation_091_results.json`](../pt_gtw_backtranslation_091_results.json).
- **Ergebnis:** **`5/5 CONFIRMED`, `0 REFUTED`, `0 UNMEASURED`**.

| Arm | Verdict | Gemessene Werte (Schwellen) |
|:---|:---|:---|
| **A — Deterministische Extraktion** | `H_091_DETERMINISTIC_EXTRACTION_CONFIRMED` | 4/4 Rohkorpora vorhanden und SHA-256-exakt; **8584** eindeutige Zitate (`Leibniz 197`, `Plato 2040`, `Spinoza 3023`, `Wittgenstein 3324`), **0** doppelte `quote_ids`, 4/4 Philosophen; Replay unter umgekehrter Dateireihenfolge **identisch** (0 Mismatches). |
| **B — Atomabdeckung oberhalb der Null** | `H_091_ATOM_ALIGNMENT_ABOVE_NULL_CONFIRMED` | Eindeutige 1:1-Zuordnung: mittlere Abdeckung **`0.7435185`** (`≥ 0.70`), minimale Knotenabdeckung **`0.5714286`** (`4/7`, `≥ 0.50`); Top-1 mittlere Abdeckung **`0.7718254`** (`≥ 0.70`) bei **12** verschiedenen Top-1-Zitaten (6 Kollisionen, ehrlich berichtet); Zufalls-Null overall **`0.0625542`** (`≤ 0.10`), Maximalwert eines Knotens **`0.1019671`** (`≤ 0.12`), Gap beobachtet minus Null **`0.6809643`** (`≥ 0.50`). |
| **C — Eindeutige 1:1-Zuordnung + Reverse** | `H_091_UNIQUE_ASSIGNMENT_AND_REVERSE_CONFIRMED` | **18/18** Knoten auf **18/18** paarweise verschiedene Zitate (max. Wiederverwendung `1`), Zuordnung replay-identisch (0 Mismatches); Reverse-Walk Top-1 **`14/18 = 0.7777778`** (`≥ 0.70`), **MRR `0.8518519`** (`≥ 0.80`); nicht-Top-1-Fälle: `S07_master_assembly` Rang 2, `S09_certificate` Rang 3, `S14_thmA` Rang 3, `S17_thmD` Rang 6. |
| **D — GTW-Lexikon-Kollapskontrolle** | `H_091_GTW_COLLAPSE_CONTROL_CONFIRMED` | `uni_272`: 2081 Einträge / 8324 Perspektivenpaare / nur **243** eindeutige Sätze (Ratio `0.1167708 ≤ 0.20`); `uni_277`: 5000 Einträge / **31** eindeutige Definitionen (`≤ 100`), Top-Definition `1853×` (`0.3706 ≥ 0.30`); `uni_267`: 31 Wort-Einträge + 2085 Konstrukte, **5** beförderte Nullformel-Wörter (`≥ 1`); **0** Zitate aus GTW-Lexika (100 % aus den 4 gepinnten Rohkorpora). |
| **E — Lean-Provenienz & Disziplin** | `H_091_LEAN_PROVENANCE_DISCIPLINE_CONFIRMED` | **18/18** Lean-Deklarationen vorhanden und **18/18** Statement-Probes passend; Korpus unverändert **340** Dateien, **4876** Theoreme, **298** assumed Props, **0** `sorry`, **0** Axiome; **0** `kernelCertified`-Zitatbehauptungen, **18/18** `quoteHeuristic`-Knoten. |

---

## 3. Die 18 Rückübersetzungs-Knoten (deterministisch zugeordnet)

Alle 18 Zuordnungen sind 1:1 eindeutig (`quote_id`-Hash und Satztext im Raw nachprüfbar). `Top1` markiert, ob die gierige 1:1-Zuordnung auch der Einzelknoten-Top-1 entspricht (12/18); `Rev` ist der Rang des Knotens beim Reverse-Walk aus dem zugeordneten Zitat (14/18 auf Rang 1).

| Knoten | Formale Aussage (Lean) | Zitatquelle | Abdeckung | Top1 | Rev | Zitat (gekürzt) | Evidenz |
|:---|:---|:---|:---:|:-:|:-:|:---|:---|
| `S01_chebyshev` | `Chebyshev.lean:chebyshevMertens` (`ChebyshevMertens`) | Wittgenstein #2222 | 3/4 = 0.750 | — | 1 | „All truth-functions are results of successive applications to elementary propositions of a finite number of truth-operations.“ | `quoteHeuristic` |
| `S02_explicit_formula` | `Final.lean:zetaEF` (`EF_lit`) | Spinoza #328 | 5/5 = 1.000 | ✓ | 1 | „… solely from the necessity of the divine nature … an infinite number of things absolutely follow in an infinite number of ways; and we proved …“ | `quoteHeuristic` |
| `S03_rvm` | `Final.lean:riemannVonMangoldt_zeta` (`RiemannVonMangoldt`) | Spinoza #1606 | 4/5 = 0.800 | ✓ | 1 | „… the will has a wider scope … clear and distinct ideas … by the same faculty … an infinite number of things (one after the other … in succession) …“ | `quoteHeuristic` |
| `S04_mv` | `MV/Final.lean:mv_hilbert` (`MVHilbert`) | Spinoza #829 | 4/5 = 0.800 | ✓ | 1 | „… God's power of thinking is equal to his realized power of action … follows … in the same order and connection …“ | `quoteHeuristic` |
| `S05_trivial_chain` | `Statement.lean:trivial_chain` (`N0star`) | Plato #185 | 5/6 = 0.833 | ✓ | 1 | „Having made a compound of all the three, he proceeded to divide the entire mass into portions related to one another in the ratios of 1, 2, 3, 4, 9, 8, 27 …“ | `quoteHeuristic` |
| `S06_lemmaR` | `ZeroSide/TightMult.lean:lemmaR_tight` (`rtrace`) | Spinoza #3597 | 5/6 = 0.833 | ✓ | 1 | „Again, whatsoever brings about a change in the aforesaid proportion causes the human body to assume another specific character … self-evident …“ | `quoteHeuristic` |
| `S07_master_assembly` | `Weil/MasterAssemblyVerified.lean:cert_eq_penalties` (`penalties`) | Plato #68 | 4/6 = 0.667 | ✓ | 2 | „With Heracleitus, he acknowledges the perpetual flux … he supposes the mystery of the world to be contained in number.“ | `quoteHeuristic` |
| `S08_traces` | `PrimeSideB/Final.lean:thm_traces` (`ThmTracesHyp`) | Plato #1577 | 3/5 = 0.600 | ✓ | 1 | „… they have no name for them, and do not measure them against one another by the help of number … their wanderings, being infinite in number … make up time.“ | `quoteHeuristic` |
| `S09_certificate` | `Assembly/Certificate.lean:count_certificate` (`lower T`) | Spinoza #845 | 3/5 = 0.600 | — | 3 | „The nature of a circle is such that if any number of straight lines intersect within it, the rectangles formed by their segments will be equal to one another; thus, infinite equal rectangles are contained in a circle.“ | `quoteHeuristic` |
| `S10_seam_mult2` | `Assembly/SeamMult.lean:seamA_mult2` (`N0s`) | Plato #1539 | 4/6 = 0.667 | ✓ | 1 | „… Out of the indivisible and unchangeable, and also out of that which is divisible … he compounded a third and intermediate kind of essence … placed accordingly in a mean between the indivisible, and the divisible and material.“ | `quoteHeuristic` |
| `S11_seam_mult3` | `Assembly/SeamMult.lean:seamA_mult3` (`Nd`) | Wittgenstein #3862 | 4/6 = 0.667 | — | 1 | „… the decimal figures as numbers of the separate propositions indicate the logical importance of the propositions …“ | `quoteHeuristic` |
| `S12_kfun` | `FinalMult.lean:Hfun_eq_two_sub_kfun` (`kfun`) | Spinoza #349 | 5/5 = 1.000 | ✓ | 1 | „… from God's supreme power, or infinite nature, an infinite number of things … necessarily flowed forth in an infinite number of ways … from the same necessity …“ | `quoteHeuristic` |
| `S13_Gfun` | `FinalMult.lean:Gfun_ge_near_one` (`Gfun`) | Spinoza #4811 | 4/6 = 0.667 | — | 1 | „Proof.—In proportion as each thing is more perfect, it possesses more of reality (II.“ | `quoteHeuristic` |
| `S14_thmA` | `Final.lean:thmA₀` (`2 / 3`) | Plato #288 | 4/7 = 0.571 | — | 3 | „Next, we must determine what are the four most beautiful figures which are unlike one another and yet sometimes capable of resolution into one another … the unequal-sided has an infinite variety of forms … the half of an equilateral triangle.“ | `quoteHeuristic` |
| `S15_thmB_mult` | `FinalMult.lean:thmB₀_mult` (`2 / 3`) | Wittgenstein #2934 | 4/6 = 0.667 | ✓ | 1 | „Russell said that there were simple relations between different numbers of things (individuals).“ | `quoteHeuristic` |
| `S16_thmC_mult` | `FinalMult.lean:thmC₀_mult` (`5 / 6`) | Plato #769 | 5/6 = 0.833 | ✓ | 1 | „… Plato nowhere says that his proportion is to be limited to prime numbers; … the distinction of prime from other numbers was known to him.“ | `quoteHeuristic` |
| `S17_thmD` | `ThmD/Final.lean:thmD₀` (`HD 1`) | Plato #1514 | 4/7 = 0.571 | — | 6 | „In order then that the world might be solitary, like the perfect animal, the creator made not two worlds or an infinite number of them; but there is and ever will be one only-begotten and created heaven.“ | `quoteHeuristic` |
| `S18_thmE` | `ThmE/Mult.lean:thmE_C₀_mult` (`NdistL`) | Spinoza #996 | 6/7 = 0.857 | ✓ | 1 | „If from a body or individual, compounded of several bodies, certain bodies be separated, and if, at the same time, an equal number of other bodies of the same nature take their place, the individual will preserve its nature as before …“ | `quoteHeuristic` |

---

## 4. Ehrliche Grenzen und Diagnosen

- **Lexikalismus, keine Semantik:** Die Zuordnung maximiert Abdeckung von 31 Wort-Atomen plus IDF-Tie-Breaks. Sie misst **Wort-Co-Occurrence**, nicht mathematische Wahrheit, Beweisführung oder philosophische Intention. Mehrere Zuordnungen lesen sich thematisch überraschend stimmig (z. B. `S05` Proportionen/Teilung, `S16` Primzahlen/Proportion, `S12` Notwendigkeit/unendliche Entfaltung, `S10` zwischen unteilbar/teilbar), andere bleiben rein lexikalisch (z. B. `S03` Wille/Unendlichkeit, `S17` „solitary/perfect animal“).
- **Top-1-Kollisionen (ehrlich):** Auf Einzelknoten-Top-1 entfallen nur **12** verschiedene Zitate auf 18 Knoten. Vier Kollisions-Zitate decken 10 Knotenplätze ab: `4569e64eaa7ea436` (Spinoza #349: `S09/S12/S13/S17`), `739d8e11c57c8d80` (Plato #769: `S14/S16`), `f42095c82ff9cfa8` (Spinoza #1606: `S01/S03`), `fcdc7c139b0e10bf` (Spinoza #996: `S11/S18`). Die gierige 1:1-Zuordnung löst dies deterministisch auf (18/18 verschieden), entfernt aber 6 Knoten von ihrer Einzel-Top-1 (`top1_kept = 12`).
- **Reverse-Misses (ehrlich):** Aus den zugeordneten Zitaten zurück auf den Knoten ergeben sich **14/18** Top-1-Treffer und **MRR 0.8519**; `S07` landet auf Rang 2, `S09`/`S14` auf Rang 3, `S17` auf Rang 6. Diese Fälle sind im Raw als `reverse.misses` gespeichert und werden nicht geglättet.
- **Null-Baseline:** Die erwartete Zufallsabdeckung pro Knoten (Mittel über alle 8584 Zitate) reicht von `0.0431` (`S08`) bis `0.1020` (`S18`), overall `0.0625542`. Der beobachtete Mittelwert `0.7435` liegt deutlich darüber (Gap `0.6810`), belegt aber nur, dass die Atome seltene Trigger-Tokens gezielt treffen — keine darüber hinausgehende Semantik.
- **GTW-Lexika:** Die Kontrolle bestätigt erneut, dass die alten GTW-Lexika kollabieren (243 Sätze für 2084 Einträge, 31 Definitionen für 5000 Einträge, 5/6 beförderte Nullformeln); die 8584 Zitate stammen aus den **Rohkorpora**, nicht aus diesen Lexika.
- **Formale Reichweite:** Alle 18 Lean-Knoten sind unverändert im Korpus (340 Dateien / 4876 Theoreme / 298 assumed Props / 0 `sorry` / 0 Axiome) vorhanden; die bewiesenen Aussagen sind Zeta23-**Teilbeweise** der kritischen Linie (A/B/C/D/E plus Kette), kein Beweis der vollen RH oder GRH.

---

## 5. Reproduktion & Provenienz

- **Prereg-Freeze:** `sha256sum pt_gtw_backtranslation_091_prereg.json` = `d69020f080b7c50e45f57a60bc627726f666d2409cd0bd2e6238bf84f10d1c7b`.
- **Offizieller Lauf:** `./venv/bin/python pt_gtw_backtranslation_091.py && ./venv/bin/python pt_gtw_backtranslation_091_evaluate.py` → `5/5 CONFIRMED`, `quotes=8584`, `unique=18`, `mean_cov=0.743519`, `null=0.062554`, `gap=0.680964`, `reverse_top1=14/18`, `mrr=0.851852`.
- **Testsuite:** [`tests/test_gtw_backtranslation_091.py`](../tests/test_gtw_backtranslation_091.py) (23 neue Tests); Gesamt-Suite `2263 tests collected`, [`presentation/claims.py`](../presentation/claims.py) `test_count = 2263`.
- **Korpus-/Claims-Guards:** [`tests/test_zeta23_corpus_build.py`](../tests/test_zeta23_corpus_build.py) (`340` Module, `0 sorry`), [`tests/test_exp086_mathlib_contact.py`](../tests/test_exp086_mathlib_contact.py) (`340` Dateien, `318` Mathlib-Importe in `121` Dateien, `4876` Theoreme, `298` Props, `0` Axiome/`0` `sorry`).
- **Quell-SHA-256 (Rohkorpora, extern unter `.../group3_p2_5_machine`):**
  - `leibniz_monadology.txt` `34963` B `d6b2b505581ca6f3e1c92d428d0dc645bd3590d683365e50455f6bc596a2e01b` (197 Zitate)
  - `plato_timaeus.txt` `475731` B `149ad25c3a8a72e9d41457b953cf8fb0f3a88a7b312bf2d90f849ce66755abe4` (2040 Zitate)
  - `spinoza_ethics.txt` `531724` B `5839e85a9e142c5709ce579a43b5929b2c56d86e82030ac5f279b73e5fd12fe0` (3023 Zitate)
  - `wittgenstein_tractatus.txt` `453806` B `c732aaf8029096bb08835a8f4fb9aaa88117e40a6e049cd863ea325d8b8b6b6f` (3324 Zitate)
- **Kontroll-Lexika-SHA-256 (nur Kollapskontrolle, nie Zitatquelle):**
  - `uni_267_lexicon.json` `2102a71d764944124e365abdcd58118a7e6c89588d2aa79fdb1e543f10c00db4`
  - `uni_272_clarified_lexicon_poly.json` `90b8d05f26917b0fe9da4fca9a7af4216c5a2cd65ed556fb02e842273a17129d`
  - `uni_277_clarified_global_lexicon.json` `a6d9530fffb2e434ad5607d0d4d2da4de9d627aa2a682c5f384d98f0d1d22484`
- **Lean-Knoten-Provenienz:** Alle 18 Deklarationen und Probes in `pt_gtw_backtranslation_091_raw.json` unter `lean_provenance.nodes` (Datei, Zeile, Deklarations-Excerpt, Datei-SHA-256); 18/18 vorhanden und passend.
