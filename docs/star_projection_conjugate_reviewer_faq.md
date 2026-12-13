# Reviewer FAQ: `IsStarProjection.conjugate` (mathlib4 PR #46738)

Upstream PR: [leanprover-community/mathlib4#46738](https://github.com/leanprover-community/mathlib4/pull/46738)

> [!WARNING]
> **Ausgang: `CLOSED` am 2026-12-01 12:17 UTC, nicht gemerged.**
> Geschlossen durch `mathlib-triage` mit Verweis auf die
> [AI-Nutzungsrichtlinie](https://leanprover-community.github.io/contribute/#use-of-ai).
> Der Grund war **Provenienz, nicht Mathematik** — es wurde nie gezeigt, dass das
> Lemma falsch ist. Die 10 Zeilen kompilierten, CI war grün, `#print axioms` ergab
> `[propext, Quot.sound]`. Der PR bleibt als geschlossener Datensatz stehen; dieses
> Dokument ist die nachträgliche Aufarbeitung, kein offener Aufruf.
>
> Diese FAQ wurde **vor** dem PR-Ausgang geschrieben (29.11.) und beantwortet die
> Fragen, die Reviewer in vergleichbaren PRs gestellt haben. Sie ist damit ein
> Dokument über Reviewer-Erwartungen — nicht über das Schicksal dieses PRs.

```lean
theorem IsStarProjection.conjugate {R : Type*} [Monoid R] [StarMul R] {u p : R}
    (hu : u ∈ unitary R) (hp : IsStarProjection p) : IsStarProjection (u * p * star u)
```

The algebraic core of every claim below is machine-checked in
[`StarProjectionConj.lean`](../zeta-23-lean-review/Zeta23/Weil/StarProjectionConj.lean)
(Mathlib-free, Lean 4.33, six theorems, zero `sorry`).

---

## 0. Chronologie des Ausgangs

| Zeit (UTC) | Ereignis |
|---|---|
| 2026-11-29 20:21 | PR erstellt; Label `LLM-generated` gesetzt |
| 2026-11-30 16:34 | `themathemqueen`: Beschreibung zu lang für 10 Zeilen; Bitte um eigene Worte |
| 2026-12-01 04:28 | Antwort: Beschreibung von ~9 500 auf ~3 300 Zeichen gekürzt; „I cannot do that" zur Bitte um eigene Worte |
| 2026-12-01 05:48 | `JX-Mo`: „Are you serious?" |
| 2026-12-01 12:17 | **`CLOSED`** durch `mathlib-triage` |
| 2026-12-02 23:28 | Erklärung des Autors (kognitive Einschränkung) — **einen Tag nach der Schließung** |

**Was daraus folgt:** Die Begründung des Autors erreichte die Entscheider nicht
mehr. Die Schließung beruht auf der im PR selbst erklärten Unfähigkeit, den
Inhalt zu verantworten — nicht auf einem mathematischen Einwand.

**Was *nicht* daraus folgt:** Dass das Lemma wertlos oder falsch wäre. Der
Nutzen ist unabhängig geprüft und schmal: `IsStarProjection` ist eine Konjunktion,
Mathlib hat Transport-Lemmata für die Selbstadjungiertheit allein, und
Konjugation mit einem beliebigen Element zerstört Idempotenz. Ohne Unitarität
kombinieren die beiden Hälften nicht. Das ist eine API-Lücke — aber eine kleine.

**Der einzige Weg nach vorn**, wenn der Aussagewert erhalten bleiben soll: eine
Lean-Mathematikerin oder ein Lean-Mathematiker liest den Beweis und zeichnet mit.
Das ist der Pfad, den der Autor selbst benannt hat und den er allein nicht gehen kann.

---

## 1. Empirical basis: what reviewers actually asked in comparable PRs

Derived from all inline and general review comments of
**#35898, #35997, #40513, #40516, #45485, #45488, #45489, #45491, #45966, #46687**.
#40516 is the closest precedent: same author, same file (`Unitary.lean`), same hypothesis shape
(`u ∈ unitary R`). #46687 is currently open, touches the same file, and shares the theme
(`u * u = 1` ↔ unitary).

| # | Question type | Verbatim example | Source |
|---|---|---|---|
| 1 | **Name** | "Another option for a name here could be `star_left_conjugate` instead of `star_mul_mul`" | #40516 |
| 2 | **Name / deprecation** | "I just realized we have `IsSelfAdjoint.mono` (which is maybe a bad name?)" → deprecated for `.of_ge` | #40513 |
| 3 | **Placement (file)** | "can this go in an earlier file?" | #45966 |
| 4 | **Placement (in file)** | "can you move these below the `IsStarNormal` results?" | #40516 |
| 5 | **Namespace** | "I realize you want this for dot notation, but I think that's not good to have in the root namespace." | #35997 |
| 6 | **Binder explicitness** | "shouldn't `hu` be explicit here and below?" | #40516 |
| 7 | **`protected`?** | "Should this carry: `protected theorem map …`" | #35898 |
| 8 | **Generalisation (weaker hyp.)** | "you can generalize `IsStarProjection.mul_right_and_mul_left_of_nonneg_of_le`" | #45488 |
| 9 | **Mirrored version** | "Do we not want the right version as well?" | #45485 |
| 10 | **`iff` version** | "why not also show the iff version?" | #45488 |
| 11 | **API completeness** | "Could we have the List and Multiset versions too?" | #45485 |
| 12 | **Redundancy** | "Is there any point having these given the lemma below?" | #45485 |
| 13 | **Alias instead of duplicate** | "why not use the alias `IsStarOrtho.of_mul_eq_zero` instead of `.mpr`" | #45491 |
| 14 | **Documenting the difference** | "Perhaps worth a comment indicating how this differs from the unprimed version" | #45485 |
| 15 | **Proof golf** | "here's a slight golf: …" | #45966 |
| 16 | **Alternative proof** | "Another proof is by using `isStarNormal_of_mem_unitary`." | #40516 |
| 17 | **Hypothesis level (private lemmas)** | "why not just make the hypotheses self-adjoint instead of normal?" | #45491 |
| 18 | **Authors line** | "Pretty sure this is all you! `Authors: …`" | #45966 |
| 19 | **Leftover code** | "leftover?" | #45966 |
| 20 | **Indirection cost** | "all that does is shift where we put the `.isStarNormal`" | #45491 |

**Pattern:** name (#1, #2) and placement (#3, #4, #5) dominate, followed by
generalisation/mirrored form/alias (#8, #9, #13). Substantive correctness was essentially
never challenged — the friction was almost always about form.

---

## 2. The FAQ

### Q1: Why `conjugate` and not `conj` / `star_mul_mul`?

Two existing declarations set the name: `IsSelfAdjoint.conjugate`
(`Mathlib/Algebra/Star/SelfAdjoint.lean:199`) and `IsStarProjection.conjugate_of_nonneg_of_le`
(`Mathlib/Algebra/Order/Star/Basic.lean:603`). The original draft used `isStarProjection_conj`
and was renamed after finding those. `conjugate` is also what won out in #40516, where
`star_mul_mul` was the alternative.

### Q2: `(hu : u ∈ unitary R)` or `(u : unitary R)`?

Both elaborate; the subtype form is `hp.conjugate u.prop` (verified, EXIT=0). The membership
form was chosen because `IsSelfAdjoint.conjugate` takes a bare element plus hypothesis, so
`hu` becomes explicit — which is exactly what was requested in #40516.

### Q3: Only `star u * u = 1` is used. Why not weaken the hypothesis?

Correct, only that half is used — verified: the lemma goes through with
`hu : star u * u = 1` alone (EXIT=0). `u ∈ unitary R` was kept because
(a) `IsSelfAdjoint.conjugate` does not demand more structure than it needs, and (b) the
statement should read as "conjugation by a unitary", which is what this file is about.
Weakening is a one-line change.

### Q4: Why is this needed at all, when `IsSelfAdjoint.conjugate` exists?

`IsStarProjection` has two conditions; `IsSelfAdjoint.conjugate` supplies only one.
Idempotence does **not** survive arbitrary conjugation. Counterexample, verified in Lean
(`nonunit_conj_not_idempotent`): in `ℤ` with trivial star, `p = 1` and `u = 2` give
`(2*1*2)*(2*1*2) = 16 ≠ 4 = 2*1*2`.

For unitary `u` we have `star u = u⁻¹` (verified, `star_eq_inv_of_unitary`, zero axioms),
and conjugation by a unit preserves idempotence — which is the gap this lemma closes.

### Q5: Can `aesop` / `grind` do this already?

No. Measured against Mathlib v4.37.0-rc1:

```
aesop  → "aesop: failed to prove the goal after exhaustive search."   EXIT=1
grind  → "`grind` has failed"                                         EXIT=1
```

With `@[aesop safe apply]` on the lemma, `aesop` **does** close the goal (EXIT=0). Its
sibling `IsSelfAdjoint.conjugate` carries exactly that attribute (`SelfAdjoint.lean:198`).
It was left off because search-space cost is a maintainer decision. One line if wanted.

### Q6: Why `Unitary.lean` and not `StarProjection.lean`?

`Unitary.lean` imports `StarProjection.lean` (line 12), so the reverse placement would need a
cycle — unless phrased without `unitary`, i.e. with `star u * u = 1`, which **does** work in
`StarProjection.lean` (verified, EXIT=0). Both placements are technically possible:

- **A (current):** `Unitary.lean`, hypothesis `u ∈ unitary R`, name `IsStarProjection.conjugate`.
- **B:** `StarProjection.lean`, hypothesis `star u * u = 1`, no new import.

A was chosen because the statement is only half-intelligible without the word "unitary", and
because that file already holds `IsStarProjection.two_mul_sub_one_mem_unitary`.

### Q7: Why at the very end of the file?

It sits next to `IsStarProjection.two_mul_sub_one_mem_unitary` (line 497), the only other
`IsStarProjection` result in the file. Precise facts:

| Lemma | Line | Inside `namespace Unitary`? |
|:--|:--|:--|
| `Unitary.star_mul_self_of_mem` | 64 | yes (block ends line 214) |
| `isStarNormal_of_mem_unitary` | 192 | yes |
| `two_mul_sub_one_mem_unitary` | 497 | **no** (namespace ends line 495) |
| `IsStarProjection.conjugate` (ours) | 504 | **no**, directly after the precedent |

This is the weakest point of the PR. #40516 shows that moving lemmas under the
`IsStarNormal` results is a real request. Moving is trivial.

### Q8: Do you want the mirrored version `star u * p * u`?

It follows in one line: `simpa using hp.conjugate (Unitary.star_mem hu)` (verified, EXIT=0).
Left out to keep the PR minimal.

### Q9: Why not `protected`?

`IsStarProjection.map` is `protected` because `map` collides with many other `map`s in dot
notation. `conjugate` is already established by `IsSelfAdjoint.conjugate`, and
`IsStarProjection.conjugate_of_nonneg_of_le` is not `protected` either (verified: line 603).

### Q10: Why no `@[simp]`?

Among `IsStarProjection` lemmas only `.zero` and `.one` carry `@[simp]`, and both state
`IsStarProjection` of a *constant*, i.e. genuine normal forms. This lemma states
`IsStarProjection (u * p * star u)`, which normalises nothing and would risk a rewrite loop.

### Q11: Why no `iff` / `List` / `Multiset` / `map_iff` version, or an `alias`?

The `iff`/`List`/`Multiset` variants in the `IsStarOrtho` API exist because those statements
are built over sums and finsets. This statement concerns a single element and is not an
equivalence, so there is no `_iff` to alias and nothing to distribute over.

**On the alias question (#45491):** themathqueen asked "why not use the alias
`IsStarOrtho.of_mul_eq_zero` instead of `.mpr`". That does not apply here: there is no `_iff`
lemma whose two directions could be aliased. Verified: `alias` occurrences for
`IsStarProjection` exist only for `_iff` lemmas (`IsStarProjection.ext`,
`IsStarProjection.inr`).

### Q12: Is the proof shorter than five lines?

Not found, and tried repeatedly. Every attempt fails for the same structural reason:

| Attempt | Result |
|:--|:--|
| `simp only [mul_assoc]` first | reassociates right, hiding `star u * u` before it can be rewritten |
| one `simp` with `mem_iff.mp hu` and `hp.isIdempotentElem.eq` | leaves `u * (p * (star u * (u * (p * star u)))) = u * (p * star u)` |
| `rw [star_mul_self_of_mem hu, one_mul, ← mul_assoc p p (star u), …]` without `have`s | "did not find an occurrence of the pattern `star u * u`" |

The two local `have`s pin the rewrite at the association site where `star u * u` actually
appears. This is the same mechanism reproduced in the standalone Lean file: `conj_idempotent`
there requires explicit reassociation.

### Q13: Why two local `have`s instead of one `calc`?

Same reason. A flat `calc` over six reassociation steps also works but is harder to follow.
`Unitary.star_mul_self_of_mem` carries `@[simp]`, so the `have` form keeps the single
interesting rewrite visible.

### Q14: `Type*` vs `Type u`?

`IsSelfAdjoint.conjugate` and `IsStarProjection.two_mul_sub_one_mem_unitary` both write
`{R : Type*}` explicitly at the end of the file, so that is the local convention.

---

## 3. Where each claim is machine-checked

[`zeta-23-lean-review/Zeta23/Weil/StarProjectionConj.lean`](../zeta-23-lean-review/Zeta23/Weil/StarProjectionConj.lean),
Mathlib-free (Lean 4.33), one theorem per claim:

| Claim | Theorem | Axioms |
|:--|:--|:--|
| self-adjoint half needs no unitarity | `conj_selfadjoint` | none |
| idempotence needs exactly `star u * u = 1` | `conj_idempotent` | `propext` |
| both halves (the PR statement) | `conj_isStarProjection` | `propext` |
| counterexample without unitarity | `nonunit_conj_not_idempotent` | `propext` |
| `star u = u⁻¹` for unitary `u` | `star_eq_inv_of_unitary` | none |
| mirrored form follows | `mirrored_isStarProjection` | `propext` |

No `sorry`. Checked as one of six modules by the repository's six-kernel suite
(55 theorems total). Test coverage: `tests/test_star_projection_conj.py`.

---

## 4. Known weak points (honest assessment)

| Point | Risk | Note |
|:--|:--|:--|
| Placement at end of file (line 504) | medium | #40516 shows re-placement is requested in practice |
| `u ∈ unitary R` instead of `star u * u = 1` | low | defensible via `IsSelfAdjoint.conjugate` |
| No `@[aesop safe apply]` | medium | sibling lemma has it |
| No mirrored version | low | one-liner |
| Proof length | low | five lines for two conditions |
| AI provenance | high | disclosed in PR; `LLM-generated` label set |

## 5. Self-test (the only part that cannot be delegated)

Per the mathlib [Use of AI](https://leanprover-community.github.io/contribute/index.html#use-of-ai)
policy, the author must be able to justify each decision without an AI. Answer these without
consulting this document:

1. Why does the proof write `star u * (u * (p * star u))` rather than `(star u * u) * (p * star u)`?
2. Why is `isSelfAdjoint := hp.isSelfAdjoint.conjugate u` the entire self-adjoint half?
3. Why would `@[simp]` be harmful here?
4. Why does `aesop` fail without the lemma, even though `IsSelfAdjoint.conjugate` is
   registered as `aesop safe apply`?

Questions 1 and 2 are the load-bearing ones. If they cannot be answered, the honest move is to
withdraw the PR and write it by hand.
