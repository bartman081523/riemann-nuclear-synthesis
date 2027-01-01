#!/usr/bin/env python3
"""
The Finite Fiber — Frame-accurate procedural audio synthesis (48 kHz / 32-bit float stereo WAV)
Synchronised with render_finite_fiber_proto.py (Acts 3, 4, 5, 6):
  - Act 3: 13 singular-value oscillators (U -> W_q, rank-2 collapse)
  - Act 4: q=5 QuQuint resonance (L=2) & q=31 dual-QPU stereo separation (fez L / kingston R)
  - Act 5: Artin-Schreier particles (q=53) + 17 GUE modal bells
  - Act 6: N=31 non-Markovian noise -> XY4 filter gate -> 5-peak chord [0, 6, 13, 19, 26]

Usage:
  python3 synth_finite_fiber_audio.py --act 4 --preview
  python3 synth_finite_fiber_audio.py --act 6 --4k \
      --json-fez pt_qpu_nonmarkovian_089_raw_fez.json \
      --json-kingston pt_qpu_nonmarkovian_089_raw_kingston.json
"""

import argparse
import json
import math
import os
import struct
import numpy as np

SR = 48000

ACT_FULL_DURATIONS = {
    1: 95.0,
    2: 85.0,
    3: 80.0,
    4: 95.0,
    5: 110.0,
    6: 105.0,
}
QPE31_PEAK_BINS = [0, 6, 13, 19, 26]

EXP089_DEFAULTS = {
    "fez": {
        "galois_inv_base": 0.82400, "galois_ortho_base": 0.22125,
        "galois_inv_mit": 0.78400,  "galois_ortho_mit": 0.29750,
        "markov_exact5": 0.43079,
        "base_exact5": 0.16946,
        "mit_exact5": 0.19262,
    },
    "kingston": {
        "galois_inv_base": 0.86975, "galois_ortho_base": 0.15950,
        "galois_inv_mit": 0.85075,  "galois_ortho_mit": 0.24275,
        "markov_exact5": 0.52477,
        "base_exact5": 0.20976,
        "mit_exact5": 0.26383,
    },
}


# ============================================================================
# 1. DATA LOADER & MATHEMATICS
# ============================================================================

def _counts_to_exact5(counts_dict: dict) -> float:
    total, hit = 0.0, 0.0
    for k, v in counts_dict.items():
        if isinstance(k, str):
            kc = k.strip().split()[-1]
            idx = int(kc, 2) if set(kc) <= {"0", "1"} else int(kc)
        else:
            idx = int(k)
        if 0 <= idx < 32:
            total += float(v)
            if idx in QPE31_PEAK_BINS:
                hit += float(v)
    return hit / total if total > 0 else 0.0


def load_qpu_audio_data(json_path: str | None, backend_key: str) -> dict:
    d = dict(EXP089_DEFAULTS[backend_key])
    if not json_path or not os.path.isfile(json_path):
        return d
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        for src_key, dst_key in [
            ("baseline_arm0_counts", "base_exact5"),
            ("mitigated_arm0_counts", "mit_exact5"),
            ("arm0_baseline", "base_exact5"),
            ("arm0_mitigated", "mit_exact5"),
        ]:
            if src_key in raw and isinstance(raw[src_key], dict):
                d[dst_key] = _counts_to_exact5(raw[src_key])
        if "baseline" in raw and isinstance(raw["baseline"], dict):
            b_arm = raw["baseline"].get("arm0", raw["baseline"])
            if isinstance(b_arm, dict) and "counts" in b_arm:
                d["base_exact5"] = _counts_to_exact5(b_arm["counts"])
        if "mitigated" in raw and isinstance(raw["mitigated"], dict):
            m_arm = raw["mitigated"].get("arm0", raw["mitigated"])
            if isinstance(m_arm, dict) and "counts" in m_arm:
                d["mit_exact5"] = _counts_to_exact5(m_arm["counts"])
        for k in ("galois_inv_base", "galois_ortho_base", "galois_inv_mit", "galois_ortho_mit"):
            if k in raw:
                d[k] = float(raw[k])

        # EXP-089 real schema: raw_counts_baseline / raw_counts_xy4_twirl
        rb = raw.get("raw_counts_baseline")
        rm = raw.get("raw_counts_xy4_twirl")
        if isinstance(rb, dict) and isinstance(rb.get("arm0_n31_qpe_opt"), dict):
            d["base_exact5"] = _counts_to_exact5(rb["arm0_n31_qpe_opt"])
        if isinstance(rm, dict) and isinstance(rm.get("arm0_n31_qpe_opt"), dict):
            d["mit_exact5"] = _counts_to_exact5(rm["arm0_n31_qpe_opt"])

        def _p0_arm(block, arm):
            counts = block.get(arm) if isinstance(block, dict) else None
            if not isinstance(counts, dict):
                return None
            total = sum(float(v) for v in counts.values())
            return float(counts.get("0", 0)) / total if total > 0 else None

        for block, suffix in ((rb, "base"), (rm, "mit")):
            inv = _p0_arm(block, "arm2_q31_galois_inv")
            ort = _p0_arm(block, "arm3_q31_galois_ortho_k2")
            if inv is not None:
                d[f"galois_inv_{suffix}"] = inv
            if ort is not None:
                d[f"galois_ortho_{suffix}"] = ort
    except Exception as exc:
        print(f"[Warning] Audio loader fallback for {json_path} ({exc})")
    return d


def build_weil_operators(q: int):
    idx = np.arange(q, dtype=np.int64)
    zeta = np.exp(2j * np.pi / q)
    F_q = (zeta ** np.outer(idx, idx)) / np.sqrt(q)
    D_1 = np.diag(zeta ** ((idx * idx) % q))
    Pi_G = np.zeros((q, q), dtype=np.complex128)
    for a in range(1, q):
        M_a = np.zeros((q, q), dtype=np.complex128)
        for x in range(q):
            M_a[(a * x) % q, x] = 1.0
        Pi_G += M_a
    Pi_G /= (q - 1)
    U = D_1 @ F_q
    return U, Pi_G @ U


def compute_artin_schreier_angles(q: int) -> np.ndarray:
    x = np.arange(q, dtype=np.int64)
    angles = np.zeros(q, dtype=np.float64)
    denom = 2.0 * math.sqrt(q)
    for a in range(q):
        s_val = np.sum(np.exp(2j * np.pi * ((x**3 + a * x) % q) / q))
        angles[a] = math.acos(np.clip(s_val.real / denom, -1.0, 1.0))
    return angles


# ============================================================================
# 2. DSP BUILDING BLOCKS
# ============================================================================

def pan_stereo(mono: np.ndarray, pan: float) -> np.ndarray:
    angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (0.25 * math.pi)
    out = np.empty((len(mono), 2), dtype=np.float64)
    out[:, 0] = mono * math.cos(angle)
    out[:, 1] = mono * math.sin(angle)
    return out


def synth_modal_bell(freq: float, dur_s: float, amp: float = 0.25) -> np.ndarray:
    n = int(SR * dur_s)
    t = np.arange(n, dtype=np.float64) / SR
    partials = [(1.00, 1.00, 1.8), (2.00, 0.55, 2.6), (2.76, 0.32, 3.8), (4.07, 0.18, 5.2), (5.43, 0.10, 7.0)]
    sig = np.zeros(n, dtype=np.float64)
    attack = np.minimum(1.0, t / 0.004)
    for ratio, weight, decay in partials:
        f = freq * ratio
        if f < SR * 0.45:
            sig += weight * np.sin(2.0 * np.pi * f * t) * np.exp(-decay * t)
    return sig * attack * amp


def correlated_nonmarkovian_noise(n_samples: int, seed: int, alpha_mem: float = 0.965) -> np.ndarray:
    """
    Generates temporally correlated (non-Markovian) noise via a 1-pole memory filter
    plus slow coherent phase modulation (crosstalk character).
    """
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n_samples)
    # Fast FFT convolution with an exponential memory kernel h[k] = alpha^k
    k_len = 512
    kernel = alpha_mem ** np.arange(k_len, dtype=np.float64)
    kernel /= np.linalg.norm(kernel)
    n_fft = 1 << (n_samples + k_len - 1).bit_length()
    colored = np.fft.irfft(np.fft.rfft(white, n=n_fft) * np.fft.rfft(kernel, n=n_fft), n=n_fft)[:n_samples]
    return colored / (np.std(colored) + 1e-12)


def apply_stereo_reverb(stereo: np.ndarray, rt60: float = 2.6, wet: float = 0.28) -> np.ndarray:
    rng = np.random.default_rng(42)
    ir_len = int(SR * rt60)
    t = np.arange(ir_len, dtype=np.float64) / SR
    env = np.exp(-6.907755 * t / rt60) * np.minimum(1.0, t / 0.025)
    n_fft = 1 << (len(stereo) + ir_len - 1).bit_length()
    wet_sig = np.zeros_like(stereo)
    for ch in range(2):
        ir = rng.standard_normal(ir_len) * env
        ir = np.convolve(ir, np.ones(12) / 12.0, mode="same")
        ir /= (np.linalg.norm(ir) + 1e-12)
        conv = np.fft.irfft(np.fft.rfft(stereo[:, ch], n=n_fft) * np.fft.rfft(ir, n=n_fft), n=n_fft)[:len(stereo)]
        wet_sig[:, ch] = conv
    return (1.0 - wet) * stereo + wet * wet_sig


def write_wav_float32(path: str, stereo: np.ndarray):
    """Soft-limit, write float WAV, then apply unified EBU R128 loudness (-16 LUFS).

    Replacing the old per-act peak normalization (-1.0 dBFS) prevents loudness
    jumps between acts (Hoch 9 fix). Falls back to peak normalization if ffmpeg
    loudnorm is unavailable.
    """
    import subprocess, tempfile
    stereo = np.tanh(stereo * 0.95)
    peak = np.max(np.abs(stereo)) + 1e-12
    stereo = (stereo / peak) * 0.89125  # safety scale before loudnorm
    data = stereo.astype(np.float32).tobytes()
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            raw_path = tf.name
        with open(raw_path, "wb") as f:
            f.write(b"RIFF")
            f.write(struct.pack("<I", 36 + len(data)))
            f.write(b"WAVEfmt ")
            f.write(struct.pack("<IHHIIHH", 16, 3, 2, SR, SR * 8, 8, 32))
            f.write(b"data")
            f.write(struct.pack("<I", len(data)))
            f.write(data)
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", raw_path,
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", path,
        ], check=True)
        os.remove(raw_path)
    except Exception:
        with open(path, "wb") as f:
            f.write(b"RIFF")
            f.write(struct.pack("<I", 36 + len(data)))
            f.write(b"WAVEfmt ")
            f.write(struct.pack("<IHHIIHH", 16, 3, 2, SR, SR * 8, 8, 32))
            f.write(b"data")
            f.write(struct.pack("<I", len(data)))
            f.write(data)


# ============================================================================
# 3. ACT SYNTHESISERS (ACTS 1-6)
# ============================================================================

def synth_act1(duration_s: float) -> np.ndarray:
    """
    Prologue & Act 1 (00:00-01:35):
      - t in [0.000, 0.232): 55 Hz sub-bass + harmonic series + 7 golden zero impulses
      - t in [0.232, 0.579): left warm F_q[T] overtone (with reverb), right dry Z clicks (no reverb)
      - t in [0.579, 1.000]: 122 counterexample dissonances -> lock into a pure fifth at 0 sorry
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    wet_bus = np.zeros((n_samples, 2), dtype=np.float64)
    dry_bus = np.zeros((n_samples, 2), dtype=np.float64)

    # --- Phase A: Prologue (55 Hz + harmonic series) ---
    w_pro = np.clip(1.0 - np.maximum(0.0, (t_norm - 0.20) / 0.055), 0.0, 1.0)
    ramp_over = np.clip(t_norm / 0.20, 0.0, 1.0)
    sub = 0.22 * np.sin(2.0 * np.pi * 55.0 * t_audio) * (0.45 + 0.55 * w_pro)
    overtones = (
        0.10 * np.sin(2.0 * np.pi * 110.0 * t_audio)
        + 0.07 * np.sin(2.0 * np.pi * 165.0 * t_audio) * ramp_over
        + 0.05 * np.sin(2.0 * np.pi * 220.0 * t_audio) * (ramp_over ** 1.5)
        + 0.03 * np.sin(2.0 * np.pi * 275.0 * t_audio) * (ramp_over ** 2.0)
    ) * w_pro
    wet_bus += pan_stereo(sub + overtones, 0.0)

    # 7 golden zero impulses in the prologue
    for i, u_pos in enumerate([0.04, 0.075, 0.105, 0.135, 0.16, 0.185, 0.205]):
        idx = int(u_pos * duration_s * SR)
        bell = synth_modal_bell(220.0 * (1.0 + 0.25 * (i % 4)), dur_s=1.4, amp=0.075)
        nb = min(len(bell), n_samples - idx)
        if nb > 0:
            wet_bus[idx:idx + nb] += pan_stereo(bell[:nb], -0.45 + 0.15 * i)

    # --- Phase B: Multiplicity Barrier (Split Stereo) ---
    w_bar = (
        np.clip((t_norm - 0.215) / 0.045, 0.0, 1.0)
        * np.clip(1.0 - np.maximum(0.0, (t_norm - 0.55) / 0.05), 0.0, 1.0)
    )
    # Left (-0.68): warm, continuous F_q[T] string pad with gentle vibrato
    vib = 0.003 * np.sin(2.0 * np.pi * 4.8 * t_audio)
    phase_f = 2.0 * np.pi * 110.0 * np.cumsum(1.0 + vib) / SR
    fq_pad = (
        0.18 * np.sin(phase_f)
        + 0.10 * np.sin(2.0 * phase_f)
        + 0.06 * np.sin(3.0 * phase_f)
        + 0.03 * np.sin(4.0 * phase_f)
    ) * w_bar
    wet_bus += pan_stereo(fq_pad, -0.68)

    # Right (+0.68): dry, woody click impulses (no reverb on dry_bus)
    rng = np.random.default_rng(1969)
    n_clicks = max(14, int(duration_s * 0.45))
    click_u = np.linspace(0.245, 0.555, n_clicks) + rng.uniform(-0.003, 0.003, size=n_clicks)
    for k, u_pos in enumerate(np.clip(click_u, 0.24, 0.56)):
        idx = int(u_pos * duration_s * SR)
        click_len = min(int(0.018 * SR), n_samples - idx)
        if click_len > 0:
            tk = np.arange(click_len, dtype=np.float64) / SR
            fc = 1150.0 + (k % 5) * 280.0
            wood = (
                0.24 * np.sin(2.0 * np.pi * fc * tk)
                + 0.12 * np.sin(2.0 * np.pi * (fc * 1.93) * tk)
            ) * np.exp(-320.0 * tk)
            dry_bus[idx:idx + click_len] += pan_stereo(wood, 0.68)

    # --- Phase C: 122 counterexamples -> pure fifth at '0 sorry' ---
    w_ce = (
        np.clip((t_norm - 0.60) / 0.08, 0.0, 1.0)
        * np.clip(1.0 - np.maximum(0.0, (t_norm - 0.76) / 0.08), 0.0, 1.0)
    )
    # Dissonant minor second during the amber-red glow
    friction = (
        0.11 * np.sin(2.0 * np.pi * 220.00 * t_audio)
        + 0.10 * np.sin(2.0 * np.pi * 233.08 * t_audio)
        + 0.06 * np.sin(2.0 * np.pi * 311.13 * t_audio)
    ) * w_ce
    wet_bus += pan_stereo(friction, 0.0)

    # 122 fine counterexample shards in stereo space
    for i in range(122):
        onset_u = 0.615 + (i / 122.0) * 0.145
        idx = int(onset_u * duration_s * SR)
        g_len = min(int(0.022 * SR), n_samples - idx)
        if g_len > 0:
            tg = np.arange(g_len, dtype=np.float64) / SR
            fg = 440.0 + ((i * 73) % 1050)
            shard = 0.055 * np.sin(2.0 * np.pi * fg * tg) * np.exp(-210.0 * tg)
            wet_bus[idx:idx + g_len] += pan_stereo(shard, math.cos(i * 2.39996) * 0.85)

    # Lock into a pure fifth (A2 + E3 + A3 + E4) + verification bell
    w_ver = np.clip((t_norm - 0.76) / 0.10, 0.0, 1.0)
    fifth = (
        0.20 * np.sin(2.0 * np.pi * 110.0 * t_audio)
        + 0.15 * np.sin(2.0 * np.pi * 165.0 * t_audio)
        + 0.09 * np.sin(2.0 * np.pi * 220.0 * t_audio)
        + 0.05 * np.sin(2.0 * np.pi * 330.0 * t_audio)
    ) * w_ver
    wet_bus += pan_stereo(fifth, 0.0)

    v_idx = int(0.84 * duration_s * SR)
    v_bell = synth_modal_bell(659.25, dur_s=max(1.2, duration_s * 0.15), amp=0.16)
    nvb = min(len(v_bell), n_samples - v_idx)
    if nvb > 0:
        wet_bus[v_idx:v_idx + nvb] += pan_stereo(v_bell[:nvb], 0.0)

    out = apply_stereo_reverb(wet_bus, rt60=2.6, wet=0.32) + dry_bus
    fade_in = min(int(SR * 0.35), n_samples // 4)
    fade_out = min(int(SR * 0.65), n_samples // 4)
    out[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    out[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return out


def synth_act2(duration_s: float) -> np.ndarray:
    """
    Act 2 (01:35-03:00): Inside the Local Fiber (paced v2)
      - t in [0.000, 0.180): brisk AddCircle 1 pad + plucked overtones for q in {5, 7, 11, 13}
      - t in [0.145, 0.385): phase-modulated arpeggios from D_1 = diag(zeta_13^{x^2})
      - t in [0.385, 1.000]: pulsing L^2 wave-loop cycles with wide hall reverb
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # Continuous choir pad for AddCircle 1 (C2 + G2 + C3)
    slow_swell = 0.78 + 0.22 * np.sin(2.0 * np.pi * (t_norm * 2.5))
    pad_gain = 1.0 - 0.30 * np.clip((t_norm - 0.42) / 0.58, 0.0, 1.0)
    pad = (
        0.16 * np.sin(2.0 * np.pi * 65.41 * t_audio)
        + 0.11 * np.sin(2.0 * np.pi * 98.00 * t_audio)
        + 0.07 * np.sin(2.0 * np.pi * 130.81 * t_audio)
    ) * slow_swell * pad_gain
    stereo += pan_stereo(pad, 0.0)

    # --- Phase A: brisk sequence q in {5, 7, 11, 13} synchronised with build_act2_geometry ---
    windows = [
        (0.004, 0.045, 5),
        (0.048, 0.082, 7),
        (0.085, 0.118, 11),
        (0.121, 0.165, 13),
    ]
    for u0, u1, q_val in windows:
        for k in range(q_val):
            onset_u = u0 + (k / max(1, q_val)) * (u1 - u0) * 0.88
            idx = int(onset_u * duration_s * SR)
            n_p = min(int(0.45 * SR), n_samples - idx)
            if n_p > 0:
                tp = np.arange(n_p, dtype=np.float64) / SR
                f_k = 220.0 * (2.0 ** (k / q_val))
                env = np.minimum(1.0, tp / 0.005) * np.exp(-6.5 * tp)
                pluck = (0.095 * np.sin(2.0 * np.pi * f_k * tp) + 0.032 * np.sin(4.0 * np.pi * f_k * tp)) * env
                stereo[idx:idx + n_p] += pan_stereo(pluck, math.cos(2.0 * math.pi * k / q_val) * 0.72)

    # --- Phase B: quadratic Gauss phases D_1 * F_13 (2 passes of 13 steps each) ---
    q = 13
    n_steps = 2 * q
    for s_i in range(n_steps):
        x = s_i % q
        phi = ((x * x) % q) / float(q)
        onset_u = 0.150 + (s_i / n_steps) * (0.385 - 0.150)
        idx = int(onset_u * duration_s * SR)
        n_g = min(int(0.55 * SR), n_samples - idx)
        if n_g > 0:
            tg = np.arange(n_g, dtype=np.float64) / SR
            fc = 261.63 * (2.0 ** (phi * 1.5))
            mod_env = np.exp(-9.0 * tg)
            pm_idx = 0.65 + 1.85 * phi
            voice = 0.09 * np.sin(2.0 * np.pi * fc * tg + pm_idx * mod_env * np.sin(4.0 * np.pi * fc * tg))
            voice *= np.minimum(1.0, tg / 0.006) * np.exp(-4.5 * tg)
            stereo[idx:idx + n_g] += pan_stereo(voice, math.cos(2.0 * math.pi * phi) * 0.80)

    # --- Phase C: finite torus vs. L^2 — 4 pulsing loop cycles of 14 fourierLp modes k = 7..20 ---
    loop_len_u = 0.145
    n_cycles = 5
    for cyc in range(n_cycles):
        cyc_start_u = 0.385 + cyc * loop_len_u
        if cyc_start_u >= 0.99:
            break
        for m in range(14):
            k_mode = 7 + m
            onset_u = cyc_start_u + (m / 14.0) * loop_len_u * 0.55
            if onset_u >= 0.995:
                continue
            idx = int(onset_u * duration_s * SR)
            n_r = min(int(3.2 * SR), n_samples - idx)
            if n_r > 0:
                tr = np.arange(n_r, dtype=np.float64) / SR
                f_mode = min(6500.0, 130.81 * (k_mode / 2.0))
                fade_m = np.minimum(1.0, tr / 0.35) * np.exp(-1.6 * tr)
                amp_m = (0.026 * math.exp(-0.08 * m)) * (0.75 + 0.25 * cyc) * max(0.35, 1.0 - 0.12 * cyc)
                ring = amp_m * np.sin(2.0 * np.pi * f_mode * tr) * fade_m
                stereo[idx:idx + n_r] += pan_stereo(ring, math.sin(k_mode * 1.15 + cyc * 0.8) * 0.90)
            # rhythmic low pulse at cycle start (beat accent)
        p_idx = int(cyc_start_u * duration_s * SR)
        n_pulse = min(int(1.2 * SR), n_samples - p_idx)
        if n_pulse > 0:
            tb = np.arange(n_pulse, dtype=np.float64) / SR
            pulse_wave = 0.10 * np.sin(2.0 * np.pi * 55.0 * tb) * np.minimum(1.0, tb / 0.04) * np.exp(-3.2 * tb)
            stereo[p_idx:p_idx + n_pulse] += pan_stereo(pulse_wave, 0.0)

    fade_in = min(int(SR * 0.35), n_samples // 4)
    fade_out = min(int(SR * 0.85), n_samples // 4)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return apply_stereo_reverb(stereo, rt60=3.6, wet=0.36)


def synth_act3(fps: int, duration_s: float, q: int = 13) -> np.ndarray:
    total_frames = int(fps * duration_s)
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_frames = np.linspace(0.0, duration_s, total_frames)

    U, W_q = build_weil_operators(q)
    sigma_curves = np.zeros((q, total_frames), dtype=np.float64)
    for f in range(total_frames):
        u = f / max(1, total_frames - 1)
        alpha = u * u * (3.0 - 2.0 * u)
        _, sigma_curves[:, f], _ = np.linalg.svd((1.0 - alpha) * U + alpha * W_q)

    stereo = pan_stereo(0.14 * np.sin(2.0 * np.pi * 55.0 * t_audio), 0.0)
    base_freqs = [110.0, 165.0] + [220.0 * (2.0 ** (k / q)) for k in range(2, q)]

    for m in range(q):
        sig_env = np.interp(t_audio, t_frames, sigma_curves[m])
        if m < 2:
            phase = 2.0 * np.pi * base_freqs[m] * t_audio
            voice = (0.24 * np.sin(phase) + 0.07 * np.sin(2.0 * phase)) * sig_env
            pan = -0.18 if m == 0 else 0.18
        else:
            f_inst = base_freqs[m] * (0.88 + 0.12 * sig_env)
            phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
            voice = np.sin(phase) * (0.11 * (sig_env ** 1.6))
            pan = math.cos(2.0 * math.pi * m / q) * 0.75
        stereo += pan_stereo(voice, pan)

    fade = int(SR * 0.4)
    stereo[:fade] *= np.linspace(0.0, 1.0, fade)[:, None]
    stereo[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    return apply_stereo_reverb(stereo, rt60=2.8, wet=0.30)


def synth_act4(duration_s: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Act 4:
      - t in [0.0, 0.45): q=5 QuQuint walk (peak at L=2 -> resonance chord + shot clicks)
      - t in [0.45, 1.0]: q=31 dual-QPU stereo separation (fez left, kingston right)
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    w_q5 = np.clip(1.0 - np.maximum(0.0, (t_norm - 0.38) / 0.12), 0.0, 1.0)
    w_q31 = np.clip((t_norm - 0.42) / 0.12, 0.0, 1.0)

    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # --- Part A: q=5 QuQuint walk & L=2 resonance ---
    step_phase = np.minimum(1.0, t_norm / 0.35)
    res_boost = np.exp(-((step_phase - 0.65) ** 2) / 0.04)  # Exactly synchronised with the render peak

    # 5 diskrete Walk-Taktpulse (L = 0..4)
    for step_idx in range(5):
        onset_s = (0.04 + step_idx * 0.075) * duration_s
        s_idx = int(onset_s * SR)
        is_l2 = (step_idx == 2)
        bell = synth_modal_bell(440.0 if is_l2 else 220.0 * (1.0 + 0.15 * step_idx), 0.7 if is_l2 else 0.25,
                                amp=0.22 if is_l2 else 0.09)
        n_b = min(len(bell), n_samples - s_idx)
        if n_b > 0:
            stereo[s_idx:s_idx + n_b] += pan_stereo(bell[:n_b], 0.0)

    # Warm resonance chord at L = 2 (D2 + A2 + F#3)
    q5_chord = (
        0.18 * np.sin(2.0 * np.pi * 146.83 * t_audio)
        + 0.14 * np.sin(2.0 * np.pi * 220.00 * t_audio)
        + 0.10 * np.sin(2.0 * np.pi * 369.99 * t_audio)
    ) * (0.25 + 0.75 * res_boost) * w_q5
    stereo += pan_stereo(q5_chord, 0.0)

    # Subtle hardware shot clicks during the q=5 overlap
    rng = np.random.default_rng(63)
    shot_times = rng.uniform(0.18 * duration_s, 0.40 * duration_s, size=90)
    for st in shot_times:
        idx = int(st * SR)
        if idx + 120 < n_samples:
            tk = np.arange(120, dtype=np.float64) / SR
            click = 0.035 * np.sin(2.0 * np.pi * 3200.0 * tk) * np.exp(-80.0 * tk)
            stereo[idx:idx + 120] += pan_stereo(click, rng.uniform(-0.5, 0.5))

    # --- Part B: q=31 dual-QPU stereo separation (fez left, kingston right) ---
    mit_blend = np.clip((t_norm - 0.62) / 0.25, 0.0, 1.0)
    mit_s = mit_blend * mit_blend * (3.0 - 2.0 * mit_blend)

    for pan_pos, data, f_root in [(-0.72, fez, 110.0), (0.72, kingston, 110.45)]:
        inv_env = ((1.0 - mit_s) * data["galois_inv_base"] + mit_s * data["galois_inv_mit"]) * w_q31
        ort_env = ((1.0 - mit_s) * data["galois_ortho_base"] + mit_s * data["galois_ortho_mit"]) * w_q31

        # Invariant sector (k=0): clear fifth
        v_inv = (0.26 * np.sin(2.0 * np.pi * f_root * t_audio)
                 + 0.15 * np.sin(2.0 * np.pi * (f_root * 1.5) * t_audio)) * inv_env
        # Orthogonal sector (k=2): lower, slightly beating secondary layer
        v_ort = (0.14 * np.sin(2.0 * np.pi * (f_root * 1.414) * t_audio)) * ort_env

        stereo += pan_stereo(v_inv + v_ort, pan_pos)

    fade = int(SR * 0.4)
    stereo[:fade] *= np.linspace(0.0, 1.0, fade)[:, None]
    stereo[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    return apply_stereo_reverb(stereo, rt60=2.6, wet=0.28)


def synth_act5(duration_s: float, q: int = 53) -> np.ndarray:
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    pad = 0.13 * np.sin(2.0 * np.pi * 82.41 * t_audio) + 0.08 * np.sin(2.0 * np.pi * 123.61 * t_audio)
    stereo = pan_stereo(pad, 0.0)

    angles = compute_artin_schreier_angles(q)
    raw_sp = np.diff(np.sort(angles))
    norm_sp = raw_sp / (np.mean(raw_sp) + 1e-12)

    draw_end = duration_s / 1.35
    for a in range(q):
        s_idx = int((a / q) * draw_end * 0.92 * SR)
        freq = 330.0 * (2.0 ** (angles[a] / math.pi * 1.5))
        n_g = min(int(SR * 0.55), n_samples - s_idx)
        if n_g > 0:
            tg = np.arange(n_g, dtype=np.float64) / SR
            grain = 0.055 * np.sin(2.0 * np.pi * freq * tg) * (np.sin(np.pi * tg / 0.55) ** 2)
            stereo[s_idx:s_idx + n_g] += pan_stereo(grain, math.cos(angles[a]) * 0.8)

    n_bells = 17
    bell_indices = np.linspace(0, len(norm_sp) - 1, n_bells, dtype=int)
    for idx_pos, sp_idx in enumerate(bell_indices):
        delta_j = float(norm_sp[sp_idx])
        s_idx = int((0.55 + (idx_pos / max(1, n_bells - 1)) * 0.33) * duration_s * SR)
        bell = synth_modal_bell(293.66 * (2.0 ** (np.clip(delta_j, 0.15, 2.6) * 0.65)), 2.4, amp=0.14)
        n_b = min(len(bell), n_samples - s_idx)
        if n_b > 0:
            stereo[s_idx:s_idx + n_b] += pan_stereo(bell[:n_b], ((idx_pos / max(1, n_bells - 1)) * 2.0 - 1.0) * 0.65)

    fade_in, fade_out = int(SR * 0.35), int(SR * 0.8)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return apply_stereo_reverb(stereo, rt60=3.2, wet=0.34)


def synth_act6(duration_s: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Act 6: N=31 dual-QPU XY4 filter gate from non-Markovian noise
    into the 5-peak chord [0, 6, 13, 19, 26] (fez left, kingston right).
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    # Exactly synchronised with render_finite_fiber_proto.py (t in [0.35, 0.75])
    mit_raw = np.clip((t_norm - 0.35) / 0.40, 0.0, 1.0)
    mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)

    # Rhythmic XY4 echo pulse during the activation phase (8 Hz)
    xy4_active = ((t_norm >= 0.35) & (t_norm <= 0.75)).astype(np.float64)
    xy4_gate = 1.0 - 0.32 * xy4_active * (0.5 - 0.5 * np.cos(2.0 * np.pi * 8.0 * t_audio))

    # 1. Deep 55 Hz sub drone (carries the 944-depth circuit)
    stereo = pan_stereo(0.16 * np.sin(2.0 * np.pi * 55.0 * t_audio), 0.0)

    # 2. 5-peak chord from the exact QPE bins [0, 6, 13, 19, 26]
    #    Frequency mapping: f_b = 110 Hz * 2^(b / 16) -> open, harmonically shimmering 5-tone chord
    peak_freqs = [110.0 * (2.0 ** (b / 16.0)) for b in QPE31_PEAK_BINS]

    for seed, pan_pos, data in [(8901, -0.65, fez), (8902, 0.65, kingston)]:
        # Correlated non-Markovian noise (drops under XY4 but never vanishes completely!)
        nm_noise = correlated_nonmarkovian_noise(n_samples, seed=seed, alpha_mem=0.968)
        # Honest remaining gap to the Markovian prediction sets the residual noise floor
        gap_ratio = max(0.25, 1.0 - (data["mit_exact5"] / max(1e-6, data["markov_exact5"])))
        noise_env = (0.22 * (1.0 - mit_s) + 0.14 * gap_ratio * mit_s) * xy4_gate
        stereo += pan_stereo(nm_noise * noise_env, pan_pos)

        # 5-peak chord grows out of the noise proportional to the real exact5 mass
        exact5_live = (1.0 - mit_s) * data["base_exact5"] + mit_s * data["mit_exact5"]
        chord = np.zeros(n_samples, dtype=np.float64)
        for i, freq in enumerate(peak_freqs):
            # Slight temporal stagger as the 5 peaks settle in
            detune = 1.0 + (0.0015 if pan_pos > 0 else -0.0015)
            chord += (0.22 / (1.0 + 0.25 * i)) * np.sin(2.0 * np.pi * freq * detune * t_audio)

        # Signal emerges clearly with exact5_live * xy4_gate (kingston louder/more present than fez)
        signal_env = (exact5_live * 1.45) * (0.35 + 0.65 * mit_s) * xy4_gate
        stereo += pan_stereo(chord * signal_env, pan_pos)

    # 3. One last high closing bell at the end of Act 6 (The Open Horizon)
    end_bell_idx = int(0.82 * duration_s * SR)
    end_bell = synth_modal_bell(440.0, dur_s=max(1.2, duration_s * 0.18), amp=0.14)
    n_eb = min(len(end_bell), n_samples - end_bell_idx)
    if n_eb > 0:
        stereo[end_bell_idx:end_bell_idx + n_eb] += pan_stereo(end_bell[:n_eb], 0.0)

    fade_in, fade_out = int(SR * 0.4), int(SR * 0.9)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return apply_stereo_reverb(stereo, rt60=3.0, wet=0.32)


# ============================================================================
# 4. CLI
# ============================================================================

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[1, 2, 3, 4, 5, 6], default=6)
    p.add_argument("--preview", action="store_true", help="30fps, 8.0s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="60fps, 12.0s")
    p.add_argument("--full", action="store_true", help="Exact act length from the 9:30 master timeline")
    p.add_argument("--json-fez", type=str, default=None, help="Path to EXP-089 ibm_fez raw JSON")
    p.add_argument("--json-kingston", type=str, default=None, help="Path to EXP-089 ibm_kingston raw JSON")
    p.add_argument("--out", type=str, default=None, help="Explicit output WAV path")
    args = p.parse_args()

    fps, dur = (60, 12.0) if args.uhd else (30, 8.0)
    if args.full:
        dur = ACT_FULL_DURATIONS[args.act]
    tag = "full" if args.full else ("2160p60" if args.uhd else "1080p30")
    out_wav = args.out or f"finite_fiber_act{args.act}_{tag}.wav"

    fez_data = load_qpu_audio_data(args.json_fez, "fez")
    king_data = load_qpu_audio_data(args.json_kingston, "kingston")

    print(f"Synthesising Act {args.act} ({dur:.1f}s @ {SR} Hz stereo) -> {out_wav}")
    if args.act == 1:
        audio = synth_act1(dur)
    elif args.act == 2:
        audio = synth_act2(dur)
    elif args.act == 3:
        audio = synth_act3(fps, dur)
    elif args.act == 4:
        audio = synth_act4(dur, fez_data, king_data)
    elif args.act == 5:
        audio = synth_act5(dur)
    else:
        audio = synth_act6(dur, fez_data, king_data)

    write_wav_float32(out_wav, audio)
    print("Done.")
