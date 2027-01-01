# Research and Experiment Documentation (Alpöge–Claude Proof Synthesis)

This directory contains the structured documentation, comparative analyses, and results matrices for the Riemann Hypothesis quantum synthesis aligned with the Alpöge–Claude Lean 4 proof standard (Stepanov method, Weil bounds, and algebraic theta chains).

## Document Index

1. **[The Simplified Riemann Compendium: Discrete Metaplectic Toy Model & Exploratory Synthesis](simplified_riemann_proof_compendium.md)**
   - Architectural walkthrough of our exploratory metaplectic reduction and finite-modulus spectral experiments.
   - Details the rank-2 master operator $W_q = \Pi_G \cdot D_1 \cdot F_q$ tested for $q \in \{3, 5, 7, 11, 13\}$, finite Weil-representation toy models, and the 109.6x source-byte ratio (`240,636` vs `2,195` bytes).
   - German reference edition: [`simplified_riemann_proof_compendium_de.md`](simplified_riemann_proof_compendium_de.md).

2. **[Alpöge–Claude `Zeta23` Guide: Architecture & Mathematical Walkthrough](alpoge_claude_riemann_proof_guide.md)**
   - Architectural deconstruction of the upstream 337-file Lean 4 `zeta-23-lean-review` formalization (`remark.pdf` and `Zeta23` critical-line zero-density bounds, not a full RH/GRH proof).
   - Detailed chapter-by-chapter mapping of Theorems A–E, Lemma R, the $\sqrt{X}$ theta-lift multiplicity mechanism, and the Pair Ceiling.
   - German reference edition: [`alpoge_claude_riemann_proof_guide_de.md`](alpoge_claude_riemann_proof_guide_de.md).

3. **[Anthropic Preregistration Proposal: Lean 4 Proof Simplification](alpoge_anthropic_prereg_proposal.md)**
   - Formal collaborative preregistration proposal to Levent Alpöge and Anthropic.
   - Proposes replacing continuous Euler–Maclaurin contour integrals with the verified rank-2 discrete metaplectic kernel in Mathlib.

4. **[Alpöge–Claude vs. Riemann Synthesis Comparative Analysis](comparison_alpoge_riemann_synthesis.md)**
   - Comprehensive comparison between the 4 pillars of the Lean 4 proof and their quantum-mechanical realizations in `primequant`.
   - Structural translation table: Stepanov multiplicity $\leftrightarrow$ walk depth $L = \lfloor\sqrt{q}\rfloor$, Weil Gauss sums $\leftrightarrow$ quadratic phases $e_q(h Q(x))$, Deligne bound $\leftrightarrow$ GGP spectral gap.
   - German reference edition: [`comparison_alpoge_riemann_synthesis_de.md`](comparison_alpoge_riemann_synthesis_de.md).

5. **[Strategic Memorandum: Lean 4 Transfer & Exploratory Simplification](strategic_lean4_alpoge_synthesis.md)**
   - Architectural assessment of transferring finite-modulus Weil structures to Lean 4.
   - Outlines 3 exploratory refactoring levers for modularizing the 337-file `Zeta23` critical-line codebase.
   - German reference edition: [`strategic_lean4_alpoge_synthesis_de.md`](strategic_lean4_alpoge_synthesis_de.md).

6. **[Preregistration Sharpening Plan: Weil–Theta Lift](prereg_sharpening_weil_theta.md)**
   - Mathematical definition of the Weil representation $Mp_2(\mathbb{F}_q)$ over cyclotomic rings $\mathbb{Z}[\zeta_q]$.
   - Galois projector $\Pi_G$, trace-gram matrices, and quantitative falsification criteria.
   - German reference edition: [`prereg_sharpening_weil_theta_de.md`](prereg_sharpening_weil_theta_de.md).

7. **[Master Inventory: Experiments & Physical QPU Results Matrix](experiments_and_qpu_results_matrix.md)**
   - Complete record linking all historical and contemporary IBM Quantum jobs (backends, job IDs, tokens, raw data, and evaluation verdicts).
   - Covers 160-circuit jobs (EXP-055), Ramanujan resonance (EXP-059), and the synthesis series EXP-060 through EXP-073.

8. **[Universal Master Experiment Ledger & Report](universal_all_experiments_master_report.md)**
   - Master report generated across all 91 registered experiments in the repository with exact SHA-256 hashes and verdicts.

9. **[Proof Ladder & Verification Task Tracker](task_alpoge_proof_ladder.md)**
   - Detailed milestone and task progression log tracking all implementation, verification, and hardware validation phases.

10. **[Multi-Kernel Lean 4 Verification Report](lean4_multi_kernel_verification_report.md)**
    - Scoped 6-kernel verification report certifying our standalone conditional record theorems and finite-range checks across:
      1. Lean 4 Native Kernel (`lean -t 0`, 55 conditional record theorems across 6 standalone `*Verified.lean` files; draft files `MasterKernel.lean` and `Metaplectic.lean` still retain `sorry`)
      2. Lean FRO Official Kernel Replayer (`leanchecker`, exit code 0 on compiled `.olean` artifacts)
      3. Nanoda Rust Independent Typechecker (`nanoda_bin`, 59,470 declarations verified with 0 errors across the compiled `.olean` export)
      4. Comparator Headline Theorem Audit (12 algebraic record properties & signature checks across `comparator/`)
      5. Exact Discrete Metaplectic SVD & Fluctuation Annihilation (strict rank-2 for tested small prime moduli $q \in \{3, 5, 7, 11, 13\}$)
      6. High-Throughput Prime-Sieve Arithmetic Sweep to $10^{10}$ (455,052,511 primes counted in pure arithmetic, external to Lean 4).

11. **[Source Papers Audit & Methodology Synchronization](source_papers_methodology_audit.md)**
   - Chronological cross-audit of source papers against our mathematical models, Lean 4 formalization sketches, and IBM Quantum QPU data.
   - Documents synchronization points, the empirical Latorre–Sierra check, the 109.6x source-byte ratio comparison, and Masullo (2026) documented as an unfinished, non-Lean-evaluated raw draft.

12. **[Storage Architecture & Streaming Engine for 455 Million Primes ($10^{10}$)](primes_10e10_storage_architecture.md)**
   - Comprehensive format benchmark across ASCII (4.95 GB), uint64 (3.64 GB), Bitset (625 MB), and Half-Gap Delta (455 MB).
   - Details GitHub's 100 MB hard limit and why committing raw binary datasets $> 100\text{ MB}$ to Git breaks pushes.
   - Provides the deterministic OpenMP C code-as-data generator, zero-copy memory-mapped Python API (`PrimeTable10e10`), and checksum verification.

13. **[Anthropic / Alpöge Collaborative Submission Dossier](alpoge_anthropic_collaborative_submission_dossier.md)**
   - Draft collaborative Mathlib integration proposal and pull-request blueprint aligned with Levent Alpöge and the Anthropic formal math team.
   - Synthesizes the 6 standalone `*Verified.lean` record modules (55 conditional record theorems; core `MasterKernel.lean` / `Metaplectic.lean` remain drafts with `sorry`), multi-kernel `.olean` checks, and the 4-step upstream Mathlib PR plan.
   - **Wichtig:** die „4 PRs" sind eine **geplante Roadmap**, keine Einreichungen — siehe [Mathlib-PR-Status](mathlib_pr_status.md).

14. **[Mathlib-PRs 2026-12-13: 3 neue Drafts, verifiziert](mathlib_prs_2026_12_13.md)**
   - **Drei neue Draft-PRs** gegen `leanprover-community/mathlib4`: [#47295](https://github.com/leanprover-community/mathlib4/pull/47295) (`conjugate'`, Spiegelform), [#47296](https://github.com/leanprover-community/mathlib4/pull/47296) (Konjugation als **Äquivalenz**), [#47297](https://github.com/leanprover-community/mathlib4/pull/47297) (`IsIdempotentElem.conjugate`).
   - Jeder einzeln verifiziert: `lake build` **2802 jobs success**, `lint-style` **exit 0**, `#print axioms` = **`[propext, Quot.sound]`**.
   - **Ein aufgedeckter Fehler:** der erste Entwurf war ein Einzeiler via `hp.conjugate` — schlug fehl, weil das Lemma aus dem geschlossenen #46738 nie gemergt wurde. Jetzt eigenständig bewiesen.
   - Enthält die ehrliche Sortierung, was aus unseren Studien **nicht** in Mathlib gehört (EXP 074–084) und warum EXP 077 der einzige echte Kandidat ist.

15. **[Mathlib-PR-Status (Verlauf): 1 eingereicht, 0 gemergt, 4 geplant](mathlib_pr_status.md)**
   - Verlaufsdokument **vor** dieser Runde: trennt die zwei Bedeutungen von „4 PRs" — genau ein PR wurde eingereicht (`#46738`, `CLOSED`), die vier Schritte sind eine Roadmap in einem Entwurfsdokument.
   - Dokumentiert die **Abschwächung zwischen den Fassungen**: aus „0 axioms" / „Substitute Lemma R" wurde „instanziieren" / „untersuchen" / „erkunden" — aus Zusagen wurden Untersuchungsaufträge.
   - Nennt den Grund, warum keiner der vier eingereicht wurde: die Instanziierung der Hypothesis-Records auf konkrete `ZMod`-Matrizen fehlt.

16. **[Reviewer FAQ: `IsStarProjection.conjugate` (mathlib4 PR #46738, `CLOSED`)](star_projection_conjugate_reviewer_faq.md)**
   - **Ausgang: `CLOSED` am 2026-12-01 durch `mathlib-triage` — Provenienz, nicht Mathematik.** Das Lemma wurde nie widerlegt; es kompiliert, CI war grün, `#print axioms` = `[propext, Quot.sound]`. Die Begründung des Autors erreichte die Entscheider erst einen Tag nach der Schließung.
   - Empirische Auswertung von 10 vergleichbaren Mathlib-PRs (#35898, #35997, #40513, #40516, #45485, #45488, #45489, #45491, #45966, #46687) und den 20 wiederkehrenden Reviewer-Frage-Typen — **vor** dem Ausgang erstellt.
   - 14 beantwortete Fragen, jede technische Behauptung maschinengeprüft in [`StarProjectionConj.lean`](../zeta-23-lean-review/Zeta23/Weil/StarProjectionConj.lean); enthält Chronologie des Ausgangs und eine ehrliche Schwachstellen-Tabelle.

17. **[Experiment-Ledger 074–078: RSA-/PQC-Angriffsflächen](pqc_rsa_attack_surface_ledger.md)**
    - Vier statistische Angriffsarme auf RSA (Gap-Statistik, Fermat-Kosten, p−1-Glätte) und Ring-LWE (Whitening) — **alle REFUTED**, jeweils gegen eine größenangepasste Kontrolle und mit eingefrorenem Prereg (SHA-256).
    - Ein tragendes Strukturresultat: `x^n+1` zerfällt nur dann vollständig in GF(q), wenn `ord_{2n}(q) = 1` — ML-KEM-768 hat 128 quadratische Blöcke, ML-DSA-65 hat 256 lineare.
    - Enthält eine Instrumentenkritik mit 15 Positivkontrollen, die zwei echte Messdefekte aufgedeckt haben.

18. **[Experiment-Ledger 079–081: NTT-Frontier](pqc_ntt_frontier_ledger.md)**
    - Aufbau auf H-PQC-077: **Dichte** der NTT-freundlichen Moduli = `1/n` (exakt bis 2³², π = 203 280 221), **Kostengesetz** `total = n·d^(log₂3−1)` und **Natural-Proofs-Zeugnis** an der eigenen Observablen.
    - Enthält eine dokumentierte **Korrektur** (Arm B: Registrierungsdefekt im Prereg, Verdict bleibt `REFUTED` — Einstufung statt Re-Decide).
    - **Kein P-vs-NP-Resultat**, sondern ein Barrieren-Zeugnis; ausdrücklich so festgehalten.

19. **[QPU-Ledger 082: Erster echter Shor-Lauf](qpu_shor_082_ledger.md)**
    - Job `dc9te6i47qes73bk779g` auf `ibm_fez`, N=15, a=11: **90,6 %** der 4000 Shots auf den vorab registrierten Peaks {0, 8}, **z = 149,4 σ**, alle 16 Bins persistiert.
    - Das registrierte Band `[0,20; 0,60]` wurde **verfehlt** (nach oben) — meine a-priori-Schätzung war um Faktor 3 zu pessimistisch. Der Falsifier wurde nicht ausgelöst; beides steht so im Ledger.
    - **Kein RSA-Angriff**: Positivkontrolle. Die RSA-2048-Lücke beträgt Faktor **128 205×** bei der Qubit-Zahl (Gidney–Ekerå 2021), und der echte Blocker ist die **Tiefe** (N=21: 51× über dem Kohärenz-Budget).

20. **[QPU-Ledger 083: Tiefenreduktion um 5,3×](qpu_depth_083_ledger.md)**
    - Für Mersenne-Moduli ist `x → a·x` eine **Bit-Rotation**; kontrolliert wird daraus eine Fredkin-Kette. Operator-verifiziert: Tiefe **108 vs. 1729**, CZ **32 vs. 491**.
    - Voller Schaltkreis N=15, a=4: **298 Layer / 183 CZ** gegen 1 221 Budget — **5,3× flacher** als der real gelaufene EXP-082-Schaltkreis (1 565) und 4,1× unter Budget.
    - Enthält einen **echten, fast durchgerutschten Fehler**: der Erstlauf war halb falsch verdrahtet (exakt 50 % korrekte Basiszustände). Aufgefallen nur durch Operator-Prüfung über alle Basiszustände; jetzt als Tor in den Runner eingebaut.
    - Arm C misst die ehrliche Grenze: nur Mersenne-Moduli, **kein RSA-Angriff**.

21. **[QPU-Ledger 084: Kauft Tiefenreduktion Signal?](qpu_shor_084_ledger.md)**
    - Kontrollierter Vergleich in EINEM Job: identischer Ideal-Zustand (a=4, r=2), nur die Synthese unterscheidet sich — **255 Layer / 93 CZ** (Fredkin) gegen **1543 / 452** (dicht). Unitär identisch bis 8,6·10⁻¹³, Verdrahtung 256/256 korrekt.
    - Ergebnis: Peak-Masse **0,9187 vs. 0,7963**, Δ = +0,1224 mit **z = 15,90**. Tiefenreduktion kauft messbares Signal.
    - **Ehrlich asymmetrisch**: gegen EXP 082 sind es nur **+1,27 Punkte (z = 2,01)**; und die Fehlmasse skaliert **sublinear** (Faktor 2,51 bei Tiefenfaktor 6,05) — das lineare CZ-Modell traf Arm S, verfehlte Arm D klar.

22. **[EXP 085: Audit des eigenen Lean-Korpus gegen „mehrere Kernel verifiziert"](lean_corpus_audit_085_ledger.md)**
    - Drei Arme mit eingefrorenem Prereg (SHA-256 `08874fd3…`): **A bestätigt**, **B und C widerlegt**.
    - **A:** drei unabhängige Kernel stimmen überein — `lean` 0 Fehler, `leanchecker` exit 0, `nanoda_bin` **59 963 Deklarationen, 0 Typechecker-Fehler**. Die Docstring-Behauptung ist damit **wahr**.
    - **B widerlegt:** der Korpus importiert **nichts** — 0 Mathlib-Typen berührt. „Von drei Kerneln verifiziert" ist wahr, „gegen Mathlib verifiziert" nicht.
    - **C widerlegt:** **50 angenommene Propositionen** in Struktur-Feldern auf 149 Theoreme = **0.336** (Schwelle 0.1). Bei `MasterKernelVerified` (1.57) und `StarProjectionConj` (1.50) gibt es **mehr Annahmen als Theoreme**.
    - Löst zugleich die Zahlendiskrepanz „55 Theoreme" vs. „149": 149 = alle Deklarationen, 80 = per `#print axioms` ausgewiesene Ergebnisse, 55 = Ergebnisse der sechs Dateien ohne `Kernel7`.

23. **[EXP 086: Vollständiger Mathlib-Kontakt- & Zirkularitäts-Audit](exp086_mathlib_audit.md)**
    - Korrigiert EXP 085 über den Gesamtkorpus: **309 Mathlib-Importe in 118/335 Dateien** (`161` Module), `4 788` Theoreme, Ratio `0.0622` (`0` Axiome, exakt die 2 bekannten Entwurfs-`sorry`).
    - Beweist Zirkularitätsfreiheit von `TracesBounds` (`H_086_CHAIN_NOT_CIRCULAR`, `c = 2` eindeutig erzwungen) und widerlegt per Kernel die Erwartung `H_086_RH_DOES_NOT_SATURATE`.

24. **[EXP 087: Mathlib-Typklassenbrücken, 298/298-Buchführung & RH-Multiplizität](exp087_mathlib_bridges_ledger.md)**
    - Lückenloser Nachweis aller **58** Prop-tragenden Strukturen (**298/298 Felder**, `0` unerklärt): 49 korpus-entladen (`259` Props) + 9 eingefrorene `Weil`-Strukturen (`39` Props) über 3 neue Brückenmodule an Mathlib gebunden (`0` `sorry`, `0` neue Axiome).
    - ergänzt [`RHMultiplicity.lean`](../zeta-23-lean-review/Zeta23/Statement/RHMultiplicity.lean) als Fork-Konsumenten von Mathlibs `RiemannHypothesis` samt CI-Orphan-Check.

25. **[Simulation Hypothesis & Widerlegung von Faizal et al. (2025) in Lean 4](simulation_hypothesis_faizal_refutation_report.md)**
    - Import-freies, Dual-Kernel-verifiziertes Modul [`SimulationHypothesisVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/SimulationHypothesisVerified.lean) (12 Theoreme, `0 sorry`, `0` Axiome).
    - Beweist Regel-30-Orbit `[16, 56, 76, 246]`, internes Halteproblem (`no_internal_halting_decider`), formale Widerlegung von Faizal et al. (`faizal_deduction_refuted`) und endliche Trace-Unterbestimmtheit (`finite_trace_underdetermination`).

26. **[EXP 088: Proof-Carrying Quantum Symmetry & Mersenne-31 Dual-QPU Run](qpu_proof_carrying_088_ledger.md)**
    - Verbindet Trust-Level-0-Schaltungsbeweise ([`ProofCarryingQuantumVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/ProofCarryingQuantumVerified.lean)) und Mathlib-Quantenkanal-Invarianz ([`QuantumChannelMathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/QuantumChannelMathlibBridge.lean), inkl. `v4.37.0-rc1`-Abgleich) mit identischen Live-Läufen auf **`ibm_fez`** (`dcg4rnism80s73drlma0`) und **`ibm_kingston`** (`dcg4rtg51mas73dh0seg`).
    - Bestätigt `IsStarProjection`-Symmetriebruch (`+0.031` / `+0.020`) und $N=15$-Anker (`90,45%` / `91,50%`) auf beiden Chips; falsifiziert markovsche `NoiseModel`-Prognosen für $N=31$ (`354 CZ`, Tiefe ~965).

27. **[EXP 089 & Phase 1–3: Zero-`sorry`-Korpus, Adelic-Bridge, Gödel-Universum & Dual-QPU Non-Markovian-Mitigation](exp089_nonmarkovian_goedel_ledger.md)**
    - **Phase 1:** `0 sorry` / `0 axiom` über alle **338** Lean-Module (`Metalectic`/`MasterKernel` geschlossen, `4 828` Theoreme, `317` Mathlib-Importe in `120` Dateien, CI- & Pytest-Guard verschärft). *(Historischer Stand Phase 1; nach EXP 090: **340** Dateien, `4 876` Theoreme, `318` Mathlib-Importe in `121` Dateien, `298` assumed Props — siehe Eintrag 28.)*
    - **Phase 2:** [`AdelicContinuousBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/AdelicContinuousBridge.lean) verbindet `ZMod q`-DFT / `masterMetaplecticOperator` formal mit `AddCircle 1`-Fourier/Parseval und beweist `finite_prime_torus_does_not_saturate_L2`.
    - **Gödel-Universum:** [`GoedelUniverseVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/GoedelUniverseVerified.lean) & [`GoedelUniverseMathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/GoedelUniverseMathlibBridge.lean) beweisen Gödel-Chronologie-Horizont (`g_φφ < 0 ↔ arsinh 1 < r`), klassisches Odd-NOT-No-Go und Deutsch-CTC-Fixpunkt `pauliX |+⟩⟨+| = |+⟩⟨+|` — bei klarer Trennung vom empirisch-kosmologischen Rotationsbefund.
    - **EXP 089 (Dual-QPU):** `ibm_fez` (`dcgek9ism80s73ds2ih0` / `dcgek9oo52fc7383s6j0`) und `ibm_kingston` (`dcgfq6lq9bcs73a96hig` / `dcgfq6o51mas73dhfdjg`): `H_089_nm_sim_closer_to_088` ehrlich `False` (Δ=0,044/0,040 < 0,08), `H_089_dd_twirl` auf beiden Chips bestätigt (`0,17075→0,19262` $z=6{,}23$; `0,20850→0,26383` $z=18{,}03$), Galois-Sektor-Trennung `0,4865`/`0,6080`, Deutsch-CTC `0,99375`/`0,98850` vs klassisch `0,03175`/`0,02525`.

28. **[EXP 090 & Transferdisziplin-Ledger: GTW-/Zitat-Audit, geerbte Phänomene und Lean-4-Kernaussagen](exp090_gtw_transfer_discipline_ledger.md)**
    - **Kein zirkulärer Beweis:** Explizite Evidenzstufen-Trennung (`quoteHeuristic`, `formalConjecture`, `kernelCertified`, `kernelRefuted`); GTW/Zitate bleiben Hypothesengenerator, „quantum“ ausschließlich für echte Schaltkreise/QPU.
    - **Neue Lean-4-Module:** [`TransferDisciplineVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/TransferDisciplineVerified.lean) (import-frei, `33` Theoreme, `0 sorry`/`0 axiom`: Quote-/Lookup-Token erreichen nie `kernelCertified`, Präfix-Decoy-Blindheit, Häretiker-/Toleranzmodell inkl. Inquiry-23-Schwelle `r·199 < 3000`; `TransferGates` daten-only → `298/298` invariant) und [`InheritedPhenomenaVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/InheritedPhenomenaVerified.lean) (`import Mathlib`, `15` Theoreme, `0 sorry`/`0 axiom`: Wick-Boltzmann-Identität, Schrödinger-Einheitsmodul, vier Schatten-Kraftgesetze, Swift–Hohenberg-Maximum `k=1`/instabiles Band, Lorentz→Euklid-Vorzeichen).
    - **EXP 090 (Prereg `sha256=8f272e8c…`, `5/5` bestätigt):** A Lexikon-Kollaps (`243` eindeutige Sätze / `8324` Paare = `0.1168`; `31` Defs / `5000` Einträge, Top-Anteil `0.3706`; `5/6` beförderte Nullformeln) · B `0` Qiskit-/Quanten-/Zeta-Token in `24` GTW-Skripten · C `8D`-Dimensionsresonanz-Artefakt (`8D` gewinnt `0.21` iid, `0.29` permutiert, aber `0.9575` zeilen-aligned; festverdrahtete `has_conservation and best_dim == 8`-Regel) · D gemischte Logs (`3` FALSIFIED/AMBIGUOUS inkl. Inquiry 23 `RESULT: FALSIFIED.`, Innovationsrate `0.01`; `0` „psychomotor“-Quelltreffer; `126a` `score=10` hartkodiert; `99` nur gegen schwache Drift-Null) · E Lean-Korpus `340` Dateien / `4876` Theoreme / `298` assumed Props.

29. **[EXP 091 & Rückübersetzungs-Ledger: Zeta23-Beweis-Leiter → philosophische Zitate (deterministisch, `quoteHeuristic`)](exp091_gtw_backtranslation_ledger.md)**
    - **Kein zirkulärer Beweis:** Deterministische lexikalische **Rückübersetzung** von 18 ausgewählten Lean-4-Knoten der Zeta23-Kritiklinien-Leiter (Hilfslemmas, explizite Formel, RvM, MV, triviale Kette, Lemma R, Master-Assembly, Traces, Zertifikat, Seams `c=2/3`, `kfun`, `Gfun`, Theoreme A, B_mult, C_mult, D, E) auf Zitate aus den vier GTW-Rohkorpora — strikt `quoteHeuristic`, niemals `kernelCertified`; formale Seite bleibt die Zeta23-Teilbeweise (A/B/C/D/E), nicht die volle RH/GRH.
    - **Prereg `sha256=d69020f0…`, `5/5` bestätigt:** A extrahiert deterministisch **8584** eindeutige Zitate (`Leibniz 197`, `Plato 2040`, `Spinoza 3023`, `Wittgenstein 3324`, 4/4 SHA-256-exakt, 0 Duplikate, Replay-identisch) · B Atomabdeckung **0.7435** (1:1) / **0.7718** (Top-1) gegen Zufalls-Null **0.0626** (Max `0.1020`), Gap **0.6810**; Top-1 nur **12** verschiedene Zitate (6 Kollisionen ehrlich berichtet) · C **18/18** eindeutige 1:1-Zuordnung, Reverse-Top-1 **14/18**, **MRR 0.8519** (Misses `S07:2`, `S09:3`, `S14:3`, `S17:6`) · D GTW-Lexika kollabieren weiterhin (`243` Sätze / `2084` Einträge = `0.1168`, `31` Defs / `5000`, Top `0.3706`, `5/6` Nullformel-Wörter), **0** Zitate aus GTW-Lexika · E **18/18** Lean-Deklarationen/Probes vorhanden, Korpus unverändert **340** Dateien / **4876** Theoreme / **298** assumed Props / **0** `sorry` / **0** Axiome.
    - **Artefakte:** [`pt_gtw_backtranslation_091_prereg.json`](../pt_gtw_backtranslation_091_prereg.json) (Freeze `.sha256`), [`pt_gtw_backtranslation_091.py`](../pt_gtw_backtranslation_091.py), [`pt_gtw_backtranslation_091_evaluate.py`](../pt_gtw_backtranslation_091_evaluate.py), [`pt_gtw_backtranslation_091_raw.json`](../pt_gtw_backtranslation_091_raw.json), [`pt_gtw_backtranslation_091_results.json`](../pt_gtw_backtranslation_091_results.json), [`tests/test_gtw_backtranslation_091.py`](../tests/test_gtw_backtranslation_091.py) (23 neue Tests; Gesamt-Suite `2263 tests collected`).

30. **[EXP 092 & Kreatives GTW-Netzwerk-Transfer-Ledger: Wortnetz ↔ uni_286-Anker ↔ neuestes SymPy↔Zitat-Transfer-JSON](exp092_gtw_network_transfer_ledger.md)**
    - **Kreatives Experiment, kein Beweis:** Deterministische Netzwerk-Auflösung von 31 Zeta23-Atomen über 17 `uni_286`-Anker in das neueste 2241-Einträge-Transfer-JSON (`qnn-backup/uni_272_clarified_lexicon_poly.json`) samt GTW-Ableitungsbaum; Zitat-/Transfer-Seite strikt `quoteHeuristic`, kein zirkulärer Beweis, kein RH/GRH-/Millennium-Beweis, kein QPU-/Quantenanspruch.
    - **Prereg `sha256=46e57da5…`, `5/5` bestätigt:** A Quellen/Netzwerk (`2116` Einträge, `2110` Namen, `2087` kanonische Kanten, `3` Duplikate, `1` Zyklus `CPT_9EAB4E↔CPT_CFCD20`, `1` fehlende Referenz `CPT_A494DF`, Replay identisch) · B 31/31 Atome→17 Anker (14 direkt / 1 Formel / 2 1-Hop), Baum **101** kanonisch (+1 Platzhalter)/**178** Kanten/**13** Blätter (12 auflösbar), **88/88** vollständige Eltern (176 Kanten) symbolisch `diff==0` und numerisch bestätigt · C **18/18** eindeutige 1:1-Zuordnung (mean `0.2959`, min `1/6`, Null `0.2208`, Gap `0.0751`; ehrlich: 10 `best_match`, 37 Perspektivensätze, Spinoza 9/Plato 9, 9 Top-1-Schlüssel, 8/18 Top-1 erhalten, dist0-only 11/18) · D Upgrade **2241/8964/2743** vs **2081/8324/243** (+160, 933 Overlap-Änderungen, **8964/8964** exakte Perspektivensätze, 14/14 direkte Anker identisch; ehrlich `best_match`: 1765 exakt / 246 Case / 230 synthetisch) · E Lean-Korpus unverändert **340** Dateien / **4876** Theoreme / **298** assumed Props / **0** `sorry` / **0** Axiome.
    - **Artefakte:** [`pt_gtw_network_transfer_092_prereg.json`](../pt_gtw_network_transfer_092_prereg.json) (Freeze `.sha256`), [`pt_gtw_network_transfer_092.py`](../pt_gtw_network_transfer_092.py), [`pt_gtw_network_transfer_092_evaluate.py`](../pt_gtw_network_transfer_092_evaluate.py), [`pt_gtw_network_transfer_092_raw.json`](../pt_gtw_network_transfer_092_raw.json), [`pt_gtw_network_transfer_092_results.json`](../pt_gtw_network_transfer_092_results.json), [`tests/test_gtw_network_transfer_092.py`](../tests/test_gtw_network_transfer_092.py) (23 neue Tests; Gesamt-Suite `2286 tests collected`).

---

## Synthesis of the EXP-060 to EXP-073 Experiment Series

| Experiment | Designation | Method / Backend | Status / Verdict | Key Result |
|---|---|---|---|---|
| **EXP-060** | Weil–Theta Lift / Stepanov Resonance | Statevector ($q \in \{2,3,5,7,11\}$) | **`CONFIRMED_ALL_HYPOTHESES`** | Exact trace-gram invariance, resonant peak at $L=\lfloor\sqrt{q}\rfloor$, entanglement robust against noise. |
| **EXP-061** | Path Quadrics & Weil Saturation | Statevector / Clifford Chain | `MIXED` | Bit-exact equality of Ramanujan sums with Deligne character sums ($|G|^2 = q^k$); inversion swap detected. |
| **EXP-062** | Von Mangoldt State & GRH Decay | Statevector / Exact Arithmetic | `REFUTED` (Popperian) | Chebyshev bias / prime-race fluctuations identified: scaling follows $O(\ln^2 X / X)$ instead of naive $O(1/X)$. |
| **EXP-063** | Clifford–Weil Walk on Real Hardware | Real QPU (`ibm_fez`, Job `dc1f7ids2omc738ahl0g`) | **`CONFIRMED_ALL_HYPOTHESES`** | Hardware extinction resonance $P_{L=2}(q_0=0) = \mathbf{98.08\%}$ using only $10.49\text{ s}$ QPU quota. |
| **EXP-064** | Artin–Schreier & Deligne Bounds | Statevector / $\mathbb{Z}[\zeta_q]$ ($q \le 19$) | **`CONFIRMED_ALL_HYPOTHESES`** | Exact Gauss saturation $|S|^2 = q \cdot 1$; Deligne bound $\le 4q$ for cubic forms verified across all Galois embeddings. |
| **EXP-065** | Logarithmic Entropy Asymptotics | Statevector ($N \le 16383$) | **`CONFIRMED_ALL_HYPOTHESES`** | Latorre–Sierra tension resolved: $S_{vN} = 0.5967 \ln(N) - 0.8972$ with $R^2=0.9955$; $\alpha \to 1$ refuted. |
| **EXP-066** | Wigner Semicircle & Sato–Tate Emergence | Statevector ($q \le 1009$) | `MIXED` | Moments $m_2=1/4, m_4=1/8, m_6=5/64$ confirm Catalan numbers; KS test detects $\mu_3$ ramification at $q \equiv 1 \pmod 3$. |
| **EXP-067** | Frobenius–Bell Spectroscopy | Real QPU (`ibm_fez`, Job `dc1kabqnj2vs73dffch0`) | **`CONFIRMED_ALL_HYPOTHESES`** | Artin–Schreier Frobenius eigenangles over $\mathbb{F}_5$ verified within $0.07\%$ to $0.38\%$ on physical QPU ($10.50\text{ s}$ quota). |
| **EXP-068** | Frobenius Monodromy Pair Correlation | Statevector ($q \le 20000$) | **`CONFIRMED_ALL_HYPOTHESES`** | Confirmed Montgomery–Odlyzko GUE repulsion ($P(s<0.2)=0.012$) over finite fields. |
| **EXP-069** | Jacobi–Frobenius Symplectic Asymptotics | Statevector ($\text{USp}(2g)$) | **`CONFIRMED_ALL_HYPOTHESES`** | Quadratic level repulsion in $\text{USp}(2g)$ verified ($P(s<0.2)=0.74\%$). |
| **EXP-070** | CUE Wigner Surmise Synthesis | Statevector ($N=1000$) | **`CONFIRMED_ALL_HYPOTHESES`** | Spacing convergence ratio $0.0435$ against Poisson baseline confirmed. |
| **EXP-071** | Prime-GUE Spectral Duality | Statevector & Numerical | **`CONFIRMED_ALL_HYPOTHESES`** | Genuine non-trivial Riemann zeros exhibit zero-spacing suppression ($P(s<0.2)=0.00$) and Weil–Cramer resonance ($C=1.491$). |
| **EXP-072** | Metaplectic Simplification Toy Study | Statevector & Symbolic | `MIXED_PARTIAL` | Finite-modulus projector idempotence tested; 29.08x source-byte ratio vs comparison target. |
| **EXP-073** | Ultra-Compression Master Kernel | Statevector & SVD | **`CONFIRMED_WITHIN_FINITE_SCOPE`** | Master operator $W_q = \Pi_G \cdot D_1 \cdot F_q$ observed strictly rank-2 for tested $q \in \{3, 5, 7, 11, 13\}$, with **109.6x source-byte ratio** (`240,636` vs `2,195` bytes). |
