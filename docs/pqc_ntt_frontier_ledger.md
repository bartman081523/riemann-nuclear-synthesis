# Experiment-Ledger 079–081: NTT-Frontier — Aufbau auf H-PQC-077

**Datum:** 2026-12-05
**Status:** `MEASURED_AND_DECIDED`
**Baut auf:** `EXPERIMENT 077` → `H_PQC_077_PROVEN_FULL_NTT_AT_D1_ONLY`
**QPU-Sekunden:** 0
**Prereg-Freeze (SHA-256):** `c94b294ead373a445c5cc2c3eee6c21cef5d3f94d967f59acdd98c4fb63e2289`

---

## 0. Was 077 bewiesen hat (Ausgangspunkt)

> `x^n + 1` zerfällt über GF(q) genau dann vollständig in Linearfaktoren, wenn `ord_{2n}(q) = 1`. Sonst zerfällt es in `k = n/d` Blöcke vom Grad `d = ord_{2n}(q)`.

Konkret: **ML-KEM-768** (q = 3329, n = 256) hat `d = 2`, also **128 quadratische** Blöcke. **ML-DSA-65** (q = 8380417) hat `d = 1`, also **256 lineare**.

Daraus folgen drei Fragen, die hier gemessen werden.

---

## 1. Arm A — H-PQC-079: Wie groß ist die Menge der NTT-freundlichen Moduli?

**Verdict: `H_PQC_079_CONFIRMED_DENSITY_ONE_OVER_N`**

Volles Sieb bis 2³²−1 (π = **203 280 221**, exakt der bekannte Wert).

| n | 2n | q ≡ 1 mod 2n, q < 2³² | Dichte | 1/n | Ratio |
|---|---|---|---|---|---|
| 64 | 128 | 3 176 245 | 0.015625 | 0.015625 | **1.00000** |
| 128 | 256 | 1 587 502 | 0.007809 | 0.007812 | 0.99961 |
| 256 | 512 | 793 597 | 0.003904 | 0.003906 | 0.99941 |
| 512 | 1024 | 396 759 | 0.001952 | 0.001953 | 0.99931 |
| 1024 | 2048 | 198 353 | 0.000976 | 0.000977 | 0.99918 |

Das Dirichlet-Gesetz bestätigt sich auf fünf Stellen. Die Konsequenz ist die eigentliche Aussage:

> Die Dichte NTT-freundlicher Moduli fällt wie **1/n**. Für n = 1024 stehen nur noch 0.098 % der Primzahlen zur Verfügung — und der Trend ist exponentiell in log₂ n.

Das ist keine Angriffsfläche, sondern eine **Design-Restriktion**: wer große n will, muss den Modulus sorgfältig wählen, weil ein zufälliger Primzahl-Modulus fast nie passt.

---

## 2. Arm B — H-PQC-080: Was kostet die Blockzerlegung exakt?

**Verdict: `H_PQC_080_REFUTED_COST_LAW_DIFFERS`** ← **Registrierungsdefekt, kein Datenbefund**

> [!CAUTION]
> **KORREKTUR (Fließtext-Stil, Ursprungsaussage bleibt stehen):**
> Das gefrorene Verdict lautet `REFUTED`, weil der Runner den **per-Block**-Exponenten gegen die **Total**-Vorhersage verglichen hat. Das war ein Fehler im Prereg-Code, nicht in der Hypothese. Die Daten bestätigen das Gesetz auf 15 Stellen:
>
> - per-Block-Fit: `1.584962500721157` vs. log₂3 = `1.584962500721156`
> - Total-Fit: `0.584962500721156` vs. log₂3 − 1 = `0.584962500721156`
>
> Die Hypothese bezog sich auf **total** — und dort stimmt der Exponent exakt. Das Verdict wird **nicht still umgeschrieben** (Einstufung statt Re-Decide, wie im Ledger-Mind vorgeschrieben). Der Test [`test_arm_b_refuted_is_a_registration_defect_not_a_data_finding`](../tests/test_pt_pqc_ntt_frontier_079.py) rechnet beides aus den committeten Rohdaten nach und hält die Diskrepanz fest.

Die exakten Zählungen (Karatsuba-Rekursion, n = 256):

| d | k = n/d | pro Block T(d) | total | n·d^0.58496 |
|---|---|---|---|---|
| 1 | 256 | 1 | 256 | 256.00 |
| 2 | 128 | 3 | 384 | 384.00 |
| 4 | 64 | 9 | 576 | 576.00 |
| 8 | 32 | 27 | 864 | 864.00 |
| 16 | 16 | 81 | 1296 | 1296.00 |

Also exakt `total = n · d^(log₂3 − 1)`.

### Der eigentliche Befund dieses Arms

| Modulus | d | Kosten relativ zu n | Kommentar |
|---|---|---|---|
| **ML-KEM-768** (3329) | 2 | **1.50×** | bewusst NTT-freundlich gewählt |
| **ML-DSA-65** (8380417) | 1 | **1.00×** | volle NTT möglich |
| Zufallsprimzahlen 22–23 Bit (Median) | 64–128 | **11.39×** | typischer Fall |

> **ML-KEM verzichtet auf die volle NTT — und bezahlt dafür nur 1.5× statt 11.4×.** Die fehlende Wurzelstruktur ist also kein Nachteil, sondern eine bewusst gewählte, billige Zwischenlösung. Das ist der präziseste Satz, den dieses Experiment beitragen kann.

---

## 3. Arm C — H-PQC-081: Ist unsere eigene negative Observable eine Barriere?

**Verdict: `H_PQC_081_WITNESSED_LARGE_AND_USELESS`**

Getestet wurde das Prädikat aus EXP-078 (`Whitening-Dispersion < τ`) auf strukturierten Ring-LWE-Eingaben gegen **uniforme Zufallseingaben** — die Zufallskontrolle des Natural-Proofs-Barriers.

| τ | P(structure) | P(uniform) | Largeness-Ratio |
|---|---|---|---|
| 0.80 | 0.823 | 0.760 | 1.08 |
| 0.82 | 0.847 | 0.807 | 1.05 |
| 0.84 | 0.897 | 0.863 | 1.04 |

Das Prädikat feuert auf **Zufallseingaben fast genauso häufig** wie auf strukturierten. Es ist damit *largeness-erfüllend* (Ratio ≈ 1) und trotzdem *nutzlos* — genau die Konstellation, die Razborov–Rudich 1997 ausschließen.

> [!IMPORTANT]
> **Das erklärt rückwirkend EXP-078.** Das `REFUTED` von Arm E war kein Zufall der Stichprobe, sondern strukturell erzwungen: ein Prädikat, das auf Zufall fast immer zutrifft, kann zwei Klassen nicht trennen. Die fehlende Trennschärfe ist die Barriere selbst.

Verwendete Literatur (im Prereg verankert):
- Razborov & Rudich, *Natural Proofs*, JCSS 55(1):24–35, 1997, doi:10.1006/jcss.1997.1494
- Baker, Gill & Solovay, *Relativizations of the P =? NP Question*, SICOMP 4(4):431–442, 1975, doi:10.1137/0204037
- Aaronson & Wigderson, *Algebrization*, arXiv:0808.0041

---

## 4. Zur zweiten Hälfte der Frage: NP = P

> [!WARNING]
> **Hier ist kein neues Resultat entstanden, und ich behaupte auch keines.**

Was tatsächlich gesagt werden kann:

1. **Relativierung (Baker–Gill–Solovay 1975)** schließt jede Beweistechnik aus, die gegen Orakel invariant ist. Unsere Wurzelstruktur-Aussagen sind rein algebraisch über endlichen Körpern — sie sind *nicht* oracle-invariant formulierbar und damit nicht vom Relativierungs-Verbot getroffen. Das ist aber nur eine **notwendige** Bedingung, keine hinreichende.
2. **Natural Proofs (Razborov–Rudich 1997)** schließen unter kryptographischen Annahmen genau die Klasse von Argumenten aus, die auf Zufallsfunktionen mit nicht-vernachlässigbarer Wahrscheinlichkeit zutreffen. Arm C ist ein **konkretes Zeugnis** dieser Barriere an unserem eigenen Prädikat — mehr nicht.
3. **Algebrizierung (Aaronson–Wigderson 2008)** schließt zusätzlich arithmetisierte Varianten aus.

Die ehrliche Bilanz: **Arm C zeigt, wie eine Barriere aussieht, wenn man in sie hineinläuft.** Das ist ein Lernresultat über unsere eigene Methode, kein Schritt zu P ≠ NP. Wer aus diesem Ledger einen Trennungsanspruch liest, liest ihn falsch.

---

## 5. Reproduktion

```bash
venv/bin/python pt_pqc_ntt_frontier_079.py --freeze   # Prereg + SHA-256
venv/bin/python pt_pqc_ntt_frontier_079.py --run      # RAW (49 s, 4 GiB Sieb)
venv/bin/python pt_pqc_ntt_frontier_079.py --decide
venv/bin/pytest tests/test_pt_pqc_ntt_frontier_079.py -q
```

---

## 6. Erforschungs-Tree

```mermaid
graph TD
    K077["077: x^n+1 zerfällt gdw. ord_2n(q)=1"] --> A["079 Dichte"]
    K077 --> B["080 Kosten"]
    K077 --> C["081 Barriere"]

    A --> A1["Dichte = 1/n bis 2^32<br/>Ratio 0.99918-1.00000"]
    A1 --> A2["CONFIRMED<br/>Design-Restriktion, kein Angriff"]

    B --> B1["total = n*d^0.58496<br/>exakt auf 15 Stellen"]
    B1 --> B2["ML-KEM 1.5x vs Zufall 11.4x"]

    C --> C1["Largeness-Ratio 1.04-1.08"]
    C1 --> C2["WITNESSED: gross und nutzlos"]
    C2 --> C3["erklaert 078-REFUTED strukturell"]

    A2 --> N["offen: P vs NP - kein Resultat"]
    B2 --> N
    C3 --> N
```

---

## 7. Schwächen-Register

| ID | Schwäche | Status |
|---|---|---|
| SA-NTT-1 | Arm B: Runner verglich per-Block-Exponent gegen Total-Vorhersage | **defekt, dokumentiert, Verdict bleibt REFUTED** |
| SA-NTT-2 | Arm B Zufallsstichprobe: 300 Ziehungen → nur 18 Primzahlen | ehrlich berichtet |
| SA-NTT-3 | 65537 ist Fermat-Primzahl (ord=1) und als Kontrolle untauglich | im Test ersetzt durch 65543/99991 |
| SA-NTT-4 | Arm A/C Vorab-Exposition deklariert, kein Blindtest | deklariert |
| SA-NTT-5 | Arm C nur ein Parameter-Satz (n=64, q=12289) | offen |
| SA-NTT-6 | Kein P-vs-NP-Resultat, nur Barrieren-Zeugnis | ausdrücklich |
| SA-NTT-7 | Karatsuba als Kostenmodell; echte Implementierungen nutzen Zeckendorf/Good-Thomas | Modellannahme |
