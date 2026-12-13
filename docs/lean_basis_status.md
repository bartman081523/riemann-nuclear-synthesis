# Die Lean-Basis — was jetzt bewiesen ist, und was nicht

**Stand:** 2026-12-13. Fortsetzung von
[EXP 085](lean_corpus_audit_085_ledger.md), das gemessen hat, wie viel unseres
Korpus tatsächlich bewiesen ist. Dieses Dokument hält fest, was daraus an
*Basis* geworden ist: was geschlossen wurde, was offen bleibt, und warum die
Grenze genau dort liegt.

> [!IMPORTANT]
> Dieses Dokument greift Riemann, RSA oder P-vs-NP nicht an. Es ist eine
> Bestandsaufnahme der eigenen Lean-Basis.

---

## 1. Der wichtigste Befund: ein `sorry` über einem falschen Satz

`Zeta23/Weil/MasterKernel.lean` trug ein `sorry` bei
`master_assembly_tight_bound`:

```
2 * c * r - (r + c^2 * b) = (∑ j, if m j = 1 then 3 else 4) + c^2 * b
```

Diese Aussage ist **falsch**, aus zwei unabhängigen Gründen:

1. **Der Trace-Beitrag der Paar-Blöcke fehlt.** Der Trace des Zertifikats ist
   `(∑ m_j) + c·b`, nicht `r`. Mit `r = 0`, `b = 1` ist die linke Seite `−4`
   und die rechte `4`.
2. **Jede Multiplizität `≥ 2` wird als doppelte Nullstelle bepreist.** Bei
   `r = 1`, `m = (2,)` ist die linke Seite `3` und die rechte `4`.

Für `c = 2` allein existieren **122 Gegenbeispiele**. Das `sorry` hat alle
verdeckt — der schlimmste mögliche Gebrauch eines `sorry`: die Datei sah fertig
aus, während sie etwas Unwahres behauptete.

> [!WARNING]
> Das ist kein Formfehler, sondern der Grund, warum ein `sorry` in einem
> *Satz* gefährlicher ist als in einem Beweis: der Satz wird von niemandem mehr
> geprüft, und die umgebende Prosa übernimmt seine Autorität.

---

## 2. Was jetzt bewiesen ist

Neu: [`Zeta23/Weil/MasterAssemblyVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/MasterAssemblyVerified.lean),
import-frei, damit `lean`, `leanchecker` und `nanoda_bin` es in Sekunden prüfen
können.

| Theorem | Aussage | Axiome |
|:---|:---|:---|
| `cert_eq_penalties` | `2c·tr − ‖·‖² = ∑_j k_c(m_j) + c²·b` für alle `c`, `b` und endliche Multiplizitäten-Listen | `[propext, Quot.sound]` |
| `old_form_refuted_no_pairs` | Der alte Satz scheitert bei `r=0, b=1` (`−4 ≠ 4`) | keine |
| `old_form_refuted_double_zero` | Der alte Satz scheitert bei `m=(2,)` (`3 ≠ 4`) | keine |
| `kc_two_one` / `kc_two_two` / `kc_three_three` | `k_2(1)=3`, `k_2(2)=4`, `k_3(3)=9` | keine |
| `cert_two_of_simple_and_double` | Das `c=2`-Zertifikat zählt einfache und doppelte Nullstellen | `[propext, Quot.sound]` |
| `kc_nonneg_of_le` | `k_c(m) ≥ 0` unter Lemma R's Rang-Schranke `m ≤ c` | `[propext, Quot.sound]` |

---

## 2b. Die zweite Lücke derselben Bauart: `p₀` war Prosa

Dieselbe Klasse von Lücke, ein anderer Ort. `Zeta23/PairCeiling/LawN256.lean`
notierte die Simple-Point-Fraktion der 256-periodischen Law **nur im Docstring**:

```
p₀ = 1 − a_N = 10909258999421303588095230195816054408197 /
               16000000000000000000000000000000000000000   (= 0.68182868746…)
```

`p₀` war nie eine Lean-Definition. Alles, was daran hängt — `LawN256_check`,
`RowCert`, die Ceiling-Arithmetik — ist kernel-geprüft **unter Voraussetzung
dieser Zahl**. Die Zahl selbst war Prosa, und damit ungeprüft.

Neu: [`Zeta23/PairCeiling/PairCeilingLawVerified.lean`](../zeta-23-lean-review/Zeta23/PairCeiling/PairCeilingLawVerified.lean),
import-frei, nur `decide`.

| Theorem | Aussage | Axiome |
|:---|:---|:---|
| `band_11` | `0.68182868746 ≤ p₀ < 0.68182868747` (11 Dezimalen, kreuzmultipliziert) | keine |
| `band_8` | `68.182865% ≤ p₀ < 68.182875%` | keine |
| `coprime` | `Nat.gcd p₀Num p₀Den = 1` — `p₀` liegt bereits gekürzt vor | keine |
| `compl_add` | `p₀Num + p₀Compl = p₀Den`, also `1 − p₀ = p₀Compl/p₀Den` exakt | keine |
| `compl_lt_num` / `compl_pos` | `a_N < p₀` und `a_N > 0`, also `0 < p₀ < 1` | keine |
| `below_five_sixths` / `above_two_thirds` | `2/3 < p₀ < 5/6` | keine |
| `p0_band_11` | dieselbe Bande in `Rat`-Form | `[propext, Classical.choice, Quot.sound]` |
| `ceiling_cross` | `1/393216 + 3/(512·10⁴⁰) = ceilingNum/ceilingDen` kreuzmultipliziert | keine |
| `ceiling_lt_25431316` | `1/(6·256²) + τ/512 < 2.5431316·10⁻⁶` | keine |
| `ceiling_gt_bare` | `τ/512` ist eine echte positive Korrektur | keine |
| `six_256_sq` | `6·256² = 393216` | keine |

Kernel-Status, lokal ausgeführt:

| Kernel | Ergebnis | In CI? |
|:---|:---|:---|
| `lean -t 0` | 0 Fehler, 0 `sorryAx` | ja |
| `leanchecker` | exit 0 | ja |
| `nanoda_bin` | 0 Typechecker-Fehler, exit 0 | **nein** |

> [!IMPORTANT]
> **CI fährt zwei der drei Kernel, nicht drei.** `nanoda_bin` und `lean4export`
> haben kein reproduzierbares Linux-Release (das letzte `nanoda_lib`-Release
> mit Assets, v0.2.0, ist älter als das Exporter-Protokoll). Die 28 betroffenen
> Tests **skippen** in CI mit der Begründung „nanoda_bin / lean4export not
> installed", statt grün zu lügen. Deshalb zeigt CI `2118 passed, 29 skipped`
> und lokal `2146 passed, 1 skipped` — gleiche Collection (2147), verschiedene
> Umgebung. Der dritte Kernel ist gemessen, aber nicht bei jedem Push.

> [!NOTE]
> **Was hier nicht bewiesen wird.** Dass `p₀` für das 256-periodische lineare
> Programm *optimal* ist, ist eine LP-Dualitätsaussage über die Zertifikatsdatei
> `cert_N256_blk_b128m.json` — die liegt nicht in diesem Repo. Und `EnclOK`,
> also dass die wahre Formfaktor-Funktion `S` in den 70-stelligen Enclosures
> liegt, ist außerhalb von Lean per Intervallarithmetik geprüft und geht
> stromabwärts als Hypothese ein. Dieses Modul macht die **Zahlen** echt, ohne
> die **Optimierung** als verifiziert auszugeben.

> [!TIP]
> **Warum `Rat`-Arithmetik hier über `Nat` läuft.** `decide` reduziert
> `Rat.divInt`, aber nicht `Rat`'s `+`, `-` oder `/`: die gehen über
> `Rat.normalize`, dessen `Decidable`-Instanz stecken bleibt. Selbst
> `3/1 − 1/1 = 2/1` scheitert an `decide`. Deshalb sind die Summen-Aussagen
> kreuzmultipliziert über `Nat` formuliert und die `Rat`-Aussagen nur zwischen
> zwei `Rat.divInt`-Literalen. Das ist gemessen, nicht angenommen.


Kernel-Status, lokal ausgeführt:

| Kernel | Ergebnis |
|:---|:---|
| `lean -t 0` | 0 Fehler, 0 `sorryAx` |
| `leanchecker` | exit 0 |
| `nanoda_bin` | 0 Typechecker-Fehler |

> [!NOTE]
> `nanoda_bin` druckt eine Zeile `Skipped exported but unpermitted axioms
> ["Lean.ofReduceNat", "sorryAx", "Lean.ofReduceBool"]`. Dieselbe Zeile
> erscheint für das bereits vorher existierende, `sorry`-freie
> `MasterKernelVerified.lean` — sie stammt aus der Lean-Prelude und nicht aus
> diesen Beweisen. Das ist gemessen, nicht angenommen.

---

## 3. Was offen bleibt, und warum

Zwei `sorry` bleiben in `Zeta23/Weil/Metaplectic.lean`:

| Theorem | Aussage | Status |
|:---|:---|:---|
| `galoisProjector_is_projector` | `Π_G * Π_G = Π_G` | numerisch exakt bestätigt für alle getesteten Primzahlen (`max|P²−P| = 0` bis auf 1.4e-17 bei `q=11`), Beweis fehlt |
| `stepanov_multiplicity_bound_exact` | `‖Π_G‖ ≤ 1` | offen |

Beide brauchen `Matrix (ZMod q) (ZMod q) ℂ`, also Mathlib. Ein lokaler
Mathlib-Build ist derzeit nicht möglich:

> [!CAUTION]
> Beide lokalen Mathlib-Checkouts (`ML4/riemann/mathlib4` und
> `ML6/mathlib4-work/mathlib4`) sind **gemischt**, und zwar exakt gleich:
> **7653 Oleans mit `4.37.0-rc1`, 1113 mit `4.37.0-rc2`** (gemessen aus den
> Olean-Headern, beide Checkouts 8766 Dateien). Mit dem rc1-Toolchain liest
> Lean `Matrix/Diagonal` (rc1) und scheitert erst an
> `Algebra/Algebra/Operations` (rc2); mit rc2 scheitert es sofort. Beide
> Toolchains lehnen die jeweils anderen Oleans mit `incompatible header` ab.
>
> Zusätzlich ist der elan-**Default** `v4.33.0-rc2`, während beide Checkouts
> `v4.37.0-rc2` deklarieren — `lake env` im ML4-Verzeichnis löst deshalb auf den
> ML6-Pfad auf.
>
> Ein Rebuild bräuchte den kompletten `build/`-Baum neu (7,5 GB). ML4 hat 5,7 GB
> frei, ML6 9,7 GB, `/home` 58 GB — in-place auf ML4 ist es **nicht** möglich.
> Das ist der gemessene Grund, warum die Basis dort endet.

> [!NOTE]
> `lake build <Modul>` hilft hier **nicht**: der Trace-Cache ist quelltextbasiert,
> nicht toolchain-basiert, also meldet `lake build` „Build completed
> successfully", ohne einen einzigen Olean-Header anzufassen. Das wurde geprüft
> und ist keine Lösung.

Das ist der ehrliche Grund, warum die Basis dort endet. Die Alternative — die
Aussage abstrakt über eine erfundene Struktur zu „beweisen", in der die
Idempotenz nur eine Längen-Aussage über Listen ist — wurde versucht und
**verworfen**: sie hätte wie ein Beweis ausgesehen, ohne einer zu sein. Das wäre
derselbe Fehler wie das `sorry`, das dieses Dokument eröffnet.

---

## 4. Was das für „mehrere Kernel verifiziert" bedeutet

Die Behauptung ist jetzt in zwei Teile zerlegt, die sich getrennt prüfen lassen:

* **Acht `*Verified.lean`-Module, import-frei.** Geprüft von `lean -t 0` und
  `leanchecker` in CI, bei jedem Push. Die Liste wird per `find` entdeckt, nicht
  aufgezählt — ein neues `*Verified.lean` ist ab dem Moment abgedeckt, in dem es
  landet, egal wo unter `Zeta23/`. Das ist der Teil, den die Docstrings
  behaupten, und er ist echt.
* **Der restliche Korpus (340 `.lean`-Dateien).** Braucht Mathlib plus neun
  gepinnte Abhängigkeiten. Wird in CI **nicht** gebaut, und der Job behauptet
  das auch nicht mehr.

Der frühere CI-Job versuchte `lake build Zeta23` und scheiterte an
`plausible: cloning ... fatal: could not read Username`. Das war ein Symptom:
der Job behauptete etwas, das die Docstrings nie gesagt haben.

---

## 5. Offene Punkte

| # | Punkt | Blockiert durch |
|:---|:---|:---|
| 1 | `galoisProjector_is_projector` beweisen | Mathlib-Rebuild (gemischte Oleans, 7,5 GB) |
| 2 | `stepanov_multiplicity_bound_exact` beweisen | dito; zusätzlich ist die Aussage forschungsnah, nicht arithmetisch |
| 3 | `master_spectral_deligne_bound` (in `MasterKernel.lean`) | dito; echte Analysis-Aussage |
| 4 | 50 angenommene Propositionen aus EXP 085 Arm C durchgehen | jede einzeln: „in Mathlib beweisbar" oder „das ist die eigentliche Forschungsbehauptung" |
| 5 | `p₀`-**Optimalität** für das 256-periodische LP | Zertifikatsdatei `cert_N256_blk_b128m.json` nicht im Repo; braucht LP-Dualität, nicht Arithmetik |
| 6 | `EnclOK` — wahre `S` liegt in den 70-stelligen Enclosures | Intervallarithmetik außerhalb von Lean; geht stromabwärts als Hypothese ein |
| 7 | Doku-Pfad `Zeta23/LinAlg/TightMult.lean` ist falsch | Lemma R steht in `Zeta23/ZeroSide/TightMult.lean` und ist dort **vollständig bewiesen** — nur der Pfad im Kompendium ist veraltet |
