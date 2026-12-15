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

## 2c. Die dritte Lücke: `Π_G` war ein Projektor ohne Beweis

`Zeta23/Weil/Metaplectic.lean` definierte

```
Π_G = (1 / (q - 1)) • ∑ a : (ZMod q)ˣ, M_a        mit   M_a x y = 1 ⟺ a*y = x
```

und behauptete `Π_G * Π_G = Π_G` hinter einem `sorry`. Das war die letzte
strukturelle Lücke der metaplektischen Kette: `MasterKernel` und
`MasterAssembly` behandeln `Π_G` beide als Projektor, geprüft hatte es niemand.

Neu: [`Zeta23/Weil/GaloisProjectorVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/GaloisProjectorVerified.lean).

| Theorem | Aussage | Axiome |
|:---|:---|:---|
| `dilation_mul` | `M_a * M_b = M_(a*b)` | `[propext, Classical.choice, Quot.sound]` |
| `sum_dilation_mul` | `∑_b M_(a*b) = ∑_c M_c` | dito |
| `dilationSum_mul_self_general` | `S * S = (card units) • S` für **jedes** `q` mit `[NeZero q]` | dito |
| `galoisProjector_mul_self` | `Π_G * Π_G = Π_G` | dito |

**Die mathematische Pointe: die Idempotenz ist Gruppen-Mittelung, keine
Arithmetik.** `Π_G` ist der Reynolds-Operator von `(ZMod q)ˣ`, der auf `ZMod q`
wirkt. Der Beweis ist vier Zeilen Algebra:

1. `M_a * M_b = M_(a*b)` — Dilatation ist ein Homomorphismus.
2. `∑_b M_(a*b) = ∑_c M_c` — `Equiv.mulLeft a` ist eine Bijektion der Einheiten.
3. Also `S * S = (card units) • S` mit `S = ∑_a M_a`.
4. Mit `c = 1/(q-1)`: `(c•S)*(c•S) = (c*c*(q-1))•S = c•S`.

> [!IMPORTANT]
> **Schritt 3 braucht keine Primalität — gemessen, nicht angenommen.**
> `dilationSum_mul_self_general` ist unter `[NeZero q]` allein bewiesen. Die
> Primheit liefert nur zwei Zahlen: `Fintype.card (ZMod q)ˣ = q - 1`
> (`ZMod.card_units`) und `(q-1 : ℂ) ≠ 0` (aus `2 ≤ q`). Wer also fragt, ob die
> Primhypothese versteckte Algebra leistet: sie tut es nicht.

Verifikation gegen den **gepinnten** Rev `51e6992e` / `v4.33.0-rc2`:

```
cd /home/julian/mathlib-pinned && lake env lean -t 0 \
  /run/media/julian/ML4/riemann/zeta-23-lean-review/Zeta23/Weil/GaloisProjectorVerified.lean
```

`EXIT=0` in 17,6 s, keine Warnung, `#print axioms` auf allen vier Theoremen
ergibt exakt `[propext, Classical.choice, Quot.sound]`. Kein `sorry`.

> [!WARNING]
> **Der `sorry`-Guard in CI war wirkungslos — und das betraf beide Lean-Jobs.**
> `lean -t 0` meldet ein `sorry` als **Warnung** („declaration uses `sorry`")
> und beendet mit **exit 0**; `sorryAx` erscheint in dieser Ausgabe **nie**.
> Gemessen an einem Modul mit durch `sorry` ersetztem Beweis: exit 0, eine
> Warnungszeile, null Treffer für `sorryAx`. Beide Jobs prüften nur auf
> `sorryAx`, waren also grün auf einer Datei voller `sorry`. Jetzt wird auf
> beide Schreibweisen geprüft (`declaration uses .sorry.|sorryAx`), und ein
> Test pinnt das.

---

Ein `sorry` bleibt in `Zeta23/Weil/Metaplectic.lean`:

| Theorem | Aussage | Status |
|:---|:---|:---|
| `stepanov_multiplicity_bound_exact` | `‖Π_G‖ ≤ 1` | offen; Aussage zudem verdächtig (siehe unten) |

`galoisProjector_is_projector` ist **geschlossen** — siehe Abschnitt 2c.

> [!CAUTION]
> **Korrektur 2026-12-13: der Rebuild ist möglich, nur nicht auf ML4/ML6.**
> Der Absatz unten behauptet, ein Mathlib-Build sei generell unmöglich. Das
> war der Stand, bevor `/home` geprüft wurde. Gemessen:
>
> | Ort | Frei | Rebuild möglich |
> |:---|:---|:---|
> | `/run/media/julian/ML4` | 5,7 GB | nein (Build braucht 7,5 GB) |
> | `/run/media/julian/ML6` | **687 MB** | nein — die Platte ist zu 100 % voll |
> | `/home` (`/dev/sdd4`) | 58 GB | **ja** |
>
> `/home/julian/mathlib-pinned` ist ein Worktree des **gepinnten** Revs
> `51e6992e` (Toolchain `v4.33.0-rc2`, exakt der Pin in
> `zeta-23-lean-review/lean-toolchain`). `lake exe cache get` hat 8681 Dateien
> / 8313 Oleans / 7,2 GB in rund 2,5 min geholt. Damit sind die Module, die
> Mathlib importieren, erstmals wirklich prüfbar — und der Beweis aus 2c hält
> gegen genau diesen Stand.

> [!NOTE]
> **Warum die beiden Media-Platten-Checkouts unbrauchbar sind** (gemessen, gilt
> für `ML4/riemann/mathlib4` und `ML6/mathlib4-work/mathlib4`, beide exakt
> gleich): **7653 Oleans mit `4.37.0-rc1`, 1113 mit `4.37.0-rc2`** (aus den
> Olean-Headern gelesen, je 8766 Dateien). Mit dem rc1-Toolchain liest Lean
> `Matrix/Diagonal` (rc1) und scheitert erst an `Algebra/Algebra/Operations`
> (rc2); mit rc2 scheitert es sofort. Beide Toolchains lehnen die jeweils
> anderen Oleans mit `incompatible header` ab. Zusätzlich ist der
> elan-**Default** `v4.33.0-rc2`, während beide Checkouts `v4.37.0-rc2`
> deklarieren — `lake env` im ML4-Verzeichnis löst deshalb auf den ML6-Pfad auf.
> Ein Rebuild in-place bräuchte 7,5 GB, die dort nicht frei sind.

> [!NOTE]
> `lake build <Modul>` hilft hier **nicht**: der Trace-Cache ist quelltextbasiert,
> nicht toolchain-basiert, also meldet `lake build` „Build completed
> successfully", ohne einen einzigen Olean-Header anzufassen. Das wurde geprüft
> und ist keine Lösung.

Das ist der ehrliche Grund, warum die Basis an dieser Stelle endet. Die
Alternative — die Aussage abstrakt über eine erfundene Struktur zu „beweisen",
in der die Idempotenz nur eine Längen-Aussage über Listen ist — wurde versucht
und **verworfen**: sie hätte wie ein Beweis ausgesehen, ohne einer zu sein. Das
wäre derselbe Fehler wie das `sorry`, das dieses Dokument eröffnet.

### 3b. `stepanov_multiplicity_bound_exact` — die Aussage ist verdächtig

Die verbleibende `sorry` in `Metaplectic.lean` ist nicht nur unbewiesen, sie
sieht **falsch formuliert** aus: die Hypothese `galoisProjector * v = v` wird in
der Konklusion `‖Π_G‖ ≤ 1` nicht verwendet, und `L = Nat.sqrt q` kommt nur als
unbenutzte Grösse vor. Das ist dieselbe Bauart wie `master_assembly_tight_bound`
in Abschnitt 1 — eine Aussage, deren Hypothese nichts trägt. Sie wird hier
**nicht** als bewiesen geführt und **nicht** durch ein `sorry` geglättet.

---

## 4. Was das für „mehrere Kernel verifiziert" bedeutet

Die Behauptung ist jetzt in **drei** Teile zerlegt, die sich getrennt prüfen lassen:

* **Acht `*Verified.lean`-Module, import-frei.** Geprüft von `lean -t 0` und
  `leanchecker` in CI, bei jedem Push. Die Liste wird per `find` entdeckt, nicht
  aufgezählt — ein neues import-freies `*Verified.lean` ist ab dem Moment
  abgedeckt, in dem es landet, egal wo unter `Zeta23/`.
* **Ein `*Verified.lean`-Modul mit Mathlib-Import**
  (`GaloisProjectorVerified`). Geprüft in einem eigenen CI-Job gegen den
  **gepinnten** Mathlib-Rev, mit `actions/cache` auf `.lake`. Das ist der Teil,
  der vorher an "kein Mathlib auf dem Runner" gescheitert wäre.

  Die Partitionierung ist ein einziges objektives Kriterium: enthält die Datei
  eine Zeile `^import Mathlib`? Genau ein Job deckt jede Datei ab, beide Jobs
  scheitern bei leerer Auswahl, und ein Test
  (`test_jedes_verified_modul_ist_genau_einmal_zugeordnet`) pinnt die
  Vollständigkeit. Ohne diesen Test wäre `GaloisProjectorVerified.lean` beim
  Landen in den import-freien Job gefallen und hätte ihn rot gemacht — oder,
  bei expliziter Liste, wäre es von niemandem geprüft worden.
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
| 1 | ~~`galoisProjector_is_projector` beweisen~~ | **erledigt** — `GaloisProjectorVerified.galoisProjector_mul_self`, siehe 2c |
| 2 | `stepanov_multiplicity_bound_exact` beweisen | **Aussage zuerst prüfen** (3b): die Hypothese trägt die Konklusion nicht. Kein Mathlib-Blocker mehr. |
| 3 | `master_spectral_deligne_bound` (in `MasterKernel.lean`) | echte Analysis-Aussage; Mathlib steht jetzt bereit (`/home/julian/mathlib-pinned`) |
| 4 | 50 angenommene Propositionen aus EXP 085 Arm C durchgehen | jede einzeln: „in Mathlib beweisbar" oder „das ist die eigentliche Forschungsbehauptung" |
| 5 | `p₀`-**Optimalität** für das 256-periodische LP | Zertifikatsdatei `cert_N256_blk_b128m.json` nicht im Repo; braucht LP-Dualität, nicht Arithmetik |
| 6 | `EnclOK` — wahre `S` liegt in den 70-stelligen Enclosures | Intervallarithmetik außerhalb von Lean; geht stromabwärts als Hypothese ein |
| 7 | Doku-Pfad `Zeta23/LinAlg/TightMult.lean` ist falsch | Lemma R steht in `Zeta23/ZeroSide/TightMult.lean` und ist dort **vollständig bewiesen** — nur der Pfad im Kompendium ist veraltet |
| 8 | ~~`Metaplectic.lean` trägt noch `sorry` bei `galoisProjector_is_projector`~~ | **erledigt** — Brücke `galoisProjector_eq_verified`, Beweis in derselben Datei, siehe Abschnitt 6 |
| 9 | 7 von 328 Modulen werden von **keinem** CI-Job geprüft | `Metaplectic`, `MasterKernel`, `StarProjectionConj`, `MediumPNT`, `MellinCalculus`, `SmoothExistence`, `Mathlib/…/Support` — siehe Abschnitt 6.4 |

---

## 6. Der Korpus baut — und was das über die CI verrät

**Stand 2026-12-13, gemessen.** Bis hierher stand in diesem Dokument, der Korpus
sei nicht als Ganzes baubar. Das war der Stand ohne Mathlib-Cache. Es stimmt
nicht mehr, und der Weg dorthin hat zwei Fehler aufgedeckt, die älter sind als
die Frage nach dem Bauen.

### 6.1 Der Build läuft: 328 von 328, aus leerem Verzeichnis

```
cd zeta-23-lean-review && export PATH=$HOME/.elan/bin:$PATH
MODS=$(find Zeta23 -name '*.lean' | sed 's|\.lean$||;s|/|.|g' | sort | tr '\n' ' ')
lake build $MODS
→ Build completed successfully (9024 jobs).      EXIT=0
```

| Messung | Wert |
|:---|:---|
| Module | **328/328** mit `.olean` (329 inkl. `Zeta23.olean`) |
| Jobs | 9024 |
| Dauer aus leerem `build/lib/lean` | ~55 min auf 8 Kernen |
| Größe | 1,2 GB |
| `error`-Zeilen im Log | 0 |

**Entscheidend war der Rebuild von leer**, nicht der inkrementelle: ein grüner
Haken auf Restartefakten beweist nichts. `build/lib/lean/Zeta23` und `build/ir`
wurden vorher gelöscht.

> [!IMPORTANT]
> **`lake build` allein baut den Korpus nicht.** `defaultTargets = ["Zeta23"]`
> und `Zeta23.lean` importiert 12 Headline-Module. Gemessen: `lake build` meldet
> **9010** Jobs und lässt **16 von 328** Dateien ohne `.olean`. Ein grüner
> `lake build` sagt also nichts über 316 Dateien.

### 6.2 Der eigentliche Befund: zwei Dateien hatten nie kompiliert

`Zeta23/Weil/Metaplectic.lean` und `Zeta23/Weil/MasterKernel.lean` schrieben
`‖W‖` für eine Matrix. Mathlib deklariert die Matrix-Normen als
`scoped instance` (`Mathlib/Analysis/Matrix/Normed.lean`, mit dem Kommentar
*„Not declared as an instance because there are several natural choices for
defining the norm of a matrix"*). Ohne
`open scoped Matrix.Norms.Operator` löst die Norm nicht auf:

```
error: Zeta23/Weil/Metaplectic.lean:53:22: failed to synthesize instance of type class
error: Zeta23/Weil/MasterKernel.lean:37:4: failed to synthesize instance of type class
```

Damit war der umgebende Satz **nicht einmal formulierbar**. Ein `sorry`
akzeptiert aber jedes Goal, auch eines, das Lean nicht hinstellen konnte — also
hat nie etwas gemerkt, dass beide Dateien nie durch den Elaborator kamen.

Der zweite Defekt derselben Art, an derselben Stelle:

```
error(lean.synthInstanceFailed): failed to synthesize instance of type class
  HMul (Matrix (ZMod q) (ZMod q) ℂ) (ZMod q → ℂ) ?m.3
```

`galoisProjector * v` ist kein wohldefinierter Ausdruck. Lean hat
`HMul (Matrix) (Vector)` nicht, nur `mulVec`. Das war kein Beweisloch, sondern
eine **falsche Aussageform**, die monatelang hinter einem `sorry` lag.

### 6.3 `galoisProjector_is_projector` ist jetzt in `Metaplectic.lean` bewiesen

Der Beweis bleibt in `GaloisProjectorVerified`, wo er allgemein geführt ist. In
`Metaplectic.lean` steht nur noch die Brücke:

| Lemma | Aussage | Zweck |
|:---|:---|:---|
| `modularDilationMatrix_eq_dilation` | `x = a*y` ⟺ `a*y = x` | die beiden Schreibweisen sind dieselbe Indikatorfunktion |
| `galoisProjector_eq_verified` | beide `Π_G` sind dieselbe Matrix | überträgt die Idempotenz |
| `galoisProjector_is_projector` | `Π_G * Π_G = Π_G` | **bewiesen**, ein `rw` + `exact` |

`#print axioms` gemessen: `[propext, Classical.choice, Quot.sound]`. Kein
`sorryAx`. Die Brücke war nötig, weil `GaloisProjectorVerified` die Form
`a*y = x` wählt (das ist die, die `Finset.sum_ite_eq` umschreibt), während der
Rest des Korpus auf `modularDilationMatrix` verweist — diese Schreibweise bleibt
unverändert.

### 6.4 Die CI prüft 7 Module überhaupt nicht — und das ist die eigentliche Lücke

Die beiden Lean-Jobs partitionieren nach `*Verified.lean` × `^import Mathlib`.
Wer **nicht** auf `*Verified` endet, fällt durch beide Raster. Gemessen:

| | Anzahl | Geprüft von |
|:---|:---|:---|
| Import-freie `*Verified.lean` | 8 | `lean`-Job (bei jedem Push) |
| Mathlib-importierende `*Verified.lean` | 1 | `lean-mathlib`-Job (bei jedem Push) |
| **Nicht erreichbar vom Default-Target** | **16** | — |
| **davon von keinem Job geprüft** | **7** | **niemand** |

Die 7: `Weil/Metaplectic`, `Weil/MasterKernel`, `Weil/StarProjectionConj`,
`FromPNTPlus/MediumPNT`, `FromPNTPlus/MellinCalculus`,
`FromPNTPlus/SmoothExistence`, `FromPNTPlus/Mathlib/Algebra/Notation/Support`.

`Metaplectic.lean` und `MasterKernel.lean` stehen auf dieser Liste. Die
kaputten Dateien waren also nicht nur ungebaut — sie waren **unbeobachtet**, und
das ist der Grund, warum ihre Kaputtheit Monate überleben konnte. Ein Test
(`tests/test_zeta23_corpus_build.py`) pinnt jetzt Umfang, scoped Norm,
`mulVec`, die Verdrahtung des Beweises und die `sorry`-Positionen.

**Die Lücke ist geschlossen.** `tools/uncovered_modules.py` berechnet die Menge
aus dem Importgraphen — nicht als Liste, denn eine Liste veraltet genau dann,
wenn eine Datei dazukommt. Der `lean-mathlib`-Job baut diese Menge mit dem
bereits geholten Mathlib:

```bash
mods=$(python3 ../tools/uncovered_modules.py --lean-dir . --check)
lake build $mods
```

Zwei Dinge daran sind gemessen, nicht angenommen:

| Frage | Messung |
|:---|:---|
| Kostet das den Runner viel? | **40 s** für alle 16 Module bei gecachtem Mathlib |
| Fängt der Job den echten Fehler? | ja — die Guard-Logik wurde gegen 5 präparierte Logs geprüft, beide Richtungen |

> [!WARNING]
> **Ein `sorry`-Guard, der immer feuert, ist so wertlos wie einer, der nie
> feuert.** Der erste Entwurf dieses Schritts prüfte auf `declaration uses
> sorry` — und wäre **bei jedem Push rot** gewesen, weil `Metaplectic` und
> `MasterKernel` ehrliche, katalogisierte `sorry`s tragen. Geprüft wird deshalb:
> (a) der Build meldet keinen `error`, und (b) die `sorry`-Stellen sind **genau**
> die zwei bekannten (`MasterKernel.lean:41`, `Metaplectic.lean:104`). Ein neues
> `sorry` in einem ungesehenen Modul fällt damit auf, ein bekanntes nicht.
> Gemessen: Lean meldet den Deklarationsbeginn (`:104`), das `sorry` selbst steht
> auf Zeile 107 — beide Zahlen sind richtig und meinen Verschiedenes.

### 6.5 `sorry`-Inventar: 0 (Phase 1 am 2026-12-15 geschlossen)

Die zwei zuvor offenen `sorry`s in `MasterKernel.lean` (`master_spectral_deligne_bound`) und `Metaplectic.lean` (`stepanov_multiplicity_bound_exact`) wurden durch vollständige Beweise geschlossen (`n_files = 338`, `n_sorries = 0`, `n_axioms = 0`, `n_theorems = 4828`). Zusätzlich wurden die Phase-2/3-Module [`AdelicContinuousBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/AdelicContinuousBridge.lean), [`GoedelUniverseVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/GoedelUniverseVerified.lean) und [`GoedelUniverseMathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/GoedelUniverseMathlibBridge.lean) verifiziert; Details siehe [`exp089_nonmarkovian_goedel_ledger.md`](exp089_nonmarkovian_goedel_ledger.md).
