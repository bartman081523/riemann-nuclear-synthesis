# ============================================================================
# 1B. AKTE 1 & 2 — DETERMINISTISCHE VEKTOR-HELFER & GEOMETRIE-GENERATOREN
# ============================================================================

ACT_FULL_DURATIONS = {
    1: 95.0,   # 00:00 - 01:35 (Prolog + Multiplicity Barrier + 122 Counterexamples)
    2: 85.0,   # 01:35 - 03:00 (Adelic Bridge + D_1*F_q Helices + L^2 Pullback)
    3: 80.0,   # 03:00 - 04:20
    4: 95.0,   # 04:20 - 05:55
    5: 110.0,  # 05:55 - 07:45
    6: 105.0,  # 07:45 - 09:30
}

_ACT1_GRAPH_CACHE = None


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = max(0.0, min(1.0, (x - edge0) / max(1e-9, edge1 - edge0)))
    return u * u * (3.0 - 2.0 * u)


def _pack_segs(
    p0: np.ndarray,
    p1: np.ndarray,
    color,
    energy,
    width,
) -> np.ndarray:
    """Vektorisierte Verpackung in exakt das 11-Float-HDR-Instanzformat."""
    p0 = np.asarray(p0, dtype=np.float32).reshape(-1, 3)
    p1 = np.asarray(p1, dtype=np.float32).reshape(-1, 3)
    n = len(p0)
    if n == 0:
        return np.zeros((0, 11), dtype=np.float32)

    c = np.asarray(color, dtype=np.float32)
    c_arr = np.broadcast_to(c.reshape(1, 3), (n, 3)) if c.ndim == 1 else c.reshape(n, 3)

    e = np.asarray(energy, dtype=np.float32)
    e_arr = np.full((n, 1), float(e), dtype=np.float32) if e.ndim == 0 else e.reshape(n, 1)

    w = np.asarray(width, dtype=np.float32)
    w_arr = np.full((n, 1), float(w), dtype=np.float32) if w.ndim == 0 else w.reshape(n, 1)

    return np.concatenate([p0, p1, c_arr, e_arr, w_arr], axis=1).astype(np.float32)


def _rotate_y(pts: np.ndarray, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    r_mat = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float32)
    return (pts @ r_mat.T).astype(np.float32)


def _circle_segs(
    radius: float,
    n_seg: int,
    plane: str,
    color,
    energy: float,
    width: float,
    z_offset: float = 0.0,
) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * np.pi, n_seg + 1, dtype=np.float32)
    ca, sa = radius * np.cos(ang), radius * np.sin(ang)
    zeros = np.full_like(ca, z_offset)
    if plane == "xy":
        pts = np.column_stack([ca, sa, zeros])
    elif plane == "xz":
        pts = np.column_stack([ca, zeros, sa])
    else:  # "yz"
        pts = np.column_stack([zeros, ca, sa])
    return _pack_segs(pts[:-1], pts[1:], color, energy, width)


def _node_cross_segs(centers: np.ndarray, half_size: float, color, energy, width) -> np.ndarray:
    """Erzeugt winzige 2-Achsen-Sternkreuze als leuchtende Knotenpunkte ohne separaten Punkt-Shader."""
    dx = np.array([half_size, 0.0, 0.0], dtype=np.float32)
    dy = np.array([0.0, half_size, 0.0], dtype=np.float32)
    s_h = _pack_segs(centers - dx, centers + dx, color, energy, width)
    s_v = _pack_segs(centers - dy, centers + dy, color, energy, width)
    return np.vstack([s_h, s_v])


def _get_act1_graph() -> dict:
    """Deterministischer 340-Knoten-Lean-4-Graph + 122 Gegenbeispiel-Vektoren."""
    global _ACT1_GRAPH_CACHE
    if _ACT1_GRAPH_CACHE is not None:
        return _ACT1_GRAPH_CACHE

    rng = np.random.default_rng(86)
    n_nodes = 340
    idx = np.arange(n_nodes, dtype=np.float64)
    golden = math.pi * (3.0 - math.sqrt(5.0))

    y = 1.0 - 2.0 * (idx + 0.5) / n_nodes
    r_lat = np.sqrt(np.maximum(0.0, 1.0 - y * y))
    th = golden * idx
    radii = 1.50 + 0.32 * rng.uniform(0.0, 1.0, size=n_nodes)
    nodes = np.column_stack([
        radii * r_lat * np.cos(th),
        radii * y,
        radii * r_lat * np.sin(th),
    ]).astype(np.float32)

    # Kanten: 3 lokale/langreichweitige Verbindungen pro Knoten + 16 Hub-Kanten zu MasterKernel
    u_list, v_list = [], []
    for i in range(n_nodes):
        u_list.extend([i, i, i])
        v_list.extend([
            (i + 1) % n_nodes,
            (i + 17) % n_nodes,
            int(rng.integers(0, n_nodes)),
        ])
    edge_u = np.array(u_list, dtype=np.int32)
    edge_v = np.array(v_list, dtype=np.int32)

    hub_targets = np.linspace(0, n_nodes - 1, 16, dtype=np.int32)

    # 122 Gegenbeispiel-Richtungen bei c = 2 aus dem Zentrum (MasterKernel.lean)
    ce_dirs = rng.normal(size=(122, 3)).astype(np.float32)
    ce_dirs /= (np.linalg.norm(ce_dirs, axis=1, keepdims=True) + 1e-9)
    ce_lengths = rng.uniform(1.15, 1.98, size=122).astype(np.float32)

    _ACT1_GRAPH_CACHE = {
        "nodes": nodes,
        "edge_u": edge_u,
        "edge_v": edge_v,
        "hub_targets": hub_targets,
        "ce_dirs": ce_dirs,
        "ce_lengths": ce_lengths,
    }
    return _ACT1_GRAPH_CACHE


def build_act1_geometry(t: float) -> np.ndarray:
    """
    Prolog & Akt 1 (00:00-01:35):
      - t in [0.000, 0.232): Prolog 'The Finite Fiber' — Kritische Gerade Re(s) = 1/2 + Nullstellen-Knoten
      - t in [0.232, 0.579): Kapitel 01 'The Multiplicity Barrier' — F_q[T] glatt vs. Z gebrochen
      - t in [0.579, 1.000]: 340 Lean-4-Knoten, 122 Gegenbeispiele (amber) -> Filter -> 0 sorry (weiß-gold)
    """
    chunks = []

    w_prolog = 1.0 - _smoothstep(0.205, 0.248, t)
    w_barrier = _smoothstep(0.215, 0.260, t) * (1.0 - _smoothstep(0.550, 0.598, t))
    w_graph = _smoothstep(0.555, 0.610, t)

    # --- Phase A: Prolog (Kritische Gerade & Zeta23-Anker) ---
    if w_prolog > 0.01:
        xs = np.linspace(-2.9, 2.9, 65, dtype=np.float32)
        pts_line = np.column_stack([xs, np.zeros_like(xs), np.zeros_like(xs)])
        chunks.append(_pack_segs(pts_line[:-1], pts_line[1:], (0.18, 0.72, 0.95), 1.65 * w_prolog, 0.014))

        # Dezente Parallelschranken (Zeta23 >2/3 einfach, >5/6 distinkt als Hülllinien)
        for y_off, e_mul in [(0.42, 0.28), (-0.42, 0.28), (0.78, 0.16), (-0.78, 0.16)]:
            p_env = np.column_stack([xs, np.full_like(xs, y_off), np.zeros_like(xs)])
            chunks.append(_pack_segs(p_env[:-1], p_env[1:], (0.28, 0.58, 0.85), e_mul * w_prolog, 0.005))

        # 7 pulsierende Nullstellen-Knoten entlang Re(s) = 1/2
        zero_x = np.array([-2.15, -1.48, -0.82, -0.18, 0.42, 1.15, 1.92], dtype=np.float32)
        for i, zx in enumerate(zero_x):
            pulse = 0.65 + 0.35 * math.sin(t * 28.0 - i * 0.95)
            center = np.array([[zx, 0.0, 0.0]], dtype=np.float32)
            chunks.append(_node_cross_segs(center, 0.055 + 0.025 * pulse, (1.00, 0.78, 0.36), 2.5 * pulse * w_prolog, 0.014))
            chunks.append(_circle_segs(0.11 + 0.04 * pulse, 28, "xy", (1.00, 0.78, 0.36), 0.55 * pulse * w_prolog, 0.005))
            # Verschiebe Ring auf zx
            chunks[-1][:, [0, 3]] += zx

    # --- Phase B: Split-Szene 'The Multiplicity Barrier' (F_q[T] vs. Z) ---
    if w_barrier > 0.01:
        u_deriv = _smoothstep(0.26, 0.53, t)

        # Mittelachse als optische Trennung
        chunks.append(_pack_segs([[0.0, -1.45, 0.0]], [[0.0, 1.45, 0.0]], (0.40, 0.52, 0.68), 0.38 * w_barrier, 0.005))

        # LINKS: Glattes Polynom über F_q[T] + sukzessive Ableitungen P, P', P''
        u_l = np.linspace(-1.35, 1.35, 96, dtype=np.float32)
        x_l = -1.65 + 0.88 * u_l
        p0_val = 0.52 * (u_l**4 - 1.6 * u_l**2 + 0.64) - 0.15
        p1_val = 0.28 * (4.0 * u_l**3 - 3.2 * u_l) - 0.15
        p2_val = 0.08 * (12.0 * u_l**2 - 3.2) - 0.15

        blend1 = _smoothstep(0.05, 0.52, u_deriv)
        blend2 = _smoothstep(0.50, 0.96, u_deriv)
        curves_left = [
            (p0_val, -0.22, (0.18, 0.72, 0.95), (1.05 - 0.35 * blend1) * w_barrier, 0.013),
            ((1.0 - blend1) * p0_val + blend1 * p1_val, 0.0, (0.10, 0.85, 0.78), (0.40 + 1.05 * blend1) * w_barrier, 0.012),
            ((1.0 - blend2) * p1_val + blend2 * p2_val, 0.22, (1.00, 0.78, 0.36), (0.20 + 1.45 * blend2) * w_barrier, 0.013),
        ]
        for y_vals, z_off, col, en, wd in curves_left:
            pts = np.column_stack([x_l, y_vals, np.full_like(x_l, z_off)])
            chunks.append(_pack_segs(pts[:-1], pts[1:], col, en, wd))

        # Doppelte Nullstellen-Anker links bei u = +-sqrt(0.8)
        for ur in (-math.sqrt(0.8), math.sqrt(0.8)):
            xr = -1.65 + 0.88 * ur
            chunks.append(_pack_segs([[xr, -0.65, 0.0]], [[xr, 0.55, 0.0]], (1.00, 0.78, 0.36), 0.35 * w_barrier, 0.004))

        # RECHTS: Starres diskretes Gitter Z + zerbrechende Differenzen-Splitter
        z_int = np.arange(-5, 6, dtype=np.float32)
        x_r = 1.65 + 0.215 * z_int
        y_ticks_0 = np.column_stack([x_r, np.full_like(x_r, -0.55), np.zeros_like(x_r)])
        y_ticks_1 = np.column_stack([x_r, np.full_like(x_r, -0.45), np.zeros_like(x_r)])
        chunks.append(_pack_segs(y_ticks_0, y_ticks_1, (0.35, 0.48, 0.65), 0.55 * w_barrier, 0.007))

        # Diskrete Polynomwerte über Z, die beim Ableitungsversuch auseinanderbrechen
        y_z = 0.52 * ((z_int / 3.7) ** 4 - 1.6 * (z_int / 3.7) ** 2 + 0.64) - 0.15
        rng_sh = np.random.default_rng(1969)
        for i in range(len(z_int)):
            pt = np.array([[x_r[i], y_z[i], 0.0]], dtype=np.float32)
            chunks.append(_node_cross_segs(pt, 0.036, (0.95, 0.24, 0.14), 1.55 * w_barrier, 0.011))
            if i < len(z_int) - 1:
                dx_sh = float(rng_sh.uniform(-0.08, 0.08)) * u_deriv
                dy_sh = float(rng_sh.uniform(0.14, 0.48)) * (1.0 if i % 2 == 0 else -1.0) * u_deriv
                dz_sh = float(rng_sh.uniform(-0.35, 0.35)) * u_deriv
                a_pt = [x_r[i] + dx_sh * 0.4, y_z[i] + dy_sh * 0.65, dz_sh]
                b_pt = [x_r[i + 1] - dx_sh * 0.4, y_z[i + 1] - dy_sh * 0.45, -dz_sh]
                col_r = (0.95, 0.24 + 0.22 * (1.0 - u_deriv), 0.14 + 0.32 * (1.0 - u_deriv))
                chunks.append(_pack_segs([a_pt], [b_pt], col_r, (0.85 + 0.55 * u_deriv) * w_barrier, 0.009))

    # --- Phase C: 340 Lean-4-Knoten & 122 Gegenbeispiele -> 0 sorry ---
    if w_graph > 0.01:
        g = _get_act1_graph()
        rot_angle = (t - 0.55) * 1.15
        nodes = _rotate_y(g["nodes"], rot_angle)
        ce_dirs = _rotate_y(g["ce_dirs"], rot_angle * 0.6)

        burst = _smoothstep(0.61, 0.74, t)
        filter_wave = _smoothstep(0.76, 0.89, t)
        verified = _smoothstep(0.81, 0.92, t)

        # Graph-Kanten: kühl-cyan -> kristallines Weiß-Cyan nach Verifikation
        edge_col = (
            0.18 + 0.66 * verified,
            0.72 + 0.20 * verified,
            0.95 + 0.05 * verified,
        )
        chunks.append(_pack_segs(nodes[g["edge_u"]], nodes[g["edge_v"]], edge_col, (0.14 + 0.12 * verified) * w_graph, 0.0045))

        # 340 Knotenpunkte als Sternkreuze
        node_col = (
            0.35 + 0.60 * verified,
            0.80 + 0.15 * verified,
            0.98,
        )
        chunks.append(_node_cross_segs(nodes, 0.024, node_col, (0.75 + 0.55 * verified) * w_graph, 0.008))

        # Zentralknoten: MasterKernel.lean (bernsteinrot) -> MasterAssemblyVerified.lean (weiß-gold)
        amber_phase = burst * (1.0 - filter_wave)
        hub_col = (
            0.95 * (1.0 - verified) + 1.00 * verified,
            0.24 * amber_phase + 0.78 * (1.0 - amber_phase) + 0.12 * verified,
            0.14 * amber_phase + 0.36 * (1.0 - amber_phase) + 0.42 * verified,
        )
        hub_targets = nodes[g["hub_targets"]]
        chunks.append(_pack_segs(np.zeros_like(hub_targets), hub_targets, hub_col, (0.45 + 0.50 * verified) * w_graph, 0.007))
        chunks.append(_node_cross_segs(np.zeros((1, 3), dtype=np.float32), 0.095, hub_col, (2.4 + 0.9 * verified) * w_graph, 0.020))

        # 122 Gegenbeispiel-Vektoren (c = 2), werden von der Filterwelle abgetrennt & gelöscht
        ce_vis = burst * (1.0 - filter_wave)
        if ce_vis > 0.01:
            r_outer = (g["ce_lengths"] * burst).reshape(-1, 1)
            r_inner = (g["ce_lengths"] * max(0.0, filter_wave - 0.12) * 1.12).reshape(-1, 1)
            p_start = ce_dirs * np.minimum(r_outer, r_inner)
            p_end = ce_dirs * r_outer
            chunks.append(_pack_segs(p_start, p_end, (0.95, 0.24, 0.14), 1.65 * ce_vis * w_graph, 0.010))

        # Expandierende weiß-goldene Kernel-Filter-Sphäre (3 orthogonale Großkreise)
        if 0.0 < filter_wave < 0.99:
            r_shell = 0.08 + 2.08 * filter_wave
            e_shell = math.sin(math.pi * filter_wave) * 1.45 * w_graph
            for pl in ("xy", "xz", "yz"):
                chunks.append(_circle_segs(r_shell, 96, pl, (1.00, 0.88, 0.60), e_shell, 0.012))

    return np.vstack(chunks).astype(np.float32) if chunks else np.zeros((0, 11), dtype=np.float32)


def build_act2_geometry(t: float) -> np.ndarray:
    """
    Akt 2 (01:35-03:00): Inside the Local Fiber
      - t in [0.000, 0.471): Kapitel 02 'Adelic Continuous Bridge' — AddCircle 1 + F_q (q = 5, 7, 11, 13)
      - t in [0.471, 0.788): Quadratische Gauß-Phasen D_1 * F_13 -> 3D-Fresnel-Helices (Mp_2(F_13))
      - t in [0.788, 1.000]: 'Finite Torus vs. L^2' — unendliche fourierLp-Wellenringe jenseits q=13
    """
    chunks = []
    w_bridge = 1.0 - _smoothstep(0.45, 0.52, t)
    w_helix = _smoothstep(0.44, 0.51, t)
    w_l2 = _smoothstep(0.75, 0.85, t)

    # --- Phase A: AddCircle 1 + diskrete F_q-Abtastung (q = 5, 7, 11, 13) ---
    if w_bridge > 0.01:
        r_ring = 1.25
        n_ring = 144
        th = np.linspace(0.0, 2.0 * np.pi, n_ring + 1, dtype=np.float32)

        # Grundring AddCircle 1
        chunks.append(_circle_segs(r_ring, n_ring, "xy", (0.18, 0.72, 0.95), 0.75 * w_bridge, 0.009))

        # Stehende komplexe Welle e^{2*pi*i*k*x} auf dem Kreis
        k_wave = 3.0 if t < 0.24 else 5.0
        r_mod = r_ring + 0.14 * np.sin(k_wave * th - t * 14.0)
        z_mod = 0.09 * np.cos(k_wave * th - t * 14.0)
        pts_wave = np.column_stack([r_mod * np.cos(th), r_mod * np.sin(th), z_mod])
        chunks.append(_pack_segs(pts_wave[:-1], pts_wave[1:], (0.10, 0.85, 0.78), 1.25 * w_bridge, 0.010))

        # Sequenz q in {5, 7, 11, 13}
        if t < 0.15:
            q_cur, q_local = 5, _smoothstep(0.02, 0.06, t)
        elif t < 0.26:
            q_cur, q_local = 7, _smoothstep(0.15, 0.19, t)
        elif t < 0.37:
            q_cur, q_local = 11, _smoothstep(0.26, 0.30, t)
        else:
            q_cur, q_local = 13, _smoothstep(0.37, 0.41, t)

        ang_q = (2.0 * np.pi / q_cur) * np.arange(q_cur, dtype=np.float32)
        pts_q = np.column_stack([r_ring * np.cos(ang_q), r_ring * np.sin(ang_q), np.zeros(q_cur, dtype=np.float32)])

        # Gold-weiße Torsionspunkte x/q
        chunks.append(_node_cross_segs(pts_q, 0.052, (1.00, 0.78, 0.36), 2.3 * q_local * w_bridge, 0.014))

        # Diskrete Fourier-Sehnen F_q: Verbindungen x -> (m * x) mod q (Sternpolyeder)
        for m in range(1, min(q_cur, 5)):
            dst = (m * np.arange(q_cur)) % q_cur
            mix = (m - 1) / 3.0
            col_m = (
                0.38 * (1.0 - mix) + 1.00 * mix,
                0.22 * (1.0 - mix) + 0.78 * mix,
                0.92 * (1.0 - mix) + 0.36 * mix,
            )
            chunks.append(_pack_segs(pts_q, pts_q[dst], col_m, 0.42 * q_local * w_bridge, 0.0065))

    # --- Phase B: Quadratische Gauß-Phasen D_1 * F_13 -> 3D-Helices ---
    if w_helix > 0.01:
        q = 13
        alpha_quad = _smoothstep(0.47, 0.62, t)
        unfold = _smoothstep(0.47, 0.68, t)
        x = np.arange(q, dtype=np.float64)
        inv_sqrt_q = 1.0 / math.sqrt(q)
        scale_xy = 1.15  # Endpunkt-Betrag |G_k(q)| = 1.0 landet exakt auf Radius 1.15
        z_levels = unfold * (np.linspace(-1.0, 1.0, q + 1, dtype=np.float32) * 1.60)
        rot_global = (t - 0.47) * 0.85

        for k in range(q):
            phases = (2.0 * np.pi / q) * (k * x + alpha_quad * ((x * x) % q))
            steps = np.exp(1j * phases) * inv_sqrt_q
            cumsum = np.concatenate([[0j], np.cumsum(steps)]) * scale_xy

            # Feine 3D-Trajektorie
            pts = np.column_stack([
                cumsum.real.astype(np.float32),
                cumsum.imag.astype(np.float32),
                z_levels,
            ])
            pts = _rotate_y(pts, rot_global * 0.35)

            u = k / (q - 1)
            col_k = (
                0.38 * (1.0 - u) + 0.10 * u,
                0.22 * (1.0 - u) + 0.85 * u,
                0.92 * (1.0 - u) + 0.78 * u,
            )
            e_k = (0.72 if k not in (0, 1) else 1.55) * w_helix
            if k == 0:
                col_k = (1.00, 0.78, 0.36)
            chunks.append(_pack_segs(pts[:-1], pts[1:], col_k, e_k, 0.011 if k > 0 else 0.016))

            # Goldener Endpunkt auf dem Einheitskreis |G_k(q)| = 1 bei z = +1.60 * unfold
            chunks.append(_node_cross_segs(pts[-1:], 0.032, (1.00, 0.78, 0.36), 1.6 * w_helix, 0.010))

        # Oberer Einheitskreis (|G_k(q)| = 1.0) als visuelle Verankerung
        if unfold > 0.08:
            cap = _circle_segs(scale_xy, 96, "xy", (1.00, 0.78, 0.36), 0.78 * unfold * w_helix, 0.008, z_offset=1.60 * unfold)
            cap[:, :3] = _rotate_y(cap[:, :3], rot_global * 0.35)
            cap[:, 3:6] = _rotate_y(cap[:, 3:6], rot_global * 0.35)
            chunks.append(cap)

    # --- Phase C: Finite Torus vs. L^2 (unendliche fourierLp-Moden) ---
    if w_l2 > 0.01:
        n_ring = 128
        th = np.linspace(0.0, 2.0 * np.pi, n_ring + 1, dtype=np.float32)
        for m in range(14):
            k_mode = 7 + m  # Strikt oberhalb der endlichen Bandbreite q=13 (|k| > 6)
            base_r = 1.65 + m * 0.27 + 0.55 * max(0.0, t - 0.76)
            r = base_r + 0.085 * np.cos(k_mode * th - t * 10.0)
            z = 0.14 * np.sin(k_mode * th + t * 6.0)
            pts = np.column_stack([r * np.cos(th), r * np.sin(th), z])
            e_m = (0.72 * math.exp(-0.085 * m)) * w_l2
            col_m = (0.48 + 0.18 * (m / 13.0), 0.74 + 0.10 * (m / 13.0), 0.94)
            chunks.append(_pack_segs(pts[:-1], pts[1:], col_m, e_m, 0.0085))

    return np.vstack(chunks).astype(np.float32) if chunks else np.zeros((0, 11), dtype=np.float32)
