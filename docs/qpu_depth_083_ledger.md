# Experiment-Ledger 083 — Tiefenreduktion des Shor-Orakels (N = 15)

**0 QPU-Sekunden.** Reine Synthese- und Transpiler-Messung.
**Prereg:** `pt_qpu_depth_083_prereg.json`, SHA-256
`ed19e39a256857ae22e0aaffc6994aa1e079d68ea6dda481e3ba6375e8aacb70`

---

## 1. Ausgangslage: warum Tiefe und nicht Qubits

EXP 082 hat den echten Blocker lokalisiert. Qubit-Zahl ist für N = 15 kein
Problem (8 logische Qubits), Tiefe schon: 1 565 Layer gegen ein gemessenes
Kohärenz-Budget von **1 221** CZ-Layern. Für N = 21 sind es 62 205 Layer — 51×
über Budget. Mit mehr Qubits wäre nichts gewonnen, der Schaltkreis wäre nicht
kohärent ausführbar.

Zerlegung des N = 15-Schaltkreises: eine einzige kontrollierte Permutation
kostet 1 577 Tiefe, die gesamte inverse QFT(4) nur 60. **Die Permutation ist
der Schaltkreis.**

---

## 2. Der Hebel: die Permutation ist strukturell, nicht dicht

Der bisherige Bau übergab `U_{a,N}` als dichte `2^nw × 2^nw`-Matrix an
`UnitaryGate`. Qiskit synthetisiert das per Quantum Shannon Decomposition.
Gemessenes Skalierungsgesetz über `nw = 2..6` (kontrolliert, `ibm_fez`, opt 3):

| nw | dim | CZ | **CZ / dim²** |
|---|---|---|---|
| 2 | 4 | 1 | 0,06 |
| 3 | 8 | 88 | 1,38 |
| 4 | 16 | 444 | 1,73 |
| 5 | 32 | 1 937 | 1,89 |
| 6 | 64 | 8 047 | **1,96** |

`CZ/dim² → 2,0`. Das ist **Θ(4ⁿʷ)** — für jede dichte Permutation, unabhängig
davon, wie viele Zustände sie tatsächlich bewegt. Genau hier lag der
verschenkte Faktor.

### Der Befund

Für `N = 2ⁿʷ − 1` (Mersenne) ist die Multiplikation mit 2 **exakt eine
zyklische Bit-Rotation**:

```
x → 2x mod 15  ==  [((x << 1) | (x >> 3)) & 0xF]
```

Konkret: 1 → 2 → 4 → 8 → 1 (Ordnung 4), 15 ist Fixpunkt.

Eine Rotation ist ein Qubit-**Relabeling**. Kontrolliert wird daraus eine Kette
von Fredkin-Gates (CSWAP). Verifiziert am Operator, nicht behauptet:

```
Fredkin-Kette == dichte Matrix   →  np.allclose(Ua, Ub) == True
Tiefe 108 / 32 CZ   vs.   1729 Tiefe / 491 CZ
```

Das ist der gesamte Trick — und er ist strukturell, nicht numerisch.

---

## 3. Drei Arme, drei Vorhersagen, drei Falsifikatoren

### Arm A — Rotationsidentität genau für Zweierpotenzen

**Behauptung:** `x → a·x mod 15` ist eine Bit-Rotation **genau dann**, wenn
`a ∈ ⟨2⟩ = {1, 2, 4, 8}`.
**Falsifikator:** ein `a` außerhalb von ⟨2⟩, das als Rotation darstellbar ist,
oder ein `a` in ⟨2⟩, das es nicht ist.

| a | Rotation? | Shift | in ⟨2⟩? | Ordnung | stimmt |
|---|---|---|---|---|---|
| 2 | ja | 1 | ja | 4 | ✓ |
| 4 | ja | 2 | ja | 2 | ✓ |
| 8 | ja | 3 | ja | 4 | ✓ |
| 7 | nein | — | nein | 4 | ✓ |
| 11 | nein | — | nein | 2 | ✓ |
| 13 | nein | — | nein | 4 | ✓ |
| 14 | nein | — | nein | 2 | ✓ |

Der Shift ist der diskrete Logarithmus `log₂(a) mod 4` — die Rotationen bilden
eine zyklische Gruppe der Ordnung 4. **Verdikt:
`CONFIRMED_ROTATION_IFF_POWER_OF_TWO`.**

> [!NOTE]
> a = 11 ist die Basis aus EXP 082 und ausdrücklich **keine** Rotation. Die
> frühere „beste Wahl" (1565 Layer) ist für diesen Trick unbrauchbar. Das ist
> kein Rückschritt: der Trick liefert mit a = 4 deutlich mehr (298 Layer), a = 11
> war nur unter dem *dichten* Bau die günstigste Option.

### Arm B — Tiefe unter dem Kohärenz-Budget

**Behauptung:** der volle Shor-Schaltkreis (N = 15, nc = 8) mit struktureller U
bleibt unter 1 221 Layern.
**Falsifikator:** Tiefe > 1 221 für alle nicht-trivialen `a ∈ ⟨2⟩`.

| a | Ordnung | Qubits | **strukturell** | dicht | Faktor |
|---|---|---|---|---|---|
| 2 | 4 | 12 | **445** / 233 CZ | 3 151 / 993 | 7,1× |
| 4 | 2 | 12 | **298** / 183 CZ | 1 534 / 530 | 5,1× |
| 8 | 4 | 12 | **704** / 322 CZ | 3 102 / 979 | 4,4× |

Alle drei unter Budget. Bestes Ergebnis a = 4: **298 Tiefe gegen 1 221 Budget =
4,1× Reserve**, und 5,1× flacher als der dichte Bau.

Gegenüber dem tatsächlich gelaufenen EXP-082-Schaltkreis (1 565 Tiefe, a = 11):
**298 / 1 565 = 5,3× flacher.**

**Verdikt: `CONFIRMED_UNDER_COHERENCE_BUDGET`.**

### Arm C — die Grenze der Methode, gemessen

**Behauptung:** eine Rotationsdarstellung existiert **nur** für `N = 2ⁿʷ − 1`.
**Falsifikator:** ein Nicht-Mersenne-Modulus mit Rotationsdarstellung, oder ein
Mersenne-Modulus ohne.

| N | nw | Mersenne? | rotationale Basen | stimmt |
|---|---|---|---|---|
| 15 | 4 | ja | {2, 4, 8} | ✓ |
| 21 | 5 | nein | ∅ | ✓ |
| 35 | 6 | nein | ∅ | ✓ |
| 39 | 6 | nein | ∅ | ✓ |

**Verdikt: `CONFIRMED_MERSENNE_ONLY`.**

> [!IMPORTANT]
> **Das ist die ehrliche Grenze.** Die Reduktion gilt für Mersenne-Moduli. Sie
> ist **kein RSA-Angriff** und skaliert nicht auf RSA-2048, weil dort N kein
> Mersenne-Modulus ist. Arm C ist nicht Beiwerk, sondern die Messung, die
> verhindert, dass Arm B als Durchbruch fehlgelesen wird.

---

## 4. Ein echter Fehler, der fast durchgerutscht wäre

Der **erste Lauf dieses Experiments war falsch verdrahtet.** Die Sub-Schaltkreise
haben ihr Kontroll-Qubit auf Index `nw` (dem höchsten Bit). Eingefügt wurden sie
mit `[k] + range(nc, nc+nw)`, wodurch diese Kontrolle auf dem *Arbeits*- statt
dem *Zählregister* landete.

Der Schaltkreis war damit **genau zur Hälfte korrekt**:

| Verdrahtung | korrekte Basiszustände |
|---|---|
| `[k] + work` (Erstlauf, falsch) | **0,5000** exakt |
| `work + [k]` (korrigiert) | **1,0000** |

> [!CAUTION]
> Ein halb falsch verdrahteter Schaltkreis ist die gefährlichste Fehlerklasse:
> die Hälfte der Basiszustände stimmt, ein Statevector-Test auf einem einzelnen
> Zustand kann ihn übersehen — und die Tiefenmessung sieht völlig plausibel aus
> (445 → 298 Layer, nichts Verdächtiges). Aufgefallen ist es nur, weil der
> **exakte Operator** über alle 256 Basiszustände geprüft wurde.

Konsequenz für den Bau: `verify_wiring_operator()` prüft den gesamten
kontrollierten Teil gegen die erwartete Permutation
`|k⟩|w⟩ → |k⟩|a^k·w mod N⟩` und ist als Tor in den Runner eingebaut. Der Wert
`wiring_correct: true` steht im RAW. Der Defekt ist als Regressionstest
konserviert (`test_the_original_wiring_defect_is_reproducible`), damit er nicht
zurückkehren kann.

**Zweiter Fehler, kleiner:** der Verifier selbst hatte zunächst die
Bit-Reihenfolge verdreht (Zählregister auf hohen statt niedrigen Bits) und
zusätzlich `a^(2^k)` statt `a^k` erwartet. Das Zählregister kodiert `k` als
Produkt aller gesetzten Kontrollen. Beides korrigiert und gegen die
Operator-Matrix verifiziert.

---

## 5. Was gemessen wurde vs. was geschlossen wurde

**Gemessen (Operator-verifiziert, 0 QPU):**
- `x → 2x mod 15` ist eine Linksrotation der 4 Bit. Exakt.
- Fredkin-Kette == kontrollierte dichte Permutation. `np.allclose` == True.
- Verdrahtung: 256/256 Basiszustände korrekt.
- Tiefen/CZ für alle drei Basen, gegen `ibm_fez` transpiliert.

**Geschlossen (nicht gemessen):**
- Dass die Reduktion auf andere Mersenne-Moduli (31, 63, 127) übertragbar ist —
  Arm C zeigt nur, dass Nicht-Mersenne-Moduli ausscheiden. Eine Skalierung auf
  `nw = 5, 6` ist plausibel, aber **nicht** verifiziert; die Swap-Ketten wachsen
  linear in `nw`, die dichten Blöcke exponentiell — der Vorsprung sollte also
  wachsen, aber das ist eine Erwartung, keine Messung.
- Dass der flachere Schaltkreis auf echter Hardware ein besseres Signal liefert.
  Das ist die naheliegende Erwartung (weniger Depolarisierung), aber EXP 082 hat
  gezeigt, dass meine Tiefe→Signal-Rechnung um Faktor 3 daneben lag. **Nicht
  vorhersagen, messen.**

---

## 6. Reproduzierbarkeit

```
pt_qpu_depth_083.py            --freeze / --run / --decide, 0 QPU
pt_qpu_depth_083_prereg.json   Vorhersagen + Falsifikatoren, SHA-256 eingefroren
pt_qpu_depth_083_raw.json      Messung, inkl. wiring_check, keine Verdicts
pt_qpu_depth_083_results.json  Verdicts
tests/test_pt_qpu_depth_083.py 30 Tests
```

Die Tests rechnen die Kernbehauptungen **unabhängig** nach (Rotation,
Mersenne-Grenze, Verdrahtung, Tiefenordnung) und prüfen zusätzlich, dass kein
Artefakt einen RSA-Erfolg behauptet.

---

## 7. Offene Frage an den nächsten Schritt

Der strukturelle Schaltkreis für a = 4 ist mit 298 Layern **4,1× unter Budget** —
das ist reichlich Reserve für echte Hardware. Ein QPU-Lauf mit a = 4 würde die
Frage beantworten, die EXP 082 offen gelassen hat: ob der Faktor 5,3 in der Tiefe
sich in einen messbaren Gewinn an Signal umsetzt. Kostenschätzung: ~30 s von
578 s QPU-Zeit. **Das ist eine Entscheidung über deine Ressource — ich habe
nichts eingereicht.**
