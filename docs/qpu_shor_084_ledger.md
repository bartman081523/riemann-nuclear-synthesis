# Experiment-Ledger 084 — Kauft Tiefenreduktion messbares Signal?

**Job:** `dc9ug4q47qes73bk8dn0` · **Backend:** `ibm_fez` · **Datum:** 2026-12-05
**Prereg:** SHA-256 `5df36a344a1cae953b6d1af594076b6ed15d4f11671c4852c263e4067fec523e`
**QPU-Zeit:** 9,8 s (Submit → Ergebnis), 2 Schaltkreise × 4000 Shots in **einem** Job

> [!IMPORTANT]
> **Kein RSA-Angriff.** Beide Arme faktorisieren N = 15 — öffentlich Bekanntes
> seit Vandersypen et al. 2001. Der Lauf sagt etwas über den Zusammenhang
> *Tiefe → Signal auf dieser Hardware*, nicht über die Faktorisierung von
> RSA-Moduli.

---

## 1. Das Design — warum dieser Vergleich sauber ist

EXP 083 hatte ein Ergebnis von 298 Layern (a=4, strukturell), aber nur gegen
einen *Transpiler-Lauf* gemessen. Die offene Frage war: setzt sich das in
echtem Signal um?

Der naive Weg — einfach a=4 strukturell laufen lassen und mit EXP 082
vergleichen — wäre **konfundiert**: andere Basis (4 statt 11), andere Tiefe,
andere CZ-Zahl. Man wüsste nicht, was den Unterschied macht.

Deshalb zwei Schaltkreise in **einem Job**, mit **identischem Ideal-Zustand**:

| | Arm S (strukturell) | Arm D (dicht) |
|---|---|---|
| Basis a | 4 | 4 |
| Ordnung r | 2 | 2 |
| Ideal-Peaks | {0, 8}, je 0,5 | {0, 8}, je 0,5 |
| Synthese | 6× CSWAP-Kette | dichte `UnitaryGate` (QSD) |
| **Tiefe** | **255** | **1543** |
| **CZ** | **93** | **452** |

Die Tiefe ist damit die **einzige** Variable. Der Unitäre-Beweis wurde vor dem
Submit als hartes Tor geprüft:

```
np.allclose(U_structural, U_dense) == True     max|ΔU| = 8,56·10⁻¹³
Verdrahtung: 256/256 Basiszustände korrekt
Ideal-Peak-Masse: 1,000000
```

Der Submit wäre bei Verletzung eines dieser Tore **abgebrochen** worden —
die Prüfungen stehen als `sys.exit` im Runner, nicht als Kommentar.

---

## 2. Vorhersagen (eingefroren vor Submit)

| Hypothese | Behauptung | Falsifikator |
|---|---|---|
| **H-084-A** | Peak-Masse(S) > Peak-Masse(D) | S ≤ D |
| **H-084-B** | Peak-Masse(S) > 0,9060 (Wert aus 082) | S ≤ 0,9060 |
| **H-084-C** | Peak-Masse(S) ∈ [0,881; 0,995] | außerhalb |

Das Modell hinter C ist **bewusst als schwach deklariert** — im Prereg steht
wörtlich, dass es an *einem* Datenpunkt kalibriert ist und in EXP 082 mit einem
anderen Modell um Faktor 3 daneben lag. Es ist eine Extrapolation, keine Theorie.

---

## 3. Ergebnis

| | Peak-Masse | z gegen Null | TV(ideal) | Balance | Ratio zu stärkstem Nebenbin |
|---|---|---|---|---|---|
| **S strukturell** | **0,9187** | 151,8 σ | **0,0812** | 0,891 | **51,8×** |
| **D dicht** | **0,7963** | 128,4 σ | 0,2037 | 0,845 | 12,7× |

**Δ = +0,1224, z = 15,90** (Zwei-Proportionen-Test, n = 4000 je Arm).

Rohdaten strukturell: k=0 → 1943, k=8 → 1732; stärkster Nebenbin k=12 → 71;
k=11 → **exakt 0**.

> [!NOTE]
> k = 11 fehlt in den Rohdaten des strukturellen Arms, weil Qiskit Bins mit
> 0 Counts weglässt. Das ist eine **echte Null**, kein Datenverlust: bei 0,919
> Peak-Anteil und nur 93 CZ ist ein leerer Nebenbin plausibel. Die Summe bleibt
> 4000/4000.

**Verdikte:**
- `H_QPU_084A` → **`CONFIRMED_DEPTH_BUYS_SIGNAL`**
- `H_QPU_084B` → **`CONFIRMED_BETTER_THAN_082`**
- `H_QPU_084C` → **`CONFIRMED_MODEL_BAND_HIT`**

---

## 4. Was das ehrlich *nicht* ist — der Gewinn ist asymmetrisch

Die drei „CONFIRMED" sehen stärker aus, als sie sind. Zwei Einschränkungen
müssen explizit dastehen:

### 4.1 Der Gewinn gegenüber EXP 082 ist knapp

| Vergleich | Δ | z |
|---|---|---|
| S vs. D (Designvergleich) | **+0,1224** | **15,90** |
| S vs. EXP 082 (a=11, 1565 Tiefe) | **+0,0127** | **2,01** |

Gegenüber dem bereits gelaufenen 082-Schaltkreis sind es **1,27 Prozentpunkte**
bei z = 2,01 — an der Grenze. Der Grund ist strukturell interessant: 082 hatte
mit a=11 nur **461 CZ** (weil `ord₁₁(15)=2` die Hälfte der Permutationen zu
Identität macht) und war damit schon nahe am Optimum. Die 5,3× Tiefenreduktion
aus 083 kauft gegen **diesen** Vergleichspunkt fast nichts.

Der große Gewinn liegt im S-vs-D-Vergleich: dort kostet die *gleiche* Operation
in dichter Synthese 452 statt 93 CZ.

### 4.2 Das Fehlermodell ist widerlegt, nicht bestätigt

| | Fehlmasse |
|---|---|
| S (93 CZ) | 0,0813 |
| D (452 CZ) | 0,2037 |
| EXP 082 (461 CZ) | 0,0940 |

Tiefenfaktor **6,05** → Fehlmassen-Verhältnis nur **2,51**. Das ist deutlich
**sublinear**. Meine lineare CZ-Skalierung traf das Band für S (vorhergesagt
0,981, gemessen 0,9187 — im Band, aber am unteren Rand) und **verfehlte es für
D klar** (vorhergesagt 0,9078, gemessen 0,7963).

> [!WARNING]
> Ein Modell, das einen von zwei Fällen trifft, ist nicht bestätigt — es ist
> **teilweise widerlegt**. `H_084_C` bleibt formal `CONFIRMED_MODEL_BAND_HIT`
> (der Prereg bezog sich nur auf Arm S), aber der Ledger hält fest: das Modell
> überschätzt den Nutzen der Tiefenreduktion deutlich. Beide Ausgänge stehen in
> `model_calibration_honesty`, keiner wird verschwiegen.

Zweiter Datenpunkt für dieselbe Beobachtung: 082 hatte **461 CZ → 0,0940**
Fehlmasse, D hat **452 CZ → 0,2037**. Praktisch identische CZ-Zahl, mehr als
doppelte Fehlmasse. Die CZ-Zahl allein erklärt das Signal also **nicht** — was
sonst (SX-Zahl? Layout? Kalibrierungsdrift zwischen den Läufen?) ist offen.

> [!TIP]
> Das ist die eigentlich interessante offene Frage aus diesem Lauf: die
> Fehlmasse folgt **nicht** der CZ-Zahl. Ein Nachfolgeexperiment müsste SX-
> und RZ-Zahlen sowie die Kalibrierung beider Zeitpunkte mit erfassen.

---

## 5. Was belegt ist und was nicht

**Belegt (aus diesen Rohdaten reproduzierbar):**
- Beide Arme sind unitär identisch (max|ΔU| = 8,6·10⁻¹³).
- Verdrahtung 256/256 korrekt.
- S: 0,9187 ± 0,0043 (Binomial), D: 0,7963, Δ = 0,1224 mit z = 15,90.
- Fehlmassen-Verhältnis 2,51 bei Tiefenfaktor 6,05 → sublinear.

**Nicht belegt:**
- Dass sich die Reduktion auf größere Moduli überträgt (083 Arm C: nur
  Mersenne-Moduli). **Kein RSA-Bezug.**
- Dass die sublineare Fehlmassen-Skalierung ein Gesetz ist — dafür sind es
  **zwei** Datenpunkte (082 und dieser Lauf) mit unterschiedlicher Basis.
- Dass die CZ-Zahl die richtige erklärende Variable ist — siehe §4.2.

---

## 6. Reproduzierbarkeit

```
pt_qpu_shor_084.py             --preflight / --freeze / --run / --decide
pt_qpu_shor_084_prereg.json    Vorhersagen, Tore, SHA-256 eingefroren
pt_qpu_shor_084_raw.json       rohe Counts beider Arme, keine Verdicts
pt_qpu_shor_084_results.json   Verdicts + Signifikanzen + model_calibration_honesty
tests/test_pt_qpu_shor_084.py  24 Tests
```

Die Tests rechnen Unitarität, Verdrahtung und alle berichteten Zahlen
unabhängig nach — einschließlich der Feststellung, dass das Modell für Arm D
das Band verfehlte und dass der Gewinn gegen 082 nur z = 2,01 beträgt.
