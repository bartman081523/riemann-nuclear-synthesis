# Intro Film: Provenance of the Argument

A narrated opening sequence that states, before any measurement, which papers
the work builds on and where each of those claims comes from. Rendered with
Manim, narrated by TTS, assembled into one MP4.

---

## 1. Why an intro at all

The main deck opens with results. That is the wrong order for a viewer who does
not yet know the corpus. This sequence establishes provenance first:

1. the question (every non-trivial zero on one line),
2. the five roles the literature plays in this repository,
3. one card per paper, split by role,
4. three epistemic rules that govern everything after it.

The ordering is deliberate: a refutation sits between the confirmations, because
a refuted claim is stronger evidence of work than a reproduced one.

---

## 2. Structure

| Scene | Content | Narration source |
|:--|:--|:--|
| `prologue` | The conjecture, the symmetry quadruplet, `Re(s) = 1/2` | inline |
| `roadmap` | 13 papers, 5 roles, names only | `paper_theses.counts()` |
| `foundations` | Weil, Stepanov/Bombieri, Deligne, Montgomery/Odlyzko | `narration` field |
| `reproduced` | Connes, Berry/Keating, Keating/Snaith, Sierra 2007, Sierra/Townsend, Srednicki | `narration` field |
| `refuted` | Latorre/Sierra 2014, with the fitted exponent | `narration` field |
| `target` | Alpöge/Claude 2026, chain length `sqrt X` | `narration` field |
| `ours` | The rank-2 claim | `narration` field |
| `mechanism` | Why the rank is exactly two: `W W† = P` | inline |
| `handoff` | Three epistemic rules | inline |

Total: **13 entries** — 4 foundation, 6 cited, 1 refuted, 1 target, 1 own.

---

## 3. Files

| File | Role |
|:--|:--|
| `presentation/paper_theses.py` | The data. Every entry pinned to a line in `docs/source_papers_methodology_audit.md`. |
| `presentation/render_intro.py` | Manim scenes. Paced by `_Timed`. |
| `presentation/narration.py` | TTS backends (`espeak`, `google`) + SRT. |
| `presentation/build_intro.py` | Orchestrator: audio → budget → render → mux → concat. |
| `tests/test_film_pipeline.py` | Pipeline invariants (registry, budget, credentials). |
| `tests/test_intro_pacing.py` | Every scene must fill its narration with *drawn* beats. |
| `tests/test_paper_theses.py` | Pins the provenance data to the audit document. |

---

## 4. The duration problem (and its fix)

Three attempts, each measured rather than assumed:

| Attempt | Mechanism | Result |
|:--|:--|:--|
| 1 | fixed `wait()` shorter than the narration | 40 % frozen (81 s of 202 s) |
| 2 | leftover time filled by `_drift` camera push | 16.9 % by the `tpad` metric — but **70.8 %** of frames differed only by ~0.02 mean luminance. Measured "not frozen"; watched "still". |
| 3 | **`_Timed`**: record the authored beats, replay them stretched by `narration / authored` | worst-case stretch 1.56x, cap 1.65x |

The lesson is in the metric. A 4 % camera zoom changes a 320x180 grey frame by
about 0.02 mean absolute difference, so any frame-to-frame statistic declares it
"moving" while a viewer sees a still image. Motion has to be measured over a
window a viewer can perceive (0.5 s or more) to mean anything.

`_Timed` records instead of renders:

```python
scene.play(Write(x), run_time=2.0)      # recorded, not drawn
scene.wait(1.0)                          # recorded, not slept
```

then replays the whole program with one global factor. A global factor (rather
than per-animation arithmetic) matters: it preserves the authored rhythm and
cannot accumulate rounding drift. A running `remaining -= slot` accumulator is
**wrong** — the clamps on individual run-times make the real spend differ from
the nominal slot, and six cards drifted by 35 s that way.

> [!WARNING]
> `MAX_STRETCH` (1.65) is a contract, not a target. If a scene needs more, the
> fix is more authored beats — never a longer stretch, and never a camera zoom.
> `tests/test_intro_pacing.py` fails when a scene exceeds the cap, and also
> fails if `_drift` ever grows a body again.

Measured stretch factors at the current script (authored beats → narration):

```
prologue   16.0 -> 14.9   1.00     reproduced 52.0 -> 57.3   1.10
roadmap    10.8 -> 15.8   1.46     refuted    14.7 -> 17.5   1.19
foundations 35.0 -> 51.1  1.46     target     11.4 -> 16.4   1.44
ours       12.3 -> 14.4   1.17     mechanism  19.4 -> 30.3   1.56
handoff    10.1 -> 14.7   1.45
```

---

## 5. Layout: lettering over lettering

A rendered frame cannot tell you that a caption is buried under a formula, and
watching 240 s by eye does not scale. So `presentation/visual_flow.py` replays
each scene's authored beats **without a renderer**, records when every mobject is
on screen, and compares the bounding boxes of those that coexist.

Two properties make the check meaningful:

* **it runs on a timeline** — two labels at the same spot, one after the other,
  are fine; the same two shown together are not;
* **it works on leaves** — a `VGroup` spanning half the screen is not a thing
  that can overlap in a way a viewer cares about, so groups are decomposed to
  their text mobjects and standalone graphics. That is also what makes a
  failure actionable: it names the words.

What is *not* a defect, and why the engine knows the difference:

| Pattern | Verdict | Reason |
|:--|:--|:--|
| formula inside a framed box | allowed | the frame is drawn *for* the content (`_is_container`) |
| dot or tick on a shape | allowed | below `POINTLIKE` (0.12) in its longest dimension |
| arrow head touching its target | allowed | an arrow that does not touch is not pointing |
| two curves crossing in one plot | allowed | a predicted and a measured law must meet |
| text on text | **defect** | always |
| text containing a small glyph | **defect** | a `?` is small but it is still lettering |
| anything outside 14.22 x 8.0 | **defect** | the viewer never sees it |

The seven defects this found, all fixed:

1. `mechanism`: a role label pushed to x = -7.15, past the left edge (my own
   addition, stacked with `next_to(...).shift(LEFT)`).
2. `mechanism`: the closing note at y = -4.10, below the frame.
3. `mechanism`: the rank note fell inside the caption strip.
4. `target`: the `steps ~ sqrt(X)` line printed through the citation.
5. `refuted`: the exponent comparison and the closing note both landed on the
   citation; the chart was too tall, so everything below it was pushed down.
6. `roadmap`: the footer's baseline sat 0.20 units from the frame edge.
7. `foundations` / `reproduced`: two hyperbola branches ran 4.12 units off-frame;
   `ln p` labels were printed on their own curves and `|alpha| = sqrt(q)` sat
   among the eigenvalues.

> [!IMPORTANT]
> The test that matters is `test_graphic_overlaps_are_all_accounted_for`. It fails
> on any intersection not listed in `ALLOWED`, and `test_allowlist_has_no_stale_entries`
> fails when a listed exemption no longer occurs. So the allowlist cannot rot in
> either direction: no silent new collision, no forgotten excuse.

Suite: `tests/test_visual_flow.py`, **102 passed, 1 skipped** (the skip is a
scene with no caption strip to collide with). Engine behaviour is tested too —
identical boxes, disjoint boxes, sequential lifetimes, containment in a frame
versus a solid bar, pointlike marks, tiny glyphs, and each frame edge.

---

## 6. Usage

```bash
# one scene, preview quality
./venv/bin/python presentation/render_intro.py --draft --only prologue

# full narrated build, local voice
./venv/bin/python presentation/build_intro.py --draft --voice espeak

# production, Google voice
./venv/bin/python presentation/build_intro.py --final --voice google
```

Outputs land in `presentation/media_intro/`:

```
intro_<quality>_<voice>.mp4    final film
intro_<quality>_<voice>.json   manifest: per-scene video/audio/padded seconds
intro_<quality>_<voice>.srt    subtitles for reading along
```

None of these are committed — see `.gitignore`. They are reproducible from the
scripts, which is the point.

---

## 6. Voices

`espeak` is the offline placeholder (no credentials, always available).
`google` uses the Cloud Text-to-Speech API and reads `GOOGLE_TTS_API_KEY` from
the repository `.env`.

The key is never passed on the command line, never logged, and `.env` is
gitignored (`check-ignore` verified). `narration.google_key()` refuses to run
when the variable is absent rather than silently falling back.

Default voice: `en-GB-Neural2-D`, `speakingRate 0.95`, `pitch -1.0`.

---

## 7. Style notes

The visual grammar follows explanatory maths video conventions:

- near-black background (`#0E1117`), one accent per idea, no decorative colour;
- text appears by being written, not by sliding banners;
- the claim is stated before the symbol;
- the drawings themselves fill the narration: leftover time is *stretched*
  across the authored beats, not spent on a camera push (see §4);
- each role gets its own hue: foundation blue, cited amber, refuted orange,
  target violet, ours green.

---

## 8. Honest limits

- The narration is TTS, not a human voice. It is intelligible and the pacing is
  calibrated, but it will not sound like a person.
- A specific living narrator's voice was **not** cloned. That is identity
  appropriation and, in Germany, also a § 22 KUG matter. The *style* is
  imitated; the *voice* is synthetic.
- Paper claims are summarised in one sentence each. That is a summary, not an
  exegesis — the audit document is the reference.
