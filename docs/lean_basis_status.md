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
> `ML6/mathlib4-work/mathlib4`) sind **gemischt**: 220 Oleans wurden mit
> `v4.37.0-rc1` gebaut, 180 mit `v4.37.0-rc2`. Der frühere rc2-Rebuild hat sie
> halb überschrieben, und beide Toolchains lehnen die jeweils anderen Oleans mit
> `incompatible header` ab. Ein Beweis gegen Mathlib braucht daher erst einen
> vollständigen Rebuild (~8890 Jobs).

Das ist der ehrliche Grund, warum die Basis dort endet. Die Alternative — die
Aussage abstrakt über eine erfundene Struktur zu „beweisen", in der die
Idempotenz nur eine Längen-Aussage über Listen ist — wurde versucht und
**verworfen**: sie hätte wie ein Beweis ausgesehen, ohne einer zu sein. Das wäre
derselbe Fehler wie das `sorry`, das dieses Dokument eröffnet.

---

## 4. Was das für „mehrere Kernel verifiziert" bedeutet

Die Behauptung ist jetzt in zwei Teile zerlegt, die sich getrennt prüfen lassen:

* **Sieben `*Verified.lean`-Module, import-frei.** Geprüft von `lean -t 0` und
  `leanchecker` in CI, bei jedem Push. Das ist der Teil, den die Docstrings
  behaupten, und er ist echt.
* **Der restliche Korpus (338 `.lean`-Dateien).** Braucht Mathlib plus neun
  gepinnte Abhängigkeiten. Wird in CI **nicht** gebaut, und der Job behauptet
  das auch nicht mehr.

Der frühere CI-Job versuchte `lake build Zeta23` und scheiterte an
`plausible: cloning ... fatal: could not read Username`. Das war ein Symptom:
der Job behauptete etwas, das die Docstrings nie gesagt haben.

---

## 5. Offene Punkte

| # | Punkt | Blockiert durch |
|:---|:---|:---|
| 1 | `galoisProjector_is_projector` beweisen | Mathlib-Rebuild (gemischte Oleans) |
| 2 | `stepanov_multiplicity_bound_exact` beweisen | dito; zusätzlich ist die Aussage forschungsnah, nicht arithmetisch |
| 3 | `master_spectral_deligne_bound` (in `MasterKernel.lean`) | dito; echte Analysis-Aussage |
| 4 | 50 angenommene Propositionen aus EXP 085 Arm C durchgehen | jede einzeln: „in Mathlib beweisbar" oder „das ist die eigentliche Forschungsbehauptung" |
