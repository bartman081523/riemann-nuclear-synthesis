#!/usr/bin/env python3
"""
The Finite Fiber — Frame-genaue Prozedurale Audiosynthese (48 kHz / 32-Bit Float Stereo WAV)
Synchron zu render_finite_fiber_proto.py:
  - Akt 3: 13 Singulärwert-Oszillatoren (U -> W_q); 11 Fluktuationsmoden gleiten in die Stille,
           2 persistente Rang-2-Moden bleiben als reine Quinte phasenstarr stehen.
  - Akt 5: Kristalline Artin-Schreier-Klangpartikel (q = 53) + Modal-Glocken aus den
           normierten Frobenius-Winkelabständen (GUE-Sonifikation).

Aufruf:
  python3 synth_finite_fiber_audio.py --act 3 --preview
  python3 synth_finite_fiber_audio.py --act 5 --4k
"""

import argparse
import math
import struct
import numpy as np

SR = 48000  # 48 kHz Mastering-Standard


# ============================================================================
# 1. MATHEMATIK (IDENTISCH ZUM RENDER-SKRIPT)
# ============================================================================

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
    W_q = Pi_G @ U
    return U, W_q


def compute_artin_schreier_angles(q: int):
    """Berechnet die normierten Frobenius-Winkel theta_a in [0, pi] für S(x^3 + a*x)."""
    x = np.arange(q, dtype=np.int64)
    angles = np.zeros(q, dtype=np.float64)
    denom = 2.0 * math.sqrt(q)
    for a in range(q):
        phases = (x**3 + a * x) % q
        s_val = np.sum(np.exp(2j * np.pi * phases / q))
        cos_th = np.clip(s_val.real / denom, -1.0, 1.0)
        angles[a] = math.acos(cos_th)
    return angles


# ============================================================================
# 2. DSP-BAUSTEINE (STEREO-PAN, MODAL-GLOCKE, FFT-HALL, WAV-WRITER)
# ============================================================================

def pan_stereo(mono: np.ndarray, pan: float) -> np.ndarray:
    """Constant-Power-Panning: pan in [-1.0 (links), +1.0 (rechts)]."""
    angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (0.25 * math.pi)
    out = np.empty((len(mono), 2), dtype=np.float64)
    out[:, 0] = mono * math.cos(angle)
    out[:, 1] = mono * math.sin(angle)
    return out


def synth_modal_bell(freq: float, dur_s: float, amp: float = 0.25) -> np.ndarray:
    """5-Partial-Modal-Glocke (klassische Glocken-Teiltöne)."""
    n = int(SR * dur_s)
    t = np.arange(n, dtype=np.float64) / SR
    partials = [
        (1.00, 1.00, 1.8),
        (2.00, 0.55, 2.6),
        (2.76, 0.32, 3.8),
        (4.07, 0.18, 5.2),
        (5.43, 0.10, 7.0),
    ]
    sig = np.zeros(n, dtype=np.float64)
    attack = np.minimum(1.0, t / 0.004)  # 4 ms weicher Anschlag gegen Klicks
    for ratio, weight, decay in partials:
        f = freq * ratio
        if f < SR * 0.45:
            sig += weight * np.sin(2.0 * np.pi * f * t) * np.exp(-decay * t)
    return sig * attack * amp


def apply_stereo_reverb(stereo: np.ndarray, rt60: float = 2.6, wet: float = 0.28) -> np.ndarray:
    """Sauberer Stereo-Faltungshall via FFT mit dekorrelierter Impulsantwort."""
    rng = np.random.default_rng(42)
    ir_len = int(SR * rt60)
    t = np.arange(ir_len, dtype=np.float64) / SR
    env = np.exp(-6.907755 * t / rt60) * np.minimum(1.0, t / 0.025)

    n_fft = 1 << (len(stereo) + ir_len - 1).bit_length()
    wet_sig = np.zeros_like(stereo)

    for ch in range(2):
        ir = rng.standard_normal(ir_len) * env
        # Sanfter Tiefpass auf der Hallfahne (gleitender Mittelwert)
        ir = np.convolve(ir, np.ones(12) / 12.0, mode="same")
        ir /= (np.linalg.norm(ir) + 1e-12)

        sig_f = np.fft.rfft(stereo[:, ch], n=n_fft)
        ir_f = np.fft.rfft(ir, n=n_fft)
        conv = np.fft.irfft(sig_f * ir_f, n=n_fft)[:len(stereo)]
        wet_sig[:, ch] = conv

    return (1.0 - wet) * stereo + wet * wet_sig


def write_wav_float32(path: str, stereo: np.ndarray):
    """Schreibt eine normierte 48 kHz / 32-Bit IEEE-Float Stereo-WAV ohne SciPy."""
    # Soft-Limiter + Peak-Normierung auf -1.0 dBFS
    stereo = np.tanh(stereo * 0.95)
    peak = np.max(np.abs(stereo)) + 1e-12
    stereo = (stereo / peak) * 0.89125  # -1.0 dBFS

    data = stereo.astype(np.float32).tobytes()
    num_channels = 2
    bits_per_sample = 32
    byte_rate = SR * num_channels * (bits_per_sample // 8)
    block_align = num_channels * (bits_per_sample // 8)
    data_size = len(data)
    riff_size = 36 + data_size

    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", riff_size))
        f.write(b"WAVE")
        f.write(b"fmt ")
        f.write(struct.pack("<IHHIIHH", 16, 3, num_channels, SR, byte_rate, block_align, bits_per_sample))
        f.write(b"data")
        f.write(struct.pack("<I", data_size))
        f.write(data)


# ============================================================================
# 3. AKT 3: RANG-2-KOLLAPS (SINGULÄRWERT-OSZILLATOREN)
# ============================================================================

def synth_act3(fps: int, duration_s: float, q: int = 13) -> np.ndarray:
    total_frames = int(fps * duration_s)
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_frames = np.linspace(0.0, duration_s, total_frames)

    U, W_q = build_weil_operators(q)
    sigma_curves = np.zeros((q, total_frames), dtype=np.float64)

    for f in range(total_frames):
        u = f / max(1, total_frames - 1)
        alpha = u * u * (3.0 - 2.0 * u)  # Exakt identisch zum Render-Skript
        M_t = (1.0 - alpha) * U + alpha * W_q
        _, s_vals, _ = np.linalg.svd(M_t)
        sigma_curves[:, f] = s_vals

    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # 1. Ruhiger 55 Hz Sub-Drone (A1)
    drone = 0.14 * np.sin(2.0 * np.pi * 55.0 * t_audio)
    stereo += pan_stereo(drone, 0.0)

    # 2. q Singulärwert-Stimmen
    #    Mode 0 & 1 (persistenter Rang-2-Sektor): reine Quinte A2 (110 Hz) + E3 (165 Hz)
    #    Mode 2..q-1 (Fluktuationsmoden): zyklotomischer Cluster, gleitet mit sigma -> 0 weg
    base_freqs = [110.0, 165.0] + [220.0 * (2.0 ** (k / q)) for k in range(2, q)]

    for m in range(q):
        sig_env = np.interp(t_audio, t_frames, sigma_curves[m])
        if m < 2:
            # Persistente Rang-2-Moden: phasenstarr, gewinnen leicht an Brillanz
            f_inst = np.full(n_samples, base_freqs[m], dtype=np.float64)
            phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
            voice = (0.24 * np.sin(phase) + 0.07 * np.sin(2.0 * phase)) * sig_env
            pan = -0.18 if m == 0 else 0.18
        else:
            # Kollabierende Moden: Frequenz gleitet mit sinkendem sigma leicht abwärts
            f_inst = base_freqs[m] * (0.88 + 0.12 * sig_env)
            phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
            amp = 0.11 * (sig_env ** 1.6)
            voice = np.sin(phase) * amp
            pan = math.cos(2.0 * math.pi * m / q) * 0.75

        stereo += pan_stereo(voice, pan)

    # Sanftes Fade-In / Fade-Out (0.4 s)
    fade = int(SR * 0.4)
    stereo[:fade] *= np.linspace(0.0, 1.0, fade)[:, None]
    stereo[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]

    return apply_stereo_reverb(stereo, rt60=2.8, wet=0.30)


# ============================================================================
# 4. AKT 5: ARTIN-SCHREIER & GUE-MODAL-GLOCKEN
# ============================================================================

def synth_act5(fps: int, duration_s: float, q: int = 53) -> np.ndarray:
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # 1. Warmer Grund-Pad für den Deligne-Kreis (E2 = 82.41 Hz + B2 = 123.61 Hz)
    pad = (
        0.13 * np.sin(2.0 * np.pi * 82.41 * t_audio)
        + 0.08 * np.sin(2.0 * np.pi * 123.61 * t_audio)
    )
    stereo += pan_stereo(pad, 0.0)

    # 2. Frobenius-Winkel & normierte Abstände (EXP 064 / 066 / 071)
    angles = compute_artin_schreier_angles(q)
    sorted_angles = np.sort(angles)
    raw_spacings = np.diff(sorted_angles)
    mean_sp = np.mean(raw_spacings) + 1e-12
    norm_spacings = raw_spacings / mean_sp

    # Phase A (0 .. 0.74 * duration_s, synchron zu progress = min(1.0, t * 1.35)):
    # Kristalline Partikel während sich die q Pfade im Deligne-Kreis entfalten
    draw_end = duration_s / 1.35
    for a in range(q):
        onset_s = (a / q) * draw_end * 0.92
        start_idx = int(onset_s * SR)
        # Tonhöhe aus Frobenius-Winkel theta_a in [0, pi] -> Pentatonisch-kontinuierlich 330..990 Hz
        freq = 330.0 * (2.0 ** (angles[a] / math.pi * 1.5))
        grain_dur = 0.55
        n_g = min(int(SR * grain_dur), n_samples - start_idx)
        if n_g <= 0:
            continue
        tg = np.arange(n_g, dtype=np.float64) / SR
        env = np.sin(np.pi * tg / grain_dur) ** 2
        grain = 0.055 * np.sin(2.0 * np.pi * freq * tg) * env
        pan = math.cos(angles[a]) * 0.8
        stereo[start_idx:start_idx + n_g] += pan_stereo(grain, pan)

    # Phase B (0.55 .. 0.92 * duration_s, synchron zur 3D-Kippbewegung):
    # 17 ausgewählte Modal-Glocken, deren Tonhöhe direkt aus den normierten Abständen delta_j kommt
    n_bells = 17
    bell_indices = np.linspace(0, len(norm_spacings) - 1, n_bells, dtype=int)
    t_start_bells = 0.55 * duration_s
    t_end_bells = 0.88 * duration_s

    for idx_pos, sp_idx in enumerate(bell_indices):
        delta_j = float(norm_spacings[sp_idx])
        onset_s = t_start_bells + (idx_pos / max(1, n_bells - 1)) * (t_end_bells - t_start_bells)
        start_idx = int(onset_s * SR)

        # Normierter Abstand delta_j -> Glocken-Grundfrequenz (Analog zu Wolfs Nullstellen-Glocken)
        bell_freq = 293.66 * (2.0 ** (np.clip(delta_j, 0.15, 2.6) * 0.65))
        bell = synth_modal_bell(bell_freq, dur_s=2.4, amp=0.14)
        n_b = min(len(bell), n_samples - start_idx)
        if n_b <= 0:
            continue
        pan = ((idx_pos / max(1, n_bells - 1)) * 2.0 - 1.0) * 0.65
        stereo[start_idx:start_idx + n_b] += pan_stereo(bell[:n_b], pan)

    # Sanftes Fade-In / Fade-Out
    fade_in = int(SR * 0.35)
    fade_out = int(SR * 0.8)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]

    return apply_stereo_reverb(stereo, rt60=3.2, wet=0.34)


# ============================================================================
# 5. CLI
# ============================================================================

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[3, 5], default=3)
    p.add_argument("--preview", action="store_true", help="30fps, 8.0s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="60fps, 12.0s")
    args = p.parse_args()

    fps, dur = (60, 12.0) if args.uhd else (30, 8.0)
    tag = "2160p60" if args.uhd else "1080p30"
    out_wav = f"finite_fiber_act{args.act}_{tag}.wav"

    print(f"Synthetisiere Akt {args.act} ({dur:.1f}s @ {SR} Hz Stereo) -> {out_wav}")
    audio = synth_act3(fps, dur) if args.act == 3 else synth_act5(fps, dur)
    write_wav_float32(out_wav, audio)
    print("Fertig.")
