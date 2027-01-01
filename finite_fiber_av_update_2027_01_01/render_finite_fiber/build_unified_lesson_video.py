#!/usr/bin/env python3
"""
build_unified_lesson_video.py — Unified narrated lesson builder for 'The Finite Fiber' (v4).

Timeline structure:
  map_intro -> [Act 1] -> map_1to2 -> [Act 2] -> map_2to3 -> [Act 3]
            -> map_3to4 -> [Act 4] -> map_4to5 -> [Act 5] -> map_5to6
            -> [Act 6] -> map_outro

Each Act segment contains:
  1. Manim CE explanation (slowed/held to fit narration) inside 1652x930 upper frame
  2. 2D->3D transition bridge loop (curling vectors -> axis -> waves)
  3. Master audiovisual clean scene (full act duration) with scaled 4K HUD overlay,
     continuous viewer-perspective English narration, and sidechain-ducked audio.

Persistent visual aids across ALL 6 acts (never colliding with graphics or subtitles):
  - Top-right Investigation Mini-Map (6 connected nodes, active node pulsing gold)
  - Right-gutter calibrated vertical Side Scale (real values/units per act & phase;
    live animated markers on Acts 3 & 4; camera-projected a=[0..52] scale on Act 5)

The six acts distinguish exact finite algebra, numerical illustrations and measured hardware.
All spoken cues are generated from the source script; historical manifests are not render inputs.

Outputs:
  unified/the_finite_fiber_unified_lesson_en_1080p30.mp4
  unified/the_finite_fiber_unified_lesson_en_1080p30.srt
  unified/unified_lesson_manifest.json
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
MANIM_DIR = BASE / "manim_renders"
MAP_DIR = BASE / "unified" / "map_clips"
OUT_DIR = BASE / "unified"
SEG_DIR = OUT_DIR / "lesson_v4"
MASTER_AUDIO_SRC = OUT_DIR / "audio_v3"
SR = 48000

ESPEAK_VOICE = "en-gb-x-rp"
ESPEAK_SPEED = 145
ESPEAK_PITCH = 42
ESPEAK_AMPLITUDE = 175

GEMINI_TTS_MODEL = "gemini-3.8-flash-tts"
GEMINI_TTS_VOICE = "Tova"
TTS_BACKEND = "espeak"
TTS_CACHE_DIR = SEG_DIR / "tts_cache_gemini_3_8_tova"
_GEMINI_KEY_CACHE: str | None = None

CW, CH, PX = 1652, 930, 134  # 1920x1080 canvas: upper frame + 150 px subtitle band
SUB_MAX_CHARS = 68
SUB_MAX_LINES = 2
SUB_FONT_SIZE = 40

C_SOFT_WHITE = "&H00FBF6F2"   # RGB F2F6FB
C_DARK_BG = "&H00030508"      # RGB 080503
C_CYAN = "&H00D8E05C"         # RGB 5CE0D8
C_GOLD = "&H005CC7FF"         # RGB FFC75C
C_VIOLET = "&H00F56682"       # RGB 8266F5
C_MUTED = "&H00B8A28A"        # RGB 8AA2B8
C_DIM = "&H0064503E"          # RGB 3E5064


# ---------------------------------------------------------------------------
# Process & WAV helpers
# ---------------------------------------------------------------------------
def run(cmd, **kw):
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    try:
        return subprocess.run(cmd, check=True, **kw)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(f"CMD FAILED: {' '.join(map(str, cmd))}\n")
        if exc.stderr:
            sys.stderr.write(exc.stderr.decode(errors="replace") + "\n")
        raise


def probe_dur(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", str(path)]).stdout.decode().strip()
    return float(out)


def probe_video_meta(path: Path) -> dict:
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
               "-show_entries", "stream=width,height,r_frame_rate,nb_frames,codec_name",
               "-show_entries", "format=duration,size",
               "-of", "json", str(path)]).stdout.decode()
    return json.loads(out)


def read_wav_f32(path: Path) -> tuple[int, np.ndarray]:
    raw = path.read_bytes()
    assert raw[:4] == b"RIFF" and raw[8:12] == b"WAVE", f"Bad RIFF: {path}"
    pos = 12
    fmt = None
    data = None
    while pos + 8 <= len(raw):
        cid = raw[pos:pos + 4]
        csz = struct.unpack("<I", raw[pos + 4:pos + 8])[0]
        chunk = raw[pos + 8:pos + 8 + csz]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", chunk[:16])
            if fmt[0] == 0xFFFE and len(chunk) >= 40:
                # WAVE_FORMAT_EXTENSIBLE uses PCM/IEEE_FLOAT GUID at offset 24.
                subtype = struct.unpack_from("<I", chunk, 24)[0]
                if chunk[28:40] != bytes.fromhex("00001000800000aa00389b71") or subtype not in (1, 3):
                    raise ValueError(f"Unsupported WAV subtype: {path}")
                fmt = (subtype, *fmt[1:])
        elif cid == b"data":
            data = chunk
            break
        pos += 8 + csz + (csz & 1)
    assert fmt is not None and data is not None, f"Incomplete WAV: {path}"
    af, nch, sr, _, _, bits = fmt
    if af == 3 and bits == 32:
        arr = np.frombuffer(data, dtype="<f4").astype(np.float32)
    elif af == 1 and bits == 16:
        arr = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0
    elif af == 1 and bits == 24:
        b = np.frombuffer(data, dtype=np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
             | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v >= 0x800000, v - 0x1000000, v)
        arr = v.astype(np.float32) / 8388608.0
    elif af == 1 and bits == 32:
        arr = np.frombuffer(data, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported WAV format in {path}: fmt={af} bits={bits}")
    if nch == 1:
        arr = np.repeat(arr, 2)
        nch = 2
    if sr != SR or nch != 2 or arr.size % nch or not np.isfinite(arr).all():
        raise ValueError(f'Expected finite stereo {SR} Hz WAV: {path}')
    return sr, arr.reshape(-1, nch).astype(np.float32)


def write_wav_stereo_f32(path: Path, stereo: np.ndarray, sr: int = SR):
    data = np.ascontiguousarray(stereo, dtype=np.float32).tobytes()
    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + len(data)))
        f.write(b"WAVEfmt ")
        f.write(struct.pack("<IHHIIHH", 16, 3, 2, sr, sr * 8, 8, 32))
        f.write(b"data")
        f.write(struct.pack("<I", len(data)))
        f.write(data)


# ---------------------------------------------------------------------------
# TTS (Gemini 3.8 Flash TTS with local hash cache, or espeak-ng fallback)
# ---------------------------------------------------------------------------
def _get_gemini_tts_key() -> str:
    global _GEMINI_KEY_CACHE
    if _GEMINI_KEY_CACHE:
        return _GEMINI_KEY_CACHE
    key = os.environ.get("GOOGLE_TTS_API_KEY", "").strip()
    if not key:
        env_path = BASE.parent / ".env"
        if env_path.exists():
            for raw in env_path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if line.startswith("GOOGLE_TTS_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not key:
        raise RuntimeError("GOOGLE_TTS_API_KEY not found in env or ../.env")
    _GEMINI_KEY_CACHE = key
    return key


def synth_gemini_tts(text: str, out_wav: Path,
                     model: str = GEMINI_TTS_MODEL,
                     voice: str = GEMINI_TTS_VOICE) -> float:
    """Synthesize speech via Gemini TTS API with SHA-256 disk cache."""
    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256(f"{model}|{voice}|{text}".encode("utf-8")).hexdigest()[:20]
    cached_wav = TTS_CACHE_DIR / f"{h}.wav"

    if not cached_wav.exists() or cached_wav.stat().st_size < 1000:
        key = _get_gemini_tts_key()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = json.dumps({
            "contents": [{"parts": [{"text": text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {"voiceName": voice}
                    }
                },
            },
        }).encode("utf-8")

        last_err: Exception | None = None
        for attempt in range(6):
            req = urllib.request.Request(
                url, data=payload, headers={"Content-Type": "application/json"}
            )
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                part = res["candidates"][0]["content"]["parts"][0]["inlineData"]
                mime = str(part.get("mimeType", "")).lower()
                raw = base64.b64decode(part["data"])
                tmp_wav = cached_wav.with_suffix(".tmp.wav")
                if raw[:4] == b"RIFF" or "wav" in mime:
                    tmp_wav.write_bytes(raw)
                else:
                    with wave.open(str(tmp_wav), "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(24000)
                        wf.writeframes(raw)
                tmp_wav.replace(cached_wav)
                last_err = None
                break
            except urllib.error.HTTPError as exc:
                last_err = exc
                if exc.code == 429:
                    wait_s = min(65.0, 15.0 * (attempt + 1))
                else:
                    wait_s = min(30.0, 3.0 * (2 ** attempt))
                print(f"  Gemini TTS retry {attempt + 1}/6 after HTTP {exc.code} (wait {wait_s:.0f}s)...",
                      file=sys.stderr, flush=True)
                time.sleep(wait_s)
            except Exception as exc:
                last_err = exc
                wait_s = min(30.0, 3.0 * (2 ** attempt))
                print(f"  Gemini TTS retry {attempt + 1}/6 after {exc!r} (wait {wait_s:.0f}s)...",
                      file=sys.stderr, flush=True)
                time.sleep(wait_s)
        if last_err is not None:
            raise RuntimeError(f"Gemini TTS failed for {text[:60]!r}: {last_err}") from last_err
        time.sleep(1.0)

    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(cached_wav),
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(out_wav)])
    sr, arr = read_wav_f32(out_wav)
    return len(arr) / sr


def synth_tts(text: str, out_wav: Path, speed: int = ESPEAK_SPEED) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw = out_wav.with_name(out_wav.stem + "_raw.wav")
    run([
        "espeak-ng", "-v", ESPEAK_VOICE,
        "-s", str(speed), "-p", str(ESPEAK_PITCH), "-a", str(ESPEAK_AMPLITUDE),
        "-w", str(raw), text,
    ])
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw),
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(out_wav)])
    raw.unlink(missing_ok=True)
    sr, arr = read_wav_f32(out_wav)
    return len(arr) / sr


def normalize_tts(text: str, out_wav: Path, max_s: float,
                  max_speed: int = 190) -> tuple[float, int]:
    if TTS_BACKEND == "gemini":
        dur = synth_gemini_tts(text, out_wav)
        if dur > max_s:
            ratio = min(1.38, dur / max(0.2, max_s - 0.04))
            tmp_scaled = out_wav.with_name(out_wav.stem + "_atempo.wav")
            run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                 "-i", str(out_wav), "-filter:a", f"atempo={ratio:.4f}",
                 "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(tmp_scaled)])
            shutil.move(str(tmp_scaled), str(out_wav))
            sr, arr = read_wav_f32(out_wav)
            dur = len(arr) / sr
            return checked_tts_duration(dur, max_s, out_wav), int(round(100 * ratio))
        return checked_tts_duration(dur, max_s, out_wav), 100

    speed = ESPEAK_SPEED
    dur = synth_tts(text, out_wav, speed)
    while dur > max_s and speed < max_speed:
        speed = min(max_speed, speed + 5)
        dur = synth_tts(text, out_wav, speed)
    return checked_tts_duration(dur, max_s, out_wav), speed

def checked_tts_duration(duration, budget, path):
    if not math.isfinite(duration) or duration <= 0 or duration > budget + 0.02:
        raise ValueError(f'{path}: narration {duration:.3f}s exceeds {budget:.3f}s timing budget; shorten text instead of clipping it')
    return duration


# ---------------------------------------------------------------------------
# Timestamps & subtitles
# ---------------------------------------------------------------------------
def ass_ts(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, c = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def srt_ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def clean_text(text: str) -> str:
    return text.replace("{", "[").replace("}", "]").replace("\\", "/")


def wrap_lines(text: str, max_chars: int = SUB_MAX_CHARS) -> list[str]:
    words = clean_text(text).split()
    out, cur = [], ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur = cur + " " + w
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def split_caption_chunks(text: str, max_chars: int = SUB_MAX_CHARS,
                         max_lines: int = SUB_MAX_LINES) -> list[str]:
    lines = wrap_lines(text, max_chars=max_chars)
    return ["\\N".join(lines[i:i + max_lines]) for i in range(0, len(lines), max_lines)]


def make_cues_narr(text: str, start_s: float, dur_s: float,
                   max_chars: int = SUB_MAX_CHARS) -> list[dict]:
    if not math.isfinite(dur_s) or dur_s <= 0:
        raise ValueError("Narration duration must be positive and finite")
    chunks = split_caption_chunks(text, max_chars=max_chars)
    if not chunks:
        return []
    weights = [max(1, len(re.sub(r"\\N", " ", c))) for c in chunks]
    total_w = sum(weights)
    cues = []
    acc = 0
    t = start_s
    for i, (ch, w) in enumerate(zip(chunks, weights)):
        acc += w
        end = start_s + dur_s if i == len(chunks) - 1 else start_s + dur_s * (acc / total_w)
        # Keep every cue inside the actual speech duration, even for brief clips.
        gap = min(0.02, (end - t) / 4) if i < len(chunks) - 1 else 0.0
        cues.append({"start": t, "end": end - gap, "text": ch})
        t = end
    return cues


def _parse_ass_ts(ts: str) -> float:
    hh, mm, ss = ts.split(":")
    return int(hh) * 3600 + int(mm) * 60 + float(ss)


def _smootherstep(e0: float, e1: float, x: float) -> float:
    u = max(0.0, min(1.0, (x - e0) / max(1e-9, e1 - e0)))
    return u * u * u * (u * (6.0 * u - 15.0) + 10.0)


def _ass_ev(layer: int, t0: float, t1: float, style: str, text: str) -> str:
    if t1 <= t0 + 0.02:
        return ""
    return f"Dialogue: {layer},{ass_ts(t0)},{ass_ts(t1)},{style},,0,0,0,,{text}"


# ---------------------------------------------------------------------------
# Corner Investigation Mini-Map (top-right safe area: x=1608..1904, y=16..196)
# ---------------------------------------------------------------------------
def _circle_path(cx: float, cy: float, r: float, n: int = 16) -> str:
    pts = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n))
           for k in range(n)]
    parts = [f"m {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    parts += [f"l {x:.1f} {y:.1f}" for x, y in pts[1:]]
    return " ".join(parts)


def write_minimap_events(act_n: int, t_end: float) -> list[str]:
    """Compact top-left gutter 6-node investigation map (x=8..128, y=18..218).
    Sits completely inside the 134 px dark pillarbox so it NEVER touches any
    Manim timestamp/formula or Master HUD title."""
    x0, y0, x1, y1 = 8, 18, 128, 222
    ev = []
    # Panel backing
    ev.append(_ass_ev(
        6, 0.0, t_end, "Scale",
        f"{{\\an7\\pos(0,0)\\p1\\1c&H000E0905&\\1a&18&\\3c&H00483A28&\\3a&30&\\bord1}}"
        f"m {x0} {y0} l {x1} {y0} l {x1} {y1} l {x0} {y1}{{\\p0}}"
    ))
    # Header label
    ev.append(_ass_ev(
        7, 0.0, t_end, "MiniLabel",
        f"{{\\an8\\pos({(x0 + x1) // 2},{y0 + 9})\\1c{C_CYAN}}}MAP 0{act_n}/06"
    ))
    # 2x3 vertical serpentine layout (1->2->3 down-right, 4<-5<-6 up-left? Easy top-to-bottom snake!)
    coords = {
        1: (40, 74),
        2: (96, 74),
        3: (96, 132),
        4: (40, 132),
        5: (40, 190),
        6: (96, 190),
    }
    # Subtle cross-links (1-3, 2-5, 4-6)
    for a, b in ((1, 3), (2, 5), (4, 6)):
        ax, ay = coords[a]; bx, by = coords[b]
        ev.append(_ass_ev(
            6, 0.0, t_end, "Scale",
            f"{{\\an7\\pos(0,0)\\p1\\1c{C_VIOLET}\\1a&98&\\bord0}}"
            f"m {ax} {ay} l {bx} {by} l {bx} {by + 1} l {ax} {ay + 1}{{\\p0}}"
        ))
    # Primary chain edges
    for a in range(1, 6):
        b = a + 1
        ax, ay = coords[a]; bx, by = coords[b]
        dx, dy = bx - ax, by - ay
        ln = max(1e-6, math.hypot(dx, dy))
        nx, ny = -dy / ln * 1.4, dx / ln * 1.4
        col, alp = (C_CYAN, "&22&") if b <= act_n else (C_DIM, "&54&")
        ev.append(_ass_ev(
            6, 0.0, t_end, "Scale",
            f"{{\\an7\\pos(0,0)\\p1\\1c{col}\\1a{alp}\\bord0}}"
            f"m {ax - nx:.1f} {ay - ny:.1f} l {bx - nx:.1f} {by - ny:.1f} "
            f"l {bx + nx:.1f} {by + ny:.1f} l {ax + nx:.1f} {ay + ny:.1f}{{\\p0}}"
        ))
    # Nodes
    for k in range(1, 7):
        nx, ny = coords[k]
        if k == act_n:
            ev.append(_ass_ev(
                7, 0.0, t_end, "Scale",
                f"{{\\an7\\pos(0,0)\\p1\\1c{C_GOLD}\\1a&96&\\bord0}}"
                f"{_circle_path(nx, ny, 20)}{{\\p0}}"
            ))
            ev.append(_ass_ev(
                8, 0.0, t_end, "Scale",
                f"{{\\an7\\pos(0,0)\\p1\\1c{C_GOLD}\\1a&00&\\3c&H00121820&\\bord1}}"
                f"{_circle_path(nx, ny, 12.5)}{{\\p0}}"
            ))
            ev.append(_ass_ev(
                9, 0.0, t_end, "MiniNum",
                f"{{\\an5\\pos({nx},{ny})\\1c&H00080503&\\b1}}{k}"
            ))
        elif k < act_n:
            ev.append(_ass_ev(
                7, 0.0, t_end, "Scale",
                f"{{\\an7\\pos(0,0)\\p1\\1c&H00221C10&\\3c{C_CYAN}\\bord2}}"
                f"{_circle_path(nx, ny, 10.5)}{{\\p0}}"
            ))
            ev.append(_ass_ev(
                8, 0.0, t_end, "MiniNum",
                f"{{\\an5\\pos({nx},{ny})\\1c{C_CYAN}}}{k}"
            ))
        else:
            ev.append(_ass_ev(
                7, 0.0, t_end, "Scale",
                f"{{\\an7\\pos(0,0)\\p1\\1c&H00120E0A&\\3c{C_DIM}\\bord1}}"
                f"{_circle_path(nx, ny, 9.5)}{{\\p0}}"
            ))
            ev.append(_ass_ev(
                8, 0.0, t_end, "MiniNum",
                f"{{\\an5\\pos({nx},{ny})\\1c{C_MUTED}}}{k}"
            ))
    return [x for x in ev if x]


# ---------------------------------------------------------------------------
# Calibrated Right-Gutter Vertical Side Scales (x=1792..1914, y=224..890)
# ---------------------------------------------------------------------------
def _static_scale_block(t0: float, t1: float, unit: str, sub_note: str,
                        ticks: list[tuple[float, str, str | None]],
                        y_top: int = 278, y_bot: int = 838) -> list[str]:
    """Draw a calibrated vertical axis in the clean right gutter (x=1794..1914)."""
    if t1 <= t0 + 0.05:
        return []
    ax = 1812
    ev = []
    # Subtle dark panel backing inside right gutter
    ev.append(_ass_ev(
        5, t0, t1, "Scale",
        f"{{\\an7\\pos(0,0)\\p1\\1c&H000A0704&\\1a&40&\\bord0}}"
        f"m 1790 218 l 1916 218 l 1916 892 l 1790 892{{\\p0}}"
    ))
    # Unit header
    ev.append(_ass_ev(
        6, t0, t1, "ScaleHead",
        f"{{\\an8\\pos(1853,226)\\1c{C_CYAN}}}{unit}"
    ))
    if sub_note:
        ev.append(_ass_ev(
            6, t0, t1, "ScaleSub",
            f"{{\\an2\\pos(1853,884)\\1c{C_MUTED}}}{sub_note}"
        ))
    # Vertical spine
    ev.append(_ass_ev(
        6, t0, t1, "Scale",
        f"{{\\an7\\pos(0,0)\\p1\\1c{C_SOFT_WHITE}\\1a&68&\\bord0}}"
        f"m {ax} {y_top} l {ax + 2} {y_top} l {ax + 2} {y_bot} l {ax} {y_bot}{{\\p0}}"
    ))
    # Tick marks (frac=0 at top, frac=1 at bottom)
    for frac, label, col in ticks:
        ty = y_top + (y_bot - y_top) * max(0.0, min(1.0, frac))
        c = col or C_SOFT_WHITE
        tw = 12 if col else 9
        ev.append(_ass_ev(
            6, t0, t1, "Scale",
            f"{{\\an7\\pos(0,0)\\p1\\1c{c}\\1a&10&\\bord0}}"
            f"m {ax - tw} {ty - 1:.1f} l {ax + 4} {ty - 1:.1f} "
            f"l {ax + 4} {ty + 1:.1f} l {ax - tw} {ty + 1:.1f}{{\\p0}}"
        ))
        ev.append(_ass_ev(
            7, t0, t1, "ScaleTick",
            f"{{\\an4\\pos({ax + 10},{ty:.1f})\\1c{c}}}{label}"
        ))
    return [x for x in ev if x]


def _moving_marker(t0: float, t1: float, y_px: float, label: str, col: str) -> list[str]:
    ax = 1812
    return [
        _ass_ev(
            8, t0, t1, "Scale",
            f"{{\\an7\\pos(0,0)\\p1\\1c{col}\\bord0}}"
            f"m {ax - 17} {y_px:.1f} l {ax - 4} {y_px - 6:.1f} l {ax - 4} {y_px + 6:.1f}{{\\p0}}"
        ),
        _ass_ev(
            8, t0, t1, "ScaleSub",
            f"{{\\an6\\pos({ax - 19},{y_px:.1f})\\1c{col}\\b1}}{label}"
        ),
    ]


def _act5_projected_y(t_frac: float, a_val: float) -> float:
    """Exact projection of Artin-Schreier ring a in [0..52] onto screen Y pixels (0..930)."""
    # Mirrors render_finite_fiber_proto.py CAMERA_KEYS[5] & build_act5_geometry
    keys = [
        (0.000, (0.00, 0.55, 3.60), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.030, (0.00, 0.55, 3.60), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.200, (0.28, 0.85, 3.40), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.350, (0.42, 1.05, 3.30), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.390, (0.42, 1.05, 3.30), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.540, (-0.35, 1.45, 3.85), (0, 0, 0), 42.0, (0, 1, 0)),
        (0.640, (0.00, 1.75, 4.35), (0, 0, 0), 40.0, (0, 0.92, 0.35)),
        (0.760, (0.20, -4.35, 3.65), (0, 0, 0), 39.0, (0, 0.35, 0.94)),
        (0.860, (0.35, -5.65, 2.35), (0, 0, 0), 39.0, (0, 0.18, 0.98)),
        (0.930, (0.25, -6.10, 1.85), (0, 0, 0), 39.0, (0, 0.10, 0.995)),
        (1.000, (-0.15, -6.15, 1.75), (0, 0, 0), 39.0, (0, 0.10, 0.995)),
    ]
    eye = tgt = up = None
    fov = 39.0
    for i in range(len(keys) - 1):
        k0, k1 = keys[i], keys[i + 1]
        if t_frac <= k1[0]:
            s = _smootherstep(0.0, 1.0, (t_frac - k0[0]) / max(1e-9, k1[0] - k0[0]))
            eye = np.array(k0[1]) * (1 - s) + np.array(k1[1]) * s
            tgt = np.array(k0[2]) * (1 - s) + np.array(k1[2]) * s
            up = np.array(k0[4]) * (1 - s) + np.array(k1[4]) * s
            fov = k0[3] * (1 - s) + k1[3] * s
            break
    if eye is None:
        _, eye, tgt, fov, up = keys[-1]
        eye, tgt, up = np.array(eye), np.array(tgt), np.array(up)
    z_vec = eye - tgt; z_vec = z_vec / (np.linalg.norm(z_vec) + 1e-9)
    up_o = up - z_vec * float(np.dot(up, z_vec))
    up_o = up_o / (np.linalg.norm(up_o) + 1e-9)
    x_vec = np.cross(up_o, z_vec); x_vec = x_vec / (np.linalg.norm(x_vec) + 1e-9)
    y_vec = np.cross(z_vec, x_vec)
    view = np.eye(4, dtype=np.float64)
    view[0, :3], view[1, :3], view[2, :3] = x_vec, y_vec, z_vec
    view[0, 3], view[1, 3], view[2, 3] = -np.dot(x_vec, eye), -np.dot(y_vec, eye), -np.dot(z_vec, eye)
    f = 1.0 / math.tan(math.radians(fov) * 0.5)
    proj = np.zeros((4, 4), dtype=np.float64)
    proj[0, 0] = f / (CW / CH); proj[1, 1] = f
    proj[2, 2] = (100.0 + 0.1) / (0.1 - 100.0)
    proj[2, 3] = (2.0 * 100.0 * 0.1) / (0.1 - 100.0)
    proj[3, 2] = -1.0
    stretch = _smootherstep(0.42, 0.90, t_frac)
    z_half = 0.275 + 1.275 * stretch
    z_world = ((a_val / 52.0) - 0.5) * 2.0 * z_half
    clip = proj @ view @ np.array([0.0, 0.0, z_world, 1.0], dtype=np.float64)
    ndc_y = clip[1] / clip[3]
    return (1.0 - ndc_y) * 0.5 * CH


def write_side_scale_events(act_n: int, m_dur: float, b_dur: float,
                            master_dur: float) -> list[str]:
    """Generate calibrated vertical side scales for EVERY act (Manim + Bridge + Master)."""
    ev: list[str] = []
    off = m_dur + b_dur
    y_top, y_bot = 278, 838

    if act_n == 1:
        ev += _static_scale_block(
            0.0, off + 22.0, "Re(s)=½", "Im(s)↑",
            [(0.0, "t₅", C_GOLD), (0.25, "t₄", None), (0.50, "t₃", C_GOLD),
             (0.75, "t₂", None), (1.0, "t₁", C_GOLD)],
        )
        ev += _static_scale_block(
            off + 22.0, off + 55.0, "dᵏ/dxᵏ", "norm",
            [(0.0, "+1.0", C_CYAN), (0.25, "+0.5", None), (0.50, " 0.0", None),
             (0.75, "-0.5", None), (1.0, "-1.0", C_CYAN)],
        )
        ev += _static_scale_block(
            off + 55.0, off + master_dur, "r_wave", "Lean 4",
            [(0.0, "2.0", C_GOLD), (0.25, "1.5", None), (0.50, "1.0", None),
             (0.75, "0.5", None), (1.0, "0.0", None)],
        )
        # Live verification wave radius sweep (t_frac 0.76..0.89)
        for sec in range(55, int(master_dur)):
            tf = sec / master_dur
            fw = _smootherstep(0.76, 0.89, tf)
            r = min(2.0, 0.08 + 2.08 * fw)
            yp = y_bot - (r / 2.0) * (y_bot - y_top)
            ev += _moving_marker(off + sec, off + sec + 1.0, yp, f"{r:.1f}", C_GOLD)

    elif act_n == 2:
        ev += _static_scale_block(
            0.0, off + 15.3, "Im(z)", "AddCircle",
            [(0.0, "+1.0", C_CYAN), (0.25, "+0.5", None), (0.50, " 0.0", None),
             (0.75, "-0.5", None), (1.0, "-1.0", C_CYAN)],
        )
        ev += _static_scale_block(
            off + 15.3, off + 32.7, "step k", "|G|=1",
            [(0.0, "13", C_GOLD), (0.23, "10", None), (0.46, " 7", None),
             (0.69, " 4", None), (0.92, " 1", None), (1.0, " 0", None)],
        )
        ev += _static_scale_block(
            off + 32.7, off + master_dur, "mode k", "L² ring",
            [(0.0, "20", C_CYAN), (0.23, "17", None), (0.46, "14", None),
             (0.69, "11", None), (0.92, " 8", None), (1.0, " 7", None)],
        )

    elif act_n == 3:
        ev += _static_scale_block(
            0.0, off + master_dur, "σᵢ", "SVD",
            [(0.0, "1.00", C_GOLD), (0.25, "0.75", None), (0.50, "0.50", None),
             (0.75, "0.25", None), (1.0, "0.00", C_CYAN)],
        )
        # Live pointer tracking σ_rest = 1 - alpha(t) while σ_1, σ_2 stay pinned at 1.00
        ev += _moving_marker(off, off + master_dur, y_top, "σ₁₂", C_GOLD)
        for sec in range(0, int(master_dur)):
            tf = sec / master_dur
            alpha = _smootherstep(0.20, 0.72, tf)
            rest = max(0.0, 1.0 - alpha)
            yp = y_top + (1.0 - rest) * (y_bot - y_top)
            lbl = f"{rest:.1e}" if 0 < rest < 0.01 else f"{rest:.2f}"
            ev += _moving_marker(off + sec, off + sec + 1.0, yp, lbl, C_CYAN)

    elif act_n == 4:
        ev += _static_scale_block(
            0.0, off + 35.0, "P", "q=5 walk",
            [(0.0, "0.50", C_GOLD), (0.20, "0.40", None), (0.40, "0.30", None),
             (0.50, "0.25*", C_CYAN), (0.70, "0.15", None), (1.0, "0.00", None)],
        )
        ev += _moving_marker(off + 11.0, off + 35.0, y_top + (1 - 0.4272 / 0.50) * (y_bot - y_top),
                             "0.43", C_GOLD)
        ev += _static_scale_block(
            off + 60.0, off + master_dur, "P(0)", "q=31 QPU",
            [(0.0, "1.00", C_GOLD), (0.20, "0.80", None), (0.40, "0.60", None),
             (0.60, "0.40", None), (0.80, "0.20", None), (1.0, "0.00", None)],
        )
        ev += _static_scale_block(
            off + 35.0, off + 60.0, "P(0)", "EXP 063",
            [(0.0, "1.00", C_GOLD), (0.50, "0.50", None), (1.0, "0.00", None)],
        )
        ev += _moving_marker(off + 35.0, off + 60.0,
                             y_top + (1 - 0.9808) * (y_bot - y_top), "0.981", C_GOLD)
        # Live markers for ibm_fez invariant/orthogonal weights
        for sec in range(60, int(master_dur)):
            tf = sec / master_dur
            mb = min(1.0, max(0.0, (tf - 0.62) / 0.25))
            ms = mb * mb * (3.0 - 2.0 * mb)
            f_inv = (1 - ms) * 0.82400 + ms * 0.78400
            f_ort = (1 - ms) * 0.22125 + ms * 0.29750
            ev += _moving_marker(off + sec, off + sec + 1.0,
                                 y_top + (1 - f_inv) * (y_bot - y_top), "inv", C_GOLD)
            ev += _moving_marker(off + sec, off + sec + 1.0,
                                 y_top + (1 - f_ort) * (y_bot - y_top), "k=2", C_VIOLET)

    elif act_n == 5:
        # Phase 1: Manim + frontal Deligne circle (Im(S) / 2√53)
        ev += _static_scale_block(
            0.0, off + 72.0, "Im S/B", "B=2√53",
            [(0.0, "+1.0", C_CYAN), (0.25, "+0.5", None), (0.50, " 0.0", C_GOLD),
             (0.75, "-0.5", None), (1.0, "-1.0", C_CYAN)],
        )
        # Phase 2: Stretched vertical Deligne cylinder — clean unclamped linear ruler a = [0..52]
        # Matches the 5 horizontal Deligne bound rings (a = 0, 13, 26, 39, 52) + gold peak a = 43
        ev += _static_scale_block(
            off + 72.0, off + master_dur, "a ∈ [0,52]", "r = 2√53",
            [(0.00, "a=52", C_CYAN), (0.25, "a=39", None), (0.50, "a=26", C_SOFT_WHITE),
             (0.75, "a=13", None), (1.00, "a=0", C_CYAN)],
            y_top=268, y_bot=838,
        )
        y_peak = 268 + (1.0 - 43.0 / 52.0) * (838 - 268)
        ev += _moving_marker(off + 72.0, off + master_dur, y_peak, "a=43", C_GOLD)

    elif act_n == 6:
        ev += _static_scale_block(
            0.0, off + master_dur, "P(bin)", "32 bins",
            [(0.0, "0.12", C_CYAN), (0.25, "0.09", None), (0.50, "0.06", C_GOLD),
             (0.74, "1/32", C_SOFT_WHITE), (1.0, "0.00", None)],
        )
        ev += _moving_marker(off, off + master_dur, y_top + (1 - 0.03125 / 0.12) * (y_bot - y_top),
                             "unif", C_SOFT_WHITE)
    return [x for x in ev if x]


# ---------------------------------------------------------------------------
# ASS writer: subtitles + scaled 4K HUD + mini-map + side scales
# ---------------------------------------------------------------------------
def _scale_hud_dialogue(text: str, sx: float, sy: float, fscale: float) -> str:
    def repl_pos(m):
        x = PX + float(m.group(1)) * sx
        y = float(m.group(2)) * sy
        return f"\\pos({int(round(x))},{int(round(y))})"

    text = re.sub(r"\\pos\((-?[\d.]+),(-?[\d.]+)\)", repl_pos, text)
    text = re.sub(r"\\fs(\d+)", lambda m: f"\\fs{max(12, int(round(int(m.group(1)) * fscale)))}", text)

    if "\\p1" in text:
        b0 = text.find("}")
        b1 = text.rfind("{\\p0}")
        if b0 >= 0 and b1 > b0:
            head, body, tail = text[:b0 + 1], text[b0 + 1:b1], text[b1:]
            def repl_cmd(mm):
                return f"{mm.group(1)} {float(mm.group(2)) * sx:.1f} {float(mm.group(3)) * sy:.1f}"
            body = re.sub(r"([ml])\s+(-?[\d.]+)\s+(-?[\d.]+)", repl_cmd, body)
            text = head + body + tail
    return text


def ass_styles_header() -> list[str]:
    return [
        "[Script Info]",
        "Title: The Finite Fiber — Unified Lesson v4 (English)",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
         "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
         "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"),
        (f"Style: Sub,DejaVu Sans,{SUB_FONT_SIZE},{C_SOFT_WHITE},&H000000FF,&H00030508,&H00030508,"
         "0,0,0,0,100,100,0,0,1,4,1,2,60,60,10,1"),
        (f"Style: HUD,JetBrains Mono,34,{C_SOFT_WHITE},&H000000FF,{C_DARK_BG},&H80000000,"
         "0,0,0,0,100,100,0,0,1,2,0,7,96,96,60,1"),
        (f"Style: Counter,JetBrains Mono,27,{C_SOFT_WHITE},&H000000FF,{C_DARK_BG},&H80000000,"
         "0,0,0,0,100,100,0,0,1,2,0,7,96,96,60,1"),
        (f"Style: Legend,JetBrains Mono,22,{C_SOFT_WHITE},&H000000FF,{C_DARK_BG},&H80000000,"
         "0,0,0,0,100,100,0,0,1,1,0,7,96,96,60,1"),
        (f"Style: Bridge,DejaVu Sans,27,{C_CYAN},&H000000FF,{C_DARK_BG},&H00000000,"
         "1,0,0,0,100,100,0,0,1,4,1,2,60,60,36,1"),
        (f"Style: Scale,DejaVu Sans,16,{C_SOFT_WHITE},&H000000FF,{C_DARK_BG},&H00000000,"
         "0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1"),
        (f"Style: ScaleHead,JetBrains Mono,19,{C_CYAN},&H000000FF,{C_DARK_BG},&H80000000,"
         "1,0,0,0,100,100,0,0,1,2,0,8,0,0,0,1"),
        (f"Style: ScaleSub,JetBrains Mono,15,{C_MUTED},&H000000FF,{C_DARK_BG},&H80000000,"
         "0,0,0,0,100,100,0,0,1,1,0,2,0,0,0,1"),
        (f"Style: ScaleTick,JetBrains Mono,17,{C_SOFT_WHITE},&H000000FF,{C_DARK_BG},&H80000000,"
         "0,0,0,0,100,100,0,0,1,1,0,4,0,0,0,1"),
        (f"Style: MiniLabel,JetBrains Mono,15,{C_CYAN},&H000000FF,{C_DARK_BG},&H80000000,"
         "1,0,0,0,100,100,0,0,1,1,0,7,0,0,0,1"),
        (f"Style: MiniNum,JetBrains Mono,14,{C_SOFT_WHITE},&H000000FF,{C_DARK_BG},&H80000000,"
         "1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1"),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]


def write_unified_act_ass(path: Path, act_n: int, cues: list[dict], hud_ass: Path,
                          m_dur: float, b_dur: float, master_dur: float,
                          bridge_label: tuple[float, float, str] | None = None):
    act_total = m_dur + b_dur + master_dur
    lines = ass_styles_header()
    sx = CW / 3840.0
    sy = CH / 2160.0
    fscale = 0.50

    # Scaled 4K HUD during the master scene
    for raw_ln in hud_ass.read_text(encoding="utf-8").splitlines():
        if not raw_ln.startswith("Dialogue:"):
            continue
        parts = raw_ln.split(",", 9)
        if len(parts) < 10:
            continue
        layer = parts[0].split(":", 1)[1].strip()
        style = parts[3].strip()
        if style == "TC":
            continue
        t0 = max(0.0, min(_parse_ass_ts(parts[1].strip()) + m_dur + b_dur, act_total))
        t1 = max(t0 + 0.05, min(_parse_ass_ts(parts[2].strip()) + m_dur + b_dur, act_total))
        if t1 <= t0 + 0.02:
            continue
        text = _scale_hud_dialogue(parts[9], sx, sy, fscale)
        lines.append(f"Dialogue: {layer},{ass_ts(t0)},{ass_ts(t1)},{style},,{parts[5]},{parts[6]},{parts[7]},,{text}")

    # Persistent corner Investigation Mini-Map + calibrated right-gutter Side Scale
    lines.extend(write_minimap_events(act_n, act_total))
    lines.extend(write_side_scale_events(act_n, m_dur, b_dur, master_dur))

    if bridge_label is not None:
        b0, b1, label = bridge_label
        if b1 > b0 + 0.2:
            lines.append(
                f"Dialogue: 5,{ass_ts(b0)},{ass_ts(b1)},Bridge,,0,0,0,,{{\\an2\\pos(960,900)}}{clean_text(label)}"
            )

    for c in cues:
        lines.append(f"Dialogue: 10,{ass_ts(c['start'])},{ass_ts(c['end'])},Sub,,0,0,0,,{c['text']}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_map_ass(path: Path, cues: list[dict]):
    lines = ass_styles_header()
    for c in cues:
        lines.append(f"Dialogue: 10,{ass_ts(c['start'])},{ass_ts(c['end'])},Sub,,0,0,0,,{c['text']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Map transitions & 3Blue1Brown viewer-perspective narration (zero 'camera' language)
# ---------------------------------------------------------------------------
MAP_SEGMENTS = {
    "intro": {
        "file": "map_intro.mp4",
        "narr": (
            "Primes and the zeros of the Riemann zeta function are linked by explicit formulas. "
            "Ordinary polynomial differentiation does not transfer directly to integers. "
            "So we ask a sharper question: what happens if we shrink the problem to a finite clock face, "
            "verify local identities by machine, and test finite symmetry on real quantum chips? "
            "This map links all six parts of that journey."
        ),
    },
    "1to2": {
        "file": "map_1to2.mp4",
        "narr": (
            "Stepping back onto the map, smooth finite-field derivatives lead into phase sampling "
            "and three-dimensional spirals in part two."
        ),
    },
    "2to3": {
        "file": "map_2to3.mp4",
        "narr": (
            "Those Gauss phases now combine with Galois averaging into operator W q, "
            "built directly on the verified algebra of part one."
        ),
    },
    "3to4": {
        "file": "map_3to4.mp4",
        "narr": (
            "Two invariant directions survive; a separate finite symmetry experiment explores a quantum walk "
            "across two IBM quantum chips in part four."
        ),
    },
    "4to5": {
        "file": "map_4to5.mp4",
        "narr": (
            "Next we step back to pure number theory: unfolding exponential sums vertically "
            "along a third axis reveals their statistics in part five."
        ),
    },
    "5to6": {
        "file": "map_5to6.mp4",
        "narr": (
            "Finally, return to the quantum tests at arithmetic size thirty-one: "
            "ibm fez and ibm kingston."
        ),
    },
    "outro": {
        "file": "map_outro.mp4",
        "narr": (
            "Zooming all the way out: the finite fiber is machine-verified, "
            "while this project has not proved global Riemann hypothesis or closed the hardware noise gap."
        ),
    },
}

ACTS = [
    {
        "n": 1,
        "title": "01 · The Multiplicity Barrier",
        "manim_file": "Act1MultiplicityBarrier.mp4",
        "manim_trim_out": 19.45,
        "narr_manim": (
            "Every non-trivial zero of the Riemann zeta function is conjectured to lie on one critical line, "
            "where the real part is one half. "
            "Over polynomials on a finite field, derivatives behave smoothly and let us bound repeated roots. "
            "Over the integers, discrete differences break the product rule and shatter that control. "
            "To be sure our finite-field bridge had no hidden flaws, we translated it into Lean, "
            "a computer proof assistant where an unproven step is marked sorry. "
            "An audit rejected incorrect candidate identities, so the model was corrected. "
            "The current corpus records four thousand eight hundred seventy-six theorems, zero proof placeholders, and two hundred ninety-eight tracked assumptions."
        ),
        "bridge_s": 4.0,
        "bridge_text": "Curling vectors → axis → 3D waves",
        "bridge_narr": "Now watch the structure unfold in phase space.",
        "bridge_src": "loops/fast_act1_loop_1080p30.mp4",
        "master_file": "unified/master_1080p30_clean/act1_1080p30_clean.mp4",
        "hud_ass": "unified/hud_only/hud_only_act1.ass",
        "master_beats": [
            {"start": 0.5, "text":
                "The golden nodes illustrate zeta zeros on the critical line, "
                "conjectured to sit at real part one half."},
            {"start": 11.8, "text":
                "Zeta23 establishes asymptotic lower bounds: two thirds simple on-line, "
                "and five sixths are distinct, in the stated counting conventions."},
            {"start": 22.5, "text":
                "On the left, over finite-field polynomials, formal differentiation stays smooth: "
                "the curve and its derivatives descend cleanly."},
            {"start": 36.0, "text":
                "On the right, over the integers, discrete steps break the product rule, "
                "shattering the curve into amber shards."},
            {"start": 49.0, "text":
                "That contrast is Stepanov's multiplicity barrier: finite fields are controllable, "
                "while the integers escape."},
            {"start": 58.5, "text":
                "To trust the finite-field foundation, we put it into Lean. "
                "An unsupported identity was removed after exact counterexamples."},
            {"start": 73.0, "text":
                "The corrected corpus contains no unproved placeholders in its library sources: "
                "tracked hypotheses remain hypotheses; this is not a global proof."},
        ],
    },
    {
        "n": 2,
        "title": "02 · Adelic Continuous Bridge",
        "manim_file": "Act2AdelicBridge.mp4",
        "manim_trim_out": 23.23,
        "narr_manim": (
            "Now we bridge the discrete and the continuous. "
            "Take a smooth unit circle and sample it at torsion points like a clock face with five, seven, eleven, or thirteen ticks; "
            "Fourier chords connect the ring. "
            "At thirteen, quadratic Gauss phases twist each step into three-dimensional helices, "
            "all landing back on the unit circle with length one. "
            "Yet no finite prime clock can capture the full continuous circle: "
            "the missing higher frequencies keep pulsing outward as expanding wave rings."
        ),
        "bridge_s": 5.0,
        "bridge_text": "Curling vectors → axis → L² wave rings",
        "bridge_narr": "Now the morph itself: curling vectors stretch into dimensional waves.",
        "bridge_src": "loops/fast_act2_waves_extended_loop_1080p30.mp4",
        "master_file": "unified/master_1080p30_clean/act2_1080p30_clean.mp4",
        "hud_ass": "unified/hud_only/hud_only_act2.ass",
        "master_beats": [
            {"start": 0.5, "text":
                "Now the discrete turns continuous. We sample the unit circle at modular clock points: "
                "five, seven, eleven, and thirteen."},
            {"start": 10.95, "text":
                "Fourier chords sample the circle; more points give finer sampling."},
            {"start": 17.3, "text":
                "At q equals thirteen, quadratic Gauss phases lift the paths into three-dimensional helices, "
                "each ending at magnitude one."},
            {"start": 27.5, "text":
                "Looking along the third axis, what seemed flat now unfurls cleanly in space."},
            {"start": 34.5, "text":
                "Stepping back from the ring, expanding wave rings pulse outward beyond q equals thirteen."},
            {"start": 45.0, "text":
                "No finite prime torus fills the whole continuous space: higher modes keep oscillating into the dark."},
            {"start": 57.0, "text":
                "Each wave loop repeats that boundary: a finite fiber approximates the spectrum, yet never closes it."},
            {"start": 70.0, "text":
                "That open boundary is what we feed into our finite operator next."},
        ],
    },
    {
        "n": 3,
        "title": "03 · The Rank-2 Collapse",
        "manim_file": "Act3Rank2Collapse.mp4",
        "manim_trim_out": 14.15,
        "narr_manim": (
            "Here is the master operator W q: a finite Fourier transform, then a quadratic phase, then Galois averaging, "
            "shown here for q equals thirteen. "
            "Before averaging, all thirteen singular values equal one. "
            "Switching on the Galois average over all non-zero scalings collapses eleven fluctuation modes to zero. "
            "Only two golden directions survive at singular value one. "
            "This rank-two law holds strictly inside the finite space; the global Riemann hypothesis remains out of scope."
        ),
        "bridge_s": 4.0,
        "bridge_text": "Two surviving modes → quantum walk",
        "bridge_narr": "Next, symmetry drives a quantum walk.",
        "bridge_src": "loops/fast_act3_loop_4k60.mp4",
        "master_file": "unified/master_1080p30_clean/act3_1080p30_clean.mp4",
        "hud_ass": "unified/hud_only/hud_only_act3.ass",
        "master_beats": [
            {"start": 0.5, "text":
                "Act three builds the operator W q: Galois averaging composed with a phase shift and Fourier transform at q equals thirteen."},
            {"start": 12.2, "text":
                "First, the transform acts unitarily: all thirteen singular values sit at one, tracked on the right scale."},
            {"start": 21.7, "text":
                "Now the Galois projector switches on, averaging across all twelve multiplicative scalings."},
            {"start": 30.0, "text":
                "Eleven fluctuation modes spiral inward as their singular values plunge to machine zero."},
            {"start": 41.0, "text":
                "Only two golden directions survive at singular value one. The operator has collapsed to rank two."},
            {"start": 55.2, "text":
                "Looking onto the surviving plane, this exact rank-two law holds inside the finite thirteen-dimensional space."},
            {"start": 67.0, "text":
                "Keep the boundary clear: this is a finite structural law, not a proof of the global Riemann hypothesis."},
        ],
    },
    {
        "n": 4,
        "title": "04 · Quantum Walk & Galois Separation",
        "manim_file": "Act4QuantumWalkAndGalois.mp4",
        "manim_trim_out": 15.45,
        "narr_manim": (
            "Next we turn symmetry into a quantum walk. "
            "On a five-by-five grid, an ideal model predicts forty-two point seven percent at depth two "
            "on the symmetric sector, above its twenty-five percent reference. "
            "In a separate depth-two hardware circuit on ibm fez, the zero-sector probability reaches ninety-eight point one percent. "
            "At arithmetic size thirty-one, on two chips — ibm fez on the left and ibm kingston on the right — "
            "the gold invariant sector stays sharply separated from the violet orthogonal sector, "
            "with a gap of zero point four nine on fez and zero point six one on kingston."
        ),
        "bridge_s": 4.5,
        "bridge_text": "Quantum orbits → random spectra",
        "bridge_narr": "Next, the statistics of exponential sums.",
        "bridge_src": "loops/fast_act4_loop_4k60.mp4",
        "master_file": "unified/master_1080p30_clean/act4_1080p30_clean.mp4",
        "hud_ass": "unified/hud_only/hud_only_act4.ass",
        "master_beats": [
            {"start": 0.5, "text":
                "Act four starts with a quantum walk on a five-by-five grid; "
                "the gold pillar marks the symmetric zero sector."},
            {"start": 11.0, "text":
                "The ideal depth-two prediction is forty-two point seven percent, "
                "above its twenty-five percent reference."},
            {"start": 24.0, "text":
                "In a separate depth-two hardware circuit on ibm fez, the zero-sector probability is ninety-eight point one percent "
                "and experiment sixty-seven separately reports small phase errors."},
            {"start": 39.5, "text":
                "Now the arithmetic size is thirty-one, on two real chips: ibm fez on the left ring, ibm kingston on the right ring."},
            {"start": 51.5, "text":
                "In both rings, the tall gold pillar is the invariant sector, and the shorter violet pillar is the orthogonal sector."},
            {"start": 61.0, "text":
                "As error mitigation switches on, the gap between those two pillars narrows cleanly in both hardware runs."},
            {"start": 72.0, "text":
                "The invariant-minus-orthogonal gap settles at zero point four nine on ibm fez, and zero point six one on ibm kingston."},
        ],
    },
    {
        "n": 5,
        "title": "05 · Artin–Schreier · Wigner · GUE",
        "manim_file": "Act5DeligneWignerGUE.mp4",
        "manim_trim_out": 10.40,
        "narr_manim": (
            "Now for the spectral statistics. Cubic exponential sums are bounded inside the Deligne circle of radius two square root of q. "
            "Stacking each parameter a upward along a third axis stretches that flat disk into a tall cylinder, "
            "separating every winding path cleanly in space. "
            "Up to primes around one thousand, the moments match Wigner's semicircle, with a special jump when q is one mod three. "
            "Turning to fifty-two unfolded Riemann zeros, nearby spacings repel each other: "
            "no sampled spacing falls below zero point two, and the reported prime-zero statistic is one point four nine."
        ),
        "bridge_s": 4.0,
        "bridge_text": "Deligne cylinder → physical frontier",
        "bridge_narr": "Next: hardware at N equals thirty-one.",
        "bridge_src": "loops/fast_act5_loop_4k60.mp4",
        "master_file": "unified/master_1080p30_clean/act5_1080p30_clean_v2.mp4",
        "hud_ass": "unified/hud_only/hud_only_act5.ass",
        "master_beats": [
            {"start": 0.5, "text":
                "Act five opens on the Deligne circle: the white ring bounds every cubic exponential sum inside two square root of q."},
            {"start": 11.5, "text":
                "At q equals fifty-three, each winding sum unfolds inside; pairing x with minus x keeps every endpoint on the real axis."},
            {"start": 27.0, "text":
                "Viewed slightly from the side, the endpoints obey the bound: the largest slice, at a equals forty-three, reaches zero point nine four."},
            {"start": 43.2, "text":
                "Across primes up to one thousand nine, the moments match Wigner's semicircle: one quarter, one eighth, and five sixty-fourths."},
            {"start": 55.0, "text":
                "The third moment jumps whenever q is one modulo three. Notice the stacked paths beginning to stretch upward along parameter a."},
            {"start": 68.0, "text":
                "Of the fifty-one spacings between fifty-two unfolded Riemann zeros, none is below zero point two."},
            {"start": 80.0, "text":
                "Unfolding parameter a along the vertical scale from zero to fifty-two turns the flat disk into an open spiral cylinder."},
            {"start": 94.0, "text":
                "Each path illustrates partial sums; its endpoint obeys the bound, with the peak gold path at forty-three, while the high-genus limit remains open."},
        ],
    },
    {
        "n": 6,
        "title": "06 · Non-Markovian Horizon",
        "manim_file": "Act6NonMarkovianHorizon.mp4",
        "manim_trim_out": 10.35,
        "narr_manim": (
            "Finally, the order-finding test for N equals thirty-one, at circuit depth around nine hundred forty. "
            "We look at two rows of thirty-two frequency bins: ibm fez in front and ibm kingston behind. "
            "Five gold bins are the expected peaks; red bins are off-target outcomes. "
            "With error mitigation, the five-peak signal rises from zero point one seven to zero point one nine on fez, "
            "and from zero point two one to zero point two six on kingston — above the five-bin uniform baseline of fifteen point six percent, "
            "yet below the cyan Markovian model prediction."
        ),
        "bridge_s": 4.0,
        "bridge_text": "The open horizon",
        "bridge_narr": "The finite fiber opens onto an unresolved horizon.",
        "bridge_src": "loops/fast_act6_loop_4k60.mp4",
        "master_file": "unified/master_1080p30_clean/act6_1080p30_clean.mp4",
        "hud_ass": "unified/hud_only/hud_only_act6.ass",
        "master_beats": [
            {"start": 0.5, "text":
                "The final order-finding test uses N equals thirty-one and ten physical qubits per layout: "
                "ibm fez in the front row, ibm kingston in the back row."},
            {"start": 14.5, "text":
                "Uniform guessing gives one thirty-second per bin and five thirty-seconds across the five targets."},
            {"start": 25.5, "text":
                "Five gold bars mark target bins; twenty-seven red bars show off-target results, "
                "and the cyan curve is the standard Markovian prediction."},
            {"start": 44.0, "text":
                "The synthetic hiss maps the measured signal and model gap — "
                "ibm fez in the left ear, ibm kingston in the right ear."},
            {"start": 57.8, "text":
                "As error mitigation engages, a five-note chord rises out of the hiss; "
                "its strength maps to the measured five-bin probability."},
            {"start": 67.2, "text":
                "Fez: five-bin mass rises from point one seven to point one nine, "
                "with a readout-corrected z-score of six point three."},
            {"start": 76.2, "text":
                "Kingston: from point two one to point two six, "
                "with a readout-corrected z-score of eighteen point seven."},
            {"start": 85.5, "text":
                "Both mitigated results exceed the uniform five-bin baseline, yet the hiss remains: "
                "the gap to the cyan Markovian curve remains open."},
            {"start": 94.0, "text":
                "And bridging that finite fiber to the global continuum remains the open horizon."},
        ],
    },
]


# ---------------------------------------------------------------------------
# Procedural pad & mixing
# ---------------------------------------------------------------------------
def build_bed(duration_s: float, pad_root_hz: float, seed: int) -> np.ndarray:
    n = int(round(duration_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)
    for idx, mult in enumerate((1.0, 1.5, 2.0, 0.5)):
        f = pad_root_hz * mult
        ph = 2.0 * np.pi * f * t + rng.uniform(0, 2 * np.pi)
        amp = 0.025 / (1.0 + idx * 0.7)
        env = 0.55 + 0.25 * np.sin(2.0 * np.pi * (0.08 + 0.02 * idx) * t + idx)
        out[:, 0] += amp * np.sin(ph) * env
        out[:, 1] += amp * np.sin(ph * 1.002 + 0.5) * env
    out[:, 0] += 0.026 * np.sin(2.0 * np.pi * 55.0 * t)
    out[:, 1] += 0.026 * np.sin(2.0 * np.pi * 55.0 * t)
    return out.astype(np.float32)


def apply_fades(x: np.ndarray, fi: float, fo: float) -> np.ndarray:
    y = x.copy()
    ni = min(len(y), int(round(fi * SR)))
    if ni > 0:
        y[:ni] *= np.linspace(0.0, 1.0, ni, dtype=np.float32)[:, None]
    no = min(len(y), int(round(fo * SR)))
    if no > 0:
        y[-no:] *= np.linspace(1.0, 0.0, no, dtype=np.float32)[:, None]
    return y


def norm_peak(x: np.ndarray, target_peak: float = 0.82) -> np.ndarray:
    p = float(np.max(np.abs(x))) if x.size else 0.0
    if p < 1e-7:
        return x.astype(np.float32)
    return (x * (target_peak / p)).astype(np.float32)


def mix_track(dst: np.ndarray, src: np.ndarray, start_s: float, target_peak: float = 0.82):
    arr = norm_peak(src, target_peak)
    i0 = int(round(start_s * SR))
    if i0 >= len(dst):
        return
    if i0 < 0:
        arr = arr[-i0:]
        i0 = 0
    n = min(len(arr), len(dst) - i0)
    if n > 0:
        dst[i0:i0 + n] += arr[:n]


def build_map_segment(key: str, seg_dir: Path, tts_dir: Path, args, seed: int) -> dict:
    info = MAP_SEGMENTS[key]
    src_mp4 = MAP_DIR / info["file"]
    if not src_mp4.exists():
        raise FileNotFoundError(src_mp4)
    src_dur = probe_dur(src_mp4)
    w_narr = tts_dir / f"map_{key}.wav"
    max_map_s = 28.0 if key == "intro" else 14.0
    d_n, sp_n = normalize_tts(info["narr"], w_narr, max_s=max_map_s)
    # Match narration length cleanly (slow/hold map slightly if narration runs slightly longer)
    seg_dur = math.ceil(max(src_dur, d_n + 0.70) * args.fps - 1e-9) / args.fps
    n_frames = int(round(seg_dur * args.fps))
    speed = max(0.45, min(1.0, src_dur / seg_dur))

    cues = make_cues_narr(info["narr"], 0.25, d_n)
    for c in cues:
        c["end"] = min(c["end"], seg_dur - 0.05)

    ass_path = seg_dir / f"map_{key}.ass"
    write_map_ass(ass_path, cues)

    # Audio: gentle harmonic pad + narration
    mix = build_bed(seg_dur, 73.42 * (1.0 + 0.03 * (seed % 6)), 800 + seed)
    expected = int(round(seg_dur * SR))
    if len(mix) < expected:
        mix = np.pad(mix, ((0, expected - len(mix)), (0, 0)))
    mix = mix[:expected].copy()
    _, wn = read_wav_f32(w_narr)
    mix_track(mix, wn, 0.25, target_peak=0.84)
    mix = apply_fades(mix, 0.22, 0.35)
    audio_raw = seg_dir / f"map_{key}_audio_raw.wav"
    write_wav_stereo_f32(audio_raw, mix, SR)

    out_mp4 = seg_dir / f"map_{key}_video.mp4"
    vcodec = (
        ["-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq", "-rc", "vbr",
         "-cq", str(args.crf), "-b:v", "0", "-maxrate", "12M", "-bufsize", "16M",
         "-profile:v", "high"]
        if args.nvenc else
        ["-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
         "-profile:v", "high", "-pix_fmt", "yuv420p", "-tune", "animation"]
    )
    vf = (
        f"[0:v]setpts=(PTS-STARTPTS)/{speed:.5f},fps={args.fps},"
        f"scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p,"
        f"tpad=stop_mode=clone:stop_duration={max(2.0, seg_dur + 2.0):.2f},trim=duration={seg_dur:.5f},setpts=PTS-STARTPTS,"
        f"subtitles=filename='{ass_path.as_posix()}':charenc=UTF-8[vout]"
    )
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_mp4), "-filter_complex", vf, "-map", "[vout]", "-an",
        *vcodec, "-r", str(args.fps), "-pix_fmt", "yuv420p",
        "-frames:v", str(n_frames),
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", str(out_mp4),
    ])
    print(f"Map {key:5s}: src={src_dur:.2f}s narr={d_n:.2f}s (sp {sp_n}) -> {seg_dur:.2f}s "
          f"({out_mp4.stat().st_size/1e6:.2f} MB)")
    return {
        "kind": "map", "key": key, "total_dur": round(seg_dur, 5),
        "video": str(out_mp4), "audio_raw": str(audio_raw), "cues": cues,
    }


def build_audio_mix(act: dict, seg_dir: Path, tts_dir: Path, meta: dict) -> tuple[Path, float]:
    n = act["n"]
    m_dur, b_dur, master_dur, total_dur = (
        meta["manim_dur"], meta["bridge_dur"], meta["master_dur"], meta["total_dur"]
    )
    m_samples = int(round(m_dur * SR))
    b_samples = int(round(b_dur * SR))
    master_samples = int(round(master_dur * SR))

    m_mix = build_bed(m_dur, 82.41 * (1.0 + 0.04 * (n - 1)), 500 + n)
    if len(m_mix) < m_samples:
        m_mix = np.pad(m_mix, ((0, m_samples - len(m_mix)), (0, 0)))
    m_mix = m_mix[:m_samples].copy()
    _, w_manim = read_wav_f32(tts_dir / f"act{n}_narr_manim.wav")
    mix_track(m_mix, w_manim, 0.40, target_peak=0.86)
    m_mix = apply_fades(m_mix, 0.25, 0.45)

    b_mix = build_bed(b_dur, 61.74 * (1.0 + 0.04 * (n - 1)), 600 + n)
    if len(b_mix) < b_samples:
        b_mix = np.pad(b_mix, ((0, b_samples - len(b_mix)), (0, 0)))
    b_mix = b_mix[:b_samples].copy()
    _, w_bridge = read_wav_f32(tts_dir / f"act{n}_narr_bridge.wav")
    mix_track(b_mix, w_bridge, 0.18, target_peak=0.86)
    b_mix = apply_fades(b_mix, 0.15, 0.30)

    src_wav = MASTER_AUDIO_SRC / f"finite_fiber_act{n}_full.wav"
    _, bed = read_wav_f32(src_wav)
    if len(bed) < master_samples:
        bed = np.pad(bed, ((0, master_samples - len(bed)), (0, 0)))
    bed = bed[:master_samples].astype(np.float32).copy()
    rms = float(np.sqrt(np.mean(bed.astype(np.float64) ** 2))) if bed.size else 0.0
    if rms > 1e-6:
        bed *= (0.078 / rms)
    pk = float(np.max(np.abs(bed)))
    if pk > 0.72:
        bed *= 0.72 / pk

    narr_bus = np.zeros((master_samples, 2), dtype=np.float32)
    intervals: list[tuple[int, int]] = []
    for i, beat in enumerate(act["master_beats"]):
        _, beat_arr = read_wav_f32(tts_dir / f"act{n}_beat{i:02d}.wav")
        s0 = max(0, min(int(round(beat["start"] * SR)), master_samples))
        mix_track(narr_bus, beat_arr, s0 / SR, target_peak=0.82)
        s1 = min(master_samples, s0 + len(beat_arr))
        if s1 > s0:
            intervals.append((s0, s1))

    env = np.ones(master_samples, dtype=np.float32)
    duck_level = 0.38
    pre, post = int(0.10 * SR), int(0.32 * SR)
    for a, b in intervals:
        s0 = max(0, a - pre)
        if a > s0:
            env[s0:a] = np.minimum(env[s0:a], np.linspace(1.0, duck_level, a - s0, endpoint=False, dtype=np.float32))
        if b > a:
            env[a:b] = duck_level
        r1 = min(master_samples, b + post)
        if r1 > b:
            env[b:r1] = np.minimum(env[b:r1], np.linspace(duck_level, 1.0, r1 - b, endpoint=True, dtype=np.float32))
    master_mix = apply_fades((bed * env[:, None] + narr_bus * 0.95).astype(np.float32), 0.20, 0.45)

    full = np.concatenate([m_mix, b_mix, master_mix], axis=0).astype(np.float32)
    expected = int(round(total_dur * SR))
    if len(full) < expected:
        full = np.pad(full, ((0, expected - len(full)), (0, 0)))
    elif len(full) > expected:
        full = full[:expected]
    peak = float(np.max(np.abs(full)))
    if peak > 0.98:
        full *= 0.98 / peak
    wav_path = seg_dir / f"act{n}_audio_raw.wav"
    write_wav_stereo_f32(wav_path, full, SR)
    return wav_path, expected / SR


def build_act_video(act: dict, seg_dir: Path, args, meta: dict, comb_ass: Path) -> Path:
    n = act["n"]
    manim_path = MANIM_DIR / act["manim_file"]
    bridge_path = BASE / act["bridge_src"]
    master_path = BASE / act["master_file"]
    for req in (manim_path, bridge_path, master_path):
        if not req.exists():
            raise FileNotFoundError(req)

    m_dur, b_dur, master_dur, total_act = (
        meta["manim_dur"], meta["bridge_dur"], meta["master_dur"], meta["total_dur"]
    )
    n_frames = int(round(total_act * args.fps))
    v_m_src = probe_dur(manim_path)
    trim_out = min(act["manim_trim_out"], v_m_src - 0.04)
    trim_in = 0.45
    eff = max(0.1, trim_out - trim_in)
    speed_m = max(0.22, min(1.0, eff / m_dur))
    play_dur = eff / speed_m
    hold_dur = max(0.0, m_dur - play_dur)
    meta["manim_speed"] = round(speed_m, 5)
    meta["manim_play_dur"] = round(play_dur, 3)

    if hold_dur > 0.05:
        zoom_expr = f"1+0.035*clip((t-{play_dur:.4f})/{max(0.05, hold_dur):.4f},0,1)"
        zoom_chain = (
            f"scale=w='trunc({CW}*({zoom_expr})/2)*2':"
            f"h='trunc({CH}*({zoom_expr})/2)*2':eval=frame:flags=bicubic,"
            f"crop=w={CW}:h={CH}:x='(iw-{CW})/2':y='(ih-{CH})/2',"
        )
    else:
        zoom_chain = ""

    sep = f"drawbox=x=0:y={CH}:w=iw:h=2:color=0x1D3A42@0.9:t=fill"
    vf = (
        f"[0:v]trim=start={trim_in:.3f}:end={trim_out:.3f},setpts=(PTS-STARTPTS)/{speed_m:.5f},"
        f"fps={args.fps},scale={CW}:{CH}:flags=lanczos,setsar=1,format=yuv420p,"
        f"tpad=stop_mode=clone:stop_duration={max(0.2, hold_dur + 0.4):.3f},"
        f"trim=duration={m_dur:.5f},setpts=PTS-STARTPTS,{zoom_chain}"
        f"fade=t=in:st=0:d=0.25,fade=t=out:st={max(0.0, m_dur - 0.45):.3f}:d=0.40,"
        f"pad=1920:1080:{PX}:0:color=0x020306,{sep}[vm];"
        f"[1:v]trim=start=0:duration={b_dur + 0.5:.3f},setpts=PTS-STARTPTS,"
        f"fps={args.fps},scale={CW}:{CH}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={CW}:{CH},setsar=1,format=yuv420p,"
        f"tpad=stop_mode=clone:stop_duration=1.0,trim=duration={b_dur:.5f},setpts=PTS-STARTPTS,"
        f"fade=t=in:st=0:d=0.25,fade=t=out:st={max(0.1, b_dur - 0.30):.3f}:d=0.30,"
        f"pad=1920:1080:{PX}:0:color=0x020306,{sep}[vb];"
        f"[2:v]trim=duration={master_dur:.5f},setpts=PTS-STARTPTS,"
        f"fps={args.fps},scale={CW}:{CH}:flags=lanczos,setsar=1,format=yuv420p,"
        f"fade=t=in:st=0:d=0.30,fade=t=out:st={max(0.1, master_dur - 0.38):.3f}:d=0.35,"
        f"pad=1920:1080:{PX}:0:color=0x020306,{sep}[vav];"
        f"[vm][vb][vav]concat=n=3:v=1:a=0[vraw];"
        f"[vraw]subtitles=filename='{comb_ass.as_posix()}':charenc=UTF-8[vout]"
    )

    out_mp4 = seg_dir / f"act{n}_video.mp4"
    vcodec = (
        ["-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq", "-rc", "vbr",
         "-cq", str(args.crf), "-b:v", "0", "-maxrate", "12M", "-bufsize", "16M",
         "-profile:v", "high"]
        if args.nvenc else
        ["-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
         "-profile:v", "high", "-pix_fmt", "yuv420p", "-tune", "animation"]
    )
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(manim_path), "-i", str(bridge_path), "-i", str(master_path),
        "-filter_complex", vf, "-map", "[vout]", "-an",
        *vcodec, "-r", str(args.fps), "-pix_fmt", "yuv420p",
        "-frames:v", str(n_frames),
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", str(out_mp4),
    ])
    return out_mp4


def loudnorm_two_pass(in_wav: Path, out_wav: Path, total_s: float) -> dict:
    base = "loudnorm=I=-16:TP=-1.5:LRA=10"
    res = run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(in_wav),
        "-af", f"{base}:print_format=json", "-f", "null", "-",
    ])
    stderr = res.stderr.decode(errors="replace")
    i0, i1 = stderr.rfind("{"), stderr.rfind("}")
    if i0 < 0 or i1 <= i0:
        raise RuntimeError("loudnorm pass 1 produced no JSON")
    stats = json.loads(stderr[i0:i1 + 1])
    af = (
        f"{base}:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true:print_format=summary,"
        f"aresample={SR},apad=whole_dur={total_s:.6f},atrim=duration={total_s:.6f}"
    )
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(in_wav),
        "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(out_wav),
    ])
    return stats


def finalize(manifest: dict, seg_dir: Path) -> dict:
    acts_by_n = {a["n"]: a for a in manifest["acts"]}
    maps_by_k = {m["key"]: m for m in manifest["maps"]}
    if len(acts_by_n) != 6 or len(maps_by_k) != 7:
        raise RuntimeError(f"Need 6 acts and 7 map clips; have {len(acts_by_n)} acts / {len(maps_by_k)} maps")

    sequence = [
        maps_by_k["intro"],
        acts_by_n[1], maps_by_k["1to2"],
        acts_by_n[2], maps_by_k["2to3"],
        acts_by_n[3], maps_by_k["3to4"],
        acts_by_n[4], maps_by_k["4to5"],
        acts_by_n[5], maps_by_k["5to6"],
        acts_by_n[6], maps_by_k["outro"],
    ]

    total_s = sum(s["total_dur"] for s in sequence)
    raw_parts = []
    for s in sequence:
        _, arr = read_wav_f32(Path(s["audio_raw"]))
        exp = int(round(s["total_dur"] * SR))
        if len(arr) < exp:
            arr = np.pad(arr, ((0, exp - len(arr)), (0, 0)))
        elif len(arr) > exp:
            arr = arr[:exp]
        raw_parts.append(arr)
    raw_full = np.concatenate(raw_parts, axis=0).astype(np.float32)
    raw_full_wav = seg_dir / "final_audio_raw.wav"
    write_wav_stereo_f32(raw_full_wav, raw_full, SR)
    mastered_wav = seg_dir / "final_audio_mastered.wav"
    stats = loudnorm_two_pass(raw_full_wav, mastered_wav, total_s)
    mastered_dur = probe_dur(mastered_wav)
    print(f"Audio mastered: {mastered_dur:.3f}s (target {total_s:.3f}s), "
          f"pass1 I={stats.get('input_i')} TP={stats.get('input_tp')}")

    concat_txt = seg_dir / "video_concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{Path(s['video']).resolve()}'" for s in sequence) + "\n",
        encoding="utf-8",
    )
    silent_video = seg_dir / "final_video_only.mp4"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", "-movflags", "+faststart", str(silent_video),
    ])

    final_mp4 = OUT_DIR / "the_finite_fiber_unified_lesson_en_1080p30.mp4"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(silent_video), "-i", str(mastered_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
        "-metadata", "title=The Finite Fiber — Unified Narrated Lesson v4 (EN)",
        "-metadata:s:a:0", "language=eng",
        "-t", f"{total_s:.5f}", "-movflags", "+faststart", str(final_mp4),
    ])

    # Global SRT
    srt_lines = []
    idx = 1
    g_t = 0.0
    for s in sequence:
        for c in s["cues"]:
            s0, s1 = g_t + c["start"], g_t + c["end"]
            txt = c["text"].replace("\\N", "\n")
            srt_lines.append(f"{idx}\n{srt_ts(s0)} --> {srt_ts(s1)}\n{txt}\n")
            idx += 1
        g_t += s["total_dur"]
    srt_path = final_mp4.with_suffix(".srt")
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    fmeta = probe_video_meta(final_mp4)
    manifest["outputs"] = {
        "video": str(final_mp4),
        "srt": str(srt_path),
        "duration_s": probe_dur(final_mp4),
        "size_bytes": final_mp4.stat().st_size,
        "probe": fmeta,
        "loudnorm_pass1": stats,
        "loudnorm_processed": mastered_dur,
        "sequence_order": [f"map:{s['key']}" if s.get("kind") == "map" else f"act:{s['n']}"
                           for s in sequence],
    }
    (OUT_DIR / "unified_lesson_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"\nDONE: {final_mp4} ({manifest['outputs']['duration_s']:.3f}s, "
          f"{manifest['outputs']['size_bytes']/1e6:.1f} MB, {idx - 1} cues)")
    print(f"SRT:  {srt_path}")
    return manifest


def audit_no_camera_language():
    bad = re.compile(r"\bcamera\b", re.IGNORECASE)
    hits = []
    for k, info in MAP_SEGMENTS.items():
        if bad.search(info["narr"]):
            hits.append(f"map:{k}")
    for a in ACTS:
        for fld in ("narr_manim", "bridge_narr"):
            if bad.search(a[fld]):
                hits.append(f"act{a['n']}:{fld}")
        for i, b in enumerate(a["master_beats"]):
            if bad.search(b["text"]):
                hits.append(f"act{a['n']}:beat{i}")
    if hits:
        raise ValueError(f"Camera-meta phrasing still present in: {hits}")
    print("Narration audit OK: zero 'camera' references.")


def review_script() -> str:
    """A source-derived editorial script, not a measured SRT timeline."""
    lines = ["# The Finite Fiber — revised narration", "",
             "English voiceover; times below are offsets within the master act. "
             "Map and Manim cue lengths are determined by the actual TTS render.",
             "Historical SRT/manifest files must be regenerated with the revised source.", "",
             "Evidence key: exact finite identity / illustrative or numerical finite model / "
             "measured hardware shots / open global question.", ""]
    for act in ACTS:
        n = act["n"]
        key = "intro" if n == 1 else f"{n-1}to{n}"
        lines += [f"## {act['title']}", "", f"**Map:** {MAP_SEGMENTS[key]['narr']}", "",
                  f"**Explanation:** {act['narr_manim']}", "",
                  f"**Bridge ({act['bridge_s']} s):** {act['bridge_narr']}", "",
                  "**Master sequence**", ""]
        lines.extend(f"- {b['start']:.2f} s — {b['text']}" for b in act["master_beats"])
        lines.append("")
    lines += ["## Outro", "", MAP_SEGMENTS["outro"]["narr"], ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--nvenc", action="store_true")
    ap.add_argument("--crf", type=int, default=22)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--only-act", type=int, choices=range(1, 7), default=None)
    ap.add_argument("--script-review", type=Path, help="Export authoritative revised narration and timing slots as Markdown; no media or TTS needed")
    ap.add_argument("--skip-final-concat", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="Synthesize TTS & audit timings/gaps only")
    ap.add_argument("--tts-backend", choices=("gemini", "espeak"), default="espeak")
    args = ap.parse_args()

    global TTS_BACKEND
    TTS_BACKEND = args.tts_backend
    print(f"TTS backend: {TTS_BACKEND}" + (f" ({GEMINI_TTS_MODEL}, voice={GEMINI_TTS_VOICE})" if TTS_BACKEND == "gemini" else ""))

    audit_no_camera_language()
    if args.script_review:
        args.script_review.write_text(review_script(), encoding="utf-8")
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SEG_DIR.mkdir(parents=True, exist_ok=True)
    tts_dir = SEG_DIR / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = OUT_DIR / "unified_lesson_manifest_v4.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"acts": [], "maps": []}
    acts_by_n = {a["n"]: a for a in manifest.get("acts", [])}
    maps_by_k = {m["key"]: m for m in manifest.get("maps", [])}

    # Build map transition segments
    if args.only_act is None and not args.dry_run:
        print("\n=== Investigation Map Transition Segments ===")
        for idx, key in enumerate(["intro", "1to2", "2to3", "3to4", "4to5", "5to6", "outro"]):
            maps_by_k[key] = build_map_segment(key, SEG_DIR, tts_dir, args, seed=idx + 1)
    elif args.dry_run:
        for key, info in MAP_SEGMENTS.items():
            max_map_s = 28.0 if key == "intro" else 14.0
            d_n, sp_n = normalize_tts(info["narr"], tts_dir / f"map_{key}.wav", max_s=max_map_s)
            print(f"DRY map {key:5s}: narr={d_n:.2f}s (sp {sp_n})")

    acts_to_run = ACTS if args.only_act is None else [a for a in ACTS if a["n"] == args.only_act]
    for act in acts_to_run:
        n = act["n"]
        print(f"\n=== Unified Act {n}: {act['title']} ===")
        d_nm, sp_nm = normalize_tts(act["narr_manim"], tts_dir / f"act{n}_narr_manim.wav", max_s=75.0)
        b_dur = float(act["bridge_s"])
        d_br, sp_br = normalize_tts(act["bridge_narr"], tts_dir / f"act{n}_narr_bridge.wav",
                                    max_s=max(1.0, b_dur - 0.45))
        master_dur = probe_dur(BASE / act["master_file"]) if (BASE / act["master_file"]).exists() else {
            1: 95.0, 2: 85.0, 3: 80.0, 4: 95.0, 5: 110.0, 6: 105.0
        }[n]
        m_dur = math.ceil((d_nm + 1.15) * args.fps - 1e-9) / args.fps
        total_act = m_dur + b_dur + master_dur

        beats = act["master_beats"]
        beat_meta, beat_durs = [], []
        for i, beat in enumerate(beats):
            max_beat = (beats[i + 1]["start"] - beat["start"] - 0.12) if i + 1 < len(beats) else (master_dur - beat["start"] - 0.12)
            d_b, sp_b = normalize_tts(beat["text"], tts_dir / f"act{n}_beat{i:02d}.wav",
                                      max_s=min(40.0, max(0.5, max_beat)))
            beat_durs.append(d_b)
            beat_meta.append({"idx": i, "start": beat["start"], "dur": round(d_b, 3), "speed": sp_b})
            if i > 0:
                prev_end = beats[i - 1]["start"] + beat_durs[i - 1]
                gap = beat["start"] - prev_end
                if gap < 0.04:
                    print(f"  WARNING Act {n} beat {i}: gap={gap:.2f}s (OVERLAP!)", file=sys.stderr)
        print(f"Manim narr {d_nm:.2f}s (sp {sp_nm}) -> m_dur {m_dur:.2f}s | "
              f"bridge {d_br:.2f}s (sp {sp_br}) / {b_dur:.2f}s | master {master_dur:.2f}s | total {total_act:.2f}s")
        if args.dry_run:
            last_end = beats[-1]["start"] + beat_durs[-1]
            print(f"  Master end gap: {master_dur - last_end:.2f}s")
            continue

        cues: list[dict] = []
        cues += make_cues_narr(act["narr_manim"], 0.40, d_nm)
        cues += make_cues_narr(act["bridge_narr"], m_dur + 0.18, d_br)
        for i, beat in enumerate(beats):
            cues += make_cues_narr(beat["text"], m_dur + b_dur + beat["start"], beat_durs[i])
        cues.sort(key=lambda c: c["start"])
        for i, c in enumerate(cues):
            c["start"] = max(0.0, min(c["start"], total_act - 0.2))
            lim = cues[i + 1]["start"] - 0.04 if i + 1 < len(cues) else total_act - 0.05
            c["end"] = min(c["end"], lim)
            if c["end"] <= c["start"] + 0.05:
                c["end"] = min(total_act - 0.02, c["start"] + 0.30)

        meta = {
            "kind": "act", "n": n, "title": act["title"],
            "manim_dur": round(m_dur, 5), "bridge_dur": round(b_dur, 5),
            "master_dur": round(master_dur, 5), "total_dur": round(total_act, 5),
            "narr_manim_s": round(d_nm, 3), "narr_manim_speed": sp_nm,
            "narr_bridge_s": round(d_br, 3), "narr_bridge_speed": sp_br,
            "beats": beat_meta, "cues": cues,
        }
        comb_ass = SEG_DIR / f"act{n}_unified.ass"
        write_unified_act_ass(
            comb_ass, n, cues, BASE / act["hud_ass"], m_dur, b_dur, master_dur,
            bridge_label=(m_dur + 0.15, m_dur + b_dur - 0.22, f"→ {act['bridge_text']}"),
        )
        audio_raw, a_dur = build_audio_mix(act, SEG_DIR, tts_dir, meta)
        meta["audio_raw"] = str(audio_raw)
        meta["audio_raw_dur"] = round(a_dur, 5)
        video_mp4 = build_act_video(act, SEG_DIR, args, meta, comb_ass)
        meta["video"] = str(video_mp4)
        meta["video_probe"] = probe_video_meta(video_mp4)
        print(f"Act {n} video: {video_mp4.name} ({probe_dur(video_mp4):.3f}s, "
              f"{video_mp4.stat().st_size/1e6:.1f} MB, {len(cues)} cues)")
        acts_by_n[n] = meta

    if args.dry_run:
        return

    manifest["acts"] = [acts_by_n[k] for k in sorted(acts_by_n)]
    manifest["maps"] = [maps_by_k[k] for k in ["intro", "1to2", "2to3", "3to4", "4to5", "5to6", "outro"] if k in maps_by_k]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if args.only_act is None and not args.skip_final_concat:
        if len(manifest["acts"]) == 6 and len(manifest["maps"]) == 7:
            finalize(manifest, SEG_DIR)
        else:
            print("Missing segments; skipping final concat.")


if __name__ == "__main__":
    main()
