# EXP 085 — Audit des eigenen Lean-Korpus gegen „mehrere Kernel verifiziert"

**Stand:** 2026-12-13. Antwort auf die Frage: *was können wir mit unserem Mathlib-Fork
Neues machen?* — mit dem ehrlichen Zwischenschritt, zuerst zu messen, **was** unser
eigener Korpus eigentlich beweist.

> [!IMPORTANT]
> Dieses Experiment greift Riemann, RSA oder P-vs-NP **nicht** an. Es ist ein
> Provenienz-Audit: es misst, ob die Behauptung „mehrere Kernel verifiziert" für unseren
> eigenen Korpus zutrifft, und wie viel der Beweislast tatsächlich in Beweisen statt in
> Struktur-Annahmen liegt.

---

## 1. Warum dieses Experiment

Die Frage war, was wir mit dem Mathlib-Fork „Neues und völlig Neues" machen können. Bevor
man Neues baut, muss man wissen, was der Bestand trägt. Unser Korpus
`zeta-23-lean-review/Zeta23/Weil/*Verified.lean` trägt in den Docstrings Behauptungen wie
*„Zero `sorry`, zero Mathlib imports, verified under `lean -t 0`, `leanchecker`, and
`nanoda_bin`"*. Das ist eine prüfbare Aussage — also wird sie geprüft, nicht geglaubt.

---

## 2. Prereg (eingefroren vor der Messung)

| Feld | Wert |
|---|---|
| Datei | [`pt_lean_audit_085_prereg.json`](../pt_lean_audit_085_prereg.json) |
| SHA-256 | `08874fd3110de7d6471560245537e83c0a11bdf7966789b6ec0e81be7280eacd` |
| Korpus-SHA-256 | siehe `pt_lean_audit_085_raw.json` → `corpus.sha256` |
| Toolchain | `leanprover/lean4:v4.33.0-rc2` |
| Status | `PREREGISTERED_BEFORE_MEASUREMENT` |

Drei Arme, jeder mit expliziter Nullhypothese und fixierten Schwellen:

| Arm | Behauptung | Schwelle | Nullhypothese |
|---|---|---|---|
| **A** Kernel-Unabhängigkeit | Alle Theoreme werden von drei unabhängigen Kerneln akzeptiert | `max_errors ≤ 0` | Mindestens ein Kernel meldet einen Fehler |
| **B** Mathlib-Kontakt | Der Korpus hat messbaren Kontakt zu echten Mathlib-Typen | `min_imports ≥ 1` | Kein Import ⇒ kein Mathlib-Typ berührt |
| **C** Annahme-Last | Annahmen in Struktur-Feldern sind selten relativ zur Theoremzahl | `ratio ≤ 0.1` | Verhältnis ≥ 0.1 ⇒ Beweislast liegt in Annahmen |

> [!NOTE]
> Die Schwellen standen **vor** der Messung fest. Nach der Messung werden sie nicht
> angepasst — Einstufung statt Re-Decide. Das ist im Projekt etablierte Praxis.

---

## 3. Was gemessen wurde

Korpus: 7 Dateien, 149 Theoreme/Lemmata, 0 Importe.

### Arm A — drei Kernel, ein Urteil: **bestätigt**

| Kernel | Rolle | Ergebnis |
|---|---|---|
| `lean` | Elaborator + Kernel | exit 0, **0 Fehler**, 0 `sorry`-Warnungen |
| `leanchecker` | unabhängiges Re-Check der `.olean` | **exit 0** |
| `nanoda_bin` | externer Typechecker (Rust), eigener Kernel | **exit 0, 59 963 Deklarationen, 0 Typechecker-Fehler** |

Die Kette ist echt: `lean4export` erzeugt einen 6,5-Millionen-Zeilen-Export des gesamten
Prelude plus Korpus, `nanoda_bin 0.4.33` prüft ihn gegen einen **von Lean unabhängigen**
Kernel. Alle drei stimmen überein.

Das ist der Punkt, an dem die Docstring-Behauptung **stimmt**.

### Arm B — Mathlib-Kontakt: **widerlegt**

```
imports total = 0
mathlib_imports = []
```

Der Korpus importiert **nichts**. Keine der 149 Deklarationen referenziert einen
Mathlib-Typ. Konsequenz, nüchtern formuliert:

> „Von drei Kerneln verifiziert" ist wahr.
> „Gegen Mathlib verifiziert" ist es **nicht** — es gibt keinen Berührungspunkt.

Das ist kein Fehler, sondern eine Design-Entscheidung: die Dateien bauen bewusst
standalone (`StarMonoid`, `InvolutiveRing`, `CommStarRing` … statt `[Monoid R] [StarMul R]`).
Der Preis dieser Entscheidung ist Arm B.

### Arm C — Annahme-Last: **widerlegt**

| Größe | Wert |
|---|---|
| Strukturen | 13 |
| in Struktur-Feldern **angenommene** Propositionen | **50** |
| Theoreme/Lemmata | 149 |
| Verhältnis | **0.336** (Schwelle 0.1) |

Eine Proposition in einem Struktur-Feld wird nicht bewiesen, sondern **gefordert**. Wer
ein Theorem aufruft, das eine solche Struktur als Parameter nimmt, erbt die Annahmen.

Besonders deutlich in zwei Dateien:

| Datei | Strukturen | angenommene Props | Theoreme | Verhältnis |
|---|---|---|---|---|
| `MasterKernelVerified.lean` | 2 | 11 | 7 | **1.57** |
| `StarProjectionConj.lean` | 2 | 9 | 6 | **1.50** |
| `Kernel7UniversalVerified.lean` | 3 | 22 | 94 | 0.23 |
| `GoogolScaleVerified.lean` | 1 | 6 | 10 | 0.60 |
| `BSDModularVerified.lean` | 1 | 0 | 12 | 0.00 |
| `LanglandsReciprocityVerified.lean` | 2 | 0 | 8 | 0.00 |
| `ShorWeilVerified.lean` | 2 | 2 | 12 | 0.17 |

Bei `MasterKernelVerified` und `StarProjectionConj` gibt es **mehr Annahmen als Theoreme**.
Das heißt nicht, dass die Beweise falsch sind — sie sind kernel-korrekt. Es heißt, dass
die *Beweislast* überwiegend in den Hypothesen liegt, nicht in den Beweisen.

### Arm C, Zusatzbefund: Axiom-Audit-Abdeckung

Ein zweiter Blick auf denselben Korpus, der nicht im Prereg stand und deshalb **nicht**
eingestuft wird — er wird nur berichtet:

| Datei | Theoreme | `#print axioms` | Lücke |
|---|---|---|---|
| `Kernel7UniversalVerified.lean` | 94 | 25 | **69** |
| alle anderen (6 Dateien) | 55 | 55 | 0 |
| **Summe** | **149** | **80** | **69** |

Die Lücke ist **kein Defekt, sondern Design**: `Kernel7UniversalVerified.lean` enthält 94
Deklarationen, davon 25 tragende Ergebnisse und 69 interne Hilfslemmata (Zwischenschritte
der Gram-/Householder-Rechnung), die nicht einzeln auditiert werden. Die 80 auditierten
Deklarationen sind genau die in der Doku behaupteten Ergebnisse — die früher genannte
Zahl „55 Theoreme" zählt die 55 Deklarationen der **sechs kleineren** Dateien und lässt
`Kernel7` aus.

> [!NOTE]
> Damit ist die Diskrepanz zwischen „55 Theoremen" (im
> [`lean4_multi_kernel_verification_report.md`](lean4_multi_kernel_verification_report.md))
> und „149 Theoremen" (hier) aufgelöst: es sind zwei verschiedene Zählungen desselben
> Korpus. 149 = alle Deklarationen, 80 = die per `#print axioms` ausgewiesenen Ergebnisse,
> 55 = die Ergebnisse der sechs Dateien ohne `Kernel7`.

---

## 4. Einstufung

| Arm | Verdict |
|---|---|
| A | `H_LEAN_085_CONFIRMED_THREE_KERNELS_AGREE` |
| B | `H_LEAN_085_REFUTED_NO_MATHLIB_CONTACT` |
| C | `H_LEAN_085_REFUTED_HIGH_ASSUMPTION_LOAD` |

Ergebnisdatei: [`pt_lean_audit_085_results.json`](../pt_lean_audit_085_results.json)

> [!WARNING]
> Zwei von drei Armen sind widerlegt. Das ist das Ergebnis, nicht ein Zwischenstand.
> Die Verdicts bleiben stehen, auch wenn die Ursache in unserer eigenen
> Design-Entscheidung liegt (standalone statt Mathlib-Import).

---

## 5. Was daraus folgt — die ehrliche Antwort auf die Fork-Frage

Der Fork ermöglicht genau das, was ohne ihn nicht ginge: **den Korpus gegen echtes
Mathlib laufen zu lassen statt gegen selbstgebaute Strukturen.** Das ist der messbare
Unterschied, und er ist nicht kosmetisch:

| Ohne Fork | Mit Fork |
|---|---|
| `StarMonoid` (selbstgebaut, Annahmen als Felder) | `[Monoid R] [StarMul R]` aus Mathlib |
| `InvolutiveRing` | `StarRing` / `StarMul` |
| Annahmen in Strukturen, ungeprüft | Hypothesen, die Mathlib-Instanzen erfüllen müssen |
| 0 Importe | echter Import-Zwang |

Die konkrete nächste Arbeit ist damit **nicht** „mehr PRs", sondern:

1. **Instanziierung statt Neuformulierung.** `StarProjectionConj.lean` ist bereits
   Mathlib-frei nachgebaut — der Fork erlaubt, dieselben sechs Aussagen als
   `[Monoid R] [StarMul R]`-Theoreme zu schreiben und gegen echten Mathlib-Code zu
   prüfen. Das ist der Weg, auf dem aus „selbstgebaut" ein Mathlib-Beitrag wird.
2. **`#print axioms` als CI-Gate.** Der Axiom-Fußabdruck ist billig zu messen und
   teuer zu fälschen. Er gehört in die Prüfkette jedes Korpus, nicht nur in Docstrings.
3. **Die 50 Annahmen einzeln bewerten.** Für jede der 50 Propositionen in
   Struktur-Feldern ist die Frage: ist sie in Mathlib beweisbar? Wenn ja, verschwindet
   sie als Annahme. Wenn nein, ist sie die eigentliche Forschungsbehauptung — und
   gehört als solche benannt, nicht als Struktur-Feld versteckt.

---

## 6. Reproduktion

```bash
export PATH=/home/julian/.elan/bin:$PATH
cd /run/media/julian/ML4/riemann

# Rohdaten (Arm B + C sofort, Arm A mit --rebuild)
venv/bin/python pt_lean_audit_085.py --rebuild

# Einstufung gegen das eingefrorene Prereg
venv/bin/python pt_lean_audit_085_evaluate.py

# Provenienz-Tests
venv/bin/pytest tests/test_pt_lean_audit_085.py -q
```

Voraussetzungen: `lean` 4.33.0-rc2, `leanchecker`, `lean4export` 3.1.0, `nanoda_bin` 0.4.33
(alle über elan installiert). Der Export braucht ~350 MB in `/tmp`; der nanoda-Lauf
dauert rund 30 s.
