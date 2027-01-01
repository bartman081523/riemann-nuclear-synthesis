#!/usr/bin/env python3
"""
build_manim_explainer.py — Build a clear, narrated English explainer video from the
six safe-area Manim CE scenes (Acts 1-6 of 'The Finite Fiber').

Design (v2):
  * Canvas 1920x1080@30, background #020306 (matched to the Manim clips).
  * Each Manim clip is trimmed after its built-in fade-in and before its fade-out,
    then played once in calm slow motion (0.24x..1.0x) so its visuals span the
    narration time; any remaining time holds the final diagram with a slow 5% zoom.
  * The 16:9 clip is scaled to 1728x972 and placed top-center, leaving a clean
    108 px bottom band for burned-in English subtitles (ASS, opaque box) — no
    subtitles collide with equations.
  * A dark bridge card (NEXT act + bridge phrase) appears over the lower third
    during the final hold, matching the master v2 bridge banners.
  * espeak-ng narration (en-gb-x-rp, speed 145, pitch 42, amp 175) over a soft
    procedural pad; segments joined with 0.6 s xfade/acrossfade.
  * Outputs: explainer/the_finite_fiber_manim_explainer_en.mp4, .srt, manifest.

All on-screen numbers are the verified EXP values; narration stays explanatory and
never introduces invented claims.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
MANIM_DIR = BASE / "manim_renders"
OUT_DIR = BASE / "explainer"
SR = 48000
FONT = "/usr/share/fonts/TTF/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

sys.path.insert(0, str(BASE.parent / "presentation"))
try:
    import narration  # noqa: E402
    ESPEAK_VOICE = narration.ESPEAK_VOICE
    ESPEAK_SPEED = narration.ESPEAK_SPEED
    ESPEAK_PITCH = narration.ESPEAK_PITCH
    ESPEAK_AMPLITUDE = narration.ESPEAK_AMPLITUDE
except ImportError:
    ESPEAK_VOICE, ESPEAK_SPEED, ESPEAK_PITCH, ESPEAK_AMPLITUDE = "en-gb-x-rp", 145, 42, 175

ACTS = [
    {
        "n": 1,
        "file": "Act1MultiplicityBarrier.mp4",
        "title": "01 · The Multiplicity Barrier",
        "bridge": "Breaking the barrier: from multiplicity to phase",
        "trim_out": 19.45,
        "narration": (
            "Every non-trivial zero of the Riemann zeta function is conjectured to sit on "
            "the critical line, real part one half. Zeta twenty-three tells us more than two thirds "
            "are simple and more than five sixths are distinct. "
            "Over the finite polynomial ring F q of T, formal derivation is smooth and controllable. "
            "Over the ordinary integers Z, discrete differences shatter that structure: the product rule fails. "
            "The project uses Lean to check scoped claims and refute false identities. "
            "The finite-field core is not an unconditional proof of the Riemann hypothesis."
        ),
    },
    {
        "n": 2,
        "file": "Act2AdelicBridge.mp4",
        "title": "02 · Adelic Continuous Bridge",
        "bridge": "Projecting onto two degrees of freedom",
        "trim_out": 23.25,
        "narration": (
            "Now we bridge the discrete and the continuous. "
            "A circle, AddCircle one, is sampled at torsion points for q equals five, seven, eleven and thirteen; "
            "the Fourier chords fill the ring. "
            "At q equals thirteen, quadratic Gauss phases twist the steps into three-dimensional Fresnel helices, "
            "each returning to the unit circle with normalized magnitude one. "
            "But a finite prime torus beyond q equals thirteen never saturates the whole L-two space: "
            "the missing modes keep pulsing as expanding wave rings."
        ),
    },
    {
        "n": 3,
        "file": "Act3Rank2Collapse.mp4",
        "title": "03 · The Rank-2 Collapse",
        "bridge": "Two directions become a walk",
        "trim_out": 14.15,
        "narration": (
            "Here is the master operator W q, the Galois projector Pi G composed with D one times F q, "
            "tested at q equals thirteen in experiment zero seven three. "
            "Unitary first: all thirteen singular values equal one. "
            "Turning on the average over all q minus one scalings collapses every fluctuation mode below ten to the minus fifteen. "
            "Only two directions survive: singular values one, one, and zero for the rest. "
            "This holds in the finite space C to the q; the global Riemann hypothesis remains out of scope."
        ),
    },
    {
        "n": 4,
        "file": "Act4QuantumWalkAndGalois.mp4",
        "title": "04 · Quantum Walk & Galois Separation",
        "bridge": "From discrete symmetry to random spectra",
        "trim_out": 15.45,
        "narration": (
            "From a walk on the group, take q equals five. "
            "The depth L equals floor square root of five, that is two, and the resonance holds nearly forty-three percent "
            "against twenty-five percent uniform noise. "
            "A separate ibm fez experiment reports ninety-eight point zero eight percent, with angle deviations from zero point zero seven to zero point three eight percent. "
            "Scaling to q equals thirty-one on two quantum processors, "
            "the invariant orbit and the orthogonal orbit separate cleanly, and the separation drops to zero point four eight six five on fez "
            "and zero point six hundred eight on kingston."
        ),
    },
    {
        "n": 5,
        "file": "Act5DeligneWignerGUE.mp4",
        "title": "05 · Artin–Schreier · Wigner · GUE",
        "bridge": "Beyond the spectrum: memory at the horizon",
        "trim_out": 10.40,
        "narration": (
            "Now for the statistics. "
            "Artin Schreier sums S of x cubed plus a x are bounded by Deligne at two square root of q. "
            "Stacking parameter a vertically unfolds the planar sums into a tall three-dimensional cylinder, "
            "visually echoing Harrison Wolf's Into the Eye. "
            "Up to q over one thousand, the moments match the semicircle, with a ramification at q congruent to one mod three. "
            "For the fifty-two unfolded Riemann zeros of experiment zero seventy-one, "
            "none of the observed spacings is below zero point two, "
            "and the prime-zero cross-correlation reaches one point four nine one, "
            "with an early spectral form-factor dip of zero point zero one one two."
        ),
    },
    {
        "n": 6,
        "file": "Act6NonMarkovianHorizon.mp4",
        "title": "06 · Non-Markovian Horizon",
        "bridge": "The open horizon",
        "trim_out": 10.35,
        "narration": (
            "Finally, the physical horizon: N equals thirty-one, depth nine hundred forty-two over nine hundred forty-four. "
            "The five expected peaks sit at bins zero, six, thirteen, nineteen and twenty-six. "
            "Baseline hardware gives one hundred sixty-nine thousandths on fez and two hundred ten on kingston, "
            "z scores two point three and nine point three. "
            "With XY4 dynamical decoupling, Pauli twirling and readout, they rise to one hundred ninety-three and two hundred sixty-four thousandths, "
            "z scores six point three and eighteen point seven. "
            "The raw bars show measured counts; the reported exact-five masses are readout corrected. "
            "The uniform five-bin mass is five over thirty-two. A gap to the Markovian prediction remains."
        ),
    },
]


def run(cmd, **kw):
    if "input" not in kw:
        kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    try:
        return subprocess.run(cmd, check=True, **kw)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(f"CMD FAILED: {' '.join(map(str, cmd))}\n")
        if exc.stderr:
            sys.stderr.write(exc.stderr.decode(errors="replace") + "\n")
        raise


def probe_duration(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", str(path)]).stdout.decode().strip()
    return float(out)


def synth_espeak(text: str, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw = out_wav.with_name(out_wav.stem + "_raw.wav")
    run(["espeak-ng", "-v", ESPEAK_VOICE,
         "-s", str(ESPEAK_SPEED),
         "-p", str(ESPEAK_PITCH),
         "-a", str(ESPEAK_AMPLITUDE),
         "-w", str(raw), text])
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
         "-ac", "2", "-ar", str(SR), "-c:a", "pcm_f32le", str(out_wav)])
    raw.unlink(missing_ok=True)
    return probe_duration(out_wav)


def build_bed(duration_s: float, pad_root_hz: float, seed: int) -> np.ndarray:
    """Soft procedural pad under the narration so the track is not dry."""
    n = int(duration_s * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)
    for idx, mult in enumerate((1.0, 1.5, 2.0, 0.5)):
        f = pad_root_hz * mult
        ph = 2.0 * np.pi * f * t + rng.uniform(0, 2 * np.pi)
        amp = 0.026 / (1.0 + idx * 0.7)
        env = 0.55 + 0.25 * np.sin(2.0 * np.pi * (0.08 + 0.02 * idx) * t + idx)
        out[:, 0] += amp * np.sin(ph) * env
        out[:, 1] += amp * np.sin(ph * 1.002 + 0.5) * env
    out[:, 0] += 0.030 * np.sin(2.0 * np.pi * 55.0 * t)
    out[:, 1] += 0.030 * np.sin(2.0 * np.pi * 55.0 * t)
    fi = int(0.6 * SR)
    fo = int(1.2 * SR)
    out[:fi] *= np.linspace(0, 1, fi)[:, None]
    out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return out.astype(np.float32)


def write_f32(path: Path, arr: np.ndarray):
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR),
         "-i", "-", "-c:a", "pcm_f32le", str(path)], input=arr.astype(np.float32).tobytes())


def read_f32(path: Path) -> np.ndarray:
    out = run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
               "-ac", "2", "-ar", str(SR), "-"]).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, 2).copy()


def srt_ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; c = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{c:03d}"


def ass_ts(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h = cs // 360000; cs %= 360000
    m = cs // 6000; cs %= 6000
    s = cs // 100; c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def split_chunks(text: str, max_len: int = 66):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + len(w) + 1 > max_len:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    # Pair consecutive lines into clean two-line captions for the 150 px band.
    paired = []
    for i in range(0, len(lines), 2):
        paired.append("\\N".join(lines[i:i + 2]))
    return paired


def find_font() -> str:
    for cand in (FONT, FONT_BOLD, "/usr/share/fonts/noto/NotoSans-Regular.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(cand).exists():
            return cand
    raise FileNotFoundError("no usable TrueType font found")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seg_dir = OUT_DIR / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    font = find_font()
    crossfade = 0.6
    lead_s = 0.5
    tail_s = 1.0
    bridge_hold = 2.6
    trim_in = 0.45
    min_speed = 0.24
    clip_w, clip_h = 1652, 930
    pad_x = (1920 - clip_w) // 2  # 134

    global_entries = []
    seg_meta = []
    t_cursor = 0.0

    for idx, act in enumerate(ACTS):
        n = act["n"]
        vpath = MANIM_DIR / act["file"]
        if not vpath.exists():
            raise FileNotFoundError(vpath)
        vdur = probe_duration(vpath)

        narr_wav = seg_dir / f"act{n}_narration.wav"
        adur = synth_espeak(act["narration"], narr_wav)

        seg_dur = lead_s + adur + tail_s + bridge_hold
        want_play = lead_s + adur + tail_s

        trim_out = min(act["trim_out"], vdur - 0.02)
        if trim_out - trim_in < 0.5:
            raise ValueError(f"{vpath}: source clip too short after trim")
        eff = trim_out - trim_in
        ratio = eff / want_play
        speed = max(min_speed, min(1.0, ratio))
        play_dur = eff / speed
        hold_dur = max(0.05, seg_dur - play_dur)
        print(
            f"Act {n}: vdur={vdur:.2f}s trim=({trim_in:.2f},{trim_out:.2f}) eff={eff:.2f}s "
            f"narr={adur:.2f}s seg={seg_dur:.2f}s speed={speed:.3f}x play={play_dur:.2f}s hold={hold_dur:.2f}s"
        )

        # --- Audio: narration over pad ---
        narr = read_f32(narr_wav)
        n_tot = int(round(seg_dur * SR))
        mix = build_bed(seg_dur, pad_root_hz=82.41 * (1.0 + 0.04 * idx), seed=500 + n)
        if len(mix) < n_tot:
            mix = np.pad(mix, ((0, n_tot - len(mix)), (0, 0)))
        mix = mix[:n_tot].copy()
        i0 = int(lead_s * SR)
        n_copy = min(len(narr), n_tot - i0)
        peak = float(np.max(np.abs(narr))) or 1.0
        narr_scaled = narr * (0.78 / peak)
        mix[i0:i0 + n_copy] += narr_scaled[:n_copy]
        fi = int(0.15 * SR)
        fo = int(0.45 * SR)
        mix[:fi] *= np.linspace(0, 1, fi)[:, None]
        mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
        mix = np.clip(mix, -0.98, 0.98)
        seg_wav = seg_dir / f"act{n}_mix.wav"
        write_f32(seg_wav, mix)

        # --- Local subtitle cues (word-proportional) ---
        chunks = split_chunks(act["narration"], max_len=66)
        total_words = len(act["narration"].split())
        local_cues = []
        t_n = lead_s
        for ch in chunks:
            n_w = len(ch.replace("\\N", " ").split())
            dur_ch = max(1.4, adur * n_w / total_words)
            start = max(lead_s, min(t_n, lead_s + adur - 0.3))
            end = min(lead_s + adur + 0.25, start + dur_ch)
            if end - start >= 0.8:
                local_cues.append((start, end, ch))
            t_n = start + dur_ch

        card_in = seg_dur - bridge_hold
        card_out = seg_dur - 0.30
        global_entries.append((t_cursor + card_in, t_cursor + card_out, f"→ {act['bridge']}"))
        for a, b, txt in local_cues:
            global_entries.append((t_cursor + a, t_cursor + b, txt))

        # --- ASS subtitles in the bottom 150 px band ---
        ass_path = seg_dir / f"act{n}_subs.ass"
        ass_lines = [
            "[Script Info]",
            "ScriptType: v4.00+",
            "PlayResX: 1920",
            "PlayResY: 1080",
            "WrapStyle: 0",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
             "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
             "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"),
            ("Style: Sub,DejaVu Sans,42,&H00F2F6FB,&H000000FF,&H00030609,&H00030609,"
             "0,0,0,0,100,100,0,0,3,6,0,2,30,30,18,1"),
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]
        for a, b, txt in local_cues:
            parts = txt.split("\\N")
            safe = "\\N".join(
                p.replace("\\", "").replace("{", "[").replace("}", "]") for p in parts
            )
            ass_lines.append(f"Dialogue: 0,{ass_ts(a)},{ass_ts(b)},Sub,,0,0,0,,{safe}")
        ass_path.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")

        next_act = ACTS[(idx + 1) % len(ACTS)]
        card_sub_txt = seg_dir / f"act{n}_card_sub.txt"
        if idx < len(ACTS) - 1:
            card_sub_txt.write_text(f"NEXT  ·  {next_act['title']}", encoding="utf-8")
        else:
            card_sub_txt.write_text("END OF THE MANIM TOUR  ·  FULL 9:30 MASTER AVAILABLE", encoding="utf-8")
        card_main_txt = seg_dir / f"act{n}_card_main.txt"
        card_main_txt.write_text(act["bridge"], encoding="utf-8")

        # --- Video filter: slow-mo clip -> zoom hold -> pad -> subs -> bridge card ---
        zoom_expr = f"1+0.05*clip((t-{play_dur:.3f})/{hold_dur:.3f},0,1)"
        vf = (
            f"trim=start={trim_in:.3f}:end={trim_out:.3f},setpts=(PTS-STARTPTS)/{speed:.5f},"
            f"fps=30,scale={clip_w}:{clip_h}:flags=lanczos,format=yuv420p,"
            f"tpad=stop_mode=clone:stop_duration={seg_dur + 1.0:.3f},"
            f"trim=duration={seg_dur:.3f},setpts=PTS-STARTPTS,"
            f"scale=w='trunc({clip_w}*({zoom_expr})/2)*2':h=-2:eval=frame,"
            f"crop=w={clip_w}:h={clip_h}:x='(iw-{clip_w})/2':y='(ih-{clip_h})/2',"
            f"pad=1920:1080:{pad_x}:0:color=0x020306,"
            # fade clip to clean background before the bridge card (prevents overlap)
            f"fade=t=out:st={max(0.0, card_in - 0.55):.2f}:d=0.45,"
            # bottom band separator
            f"drawbox=x=0:y={clip_h}:w=iw:h=2:color=0x1D3A42@0.9:t=fill,"
            f"subtitles=filename='{ass_path.as_posix()}',"
            # bridge card panel
            f"drawbox=x=140:y=735:w=1640:h=170:color=0x020306@0.86:t=fill:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawbox=x=140:y=735:w=1640:h=3:color=0x5CE0D8@0.95:t=fill:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawbox=x=140:y=902:w=1640:h=3:color=0x5CE0D8@0.55:t=fill:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawtext=fontfile={font}:textfile={card_sub_txt.as_posix()}:fontcolor=0x8FE3DE:"
            f"fontsize=25:x=(w-text_w)/2:y=756:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})',"
            f"drawtext=fontfile={font}:textfile={card_main_txt.as_posix()}:fontcolor=0xF0F7FA:"
            f"fontsize=44:x=(w-text_w)/2:y=806:"
            f"enable='between(t,{card_in:.2f},{card_out:.2f})'"
        )

        seg_mp4 = seg_dir / f"act{n}_seg.mp4"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(vpath), "-i", str(seg_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
            "-t", f"{seg_dur:.3f}", "-movflags", "+faststart", str(seg_mp4),
        ])

        seg_meta.append({
            "n": n, "file": act["file"], "title": act["title"],
            "video_dur": vdur, "trim_in": trim_in, "trim_out": trim_out,
            "speed": speed, "play_dur": play_dur, "hold_dur": hold_dur,
            "narration_dur": adur, "seg_dur": seg_dur,
            "seg_mp4": str(seg_mp4), "start_global": t_cursor,
        })
        t_cursor += seg_dur - crossfade

    # --- Final assembly with 0.6 s crossfades ---
    final = OUT_DIR / "the_finite_fiber_manim_explainer_en.mp4"
    seg_paths = [Path(m["seg_mp4"]) for m in seg_meta]
    durs = [probe_duration(p) for p in seg_paths]
    n_seg = len(seg_paths)
    inputs = []
    for p in seg_paths:
        inputs += ["-i", str(p)]

    fc = []
    vprev = "[0:v]"
    # Use sample-aligned audio mixing instead of chaining acrossfade timestamps.
    from build_fast_loops import _aligned_audio_mix, validate_stream_durations
    for i, duration in enumerate(durs):
        fc.append(f"[{i}:a]aresample=48000,apad=whole_dur={duration:.6f},atrim=duration={duration:.6f}[a{i}]")
    offset = 0.0
    for i in range(1, n_seg):
        offset += durs[i - 1] - crossfade
        vout = f"[v{i}]"
        fc.append(f"{vprev}[{i}:v]xfade=transition=fade:duration={crossfade}:offset={offset:.4f}{vout}")
        vprev = vout
    aprev = _aligned_audio_mix(fc, durs, crossfade)

    # First pass with loudnorm on the assembled mix
    total_expected = sum(durs) - crossfade * (n_seg - 1)
    fc.append(f"{vprev}fade=t=in:st=0:d=0.5,fade=t=out:st={total_expected - 0.8:.3f}:d=0.8[vf]")
    fc.append(f"{aprev}loudnorm=I=-16:TP=-1.5:LRA=10[aout]")
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(fc),
        "-map", "[vf]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-t", f"{total_expected:.3f}", "-movflags", "+faststart", str(final),
    ])

    validate_stream_durations(final, total_expected, 30)
    # --- Global SRT ---
    srt_path = final.with_suffix(".srt")
    global_entries.sort(key=lambda e: e[0])
    lines = []
    for i, (a, b, txt) in enumerate(global_entries, 1):
        srt_txt = txt.replace("\\N", "\n")
        lines.append(f"{i}\n{srt_ts(a)} --> {srt_ts(b)}\n{srt_txt}\n")
    srt_path.write_text("\n".join(lines), encoding="utf-8")

    total = probe_duration(final)
    print(f"\nfinal: {final} ({total:.2f}s, expected {total_expected:.2f}s)")
    print(f"srt:   {srt_path}")
    manifest = {
        "output": str(final),
        "srt": str(srt_path),
        "duration_s": total,
        "expected_s": total_expected,
        "segments": seg_meta,
    }
    (OUT_DIR / "explainer_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
