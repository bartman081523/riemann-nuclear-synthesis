"""Assemble the intro sequence into one narrated MP4.

Pipeline (each stage verifiable on its own):

    1. render each intro scene with manim        -> media_intro/<slug>.mp4
    2. synthesise narration per scene            -> media_intro/voice/<slug>.wav
    3. pad video to at least audio length, then mux
    4. concatenate the muxed scenes              -> media_intro/intro_<voice>.mp4
    5. write an SRT and a JSON manifest with real durations

Scene durations come from the rendered files, not from assumptions, and the
manifest records them so drift is visible.

Usage:
    python presentation/build_intro.py --draft --voice espeak
    python presentation/build_intro.py --final --voice google
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_DIR = Path(__file__).resolve().parent
for _p in (str(REPO_ROOT), str(PRESENTATION_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import narration  # noqa: E402
import paper_theses as theses  # noqa: E402
import render_intro  # noqa: E402

MEDIA = PRESENTATION_DIR / "media_intro"
VOICE_DIR = MEDIA / "voice"
BUILD_DIR = MEDIA / "build"


def _run(cmd, **kw):
    """Subprocess with stdin detached (background builds must not read a tty)."""
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    return subprocess.run(cmd, check=True, **kw)


def _probe(path: Path) -> dict:
    res = _run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_streams", "-show_format", str(path)])
    return json.loads(res.stdout)


def _duration(path: Path) -> float:
    return float(_probe(path)["format"]["duration"])


# --------------------------------------------------------------------------
# Narration script, derived from paper_theses (single source of truth).
# --------------------------------------------------------------------------

_SPOKEN_NUM = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
               6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
               11: "eleven", 12: "twelve", 13: "thirteen"}


def _spoken(n: int) -> str:
    """Digits are read aloud badly; the narration uses words."""
    return _SPOKEN_NUM.get(n, str(n))


def script() -> list[tuple[str, str]]:
    """(slug, spoken text) in presentation order."""
    counts = theses.counts()
    items: list[tuple[str, str]] = []

    items.append(("prologue",
        "Every non-trivial zero of the Riemann zeta function is conjectured to "
        "sit on a single vertical line. This video is not about that "
        "conjecture. It is about where the idea comes from, and what this "
        "repository actually measured."))

    items.append(("roadmap",
        f"{_spoken(len(theses.PAPERS)).capitalize()} papers are involved. "
        f"{_spoken(counts['foundation']).capitalize()} lay the groundwork. "
        f"{_spoken(counts['cited']).capitalize()} are reproduced here. One is "
        "reproduced, but its own asymptotic claim is refuted. One is the "
        "formal proof we try to condense. And one is our own claim."))

    items.append(("foundations",
        "Start with the groundwork. "
        + " ".join(p.narration for p in theses.by_role("foundation"))))

    items.append(("reproduced",
        "These are the papers we reproduce directly. "
        + " ".join(p.narration for p in theses.by_role("cited"))))

    items.append(("refuted",
        "Now the refutation, because it matters more than the confirmations. "
        + " ".join(p.narration for p in theses.by_role("refuted"))))

    items.append(("target",
        "And this is what we are trying to compress. "
        + " ".join(p.narration for p in theses.by_role("target"))))

    items.append(("ours",
        "And now the claim under test. "
        + " ".join(p.narration for p in theses.by_role("ours"))))

    items.append(("mechanism",
        "Here is how the collapse works, and it is two lines of algebra. "
        "Write the operator as a projector times a unitary. The Galois "
        "projector is idempotent and self-adjoint, so its eigenvalues are zero "
        "and one. The unitary part cancels against its own adjoint. What is "
        "left is the projector, and the projector has rank two. So every "
        "singular value but two is exactly zero, and zero is not small. It is "
        "annihilation."))

    items.append(("handoff",
        "Three rules govern the rest of this video. A claim is not evidence "
        "because a paper says it. A reproduction is not a proof because it "
        "runs. And a proof is not a result until a second, independent kernel "
        "checks it."))

    return items


# --------------------------------------------------------------------------
# Stage 3: mux one scene.
# --------------------------------------------------------------------------

def mux_scene(slug: str, video: Path, audio: Path, out: Path) -> dict:
    vdur, adur = _duration(video), _duration(audio)
    pad = max(0.0, adur + 0.6 - vdur)
    if pad > 0.01:
        vf = f"tpad=stop_mode=clone:stop_duration={pad:.3f},scale=1920:1080:flags=lanczos"
    else:
        vf = "scale=1920:1080:flags=lanczos"
    af = "apad=pad_dur=1.2" if vdur > adur else "anull"
    _run(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-i", str(video), "-i", str(audio),
         "-vf", vf, "-af", af,
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", "30",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
         "-shortest", str(out)])
    return {"slug": slug, "video_s": round(vdur, 3), "audio_s": round(adur, 3),
            "padded_s": round(pad, 3), "out_s": round(_duration(out), 3)}


# --------------------------------------------------------------------------
# Stage 4: concatenate.
# --------------------------------------------------------------------------

def concat_scenes(parts: list[Path], out: Path) -> float:
    listing = BUILD_DIR / "_final.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts),
                       encoding="utf-8")
    _run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", str(listing), "-c", "copy", str(out)])
    listing.unlink(missing_ok=True)
    return _duration(out)


# --------------------------------------------------------------------------
# Driver.
# --------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the narrated intro MP4.")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--draft", action="store_true")
    mode.add_argument("--final", action="store_true")
    ap.add_argument("--voice", choices=("espeak", "google"), default="espeak")
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse already rendered scene videos")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    quality = render_intro._DRAFT if args.draft else render_intro._FINAL
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    VOICE_DIR.mkdir(parents=True, exist_ok=True)

    items = script()
    manifest: dict = {"voice": args.voice,
                      "quality": "draft" if args.draft else "final",
                      "scenes": [], "total_s": 0.0}

    # Pass 1: synthesis. Scenes size themselves against the narration, so the
    # audio has to exist before rendering starts. Doing this in one pass was
    # what produced ~40% frozen frames on the first attempt.
    durations: dict[str, float] = {}
    for slug, text in items:
        wav = VOICE_DIR / f"{slug}.wav"
        if not wav.exists():
            narration.synth(text, wav, voice=args.voice)
        durations[slug] = narration.probe_duration(wav)
        print(f"voice    {slug}: {wav.name} ({durations[slug]:.2f}s)")

    (MEDIA / "duration_budget.json").write_text(
        json.dumps(durations, indent=2), encoding="utf-8")
    print(f"budget   -> duration_budget.json "
          f"({sum(durations.values()):.1f}s total)")

    # Pass 2: render, then mux.
    muxed: list[Path] = []
    for slug, text in items:
        video = MEDIA / f"{slug}.mp4"
        if not args.skip_render or not video.exists():
            video = render_intro._render_slug(slug, quality)
            print(f"rendered {slug}: {video}")
        wav = VOICE_DIR / f"{slug}.wav"

        scene_out = BUILD_DIR / f"{slug}_mux.mp4"
        info = mux_scene(slug, video, wav, scene_out)
        info["text"] = text
        manifest["scenes"].append(info)
        muxed.append(scene_out)

    suffix = "draft" if args.draft else "final"
    final = Path(args.out) if args.out else (
        MEDIA / f"intro_{suffix}_{args.voice}.mp4")
    total = concat_scenes(muxed, final)
    manifest["total_s"] = round(total, 3)
    manifest["output"] = str(final.relative_to(REPO_ROOT))

    srt = final.with_suffix(".srt")
    segs = []
    for slug, text in items:
        wav = VOICE_DIR / f"{slug}.wav"
        segs.append(narration.Segment(slug, text, wav,
                                      narration.probe_duration(wav)))
    srt.write_text(narration.srt_timestamps(segs), encoding="utf-8")

    (MEDIA / f"intro_{suffix}_{args.voice}.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"\nfinal: {final.relative_to(REPO_ROOT)}  ({total:.1f}s)")
    print(f"srt:   {srt.relative_to(REPO_ROOT)}")
    for row in manifest["scenes"]:
        print(f"  {row['slug']:14} video={row['video_s']:6.2f}s "
              f"audio={row['audio_s']:6.2f}s out={row['out_s']:6.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
