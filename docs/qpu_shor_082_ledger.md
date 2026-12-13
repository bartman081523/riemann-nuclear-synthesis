# Experiment-Ledger 082 — Erster echter QPU-Lauf des Shor-Orakels

**Job:** `dc9te6i47qes73bk779g` · **Backend:** `ibm_fez` · **Datum:** 2026-12-05
**Schaltkreis:** N = 15, a = 11, n_work = 4, n_count = 4 (8 logische Qubits)
**Tiefe:** 1565 · **CZ:** 461 · **Shots:** 4000 · **QPU-Zeit:** ~30 s von 578 s verfügbar

> [!IMPORTANT]
> Das ist **kein RSA-Angriff**. N = 15 ist öffentlich Bekanntes und wird seit
> 2001 auf echter Hardware faktorisiert (Vandersypen et al., Nature 414, 883).
> Der Lauf ist eine **Positivkontrolle** unseres eigenen Orakels: er zeigt, dass
> die Konstruktion auf echter Hardware ein messbares Signal liefert. Mit
> `ord₁₁(15) = 2` ist a = 11 der *günstigste* Fall, nicht der schwierigste.

---

## 1. Warum dieser Lauf überhaupt möglich war

Alle bisherigen „QPU"-Ergebnisse des Projekts waren Statevector- oder
Aer-Simulationen. `pt_shor_ququint.py` (EXP 037) enthält **null Qiskit-Code**.
Der Sprung auf echte Hardware verlangt drei Dinge, die alle gemessen wurden:

| Größe | Wert | Quelle |
|---|---|---|
| Backends | 3 (`ibm_fez`, `ibm_kingston`, `ibm_marrakesh`), je 156 Qubit, alle `active` | Live-Abfrage |
| T1 / T2 Median (`ibm_fez`) | 126,07 µs / 83,07 µs | Kalibrierung |
| CZ-Gate-Zeit | 68 ns | Kalibrierung |
| **Kohärenz-Budget** | 83 000 ns / 68 ns = **1 221 CZ-Layer** | abgeleitet |

Die entscheidende Zahl ist die letzte: sie ist das Tiefen-Budget, gegen das
jeder Kandidaten-Schaltkreis geprüft werden muss. Qubit-Zahl ist hier **nicht**
der Engpass.

---

## 2. Vorab-Registrierung — und wo sie falsch lag

Der Prereg wurde **vor** dem Submit eingefroren (`pt_qpu_shor_082_prereg.json`,
Status `PREREGISTERED_BEFORE_SUBMIT`).

**Registrierte Vorhersage:** beide Peaks zusammen in `[0.20, 0.60]`.
**Begründung:** 1,28× über dem T2/CZ-Budget, plus ~0,25 % median CZ-Fehler über
461 CZ → Überleben grob `e^{-1,15} ≈ 0,3`.
**Falsifier:** wenn die Peak-Bins nicht über dem uniformen Erwartungswert
`2/16 = 0,125` liegen, gilt `H-QPU-082_REFUTED_ON_HARDWARE`.

**Gemessen: 0,9060.**

> [!WARNING]
> Das registrierte Band wurde **verfehlt** — und zwar nach oben. Meine
> a-priori-Schätzung war zu pessimistisch um mehr als den Faktor 3. Der
> Falsifier wurde **nicht** ausgelöst. Das ist keine Bestätigung der Vorhersage;
> es ist eine falsche Vorhersage mit einem Ergebnis, das die interessantere
> Richtung zeigt. Beides wird so festgehalten.

Der Grund für die Fehlschätzung ist lehrreich: ich habe Depolarisierung als
*Amplituden*-Dämpfung über die ganze Tiefe gerechnet, aber die beiden Peaks
tragen zusammen 90 % der Masse, und Fehler streuen vor allem in die 14
Nicht-Peak-Bins, statt die Peaks zu zerstören. Die Rechnung war strukturell
falsch, nicht nur zahlenmäßig daneben.

---

## 3. Rohdaten (alle 16 Bins, 4000 Shots)

| k | Counts | Anteil | | k | Counts | Anteil |
|---|---|---|---|---|---|---|
| **0** | **1820** | **0,4550** | | 8 | **1804** | **0,4510** |
| 1 | 83 | 0,0208 | | 9 | 72 | 0,0180 |
| 2 | 11 | 0,0028 | | 10 | 25 | 0,0063 |
| 3 | 7 | 0,0018 | | 11 | 6 | 0,0015 |
| 4 | 30 | 0,0075 | | 12 | 36 | 0,0090 |
| 5 | 16 | 0,0040 | | 13 | 28 | 0,0070 |
| 6 | 11 | 0,0028 | | 14 | 12 | 0,0030 |
| 7 | 22 | 0,0055 | | 15 | 17 | 0,0043 |

Erwartete Peaks für `r = 2`, `Q = 16`: `s·Q/r` für `s = 0, 1` → **k ∈ {0, 8}**. ✓

---

## 4. Kennzahlen (aus den Rohdaten reproduzierbar)

| Größe | Wert | Lesart |
|---|---|---|
| Peak-Masse | 3624 / 4000 = **0,9060** | beide Peaks zusammen |
| z gegen Null (`p = 2/16`) | **149,4 σ** | µ = 500, σ = 20,92 |
| z pro Peak-Bin gegen `1/16` | 102,6 σ / 101,5 σ | einzeln |
| **ein** Peak gegen Uniform-Bin | **7,25×** | 1812 / 250 |
| beide Peaks gegen stärkstes Nicht-Peak-Bin | **43,7×** | 3624 / 83 |
| Peak-Balance | 0,9912 | min/max |
| TV(ideal, gemessen) | **0,0940** | Ideal = {0: 0,5; 8: 0,5} |

> [!CAUTION]
> Die oft zitierte Zahl **43,7× bezieht sich auf die Summe beider Peaks** gegen
> das stärkste *Nicht-Peak*-Bin. Pro Peak sind es 7,25× gegen ein Uniform-Bin und
> 21,9× gegen ein mittleres Nicht-Peak-Bin. Die drei Zahlen dürfen nicht
> vertauscht werden; `test_single_peak_ratio_is_reported_correctly` hält die
> Unterscheidung fest.

**Verdikt:** `H-QPU-082_SIGNAL_PRESENT_BAND_MISSED`.

---

## 5. Was das *nicht* zeigt — die RSA-Lücke in Zahlen

| Größe | Verfügbar | Für RSA-2048 nötig | Faktor |
|---|---|---|---|
| Physische Qubits | 156 | ~20 000 000 | **128 205×** zu wenig |
| Logische Qubits | 0 (keine Fehlerkorrektur) | ~6 200 | — |
| Laufzeit | ~µs Kohärenz | 8 Stunden | — |
| Toffoli-Gates | — | ~2,7·10⁹ | — |

Quelle: Gidney & Ekerå, *How to factor 2048 bit RSA integers in 8 hours using
20 million noisy qubits*, Quantum 5, 433 (2021), arXiv:1905.09749.

Ohne Fehlerkorrektur gilt die harte Grenze `2n + 3 ≤ 156` → **n ≤ 76 Bit**.
Das ist weit unter jeder realen RSA-Größe und selbst unter RSA-512 (155 Bit).

---

## 6. Der echte Blocker ist die Tiefe, nicht die Qubit-Zahl

Das ist der eigentliche Befund dieses Experiments. Gemessen (Transpilation für
`ibm_fez`, `optimization_level=3`):

| Schaltkreis | Tiefe | CZ | × Budget (1221) |
|---|---|---|---|
| N = 15, a = 11 | **1 565** | 461 | **1,28×** |
| N = 15, a = 7 | 3 142 | 993 | 2,57× |
| N = 21, a = 2 | 62 205 | 17 877 | **51,0×** |
| N = 25, a = 2 | 74 726 | 22 111 | 61,2× |
| N = 27, a = 2 | 69 981 | 20 220 | 57,3× |
| N = 33, a = 2 | 310 871 | 88 660 | 254,6× |
| N = 35, a = 2 | 312 296 | 89 135 | 255,8× |
| N = 39, a = 2 | 311 723 | 89 125 | 255,3× |

Schon N = 21 — der nächste sinnvolle Testfall — liegt **51× über dem Budget**.
Bei N = 33 sind es 255×. Mit mehr Qubits wäre nichts gewonnen: der Schaltkreis
wäre nicht kohärent ausführbar. Das begründet, warum EXP 083 nicht nach mehr
Qubits, sondern nach weniger Tiefe gesucht hat.

Zerlegung für N = 15: eine einzige kontrollierte Permutation kostet 1 577 Tiefe
/ 432 CZ, die gesamte inverse QFT(4) dagegen nur 60 Tiefe / 16 CZ. **Die
Permutation ist praktisch der ganze Schaltkreis.**

---

## 7. Warum a = 11 die bisher beste Wahl war

`ord₁₁(15) = 2`, und `11^(2^k) mod 15 = 1` für alle `k ≥ 1`. Damit werden nur
2 der 4 kontrollierten Permutationen überhaupt emittiert (der Rest ist
Identität und fällt weg). Das erklärt den Faktor ~2 zwischen a = 11 (1565) und
a = 7 (3142) rein strukturell — nicht durch Glück beim Transpiler.

---

## 8. Abgrenzung zu NP vs. P

**Kein Resultat, und absichtlich keines.** Eine endliche Messung an einem
156-Qubit-Gerät kann keine Aussage über eine Komplexitätsklassen-Trennung
stützen: eine Trennung ist eine Aussage über *alle* Instanzen jeder Größe, ein
QPU-Lauf ist ein Datenpunkt endlicher Größe. Was hier sauber festgehalten
werden kann, sind Barrieren — siehe `pqc_ntt_frontier_ledger.md` (§5) für die
drei belegten: Relativierung (Baker–Gill–Solovay 1975), Natural Proofs
(Razborov–Rudich 1997), Algebrisierung (Aaronson–Wigderson 2008).

---

## 9. Reproduzierbarkeit

```
pt_qpu_shor_082_prereg.json   Vorhersage, eingefroren vor Submit
pt_qpu_shor_082_job.json      job_id, backend, depth, cz, shots
pt_qpu_shor_082_raw.json      rohe Counts, keine Verdicts
tests/test_pt_qpu_shor_082.py 15 Tests (Struktur + Kennzahlen-Nachrechnung)
```

Die Tests sind **Struktur**-Tests, keine Nachmessung: die QPU-Daten sind ein
einmaliges Ereignis. Sie sichern Prereg-Disziplin, Vollständigkeit, die
Abwesenheit von Verdicts im RAW und die Reproduzierbarkeit jeder berichteten
Zahl aus den Rohdaten — einschließlich der Feststellung, dass das registrierte
Band verfehlt wurde.
