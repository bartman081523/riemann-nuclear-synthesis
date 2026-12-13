# Mathlib-PRs: Was eingereicht wurde und was nur geplant war

**Stand:** 2026-12-13. Diese Datei beantwortet eine wiederkehrende Frage, weil
„4 PRs" im Projekt an zwei verschiedenen Stellen auftaucht und dabei zwei sehr
verschiedene Dinge meint.

> [!IMPORTANT]
> **Es wurde genau EIN PR bei Mathlib eingereicht: #46738.** Er ist `CLOSED`.
> Die „4 PRs" sind eine **Roadmap in einem Entwurfsdokument** — geplante
> Schritte, von denen keiner eingereicht wurde. Beides wurde früher undatiert
> nebeneinander genannt; diese Datei trennt es.

---

## 1. Der eine echte PR

| Feld | Wert |
|---|---|
| Repository | `leanprover-community/mathlib4` |
| Nummer | **#46738** |
| Titel | `feat(Star/Unitary): unitary conjugation preserves star projections` |
| Erstellt | 2026-11-29 20:21 UTC |
| Geschlossen | **2026-12-01 12:17 UTC** durch `mathlib-triage` |
| Status | **`CLOSED`, nicht gemerged** |
| Umfang | 10 Additionen, 0 Deletionen, 1 Datei |
| Inhalt | `IsStarProjection.conjugate` — Konjugation mit einem Unitären erhält Sternprojektionen |
| Ausgang | AI-Nutzungsrichtlinie; **kein** mathematischer Einwand |
| Dokumentation | [Reviewer FAQ](star_projection_conjugate_reviewer_faq.md) |

Es gibt **keinen zweiten** PR dieses Projekts bei Mathlib. Geprüft über
`gh search prs --author bartman081523` (alle Repositories, alle Zustände) sowie
`gh pr list --repo leanprover-community/mathlib4 --author bartman081523 --state all`
— beide liefern ausschließlich #46738.

Vollständiger Abgleich über 50 PRs des Accounts in 17 Repositories: darunter
sind die einzigen Treffer mit Lean/Mathlib-Bezug genau #46738. Alle übrigen
PRs betreffen `elektron-net-*`, `wmbusmeters*`, `morluto/rea`,
`VABISMO/QSSC` und `IvanVolosyuk/diskusage` — kein weiterer Formal-Beweis-Beitrag.

---

## 2. Die „4 PRs" — eine Roadmap, keine Einreichungen

Die Formulierung stammt aus dem Entwurfsdokument
[`alpoge_anthropic_collaborative_submission_dossier.md`](alpoge_anthropic_collaborative_submission_dossier.md),
Abschnitt 4 („Candidate Upstream Mathlib Roadmap"). Eingeführt in Commit
`ed6702f`, überarbeitet in `3633f84`.

### Fassung A (Commit `ed6702f`, 29.11.) — die ursprüngliche Formulierung

| # | Ziel | Behaupteter Inhalt |
|---|---|---|
| PR 1 | `Mathlib.NumberTheory.Weil.MasterKernel` | `InvolutiveRing` + Gram-Projektions-Identität, „0 axioms" |
| PR 2 | `Mathlib.NumberTheory.Weil.ShorWeil` | CRT-Tensor-Multiplizität & Korselt-Blindheit |
| PR 3 | `Zeta23.Condensation.SylvesterVonNeumann` | Lemma R durch Rang-2-Zertifikat ersetzen |
| PR 4 | `Mathlib.AlgebraicGeometry.LanglandsBSD` | Rang-2-Weil-Projektor an Tate-Modul `T_ℓ(E)` und BSD-Ränge |

### Fassung B (Commit `3633f84`, aktuell) — nach der Abschwächung

| # | Ziel | Inhalt |
|---|---|---|
| Step 1 | `Mathlib.NumberTheory.Weil.MasterKernel` | `InvolutiveRing` & Gram-Identität auf **konkreten** `ZMod`-Matrizen instanziieren |
| Step 2 | `Mathlib.NumberTheory.Weil.ShorWeil` | CRT-Tensoridentitäten auf endlichen zyklotomischen Räumen instanziieren |
| Step 3 | `Zeta23.Interface.SylvesterVonNeumann` | **Untersuchen**, ob Lemma R mit endlichen Rang-2-Projektoren zusammenpasst |
| Step 4 | Arithmetic-Geometry-Schnittstellen **(offen)** | Brücken **erkunden**, über bedingte Record-Definitionen hinaus |

> [!WARNING]
> **Was sich zwischen A und B geändert hat, ist der entscheidende Punkt.**
> Fassung A behauptete Ergebnisse („0 axioms", „Substitute Lemma R analytic
> integrals", „Connect … to BSD ranks"). Fassung B sagt an denselben Stellen
> „instanziieren", „untersuchen", „erkunden". Aus Zusagen wurden
> Untersuchungsaufträge. Das ist eine Korrektur des Anspruchs, keine
> Umformulierung — und sie ist der Grund, warum diese Roadmap nicht als
> Leistungsnachweis gelesen werden darf.

### Warum keiner der vier eingereicht wurde

Alle vier setzen voraus, dass abstrakte Hypothesis-Records mit konkreten
Mathlib-Strukturen (`Matrix (ZMod q) (ZMod q) ℂ`) instanziiert und analytisch
überbrückt werden. Genau diese Instanziierung ist in Fassung B als *Aufgabe*
formuliert, nicht als gelöst. Die lokalen `*Verified.lean`-Module enthalten
**bedingte** Record-Theoreme (`0 sorry` innerhalb der Dateien, aber unter
Hypothesen) — sie sind kein einreichbarer Mathlib-Inhalt, solange die
Instanziierung fehlt.

Zusätzlich: Nach der Schließung von #46738 am 01.12. ist die Hürde für weitere
Einreichungen nicht gesunken. Ein zweiter PR ohne benennbaren Experten, der ihn
mitträgt, würde nach derselben Richtlinie behandelt.

---

## 3. Was das für frühere Aussagen bedeutet

Wenn in dieser Unterhaltung von „4 PRs" die Rede war, war die Roadmap gemeint,
nicht eingereichte Pull Requests. Die Formulierung war geeignet, das zu
verwechseln; diese Datei ist die Korrektur. Die belastbare Zahl lautet:

**1 eingereichter PR, 0 gemergte PRs, 4 geplante Roadmap-Schritte.**

---

## 4. Prüfbefehle

```bash
gh pr list --repo leanprover-community/mathlib4 --author bartman081523 --state all
gh search prs --author bartman081523 --limit 30
gh pr view 46738 --repo leanprover-community/mathlib4 --json state,closedAt,reviews,comments
```
