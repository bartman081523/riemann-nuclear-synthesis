# ABC/Witt Phase 2 — verified valuation layer, global proof interface
Stand: 2027-01-02. Integrationsbasis: 07722fe353228a5c6c6c4f0a86052c9260475381. Kein Commit/Push. Kein globaler ABC-Beweis, kein neuer Copyright-Anspruch.

## 1. Was jetzt wirklich formal bewiesen ist

Das neue importfreie Lean-Modul Zeta23/Weil/WittValuationVerified.lean verwendet dieselbe positive ganze Zahl wie unser bisheriger Python-Baustein. Für p ≥ 2 definiert es:

    ExactPower p n k := p^k ∣ n ∧ ¬ p^(k+1) ∣ n
    signedDelta p n := ((n : Int) - (n : Int)^p)/(p : Int)
    deltaMagnitude p n := (n^p - n)/p

Für prime p ist ExactPower die übliche exakte p-adische Bewertung; die folgenden Teilresultate gelten sogar für alle ganzzahligen Basen p ≥ 2.

* **signedDelta_exactPower_drop:** Bei exakter Bewertung k+1 sinkt die Bewertung des Absolutbetrags der signedDelta auf k. Dies entspricht dem vorhandenen Python-Vorzeichen, nicht nur einer mod-p-Approximation.
* **iterDelta_exactPower:** j Iterationen des positiven Betrags reduzieren eine anfängliche Bewertung j+k präzise auf k.
* **residue_preserves_exactPower:** Wenn k < m, dann behält n mod p^m dieselbe exakte Bewertung k. Also genügt eine adaptive Tiefe m ≥ k+1.
* **no_fixed_residue_valuation:** Für kein festes m und keinen beliebigen Decoder f können alle exakten Bewertungen aus n mod p^m rekonstruiert werden. Der Kernbeweis nutzt p^m und p^(m+1), nicht bloß eine endliche Stichprobe.

Die übrigen 11 Theoreme (insgesamt 15) liefern die Faktoren-, Divisibilitäts-, Vorzeichen- und Modulo-Lemmata. Der Beweis der zentralen Absenkung folgt aus n=p^(k+1)u, p∤u:

    (n^p−n)/p = p^k u(n^(p−1)−1), und n^(p−1)≡0 (mod p).

Der letzte Faktor kann keine zusätzliche Teilbarkeit durch p erzeugen. Das ist elementare Zahlentheorie, keine Prioritätsbehauptung. Die Lean-Theoreme sind unbeschränkt über Nat quantifiziert, nicht nur getestete Beispiele. Die p-adische Ableitung hier ist eine integerwertige Spezialoperation für p|n; höhere rationale bzw. algebraische Witt-Jets und deren globale Höhen sind damit gerade nicht bewiesen.

**Kernelprüfung:** offizieller gepinnter Lean v4.33.0-rc2 (Commit d8b18978322de05a8f3dba51ef03cf5461676c17, SHA256 des heruntergeladenen Linux-Archivs 48010c7d6264dc992574e9b0e09ece1f9c648e8f5106066b2cdb6834a6a60a6c mit Release-API verglichen); lean -t 0 -o … und leanchecker Zeta23.Weil.WittValuationVerified erfolgreich. Alle 15 Axiom-Ausgaben enthalten ausschließlich propext und gegebenenfalls Quot.sound, weder sorryAx noch projektspezifische Axiome. Leanchecker ist eine zweite Kernel-Wiedergabe, nicht ein unabhängig implementierter mathematischer Prüfer. Die neue Datei importiert Mathlib nicht.

## 2. Unabhängige exakte Rechenbrücke und Grenzen

src/primequant/abc_witt_valuation.py bestimmt die Primfaktorprofile primitiver positiver ABC-Tripel. Für jede Primzahl p, die genau einen Term n aus {a,b,c} teilt, wird der lokale Bewertungsverlust durch modulare Potenzierung ohne riesige n^p-Potenzbildung bezeugt. Das liefert die exakte Identität

    abc = rad(abc) × Produkt_{p|abc} p^(v_p(n)−1).

Für einen Primfaktor liefert die adaptive Residuenfunktion einen exakten Wert, sobald die Tiefe größer als seine Bewertung ist. Bei gesättigter Nullrestklasse lautet die Antwort ausdrücklich unbekannt, nicht Null. Die neue Python-Rechnung gilt nur in ihrem angegebenen Definitionsbereich.

Explorativer Prüfplan: abc_witt_valuation_probe_plan_2027-01-02.json (SHA256 3f18a319764785470b31d6faa5b5f9a5dc0a0de97db2ce893b833d3f6bc77530), vor Ausführung festgelegt. Ausgänge: 608 direkte Delta-Vergleiche, 3.952 Präzisionsprüfungen, 9.974 primitive Tripel bis c=256 und 49.387 lokale Primfaktorwitnesses. Für p=999983, v_p(n)=12 wurde der Rückgang auf 11 mit modularer Rechnung nachgewiesen. Alle Prüfungen bestanden. Das alte Scan-Ergebnis bis c=2000 bleibt unverändert; dies ist keine neue globale Schranke und keine nummerierte EXP-Registrierung.

## 3. Nächstes präzises Beweisziel: die globale Höhenabschätzung

Für x=a/c mit primitiven positiven a+b=c seien h=log c und R=log rad(abc). Der wirklich fehlende Satz ist eine wirksame, von x unabhängige Höhenabschätzung. Als konkrete Vergleichsspezifikation dient im externen Proof-Baum die Aussage mul_absLogHeight₁_sub_logRadical_lt in [SlopeOne.lean](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Vojta/Abc/SlopeOne.lean). Über Q, nach den geprüften Hypothesen und korrekter Zuordnung der Definitionen, lautet die relevante Form

    512(ℓ+3)(h−R) < 3000h

für h oberhalb eines expliziten Schwellwerts. Die Diskriminantenbedingung verschwindet über Q. Wählt man ℓ so groß, dass η=3000/[512(ℓ+3)] ≤ ε/[2(1+ε)], ergibt sich oberhalb des Schwellwerts R > (1−η)h und damit (1+ε)R ≥ h. Unterhalb des Schwellwerts existiert eine endliche Suche. Dieser letzte **bedingte** Schluss ist einfach; die globale, gleichmäßige Schwellwertabschätzung zu beweisen ist der schwierige Teil. Die Identität abc=rad×excess begrenzt das Wachstum der excess-Faktoren nicht.

Die externe Referenz ist am Commit 6b1a33c1a32933e35fb9584b09ac00f74f4eea16 fixiert. Der Beweisbaum nutzt Lean v4.36.0, unser Korpus v4.33.0-rc2. Separate Toolchains/Checkouts verwenden, nicht die vorhandene Mathlib-Pinung still ändern. Diese Referenz wurde als Quelltext gelesen, hier nicht erneut vollständig gebaut.

Abhängigkeitsleiter:
1. [Atlas.exists_vanishingChain](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/WittVanishing/Main.lean) verbindet globale lokale Multiplikator-/Höhenbedingungen mit Witt-Verschwindung für beliebig große p.
2. [SlopeOne](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Vojta/Abc/SlopeOne.lean) zieht daraus plus Hilfspolynom- und Lemmata die wirksame Höhenabschätzung.
3. [Theorems.Abc.abc_explicit](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/Theorems/Abc.lean) liefert die konkrete rationale Aussage. Das separate [Originalstatement](https://github.com/AndrewVSutherland/alpoge-anon-claude/blob/main/statements/AbcInequalityRationals.lean) ist der semantische Comparator; dessen Challenge-sorry ist nicht der Lösungsbeweis.

Unser nächster Arbeitsauftrag ist eine **definitorisch exakte** Brücke zwischen unseren Integer-Residuen und einem konkret identifizierten Teil der externen Jet-/Filtrierungs-Dualität. Die externe Konstruktion nutzt Witt-Koordinaten bei einer großen Primzahl und Höhen über alle Stellen; unser δ_p bei jedem Primfaktor von abc ist noch nicht dieselbe Konstruktion. Keine Äquivalenz voraussetzen.

### Konkretes Vorhaben mit unseren Methoden

- Eine endliche Jet-/Filtrierungs-Schnittstelle aus exakten modularen Matrizen aufbauen, bei Präzision m nur nachweislich erhaltene Auswertungen J_m verwenden. Die 15 neuen Lemmata liefern dafür einen lokalen Präzisionsvertrag.
- Einen Kandidaten-P (etwa unseren Galois-Projektor) nur dann als Vereinfachung zulassen, wenn die benötigten Auswertungsfunktionale erhalten bleiben: J_m · P = J_m. Bei idempotentem P ist das äquivalent zu ker(P) ⊆ ker(J_m). Teste diese Gleichung exakt auf einer Basis, nicht mittels numerisch kleiner Singularwerte. **Negativkontrolle:** 3 unabhängige Auswertungen eines quadratischen Polynoms bei 0,1,2 für p>2 haben Rang 3; sie können nicht über eine Rang-2-Projektion faktorisieren. Unsere bisherige Rang-2-Kompression darf also nicht ohne weitere Struktur auf alle Jets übertragen werden.
- Formuliere den tatsächlichen gewählten externen Teilbeweis als Comparator mit identischen Definitionen. Erst danach versuche eine ersetzbare lineare algebraische Teilableitung. Für die spätere präzisions-unabhängige Aussage müssen die Größen-/Nenner-/Höhenkosten kontrolliert sein; m nur mit n wachsen zu lassen schließt den globalen Beweis nicht.
- Erhalte dabei die uniformen Quantoren über x, ℓ, Primzahlen und alle Stellen. Wenn diese Brücke misslingt, halte den Gegenbeweis/Informationsverlust fest; keine Umbenennung einer Annahme in ein Theorem und keine Übernahme eines kernelCertified-Labels für globale Aussagen.

Erfolgskriterium: ein formal bewiesenes Ersatzlemma, welches tatsächlich in der externen Abhängigkeitskette einsetzt und denselben oder einen besseren expliziten Höhenbound liefert. Ein Import des fremden gesamten ABC-Satzes wäre Reproduktion, nicht eigener Beweis.

## 4. Integrierbare Regression und historische Preregistrierungen

Die Live-Korpuszählung ist nach der Ergänzung 341 Dateien, 4.891 Theoreme, 791 Definitionen, unverändert 298 erfasste Prop-Annahmen, 0 sorry und 0 custom Axiome laut statischem Scanner. EXP 090–092 bleiben auf dem historischen 340-Dateien-Korpus mit 4.876 Theoremen eingefroren. tests/_gtw_snapshot.py projiziert bei diesen historischen Vergleichen ausschließlich das explizit geprüfte neue Modul mit 15 Theoremen, vier Definitionen und null neuen Annahmen heraus. Die Live-Tests scannen weiterhin **alle** Module, und die vorhandene CI entdeckt das neue importfreie *Verified.lean automatisch. Keine historischen Raw-, Result- oder Prereg-Dateien wurden geändert. Historische Runner sind auf der jeweiligen Revision erneut auszuführen, nicht auf einem gewachsenen Korpus als vermeintlich identischer Lauf.

102 gezielte Regressionstests bestanden, sechs wurden aus Gründen fehlender externer GTW-Korpora bzw. gepinntem Mathlib/Build-Artefakten übersprungen. Der neue Kernel-Replay wurde tatsächlich ausgeführt und bestanden. Sieben neue Tests; erwarteter Full-Collection-Wert 2314 = 2307+7. Volle CI auf dem Zielcheckout ist ausstehend und bleibt Pflicht.

Reproduktion:

    lean -t 0 zeta-23-lean-review/Zeta23/Weil/WittValuationVerified.lean
    python -m unittest tests.test_abc_witt_valuation -v
    python tools/abc_witt_valuation_probe.py
    python -m pytest -q -rs tests/test_abc_witt_bridge.py tests/test_abc_witt_valuation.py tests/test_zeta23_corpus_build.py tests/test_exp086_mathlib_contact.py tests/test_exp087_typeclass_bridges_and_accounting.py tests/test_gtw_transfer_discipline_090.py tests/test_gtw_backtranslation_091.py tests/test_gtw_network_transfer_092.py
