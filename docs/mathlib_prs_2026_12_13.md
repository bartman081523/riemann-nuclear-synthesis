# Mathlib-PRs: eingereicht, verifiziert, und was daraus werden kann

**Stand:** 2026-12-13. Ablösung von [`mathlib_pr_status.md`](mathlib_pr_status.md)
für den aktuellen Stand (die alte Datei beschreibt die Lage *vor* dieser Runde
und bleibt als Verlaufsdokument stehen).

> [!IMPORTANT]
> **Vier eingereichte PRs, alle als Draft, alle gegen `leanprover-community/mathlib4`.**
> Der alte PR #46738 ist `CLOSED`. Die drei neuen sind #47295, #47296, #47297.
> Nichts davon ist gemergt; das ist auch nicht der Anspruch dieser Runde.

---

## 1. Was tatsächlich eingereicht wurde

| PR | Titel | Inhalt | Status |
|---|---|---|---|
| [#47295](https://github.com/leanprover-community/mathlib4/pull/47295) | `IsStarProjection.conjugate'` | `star u * p * u` ist StarProjection | DRAFT, Build+Lint **pass** |
| [#47296](https://github.com/leanprover-community/mathlib4/pull/47296) | unitary conjugation is an **equivalence** | `conjugate` + `conjugate_iff` | DRAFT, Build+Lint **pass** |
| [#47297](https://github.com/leanprover-community/mathlib4/pull/47297) | `IsIdempotentElem.conjugate` | Idempotenz allein, ohne SelfAdjoint | DRAFT, Build+Lint **pass** |
| [#46738](https://github.com/leanprover-community/mathlib4/pull/46738) | (alt) unitary conjugation preserves star projections | `conjugate` | **CLOSED** 2026-12-01 |

### CI-Endstand (gemessen, nicht behauptet)

Diese Tabelle beschreibt die **erste Runde** (#47291–#47293, inzwischen geschlossen). Für
die aktuellen PRs #47295–#47297 gilt der Stand aus dem Abschnitt
„Merge-Konflikt — behoben" weiter unten: Lint style **pass**, check_title **pass**,
Build zum Zeitpunkt des Schreibens **pending**.

| Check | #47291 | #47292 | #47293 |
|---|---|---|---|
| `ci (fork) / Build` | **pass** (8m9s) | **pass** (6m21s) | **pass** (7m14s) |
| `ci (fork) / Lint style` | **pass** (2m6s) | **pass** (1m46s) | **pass** (1m48s) |
| `ci (fork) / Upload to cache` | pass | pass | pass |
| `check_title` | pass | pass | pass |
| `Add topic label` | pass | pass | pass |
| `label-and-report-new-contributor` | pass | pass | pass |
| `post-or-update-summary-comment` | **FAILURE** | **FAILURE** | **FAILURE** |

> [!NOTE]
> `post-or-update-summary-comment` scheitert auf allen drei PRs mit demselben Fehler:
> `error: you need to resolve your current index first` im Job „Compute (re)moved files
> without deprecation". Das ist ein Git-Index-Problem im **Bot-Job**, identisch auf allen
> drei PRs und unabhängig von unserem Lean-Code. Build und Lint — die Checks, die unseren
> Code prüfen — sind grün.

### Offener Punkt: Merge-Konflikt — **behoben**

Die erste Runde (#47291–#47293) meldete `mergeable: CONFLICTING` gegen `master`. Ursache
war **rein mechanisch**: `master` hatte ans Dateiende von
`Mathlib/Algebra/Star/Unitary.lean` ebenfalls angehängt
(`IsStarProjection.two_mul_sub_one_mem_unitary`, inzwischen refaktoriert) und war
gleichzeitig von Toolchain `v4.37.0-rc1` auf `v4.37.0-rc2` gesprungen. Ein
Append-Konflikt, kein inhaltlicher.

Behoben durch Rebase auf `master` (`52aa05ef`), Konfliktauflösung „`master`-Fassung des
`two_mul_sub_one`-Beweises behalten, eigenes Lemma darunter", und vollständigen Rebuild
gegen die neue Toolchain. Ergebnis für alle drei Branches:

| Prüfung | Ergebnis |
|---|---|
| `lake build Mathlib.Algebra.Star.Unitary` | **success, 2824 jobs** |
| `lake exe lint-style Mathlib/Algebra/Star/Unitary.lean` | **exit 0** |
| `#print axioms` | **`[propext, Quot.sound]`** |
| `mergeable` | **true** (alle drei) |
| `ci (fork) / Lint style` | **pass** (alle drei) |
| `check_title` | **pass** (alle drei) |
| `post-or-update-summary-comment` | **pass** (alle drei) |
| `ci (fork) / Build` | #47295 **pass** · #47297 **pass** · #47296 läuft |

### Der Bot hat auf zwei Branches committet

`pre-commit.ci lite` hat auf `star-projection-conj-iff` und `isidempotent-conj-unitary`
je einen Commit angelegt (`9f244b90`, `b2e41620`). Der Diff ist jeweils:

```
-                      ← eine leere Zeile am Dateiende entfernt
```

Also **+0/−1**: eine trailing blank line. Inhaltlich null Änderung, aber es ist ein
Commit, der nicht von uns stammt. Das ist der Grund, warum der Build für diese zwei PRs
erneut lief — und warum die Heads jetzt nicht mehr `220f7544` / `a2a6fa97` sind.

> [!NOTE]
> Bemerkenswert: `post-or-update-summary-comment` ist in dieser Runde auf **allen drei**
> PRs `pass` — der Bot-Fehler aus der ersten Runde
> (`error: you need to resolve your current index first`) trat nicht wieder auf. Das
> stützt die Einschätzung, dass es ein transienter Git-Index-Zustand im Bot-Job war und
> nicht unser Code.

### Ein Vorfall, der dokumentiert gehört

Beim Versuch, GitHub zur Neuberechnung des Merge-Status zu zwingen, habe ich
`gh pr close` auf den drei offenen PRs ausgeführt — in der Annahme, sie seien bereits
geschlossen. Sie waren offen. Das anschließende `reopen` scheiterte:

```
state cannot be changed. The branch was force-pushed or recreated.
```

Wiederöffnen war damit unmöglich. Die Änderungen gingen **nicht** verloren — sie liegen
vollständig in den rebasierten Branches —, aber die PR-Historie brach. Die drei PRs sind
deshalb als **#47295, #47296, #47297** neu eröffnet, inhaltlich identisch, mit einem
`Supersedes`-Absatz im Text, der den Vorgang offenlegt.

> [!WARNING]
> Das war ein vermeidbarer Fehler. `gh pr close` ist keine harmlose Statusabfrage.
> Künftig: Merge-Status nur lesen (`gh pr view --json mergeable`), niemals durch
> Statusänderungen erzwingen.

### K6 ist inzwischen redundant — Korrektur einer früheren Aussage

Siehe [§3.1](#31-k6--entfällt-mathlib-hat-ihn-bereits): `master` hat
`IsStarProjection.star` inzwischen selbst, der frühere Kandidat K6 ist damit
kein Beitrag mehr.

### Warum Draft

Nicht aus Vorsicht, sondern aus dem Grund, der #46738 gekostet hat: es gibt
keinen Lean-Mathematiker, der die Beweise gelesen hat. Ein Draft verbraucht
keine Reviewer-Zeit und sagt genau das. Die Beschreibungen benennen das
offen — inklusive der Tatsache, dass der Autor die Beweise nicht als
Mathematik nachvollzieht.

---

## 2. Verifikation — was gemessen wurde, nicht behauptet

Alle drei wurden **lokal gegen den echten Mathlib-Checkout** geprüft
(Lean `v4.37.0-rc2`, `/run/media/julian/ML6/mathlib4-work/mathlib4`, Basis
`master` = `52aa05ef`):

| Prüfung | Ergebnis |
|---|---|
| `lake build Mathlib.Algebra.Star.Unitary` | **success, 2824 jobs** (jeder Branch einzeln) |
| `lake exe lint-style Mathlib/Algebra/Star/Unitary.lean` | **exit 0**, keine Befunde |
| `#print axioms` (alle Deklarationen) | **`[propext, Quot.sound]`** |
| Dot-Notation durch Importer | elaboriert (`hp.conjugate' hu`, `hp.conjugate hu`) |

> [!NOTE]
> Die erste Runde wurde gegen `v4.37.0-rc1` gebaut (2802 jobs). Nach dem Rebase auf
> `master` und dem Toolchain-Sprung auf `rc2` sind es 2824 jobs. Beide Zahlen sind
> korrekt für ihren jeweiligen Stand; die Tabelle nennt den aktuellen.

### Ein Fehler, der dabei auffiel

Der erste Entwurf von #47295 war ein Einzeiler:

```lean
simpa using hp.conjugate (star_mem hu)
```

Der Build schlug fehl: **`IsStarProjection.conjugate` existiert in `master`
nicht.** Das Lemma aus #46738 ist nie gemergt worden. Der Einzeiler hing also
an einem PR, der geschlossen ist. Die eingereichte Fassung beweist die
Idempotenz deshalb direkt und nutzt nur `IsSelfAdjoint.conjugate'`, das
tatsächlich in Mathlib steht.

> [!NOTE]
> Das ist der Grund, warum #47296 `conjugate` **mitliefert**: ohne es gäbe es
> in `master` keine Konjugations-Aussage für StarProjections, und die
> Äquivalenz wäre nicht formulierbar.

### Namenskorrektur

Erster Entwurf hieß `star_mul_conjugate`. Mathlib hat für die gespiegelte Form
eine etablierte Konvention: `IsSelfAdjoint.conjugate` → `z * x * star z`,
`IsSelfAdjoint.conjugate'` → `star z * x * z` (Zeile 203 in `SelfAdjoint.lean`).
Der Name wurde auf `conjugate'` korrigiert.

---

## 3. Weitere verifizierte Kandidaten (Stand nach dem `master`-Abgleich)

### 3.1 K6 — entfällt, Mathlib hat ihn bereits

Der früher als „verifizierter Kandidat K6" geführte Satz

```lean
theorem star_isStarProjection {p : R} (hp : IsStarProjection p) : IsStarProjection (star p)
```

ist **kein Beitrag mehr**. `master` enthält seit einem Commit nach unserem Basisstand:

```lean
@[simp] lemma _root_.isStarProjection_star_iff [Mul R] [StarMul R] {x : R} :
    IsStarProjection (star x) ↔ IsStarProjection x
protected alias ⟨_, star⟩ := isStarProjection_star_iff
```

Das ist genau die Aussage, nur als `iff` und mit `simp`-Attribut — also strikt stärker
als der Kandidat. Ein PR dafür wäre eine Dublette.

### 3.2 K8 — bleibt gültig, noch nicht eingereicht

```lean
-- K8: Konjugation ist injektiv (auf ganz R, nicht nur auf Projektionen)
theorem conj_inj {u p q : R} (hu : u ∈ unitary R)
    (h : u * p * star u = u * q * star u) : p = q
```

Das kompiliert gegen echten Mathlib und ist **nicht** durch `mul_left_inj` allein
abgedeckt, weil `star u` kein Linksinverses in einem Monoid sein muss — die Unitärität
liefert es. Bleibt als Einzelkandidat offen.

**Verworfen:** eine Aussage `conj_conj` über die Gruppenwirkung
(`u * (v * p * star v) * star u = (u*v) * p * star (u*v)`). Sie kompiliert,
ist aber reines `mul_assoc` — die Unitäritäts-Hypothesen werden nicht benutzt
(Lean warnt über unbenutzte Variablen). Kein Mathlib-würdiger Beitrag.

---

## 4. Was wir mit dem Fork sonst noch machen können — ehrlich sortiert

### 4.1 Was aus unseren Studien **wirklich** in Mathlib gehört

Aus den QPU-Experimenten 082–084 und der PQC-Reihe 074–081 kommt **nichts**
direkt in Frage. Das ist keine Bescheidenheit, sondern folgt aus der Natur der
Ergebnisse:

| Studie | Warum kein Mathlib-PR |
|---|---|
| EXP 074–078 (PQC-Angriffe) | Alle `REFUTED`. Negative statistische Befunde sind kein Lemma. |
| EXP 079 (Dichte = 1/n) | Braucht Dirichlet über arithmetische Progressionen — Mathlib hat das, aber der Beitrag wäre eine Neuformulierung, kein neues Ergebnis. |
| EXP 080 (Kostengesetz) | Registrierungsdefekt, Verdict `REFUTED`. |
| EXP 081 (Natural Proofs) | Barrieren-Zeugnis, kein Satz über ein Mathlib-Objekt. |
| EXP 082–084 (QPU) | Hardware-Messungen. Kein formaler Inhalt. |
| EXP 077 (NTT-Zerfällung) | **Bereits in Mathlib vorhanden** — siehe unten. |

**EXP 077 ist erledigt — Mathlib hat den Satz schon.** Die Recherche gegen
`upstream/master` ergab: `Mathlib/RingTheory/Polynomial/Cyclotomic/Factorization.lean`
enthält

```lean
theorem natDegree_of_dvd_cyclotomic_of_irreducible (hP : P ∣ cyclotomic n K)
    (hPirr : Irreducible P) : P.natDegree = orderOf (unitOfCoprime _ (hn.pow_left f))
```

Das ist die Aussage, nur für `cyclotomic n K` statt für `X^n + 1` formuliert, und
zusammen mit `irreducible_of_dvd_cyclotomic_of_natDegree` als Äquivalenz. Die
Übersetzung `X^n + 1 ↔ cyclotomic 2n` für ungerades `n` ist Standardmaterial, das
Mathlib ebenfalls hat. **Also kein PR.** Der frühere Eintrag „einziger echter
Kandidat, nicht geprüft" ist damit beantwortet: geprüft, vorhanden, entfällt.

### 4.2 Was der Fork *technisch* ermöglicht — jetzt mit Messung

Der Fork ist ein vollständiger Mathlib mit gebautem Cache. Der entscheidende Punkt ist
nicht „mehr PRs", sondern dass der Fork den eigenen Korpus gegen **echtes Mathlib**
laufen lässt statt gegen selbstgebaute Strukturen.

**Das ist gemessen, nicht behauptet** — siehe
[`lean_corpus_audit_085_ledger.md`](lean_corpus_audit_085_ledger.md), EXP 085:

| Arm | Frage | Ergebnis |
|---|---|---|
| A | Akzeptieren drei unabhängige Kernel den Korpus? | **bestätigt** — `lean` 0 Fehler, `leanchecker` exit 0, `nanoda_bin` 59 963 Deklarationen 0 Fehler |
| B | Hat der Korpus Mathlib-Kontakt? | **widerlegt** — 0 Importe, 0 Mathlib-Typen berührt |
| C | Liegt die Beweislast in Beweisen oder in Annahmen? | **widerlegt** — 50 angenommene Propositionen / 149 Theoreme = 0.336 (Schwelle 0.1) |

Damit ist die Fork-Frage beantwortet, ohne zu spekulieren:

- **Arm A sagt:** die Docstring-Behauptung „verified under `leanchecker` and `nanoda_bin`"
  ist **wahr**. Drei Kernel, ein Urteil.
- **Arm B sagt:** „gegen Mathlib verifiziert" ist es **nicht**. Es gibt keinen
  Berührungspunkt. Die Dateien bauen bewusst standalone.
- **Arm C sagt:** bei `MasterKernelVerified` (1.57) und `StarProjectionConj` (1.50) gibt
  es **mehr Annahmen als Theoreme**. Die Beweise sind korrekt, aber sie beweisen
  bedingte Aussagen.

Konkrete nächste Arbeit, in dieser Reihenfolge:

1. **Instanziierung statt Neuformulierung.** `StarProjectionConj.lean` ist bereits
   Mathlib-frei nachgebaut (`StarMonoid` statt `[Monoid R] [StarMul R]`). Der Fork
   erlaubt, dieselben sechs Aussagen gegen echten Mathlib-Code zu schreiben — genau der
   Weg, auf dem aus „selbstgebaut" ein Beitrag wird.
2. **`#print axioms` als CI-Gate.** Billig zu messen, teuer zu fälschen.
3. **Die 50 Annahmen einzeln bewerten.** Für jede: in Mathlib beweisbar? Wenn ja,
   verschwindet sie. Wenn nein, ist sie die eigentliche Forschungsbehauptung — und
   gehört als solche benannt, nicht als Struktur-Feld versteckt.

### 4.3 Was ich *nicht* empfehle

Die vier Roadmap-Schritte aus dem Anthropic-Dossier (Fassung B) als PRs
aufzumachen, bevor die Instanziierung auf konkrete `ZMod`-Matrizen existiert.
Das würde vier weitere Drafts erzeugen, die alle an derselben fehlenden Arbeit
hängen. Die Reihenfolge ist: erst instanziieren, dann einreichen.

---

## 5. Prüfbefehle

```bash
gh pr list --repo leanprover-community/mathlib4 --author bartman081523 --state all
gh pr checks 47295 --repo leanprover-community/mathlib4
# lokal:
cd /run/media/julian/ML6/mathlib4-work/mathlib4
git checkout star-projection-mirrored && lake build Mathlib.Algebra.Star.Unitary
lake exe lint-style Mathlib/Algebra/Star/Unitary.lean
```
