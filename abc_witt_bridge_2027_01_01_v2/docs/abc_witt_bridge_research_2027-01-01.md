# Riemann–Nuclear Synthesis: Abgleich der Dezember-Theoreme
Stand: 2027-01-01, Revision 2. Integrationsbasis: `1e02cfb3ffd4bb6e47ed559da3d9d8dfd9a04492` (main, neuer Push 2027-01-01). Erste Prüfung und unveränderter explorativer Grid-Plan basieren auf `82b16f20a8dcce1acdb9562b7967dd21a93df00a` (main, 2026-12-15). Sechs öffentliche Branch-Tips wurden beim ersten Audit auf einschlägige Theoremnamen und Begriffe durchsucht. Kein Remote-Write, kein neuer Commit, keine Modellzuordnung oder neuer Copyright-Vermerk.

## Rebase auf den neuen Push

Der neue Commit ergänzt 308 Dateien (vor allem die audiovisuelle Experience `render_finite_fiber/` und EXP 090–092), darunter zwei neue Lean-Module:

- `TransferDisciplineVerified.lean`: 33 Theoreme laut Ledger, insbesondere `certified_implies_all_gates` und `finite_prefix_heuristic_blind`. Das ist für unsere ABC/Witt-Brücke direkt relevant: die neue Präfix-Decoy-Aussage beschreibt die allgemeine Grenze einer finiten Beobachtung; unsere p^m/p^(m+1)-Familie ist ein konkretes arithmetisches Gegenbeispiel zur Rekonstruktion aus einer fest gewählten Restklassenauflösung. Eine formale Verbindung der beiden Statements ist noch nicht erstellt. Beide Aussagen verhindern ungerechtfertigte globale Extrapolation.
- `InheritedPhenomenaVerified.lean`: 15 Theoreme (Wick-Rotation, Phasenfaktoren, Potentiale, Swift–Hohenberg-Symbol); keine zusätzliche ABC-, ERH- oder Artin-Höhenungleichung.
- EXP 090–092: die Ledgers dokumentieren je fünf bestätigte methodische Arme. Die Zitat-/Netzwerk-Zuordnungen bleiben `quoteHeuristic`, nicht `kernelCertified` und kein experimenteller Quanten- oder Beweiskanal. Unser lokaler ABC/Witt-Python-Prototyp verwendet keine solchen Zuordnungen, aber ohne konkrete Lean-Instanziierung und Kernelprüfung beansprucht er dennoch **kein** `kernelCertified`.
- Aktueller dokumentierter Korpusstand: 340 Bibliotheksdateien, 4.876 Theoreme, 298 separat gebuchte Annahmen; die 353 getrackten Lean-Dateien insgesamt enthalten zusätzlich Comparator und Hilfsdateien. 0 sorry/0 Custom-Axiom im laut Ledger geprüften Korpus ist nicht gleichbedeutend mit einer globalen unbedingten RH/GRH.
- Keine Änderung in `src/primequant/` zwischen den beiden Commits. Alle fünf Dateien des ersten ZIPs waren noch nicht vorhanden; sie konnten konfliktfrei übernommen werden. Kein neues Zieltheorem für abc/Szpiro/Skolem etc. in den neu hinzugekommenen Lean-Modulen.

**Neuberechnung auf 1e02cfb:** sechs ABC/Witt-Tests bestanden; beide 608.294-Tripel-Scans lieferten byteinhaltlich identische JSON-Werte. Die kombinierte Testauswahl ABC/Witt + EXP 090–092: 75 passed, 5 skipped (Lean nicht installiert, gepinntes Mathlib nicht gebaut, drei fehlende externe GTW-Quellkorpora/Transferdaten). Kein Gesamtsuite- oder Lean-Build behauptet. Der Grid-Plan und dessen SHA256 bleiben unverändert. Die audiovisuelle Erweiterung wird separat geliefert; sie ist keine Evidenz für die mathematischen Claims. Ergänzende Korpus-, Mathlib-Kontakt- und primequant-Tests: 30 passed, 2 skipped (fehlende lokale .olean-Artefakte und gepinntes Mathlib). Die vollständige CI bleibt erforderlich.

## Befund

| Ziel | Repo-Stand | Tragfähige Erweiterung |
|---|---|---|
| ERH/GRH | `Zeta23/Unconditional.lean` liefert asymptotische untere Anteile auf der kritischen Linie; `Statement/RHMultiplicity.lean` nimmt RH als Hypothese. EXP-062: H-GRH-1/2/3 widerlegt für die getesteten Modelle (18/12/3 Verstöße). | Neue externe ERH-Spezifikation samt Beweisabhängigkeiten vergleichen; konkrete prime-power/Positivitätsform mit unserem exakten Gram- und Weil-Kern verbinden. Kein Schluss aus endlichem Rang. |
| Artin-Holomorphie / Dedekind | `LanglandsReciprocityVerified.lean`: lokale Eulerpolynom-Identität und vorausgesetzte Spur-/Determinantengleichheit; EXP-064 untersucht Artin–Schreier-Summen über endlichen Körpern (nicht Artin-Holomorphie). | Globale L-Funktion, analytische Fortsetzung und Polausschluss explizit ausweisen; Dedekind-Zetaquotient separat. |
| abc / Szpiro | Kein entsprechender globaler Satz in den geprüften Branch-Tips gefunden. Exakte Primzahlen und endliche Körper existieren. | Radical/Valuation, p-adische/Witt-Koordinaten, Höhen-Conductor-Ungleichung und Frey-Kurven-Übersetzung. Zunächst exakte lokale Invarianten, dann globales Lemma. |
| Roth / Mordell / Faltings | BSD-Rangrecord ist keine effektive Höhenbeschränkung. | Nach effektiver Höhen-/Subraum-Ungleichung die jeweilige Reduktion prüfen. |
| Vojta / Bombieri–Lang / Zilber–Pink | Keine entsprechenden globalen Zieltheoreme gefunden. | Nach Aufbau der globalen Basis: Exzeptionsmengen, Höhen, Diskriminanten und Uniformität getrennt. |
| Skolem | Keine allgemeine Entscheidungsprozedur gefunden. | Lineare Rekurrenzen exakt simulieren; erst mit bewiesener effektiver Schranke wird Suche zum Entscheider. |

Der Dezember-Commit beweist laut Quelltext die L²-Kontraktion des finiten Masteroperators; er enthält außerdem eine korrigierte Master-Assembly-Identität. `AdelicContinuousBridge.lean` verbindet Fourier-Abtastung mit dem Kreis, enthält aber ausdrücklich eine Trennung zwischen endlichem Raum und unendlichem L². Die ältere README hinsichtlich sorry in MasterKernel/Metaplectic ist nicht mehr aktuell: die statische Suche (Kommentare und Strings entfernt) über die damals 351 Lean-Dateien fand 33 sorry-Tokens ausschließlich in den drei Comparator-Challenge-Dateien (15/12/6). Das ist kein erneuter Lean-Kernel-Build und kein Nachweis globaler RH/GRH. Lean/lake/elan fehlen im aktuellen Rechner.

## Quellenabgleich und Grenze der AI-Claims

* [Sutherland: unabhängige Prüfung der 41 veröffentlichten Aussagen](https://klein.mit.edu/~drew/alpoge-anon-claude/release/index.html), [Archiv](https://github.com/AndrewVSutherland/alpoge-anon-claude). Die Challenge-Datei ist absichtlich mit sorry; entscheidend sind geprüfte Lösungsbeweise, exakte Statement-Gleichheit und erlaubte Axiome.
* [Originale rationale abc-Aussage](https://github.com/AndrewVSutherland/alpoge-anon-claude/blob/main/statements/AbcInequalityRationals.lean): K(n)=tower(3,12n+90), epsilon=1/(n+1). Für epsilon=1 ist K=2^(2^(2^90)). Die im zugeschickten Text abweichende Konstante ist nicht die originale Formel.
* [OpenAI: Formalisierungsumfang](https://github.com/openai/math/blob/main/lean/docs/383.md), [Comparator EffectiveABC](https://github.com/openai/math/blob/main/lean/ComparatorChallenges/EffectiveABC.lean), [Manuskript](https://github.com/openai/math/tree/main/preprints/The-abc-conjecture-December-11-2026). Der Satz enthält nicht nur einen expliziten K, sondern eine explizite endliche Schranke, bis zu der das optimale K für rationale epsilon durch exakte Suche gefunden werden kann. Unsere begrenzte Suche ist ein unabhängiger Rechenbaustein, kein neues globales Resultat.
* [Sernau: lesbarere Lean-Fassung](https://github.com/lsernau/abc-lean), [Rubinsteins technische Übersicht](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/). Die beschriebene gemeinsame Idee: lokale Bewertungen und Witt-Koordinaten geben einen Ersatz für gewöhnliche Ableitungen über Z; ein globaler Höhen-/Nichtverschwindungssatz ist wesentlich. Bei Änderungen der Definitionen oder Sätze ist ein formaler Brückensatz erforderlich, nicht nur eine ähnliche Formulierung.
* [OpenAI-Repo](https://github.com/openai/math) kennzeichnet seine Manuskripte als Forschungsergebnisse in unterschiedlichen Prüfstadien. Automatische formale Verifikation ist von semantischer Übereinstimmung der Definitionen und wissenschaftlicher Prüfung zu trennen.

## Neue exakt prüfbare Brücke: Delta und Überträge

Für eine Primzahl p definiere delta_p(n)=(n-n^p)/p. Fermat garantiert Ganzzahligkeit. Mit C_p(a,b)=((a+b)^p-a^p-b^p)/p folgt durch Ausmultiplizieren:

* delta_p(a+b)=delta_p(a)+delta_p(b)-C_p(a,b).
* delta_p(ab)=a^p delta_p(b)+b^p delta_p(a)+p delta_p(a)delta_p(b).

Das sind elementare p-Derivationsidentitäten, keine neue Entdeckung. Sie lassen sich ohne Float, Hardware, Zufall oder externe Solver prüfen, und sind eine konkrete mathematische Schnittstelle zu unserem finite-field/Frobenius-Ansatz. Sie allein sind nicht der globale Nichtverschwindungssatz.

**Explizite Grenze der bisherigen Kompression:** Für jeden Primzahl p und m>=1 sind p^m und p^(m+1) kongruent modulo p^m, aber ihre p-adischen Bewertungen sind m bzw. m+1. Damit kann kein ausschließlich auf diesem festen Restklassenraum basierender Algorithmus beide exakten Bewertungen rekonstruieren, auch wenn der Rang-2-Projektor exakt ist. Das gilt ebenfalls für die beiden primitiven Tripel (1,p^m,1+p^m) und (1,p^(m+1),1+p^(m+1)) bei komponentenweiser Reduktion. Der erste Delta-Wert unterscheidet p von p² (mod p: 1 vs. 0). Ein globaler Beweis muss zusätzliche, höhenkontrollierte Daten erfassen.

## Explorative Reproduktion

Vor Ausführung festgelegter Grid-Plan: `abc_witt_bridge_probe_plan.json`, SHA256 c51997ed1161286059a7ef0e0eb09bbd7b2681b78e6604b530cc44a13a6e219e. Keine neue nummerierte EXP-Registrierung; ausschließlich explorative Prüfung.

```sh
python -m unittest tests.test_abc_witt_bridge -v
python -c 'from src.primequant.abc_witt_bridge import bounded_abc_scan; print(bounded_abc_scan(2000,1,1)); print(bounded_abc_scan(2000,1,10))'
```

6 Tests grün. 3.750 Paare/Primzahlkombinationen bei Delta-Identitäten; 48 Bewertungskollisionen. 608.294 primitive Tripel mit a<=b und c<=2000 vollständig betrachtet, für zwei epsilon-Werte. Bei epsilon=1 ist der maximale Quotient 1/2, beim Tripel (1,1,2). Für epsilon=1/10 maximiert (3,125,128), rad=30, den exakten Quotienten c^10/rad^11 = 576460752303423488/8649755859375. Nur endliche Maxima; keine Aussage über größere c.

## Nächster Forschungsmeilenstein

1. Original-Comparator-Statements und die verifizierten Beweise auf einen festen Commit pinnen; nicht den alten November-Spiegel als gesamten Dezember-Beweis behandeln. Axiom-Audit und Definitionsgleichheit separat prüfen.
2. Lean-Modul für Delta-Identitäten und die Bewertungs-Kollisionsfamilie schreiben, gegen einen kompatiblen Mathlib-Pin bauen, Axiome ausgeben; lokale Tests sind kein Ersatz.
3. Das für abc erforderliche globale Höhen-/Witt-Nichtverschwindungslemma identifizieren. Erst danach untersuchen, ob der exakte lokale Weil-/Galois-Kern einen tatsächlichen Beweisschritt vereinfacht; gegen die externe Originalaussage formal vergleichen. Für ERH analog die globale Positivität/konvergente Euler- bzw. Weil-Form.
4. Eine bewiesene bessere Schranke oder eine formal äquivalente, kürzere Ableitung wäre ein echter Beitrag. Bis dahin ausschließlich als Brücke/Negativresultat dokumentieren, keine globalen Lösungs-, Prioritäts- oder Simulationshypothesenclaims. Keine QPU-Zeit erforderlich.
