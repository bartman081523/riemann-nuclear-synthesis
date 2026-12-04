"""Narration track: turn scene narration lines into timed audio segments.

Two backends, selected by ``--voice``:

    espeak   local espeak-ng (default; no credentials, works offline)
    google   Google Cloud Text-to-Speech, key read from ``GOOGLE_TTS_API_KEY``
             in the repository ``.env`` (never from argv, never logged)

The module does not embed any credential. ``google`` mode refuses to run if the
key is missing, and never echoes it.

Each segment is written as a 16-bit mono WAV at a fixed sample rate so the
concatenation in :func:`build_track` is a plain byte-level join.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]

SAMPLE_RATE = 44100
ESPEAK_RATE_MPR = 175          # words per minute at speed 175
ESPEAK_SPEED = 145             # slightly slower than default: explanatory pace

# A voice that reads technical English clearly. en-GB "rp" (received
# pronunciation) is the closest available match to a calm lecture voice.
ESPEAK_VOICE = "en-gb-x-rp"
ESPEAK_PITCH = 42
ESPEAK_AMPLITUDE = 175

GOOGLE_ENDPOINT = "https://texttospeech.googleapis.com/v1/text:synthesize"
GOOGLE_DEFAULT_VOICE = "en-GB-Neural2-D"   # calm male British English
GOOGLE_DEFAULT_LANG = "en-GB"


@dataclass
class Segment:
    key: str
    text: str
    wav: Path
    duration: float


# --------------------------------------------------------------------------
# Credentials (never printed).
# --------------------------------------------------------------------------

def _load_dotenv(path: Path | None = None) -> None:
    """Load KEY=VALUE pairs from .env into os.environ (no overwrite)."""
    env = path or (REPO_ROOT / ".env")
    if not env.exists():
        return
    for raw in env.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip())


def google_key() -> str:
    _load_dotenv()
    key = os.environ.get("GOOGLE_TTS_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "GOOGLE_TTS_API_KEY is not set. Add it to .env "
            "(gitignored) or use --voice espeak.")
    return key


# --------------------------------------------------------------------------
# espeak backend.
# --------------------------------------------------------------------------

def _run(cmd, **kw):
    """Run a subprocess with stdin detached.

    Background processes that inherit the terminal can be stopped by SIGTTIN
    when they attempt to read stdin; that manifests as a process stuck in
    state 'T' rather than an error. Detaching stdin makes the pipeline safe to
    run from a build script.
    """
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    return subprocess.run(cmd, check=True, **kw)


def synth_espeak(text: str, out: Path) -> float:
    if shutil.which("espeak-ng") is None:
        raise RuntimeError("espeak-ng not found on PATH")
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.with_name(out.stem + "_raw.wav")
    cmd = [
        "espeak-ng",
        "-v", ESPEAK_VOICE,
        "-s", str(ESPEAK_SPEED),
        "-p", str(ESPEAK_PITCH),
        "-a", str(ESPEAK_AMPLITUDE),
        "-w", str(raw),
        text,
    ]
    _run(cmd)
    # espeak-ng emits 22050 Hz; normalise so concat stays a plain join.
    _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
          "-ac", "1", "-ar", str(SAMPLE_RATE), "-sample_fmt", "s16", str(out)])
    raw.unlink(missing_ok=True)
    return probe_duration(out)


# --------------------------------------------------------------------------
# Google backend.
# --------------------------------------------------------------------------

def synth_google(text: str, out: Path,
                 voice: str = GOOGLE_DEFAULT_VOICE,
                 lang: str = GOOGLE_DEFAULT_LANG) -> float:
    payload = {
        "input": {"text": text},
        "voice": {"languageCode": lang, "name": voice},
        "audioConfig": {"audioEncoding": "MP3", "speakingRate": 0.95,
                        "pitch": -1.0},
    }
    req = urllib.request.Request(
        GOOGLE_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-Goog-Api-Key": google_key(),
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:      # never echo the key
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"Google TTS HTTP {exc.code}: {detail}") from None
    b64 = body.get("audioContent")
    if not b64:
        raise RuntimeError("Google TTS returned no audioContent")
    import base64
    out.parent.mkdir(parents=True, exist_ok=True)
    mp3 = out.with_suffix(".mp3")
    mp3.write_bytes(base64.b64decode(b64))
    # Normalise to the same WAV format as the espeak path.
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3),
         "-ac", "1", "-ar", str(SAMPLE_RATE), "-sample_fmt", "s16", str(out)],
        check=True)
    mp3.unlink(missing_ok=True)
    return probe_duration(out)


# --------------------------------------------------------------------------
# Shared helpers.
# --------------------------------------------------------------------------

def probe_duration(path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def synth(text: str, out: Path, voice: str = "espeak") -> float:
    return synth_google(text, out) if voice == "google" else synth_espeak(text, out)


def build_track(items: Sequence[tuple[str, str]], out_dir: Path,
                voice: str = "espeak",
                gap: float = 0.45) -> List[Segment]:
    """Synthesise every (key, text) pair and return segments with durations."""
    out_dir.mkdir(parents=True, exist_ok=True)
    segs: List[Segment] = []
    for key, text in items:
        wav = out_dir / f"{key}.wav"
        dur = synth(text, wav, voice=voice)
        segs.append(Segment(key=key, text=text, wav=wav, duration=dur))
    return segs


def concat(segments: Iterable[Segment], out: Path, gap: float = 0.45) -> float:
    """Join segments with a short silence between them, return total duration."""
    parts: List[Path] = []
    tmp = out.parent / "_silence.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", f"anullsrc=r={SAMPLE_RATE}:cl=mono", "-t", str(gap),
         "-c:a", "pcm_s16le", str(tmp)], check=True)
    for s in segments:
        parts.extend([s.wav, tmp])
    listing = out.parent / "_concat.txt"
    listing.write_text(
        "".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", str(listing), "-c:a", "pcm_s16le", str(out)], check=True)
    tmp.unlink(missing_ok=True)
    listing.unlink(missing_ok=True)
    return probe_duration(out)


def srt_timestamps(segments: Sequence[Segment], gap: float = 0.45) -> str:
    """Minimal SRT for reviewers who want to read along."""
    def ts(t: float) -> str:
        h, rem = divmod(t, 3600)
        m, s = divmod(rem, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"

    lines, t = [], 0.0
    for i, seg in enumerate(segments, 1):
        start, end = t, t + seg.duration
        lines.append(f"{i}\n{ts(start)} --> {ts(end)}\n{seg.text}\n")
        t = end + gap
    return "\n".join(lines)


if __name__ == "__main__":
    _load_dotenv()
    have = "set" if os.environ.get("GOOGLE_TTS_API_KEY") else "missing"
    print(f"espeak-ng: {shutil.which('espeak-ng') or 'MISSING'}")
    print(f"ffmpeg:    {shutil.which('ffmpeg') or 'MISSING'}")
    print(f"google key: {have}")
