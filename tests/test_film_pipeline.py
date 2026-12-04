"""Tests for the intro film pipeline invariants.

These guard the properties that broke during development:

* no digit-bearing text may claim a source it does not have (handled in
  ``test_paper_theses.py``);
* the duration budget must cover every scene the film plays;
* the frozen-frame share must stay small — a held still frame is a defect, not
  a pause;
* narration must never leak credentials into a manifest or log.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_DIR = REPO_ROOT / "presentation"
for _p in (str(REPO_ROOT), str(PRESENTATION_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import narration  # noqa: E402
import render_intro  # noqa: E402

MEDIA = PRESENTATION_DIR / "media_intro"


# --------------------------------------------------------------------------
# Static pipeline invariants (always run, no rendering).
# --------------------------------------------------------------------------

def test_scene_registry_matches_order():
    assert set(render_intro.SLUG_TO_CLASS) == set(render_intro.ORDER)


def test_every_role_maps_to_a_rendered_scene():
    for role, slug in render_intro.ROLE_TO_SLUG.items():
        assert slug in render_intro.SLUG_TO_CLASS, (
            f"role {role} maps to unknown scene {slug}")
    assert set(render_intro.ROLE_TO_SLUG) == set(render_intro._ROLE_COL)


def test_budget_falls_back_when_file_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(render_intro, "BUDGET_FILE", tmp_path / "absent.json")
    assert render_intro.budget("prologue", 12.5) == 12.5


def test_budget_reads_the_file(monkeypatch, tmp_path):
    p = tmp_path / "budget.json"
    p.write_text(json.dumps({"prologue": 21.5}), encoding="utf-8")
    monkeypatch.setattr(render_intro, "BUDGET_FILE", p)
    assert render_intro.budget("prologue") == pytest.approx(21.5)
    assert render_intro.budget("unknown", 9.0) == 9.0


def test_budget_survives_corrupt_json(monkeypatch, tmp_path):
    p = tmp_path / "budget.json"
    p.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(render_intro, "BUDGET_FILE", p)
    assert render_intro.budget("prologue", 7.0) == 7.0


# --------------------------------------------------------------------------
# Credential hygiene.
# --------------------------------------------------------------------------

def test_dotenv_is_loaded_without_echoing(capsys):
    narration._load_dotenv()
    out = capsys.readouterr()
    key = __import__("os").environ.get("GOOGLE_TTS_API_KEY", "")
    if key:
        assert key not in out.out and key not in out.err


def test_google_key_raises_when_absent(monkeypatch):
    monkeypatch.delenv("GOOGLE_TTS_API_KEY", raising=False)
    monkeypatch.setattr(narration, "_load_dotenv", lambda *a, **k: None)
    with pytest.raises(RuntimeError, match="GOOGLE_TTS_API_KEY"):
        narration.google_key()


def test_env_file_is_gitignored():
    import subprocess
    res = subprocess.run(
        ["git", "check-ignore", "-q", ".env"], cwd=REPO_ROOT)
    assert res.returncode == 0, ".env must be gitignored"


# --------------------------------------------------------------------------
# Artefact gates (skip when the film has not been built yet).
# --------------------------------------------------------------------------

def _manifest() -> dict:
    found = sorted(MEDIA.glob("intro_*_espeak.json"))
    if not found:
        pytest.skip("intro film not built yet")
    return json.loads(found[-1].read_text(encoding="utf-8"))


def test_manifest_covers_every_scene():
    m = _manifest()
    slugs = [s["slug"] for s in m["scenes"]]
    assert slugs == list(render_intro.ORDER), (
        f"manifest order {slugs} != scene order {list(render_intro.ORDER)}")


def test_frozen_frame_share_is_small():
    """A still frame held while narration continues is a defect.

    Threshold is deliberately tight: the first implementation sat at 40 %, the
    corrected scheduler targets well under this bound.
    """
    m = _manifest()
    frozen = sum(s["padded_s"] for s in m["scenes"])
    share = frozen / m["total_s"] if m["total_s"] else 0.0
    assert share < 0.05, (
        f"{frozen:.1f}s of {m['total_s']:.1f}s frozen ({share:.1%}); "
        f"per scene: "
        + ", ".join(f"{s['slug']}={s['padded_s']:.1f}s" for s in m["scenes"]
                    if s["padded_s"] > 0.5))


def test_no_scene_is_shorter_than_its_narration():
    m = _manifest()
    short = [s["slug"] for s in m["scenes"]
             if s["video_s"] + s["padded_s"] + 0.05 < s["audio_s"]]
    assert not short, f"scenes cut off their narration: {short}"


def test_total_duration_is_plausible():
    m = _manifest()
    assert 60.0 < m["total_s"] < 600.0, f"implausible total {m['total_s']}s"


def test_srt_exists_and_is_ordered():
    found = sorted(MEDIA.glob("intro_*_espeak.srt"))
    if not found:
        pytest.skip("intro film not built yet")
    text = found[-1].read_text(encoding="utf-8")
    assert "-->" in text
    stamps = [line.split(" --> ")[0] for line in text.splitlines()
              if "-->" in line]
    assert stamps == sorted(stamps), "SRT cues out of order"


def test_manifest_contains_no_api_key():
    m = _manifest()
    blob = json.dumps(m)
    import os
    key = os.environ.get("GOOGLE_TTS_API_KEY", "")
    if key:
        assert key not in blob, "API key leaked into the manifest"
