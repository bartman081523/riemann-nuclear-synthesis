#!/usr/bin/env python3
"""
The Finite Fiber — Frame-genaue Prozedurale Audiosynthese (48 kHz / 32-Bit Float Stereo WAV)
Synchron zu render_finite_fiber_proto.py (Akte 3, 4, 5, 6):
  - Akt 3: 13 Singulärwert-Oszillatoren (U -> W_q, Rang-2-Kollaps)
  - Akt 4: q=5 QuQuint-Resonanz (L=2) & q=31 Dual-QPU Stereo-Separation (fez L / kingston R)
  - Akt 5: Artin-Schreier-Partikel (q=53) + 17 GUE-Modal-Glocken
  - Akt 6: N=31 Nicht-markovsches Rauschen -> XY4-Filter-Gate -> 5-Peak-Akkord [0, 6, 13, 19, 26]

Aufruf:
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
# 1. DATEN-LOADER & MATHEMATIK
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
    except Exception as exc:
        print(f"[Warnung] Audio-Loader Fallback für {json_path} ({exc})")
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
# 2. DSP-BAUSTEINE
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
    Erzeugt zeitlich korreliertes (nicht-markovsches) Rauschen via 1-Pol-Gedächtnisfilter
    plus langsame kohärente Phasen-Modulation (Crosstalk-Charakter).
    """
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n_samples)
    # Schnelle FFT-Faltung mit exponentiellem Gedächtniskern h[k] = alpha^k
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
    stereo = np.tanh(stereo * 0.95)
    peak = np.max(np.abs(stereo)) + 1e-12
    stereo = (stereo / peak) * 0.89125  # -1.0 dBFS
    data = stereo.astype(np.float32).tobytes()
    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + len(data)))
        f.write(b"WAVEfmt ")
        f.write(struct.pack("<IHHIIHH", 16, 3, 2, SR, SR * 8, 8, 32))
        f.write(b"data")
        f.write(struct.pack("<I", len(data)))
        f.write(data)


# ============================================================================
# 3. AKT-SYNTHESIZER (AKTE 3, 4, 5, 6)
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
    Akt 4:
      - t in [0.0, 0.45): q=5 QuQuint-Walk (Peak bei L=2 -> Resonanzakkord + Shot-Klicks)
      - t in [0.45, 1.0]: q=31 Dual-QPU Stereo-Separation (fez links, kingston rechts)
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    w_q5 = np.clip(1.0 - np.maximum(0.0, (t_norm - 0.38) / 0.12), 0.0, 1.0)
    w_q31 = np.clip((t_norm - 0.42) / 0.12, 0.0, 1.0)

    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # --- Teil A: q=5 QuQuint-Walk & L=2 Resonanz ---
    step_phase = np.minimum(1.0, t_norm / 0.35)
    res_boost = np.exp(-((step_phase - 0.65) ** 2) / 0.04)  # Exakt synchron zum Render-Peak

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

    # Warmer Resonanzakkord bei L = 2 (D2 + A2 + F#3)
    q5_chord = (
        0.18 * np.sin(2.0 * np.pi * 146.83 * t_audio)
        + 0.14 * np.sin(2.0 * np.pi * 220.00 * t_audio)
        + 0.10 * np.sin(2.0 * np.pi * 369.99 * t_audio)
    ) * (0.25 + 0.75 * res_boost) * w_q5
    stereo += pan_stereo(q5_chord, 0.0)

    # Subtile Hardware-Shot-Klicks während des q=5-Overlaps
    rng = np.random.default_rng(63)
    shot_times = rng.uniform(0.18 * duration_s, 0.40 * duration_s, size=90)
    for st in shot_times:
        idx = int(st * SR)
        if idx + 120 < n_samples:
            tk = np.arange(120, dtype=np.float64) / SR
            click = 0.035 * np.sin(2.0 * np.pi * 3200.0 * tk) * np.exp(-80.0 * tk)
            stereo[idx:idx + 120] += pan_stereo(click, rng.uniform(-0.5, 0.5))

    # --- Teil B: q=31 Dual-QPU Stereo-Separation (fez links, kingston rechts) ---
    mit_blend = np.clip((t_norm - 0.62) / 0.25, 0.0, 1.0)
    mit_s = mit_blend * mit_blend * (3.0 - 2.0 * mit_blend)

    for pan_pos, data, f_root in [(-0.72, fez, 110.0), (0.72, kingston, 110.45)]:
        inv_env = ((1.0 - mit_s) * data["galois_inv_base"] + mit_s * data["galois_inv_mit"]) * w_q31
        ort_env = ((1.0 - mit_s) * data["galois_ortho_base"] + mit_s * data["galois_ortho_mit"]) * w_q31

        # Invarianter Sektor (k=0): klare Quinte
        v_inv = (0.26 * np.sin(2.0 * np.pi * f_root * t_audio)
                 + 0.15 * np.sin(2.0 * np.pi * (f_root * 1.5) * t_audio)) * inv_env
        # Orthogonaler Sektor (k=2): tiefere, leicht reibende Nebenschicht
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
    Akt 6: N=31 Dual-QPU XY4-Filter-Gate aus nicht-markovschem Rauschen
    in den 5-Peak-Akkord [0, 6, 13, 19, 26] (fez links, kingston rechts).
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    # Exakt synchron zu render_finite_fiber_proto.py (t in [0.35, 0.75])
    mit_raw = np.clip((t_norm - 0.35) / 0.40, 0.0, 1.0)
    mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)

    # Rhythmischer XY4-Echo-Puls während der Aktivierungsphase (8 Hz)
    xy4_active = ((t_norm >= 0.35) & (t_norm <= 0.75)).astype(np.float64)
    xy4_gate = 1.0 - 0.32 * xy4_active * (0.5 - 0.5 * np.cos(2.0 * np.pi * 8.0 * t_audio))

    # 1. Tiefer 55-Hz-Sub-Drone (trägt den 944-Layer-Schaltkreis)
    stereo = pan_stereo(0.16 * np.sin(2.0 * np.pi * 55.0 * t_audio), 0.0)

    # 2. 5-Peak-Akkord aus den exakten QPE-Bins [0, 6, 13, 19, 26]
    #    Frequenz-Mapping: f_b = 110 Hz * 2^(b / 16) -> offener, harmonisch schimmernder 5-Klang
    peak_freqs = [110.0 * (2.0 ** (b / 16.0)) for b in QPE31_PEAK_BINS]

    for seed, pan_pos, data in [(8901, -0.65, fez), (8902, 0.65, kingston)]:
        # Korreliertes nicht-markovsches Rauschen (nimmt unter XY4 ab, verschwindet aber nie ganz!)
        nm_noise = correlated_nonmarkovian_noise(n_samples, seed=seed, alpha_mem=0.968)
        # Ehrliche Restlücke zur markovschen Prognose bestimmt das verbleibende Restrauschen
        gap_ratio = max(0.25, 1.0 - (data["mit_exact5"] / max(1e-6, data["markov_exact5"])))
        noise_env = (0.22 * (1.0 - mit_s) + 0.14 * gap_ratio * mit_s) * xy4_gate
        stereo += pan_stereo(nm_noise * noise_env, pan_pos)

        # 5-Peak-Akkord wächst proportional zur realen exact5-Masse aus dem Rauschen
        exact5_live = (1.0 - mit_s) * data["base_exact5"] + mit_s * data["mit_exact5"]
        chord = np.zeros(n_samples, dtype=np.float64)
        for i, freq in enumerate(peak_freqs):
            # Leichte zeitliche Staffelung beim Einschwingen der 5 Peaks
            detune = 1.0 + (0.0015 if pan_pos > 0 else -0.0015)
            chord += (0.22 / (1.0 + 0.25 * i)) * np.sin(2.0 * np.pi * freq * detune * t_audio)

        # Signal hebt sich mit exact5_live * xy4_gate klar heraus (kingston lauter/präsenter als fez)
        signal_env = (exact5_live * 1.45) * (0.35 + 0.65 * mit_s) * xy4_gate
        stereo += pan_stereo(chord * signal_env, pan_pos)

    # 3. Eine letzte, hohe Schlussglocke am Ende von Akt 6 (Offener Horizont)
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
    p.add_argument("--act", type=int, choices=[3, 4, 5, 6], default=6)
    p.add_argument("--preview", action="store_true", help="30fps, 8.0s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="60fps, 12.0s")
    p.add_argument("--json-fez", type=str, default=None, help="Pfad zu EXP-089 ibm_fez Roh-JSON")
    p.add_argument("--json-kingston", type=str, default=None, help="Pfad zu EXP-089 ibm_kingston Roh-JSON")
    args = p.parse_args()

    fps, dur = (60, 12.0) if args.uhd else (30, 8.0)
    tag = "2160p60" if args.uhd else "1080p30"
    out_wav = f"finite_fiber_act{args.act}_{tag}.wav"

    fez_data = load_qpu_audio_data(args.json_fez, "fez")
    king_data = load_qpu_audio_data(args.json_kingston, "kingston")

    print(f"Synthetisiere Akt {args.act} ({dur:.1f}s @ {SR} Hz Stereo) -> {out_wav}")
    if args.act == 3:
        audio = synth_act3(fps, dur)
    elif args.act == 4:
        audio = synth_act4(dur, fez_data, king_data)
    elif args.act == 5:
        audio = synth_act5(dur)
    else:
        audio = synth_act6(dur, fez_data, king_data)

    write_wav_float32(out_wav, audio)
    print("Fertig.")
