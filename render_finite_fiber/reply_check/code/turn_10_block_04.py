ACT_FULL_DURATIONS = {
    1: 95.0,
    2: 85.0,
    3: 80.0,
    4: 95.0,
    5: 110.0,
    6: 105.0,
}


def synth_act1(duration_s: float) -> np.ndarray:
    """
    Prolog & Akt 1 (00:00-01:35):
      - t in [0.000, 0.232): 55 Hz Subbass + Naturtonreihe + 7 goldene Nullstellen-Impulse
      - t in [0.232, 0.579): Links warmer F_q[T]-Oberton (mit Hall), rechts trockene Z-Klicks (ohne Hall)
      - t in [0.579, 1.000]: 122 Gegenbeispiel-Dissonanzen -> Einrasten in reine Quinte bei 0 sorry
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    wet_bus = np.zeros((n_samples, 2), dtype=np.float64)
    dry_bus = np.zeros((n_samples, 2), dtype=np.float64)

    # --- Phase A: Prolog (55 Hz + Naturtonreihe) ---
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

    # 7 goldene Nullstellen-Impulse im Prolog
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
    # Links (-0.68): warmer, kontinuierlicher F_q[T]-Streicherklang mit leichtem Vibrato
    vib = 0.003 * np.sin(2.0 * np.pi * 4.8 * t_audio)
    phase_f = 2.0 * np.pi * 110.0 * np.cumsum(1.0 + vib) / SR
    fq_pad = (
        0.18 * np.sin(phase_f)
        + 0.10 * np.sin(2.0 * phase_f)
        + 0.06 * np.sin(3.0 * phase_f)
        + 0.03 * np.sin(4.0 * phase_f)
    ) * w_bar
    wet_bus += pan_stereo(fq_pad, -0.68)

    # Rechts (+0.68): trockene, hölzerne Klick-Impulse (ohne Nachhall auf dry_bus)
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

    # --- Phase C: 122 Gegenbeispiele -> Reine Quinte bei '0 sorry' ---
    w_ce = (
        np.clip((t_norm - 0.60) / 0.08, 0.0, 1.0)
        * np.clip(1.0 - np.maximum(0.0, (t_norm - 0.76) / 0.08), 0.0, 1.0)
    )
    # Dissonante kleine Sekunde während des bernsteinroten Aufleuchtens
    friction = (
        0.11 * np.sin(2.0 * np.pi * 220.00 * t_audio)
        + 0.10 * np.sin(2.0 * np.pi * 233.08 * t_audio)
        + 0.06 * np.sin(2.0 * np.pi * 311.13 * t_audio)
    ) * w_ce
    wet_bus += pan_stereo(friction, 0.0)

    # 122 feine Gegenbeispiel-Splitter im Stereoraum
    for i in range(122):
        onset_u = 0.615 + (i / 122.0) * 0.145
        idx = int(onset_u * duration_s * SR)
        g_len = min(int(0.022 * SR), n_samples - idx)
        if g_len > 0:
            tg = np.arange(g_len, dtype=np.float64) / SR
            fg = 440.0 + ((i * 73) % 1050)
            shard = 0.055 * np.sin(2.0 * np.pi * fg * tg) * np.exp(-210.0 * tg)
            wet_bus[idx:idx + g_len] += pan_stereo(shard, math.cos(i * 2.39996) * 0.85)

    # Einrasten in reine Quinte (A2 + E3 + A3 + E4) + Verifikationsglocke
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
    Akt 2 (01:35-03:00): Inside the Local Fiber
      - t in [0.000, 0.471): Kontinuierliches AddCircle-1-Pad + gezupfte Obertöne für q in {5, 7, 11, 13}
      - t in [0.471, 0.788): Phasenmodulierte Arpeggios aus D_1 = diag(zeta_13^{x^2})
      - t in [0.788, 1.000]: L^2-Pullback mit weitem Raumhall und auslaufenden fourierLp-Moden
    """
    n_samples = int(SR * duration_s)
    t_audio = np.arange(n_samples, dtype=np.float64) / SR
    t_norm = t_audio / duration_s

    stereo = np.zeros((n_samples, 2), dtype=np.float64)

    # Kontinuierlicher Chor-Pad für AddCircle 1 (C2 + G2 + C3)
    slow_swell = 0.78 + 0.22 * np.sin(2.0 * np.pi * (t_norm * 2.5))
    pad_gain = 1.0 - 0.38 * np.clip((t_norm - 0.78) / 0.22, 0.0, 1.0)
    pad = (
        0.16 * np.sin(2.0 * np.pi * 65.41 * t_audio)
        + 0.11 * np.sin(2.0 * np.pi * 98.00 * t_audio)
        + 0.07 * np.sin(2.0 * np.pi * 130.81 * t_audio)
    ) * slow_swell * pad_gain
    stereo += pan_stereo(pad, 0.0)

    # --- Phase A: Sequenz q in {5, 7, 11, 13} exakt synchron zu build_act2_geometry ---
    windows = [
        (0.04, 0.15, 5),
        (0.15, 0.26, 7),
        (0.26, 0.37, 11),
        (0.37, 0.47, 13),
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

    # --- Phase B: Quadratische Gauß-Phasen D_1 * F_13 (2 Umläufe à 13 Schritte) ---
    q = 13
    n_steps = 2 * q
    for s_i in range(n_steps):
        x = s_i % q
        phi = ((x * x) % q) / float(q)
        onset_u = 0.471 + (s_i / n_steps) * (0.788 - 0.471)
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

    # --- Phase C: Finite Torus vs. L^2 (14 höhere fourierLp-Moden k = 7..20) ---
    for m in range(14):
        k_mode = 7 + m
        onset_u = 0.77 + (m / 14.0) * 0.16
        idx = int(onset_u * duration_s * SR)
        n_r = n_samples - idx
        if n_r > 0:
            tr = np.arange(n_r, dtype=np.float64) / SR
            f_mode = min(6500.0, 130.81 * (k_mode / 2.0))
            fade_m = np.minimum(1.0, tr / 0.65) * np.exp(-0.45 * tr)
            amp_m = 0.028 * math.exp(-0.08 * m)
            ring = amp_m * np.sin(2.0 * np.pi * f_mode * tr) * fade_m
            stereo[idx:idx + n_r] += pan_stereo(ring, math.sin(k_mode * 1.15) * 0.90)

    fade_in = min(int(SR * 0.35), n_samples // 4)
    fade_out = min(int(SR * 0.85), n_samples // 4)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return apply_stereo_reverb(stereo, rt60=3.6, wet=0.36)
