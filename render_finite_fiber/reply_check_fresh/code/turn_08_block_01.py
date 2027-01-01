#!/usr/bin/env python3
"""
The Finite Fiber — 4K HDR ModernGL/GLSL Prototype (Akte 3, 4, 5, 6)
Rendert:
  - Akt 3: Rang-2-Kollaps von W_q = Pi_G * D_1 * F_q (q = 13)
  - Akt 4: q=5 QuQuint-Resonanz & q=31 Dual-QPU Galois-Separation (ibm_fez / ibm_kingston)
  - Akt 5: Artin-Schreier-Summen S(x^3 + a*x) im Deligne-Kreis 2*sqrt(q) (q = 53)
  - Akt 6: N=31 Dual-QPU XY4 Dynamical Decoupling & Pauli Twirling (EXP 089 Track A)

Aufruf:
  python3 render_finite_fiber_proto.py --act 4 --preview
  python3 render_finite_fiber_proto.py --act 6 --4k --nvenc \
      --json-fez pt_qpu_nonmarkovian_089_raw_fez.json \
      --json-kingston pt_qpu_nonmarkovian_089_raw_kingston.json
"""

import argparse
import json
import math
import os
import subprocess
import numpy as np
import moderngl

# ============================================================================
# 1. VERIFIZIERTE EXP-089 FALLBACK-DATEN & FLEXIBLER JSON-LOADER
# ============================================================================

QPE31_PEAK_BINS = [0, 6, 13, 19, 26]

EXP089_DEFAULTS = {
    "fez": {
        "galois_inv_base": 0.82400, "galois_ortho_base": 0.22125,
        "galois_inv_mit": 0.78400,  "galois_ortho_mit": 0.29750,
        "markov_exact5": 0.43079,
        "base_exact5": 0.16946,     # Baseline + RO (z = 2.30)
        "mit_exact5": 0.19262,      # XY4 + Twirl + RO (z = 6.33)
    },
    "kingston": {
        "galois_inv_base": 0.86975, "galois_ortho_base": 0.15950,
        "galois_inv_mit": 0.85075,  "galois_ortho_mit": 0.24275,
        "markov_exact5": 0.52477,
        "base_exact5": 0.20976,     # Baseline + RO (z = 9.32)
        "mit_exact5": 0.26383,      # XY4 + Twirl + RO (z = 18.74)
    },
}


def _counts_to_32bins(counts_dict: dict) -> np.ndarray:
    """Konvertiert Qiskit-Counts (Bitstrings oder Int-Keys) in ein normiertes 32-Bin-Array."""
    arr = np.zeros(32, dtype=np.float64)
    total = 0.0
    for k, v in counts_dict.items():
        if isinstance(k, str):
            k_clean = k.strip().split()[-1]
            idx = int(k_clean, 2) if set(k_clean) <= {"0", "1"} else int(k_clean)
        else:
            idx = int(k)
        if 0 <= idx < 32:
            arr[idx] += float(v)
            total += float(v)
    return arr / total if total > 0 else arr


def _synthetic_32bins_from_exact5(exact5_mass: float, seed: int) -> np.ndarray:
    """Erzeugt eine deterministische 32-Bin-Verteilung mit exakt der gemessenen exact5-Masse."""
    rng = np.random.default_rng(seed)
    bins = np.zeros(32, dtype=np.float64)
    peak_weights = np.array([1.05, 0.98, 1.02, 0.96, 0.99], dtype=np.float64)
    peak_weights /= peak_weights.sum()
    for b, w in zip(QPE31_PEAK_BINS, peak_weights):
        bins[b] = exact5_mass * w

    rem = max(0.0, 1.0 - exact5_mass)
    non_peaks = [i for i in range(32) if i not in QPE31_PEAK_BINS]
    noise = rng.uniform(0.7, 1.3, size=len(non_peaks))
    noise /= noise.sum()
    for i, w in zip(non_peaks, noise):
        bins[i] = rem * w
    return bins


def load_qpu_backend_data(json_path: str | None, backend_key: str) -> dict:
    """
    Lädt reale QPU-Rohdaten aus einer JSON-Datei.
    Falls nicht vorhanden oder Keys abweichen, wird sauber auf EXP 089 Fallback ergänzt.
    """
    d = dict(EXP089_DEFAULTS[backend_key])
    seed_base = 101 if backend_key == "fez" else 202
    d["bins_base"] = _synthetic_32bins_from_exact5(d["base_exact5"], seed_base)
    d["bins_mit"] = _synthetic_32bins_from_exact5(d["mit_exact5"], seed_base + 1)
    d["bins_markov"] = _synthetic_32bins_from_exact5(d["markov_exact5"], seed_base + 2)
    d["source"] = "embedded EXP-089 ledger"

    if not json_path or not os.path.isfile(json_path):
        return d

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        # Flexibles Auslesen gängiger Qiskit/Repo-Strukturen
        for src_key, dst_key in [
            ("baseline_arm0_counts", "bins_base"),
            ("mitigated_arm0_counts", "bins_mit"),
            ("arm0_baseline", "bins_base"),
            ("arm0_mitigated", "bins_mit"),
        ]:
            if src_key in raw and isinstance(raw[src_key], dict):
                d[dst_key] = _counts_to_32bins(raw[src_key])
                d["source"] = os.path.basename(json_path)

        # Verschachtelte Struktur: raw["baseline"]["arm0"]["counts"]
        if "baseline" in raw and isinstance(raw["baseline"], dict):
            b_arm = raw["baseline"].get("arm0", raw["baseline"])
            if isinstance(b_arm, dict) and "counts" in b_arm:
                d["bins_base"] = _counts_to_32bins(b_arm["counts"])
                d["source"] = os.path.basename(json_path)
        if "mitigated" in raw and isinstance(raw["mitigated"], dict):
            m_arm = raw["mitigated"].get("arm0", raw["mitigated"])
            if isinstance(m_arm, dict) and "counts" in m_arm:
                d["bins_mit"] = _counts_to_32bins(m_arm["counts"])
                d["source"] = os.path.basename(json_path)

        # Optionale Galois-Werte überschreiben
        for k in ("galois_inv_base", "galois_ortho_base", "galois_inv_mit", "galois_ortho_mit"):
            if k in raw:
                d[k] = float(raw[k])
    except Exception as exc:
        print(f"[Warnung] Konnte {json_path} nicht vollständig parsen ({exc}) -> Fallback aktiv.")

    return d


# ============================================================================
# 2. GEOMETRIE-GENERATOREN FÜR AKTE 3, 4, 5, 6
# ============================================================================

def _add_seg(segments: list, p0, p1, color, energy: float, width: float):
    segments.append(np.array([
        p0[0], p0[1], p0[2],
        p1[0], p1[1], p1[2],
        color[0], color[1], color[2],
        energy, width
    ], dtype=np.float32))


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


def build_act3_geometry(q: int, alpha: float) -> np.ndarray:
    U, W_q = build_weil_operators(q)
    M_t = (1.0 - alpha) * U + alpha * W_q
    u_mat, s_vals, _ = np.linalg.svd(M_t)

    segments = []
    n_curve = 96
    t_grid = np.linspace(0.0, 2.0 * np.pi, n_curve)

    for mode_idx in range(q):
        sigma = float(s_vals[mode_idx])
        if sigma < 1e-4:
            continue
        vec = u_mat[:, mode_idx]
        angle_offset = 2.0 * np.pi * mode_idx / q
        pts = np.zeros((n_curve, 3), dtype=np.float32)

        for i, th in enumerate(t_grid):
            val = sum(vec[k] * np.exp(1j * (k + 1) * th) for k in range(q))
            r_scale = 1.45 * sigma
            x = r_scale * np.real(val) * math.cos(angle_offset) - r_scale * np.imag(val) * math.sin(angle_offset)
            y = r_scale * np.real(val) * math.sin(angle_offset) + r_scale * np.imag(val) * math.cos(angle_offset)
            z = (th / np.pi - 1.0) * (1.8 * sigma)
            pts[i] = (x, y, z)

        if mode_idx < 2:
            col = (1.00, 0.78, 0.36)
            energy, width = 1.6 + 1.8 * alpha, 0.018 + 0.008 * alpha
        else:
            mix = mode_idx / max(1, q - 1)
            col = (0.38 * (1 - mix) + 0.10 * mix, 0.22 * (1 - mix) + 0.85 * mix, 0.92 * (1 - mix) + 0.78 * mix)
            energy, width = 0.95 * (sigma ** 1.5), 0.012 * sigma

        for i in range(n_curve - 1):
            _add_seg(segments, pts[i], pts[i + 1], col, energy, width)

    return np.vstack(segments) if segments else np.zeros((0, 11), dtype=np.float32)


def build_act4_geometry(t: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Akt 4:
      t in [0.0, 0.45): q=5 QuQuint-Walk (Peak bei L=2 -> 42.72% vs 25% Rauschen)
      t in [0.45, 1.0]: q=31 Dual-QPU Galois-Separation (ibm_fez links, ibm_kingston rechts)
    """
    segments = []

    # Übergangsgewichte für weiches Überblenden
    w_q5 = max(0.0, 1.0 - max(0.0, (t - 0.38) / 0.12))
    w_q31 = min(1.0, max(0.0, (t - 0.42) / 0.12))

    # --- Teil A: q=5 QuQuint-Gitter (5x5 Säulen, Resonanz-Peak bei L=2) ---
    if w_q5 > 0.01:
        step_phase = min(1.0, t / 0.35)
        res_boost = math.exp(-((step_phase - 0.65) ** 2) / 0.04)  # Peak bei L = 2
        for x in range(5):
            for y in range(5):
                px = (x - 2.0) * 0.55
                pz = (y - 2.0) * 0.55
                is_galois_zero = (x == 0 and y == 0)
                h = (0.45 + 1.35 * res_boost) if is_galois_zero else (0.35 + 0.12 * math.sin(x + y + t * 8.0))
                col = (1.00, 0.78, 0.36) if is_galois_zero else (0.18, 0.72, 0.95)
                e = (2.2 if is_galois_zero else 0.75) * w_q5
                _add_seg(segments, (px, -0.8, pz), (px, -0.8 + h, pz), col, e, 0.022 if is_galois_zero else 0.012)

    # --- Teil B: q=31 Dual-QPU Galois-Sektor-Trennung (fez links, kingston rechts) ---
    if w_q31 > 0.01:
        mit_blend = min(1.0, max(0.0, (t - 0.62) / 0.25))
        mit_s = mit_blend * mit_blend * (3.0 - 2.0 * mit_blend)

        for side_idx, (x_offset, data) in enumerate([(-1.75, fez), (1.75, kingston)]):
            inv_h = (1.0 - mit_s) * data["galois_inv_base"] + mit_s * data["galois_inv_mit"]
            ort_h = (1.0 - mit_s) * data["galois_ortho_base"] + mit_s * data["galois_ortho_mit"]

            # 31 Orbits auf einem leuchtenden Ring (Radius 1.15)
            n_ring = 31
            for k in range(n_ring):
                ang = 2.0 * math.pi * k / n_ring
                rx = x_offset + 1.15 * math.cos(ang)
                rz = 1.15 * math.sin(ang)

                # Basisring
                ang_next = 2.0 * math.pi * ((k + 1) % n_ring) / n_ring
                _add_seg(
                    segments,
                    (rx, -0.8, rz),
                    (x_offset + 1.15 * math.cos(ang_next), -0.8, 1.15 * math.sin(ang_next)),
                    (0.25, 0.35, 0.55), 0.45 * w_q31, 0.006
                )

                # k=0: Invarianter Galois-Sektor (Gold-Weiß)
                # k=2: Orthogonaler Sektor (Violett-Cyan)
                if k == 0:
                    h = inv_h * 2.4
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (1.00, 0.78, 0.36), 2.8 * w_q31, 0.028)
                elif k == 2:
                    h = ort_h * 2.4
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (0.38, 0.22, 0.92), 1.6 * w_q31, 0.022)
                else:
                    # Restliche Orbits als dezenter Hintergrund
                    h = (0.12 + 0.08 * math.cos(k * 1.7 + side_idx)) * (1.0 - 0.2 * mit_s)
                    _add_seg(segments, (rx, -0.8, rz), (rx, -0.8 + h, rz), (0.14, 0.55, 0.78), 0.55 * w_q31, 0.009)

    return np.vstack(segments) if segments else np.zeros((0, 11), dtype=np.float32)


def build_act5_geometry(q: int, progress: float) -> np.ndarray:
    x = np.arange(q, dtype=np.int64)
    scale = 1.0 / (2.0 * math.sqrt(q))
    max_step = max(1, int(progress * q))
    segments = []

    n_circle = 180
    c_angles = np.linspace(0.0, 2.0 * np.pi, n_circle + 1)
    for i in range(n_circle):
        _add_seg(
            segments,
            (math.cos(c_angles[i]), math.sin(c_angles[i]), 0.0),
            (math.cos(c_angles[i + 1]), math.sin(c_angles[i + 1]), 0.0),
            (0.85, 0.92, 1.00), 0.85, 0.008
        )

    for a in range(q):
        phases = (x**3 + a * x) % q
        path = np.concatenate([[0j], np.cumsum(np.exp(2j * np.pi * phases / q))]) * scale
        u = a / max(1, q - 1)
        col = (0.18 + 0.80 * (u ** 2), 0.72 * (1.0 - 0.3 * u) + 0.15 * u, 0.95 * (1.0 - u) + 0.35 * u)
        z_layer = (u - 0.5) * 0.35
        for k in range(max_step):
            e = 0.22 if k < max_step - 1 else 0.75
            _add_seg(
                segments,
                (path[k].real, path[k].imag, z_layer),
                (path[k + 1].real, path[k + 1].imag, z_layer),
                col, e, 0.0055
            )

    return np.vstack(segments)


def build_act6_geometry(t: float, fez: dict, kingston: dict) -> np.ndarray:
    """
    Akt 6: N=31 Dual-QPU 32-Bin QPE-Spektrum (EXP 089 Track A).
      - Oben: Markovsche NoiseModel-Geisterlinie (Cyan)
      - Unten: Reale Hardware-Counts (Baseline -> XY4 Dynamical Decoupling + Pauli Twirling)
      - 5 exakte QPE-Peaks [0, 6, 13, 19, 26] leuchten in Warm-Gold, Nicht-Peaks in Bernsteinrot/Indigo.
    """
    segments = []
    # XY4-Mitigation setzt ab t = 0.35 ein und rastet bis t = 0.75 ein
    mit_raw = min(1.0, max(0.0, (t - 0.35) / 0.40))
    mit_s = mit_raw * mit_raw * (3.0 - 2.0 * mit_raw)

    # Visueller XY4-Echo-Puls, der während der Aktivierung über die 32 Bins läuft
    pulse_x = -2.2 + 4.4 * mit_raw if 0.0 < mit_raw < 1.0 else -99.0

    y_base = -0.95
    y_scale = 14.5  # Skaliert Bin-Wahrscheinlichkeit (~0.04..0.11) auf filmische Höhe

    for z_offset, data in [(-0.95, fez), (0.95, kingston)]:
        bins_live = (1.0 - mit_s) * data["bins_base"] + mit_s * data["bins_mit"]
        bins_markov = data["bins_markov"]

        # 1. Basis-Achse
        _add_seg(segments, (-2.3, y_base, z_offset), (2.3, y_base, z_offset), (0.25, 0.32, 0.45), 0.5, 0.005)

        # 2. 32 QPE-Bins + Markovsche Geisterlinie darüber
        prev_m_pt = None
        for b in range(32):
            bx = -2.2 + (b / 31.0) * 4.4
            is_peak = b in QPE31_PEAK_BINS
            h_live = float(bins_live[b]) * y_scale
            h_markov = float(bins_markov[b]) * y_scale

            # Reale Hardware-Säule
            pulse_boost = 1.6 * math.exp(-((bx - pulse_x) ** 2) / 0.05)
            if is_peak:
                col = (1.00, 0.78, 0.36)  # Warmes Gold für [0, 6, 13, 19, 26]
                energy = (1.4 + 1.5 * mit_s + pulse_boost)
                width = 0.022
            else:
                col = (0.85, 0.24, 0.16)  # Gedämpftes Bernsteinrot für Crosstalk-Rauschboden
                energy = (0.65 - 0.15 * mit_s)
                width = 0.010

            _add_seg(segments, (bx, y_base, z_offset), (bx, y_base + h_live, z_offset), col, energy, width)

            # Markovsche Geisterlinie (verbindet die ideale Rauschprognose oben)
            m_pt = (bx, y_base + h_markov, z_offset)
            if prev_m_pt is not None:
                _add_seg(segments, prev_m_pt, m_pt, (0.18, 0.72, 0.95), 0.70, 0.007)
            prev_m_pt = m_pt

            # Ehrliche Spalt-Markierung an den 5 Peaks (zwischen realem Signal und Markov-Linie)
            if is_peak and h_markov > h_live + 0.05:
                _add_seg(segments, (bx, y_base + h_live + 0.03, z_offset), (bx, y_base + h_markov - 0.03, z_offset),
                         (0.35, 0.65, 0.85), 0.28, 0.004)

    return np.vstack(segments)


# ============================================================================
# 3. GLSL 4.6 SHADER (IDENTISCHE HDR-PIPELINE)
# ============================================================================

FILAMENT_VERT = """
#version 460 core
in vec2 in_quad;
in vec3 in_p0;
in vec3 in_p1;
in vec3 in_color;
in float in_energy;
in float in_width;

uniform mat4 u_mvp;
uniform vec2 u_resolution;

out vec2 v_uv;
out vec3 v_color;
out float v_energy;

void main() {
    vec4 clip0 = u_mvp * vec4(in_p0, 1.0);
    vec4 clip1 = u_mvp * vec4(in_p1, 1.0);
    vec2 ndc0 = clip0.xy / clip0.w;
    vec2 ndc1 = clip1.xy / clip1.w;

    vec2 dir = ndc1 - ndc0;
    float len = length(dir);
    vec2 tangent = (len > 1e-6) ? (dir / len) : vec2(1.0, 0.0);
    vec2 normal = vec2(-tangent.y, tangent.x);

    float aspect = u_resolution.x / u_resolution.y;
    vec2 offset = normal * in_quad.y * in_width;
    offset.x /= aspect;

    vec4 clip_pos = mix(clip0, clip1, in_quad.x);
    clip_pos.xy += offset * clip_pos.w;

    gl_Position = clip_pos;
    v_uv = in_quad;
    v_color = in_color;
    v_energy = in_energy;
}
"""

FILAMENT_FRAG = """
#version 460 core
in vec2 v_uv;
in vec3 v_color;
in float v_energy;
out vec4 fragColor;

void main() {
    float dist = abs(v_uv.y);
    float core = exp(-18.0 * dist * dist);
    float halo = 0.28 * exp(-3.5 * dist * dist);
    float cap = smoothstep(0.0, 0.08, v_uv.x) * smoothstep(1.0, 0.92, v_uv.x);
    float intensity = (core + halo) * v_energy * mix(0.85, 1.0, cap);
    fragColor = vec4(v_color * intensity, 1.0);
}
"""

QUAD_VERT = """
#version 460 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

BLUR_FRAG = """
#version 460 core
uniform sampler2D u_tex;
uniform vec2 u_dir;
in vec2 v_uv;
out vec4 fragColor;

void main() {
    const float weights[5] = float[](0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216);
    vec2 texel = u_dir / vec2(textureSize(u_tex, 0));
    vec3 res = texture(u_tex, v_uv).rgb * weights[0];
    for (int i = 1; i < 5; ++i) {
        res += texture(u_tex, v_uv + texel * float(i) * 1.8).rgb * weights[i];
        res += texture(u_tex, v_uv - texel * float(i) * 1.8).rgb * weights[i];
    }
    fragColor = vec4(res, 1.0);
}
"""

TONEMAP_FRAG = """
#version 460 core
uniform sampler2D u_scene;
uniform sampler2D u_bloom;
uniform float u_bloom_strength;
uniform float u_exposure;
in vec2 v_uv;
out vec4 fragColor;

vec3 aces_film(vec3 x) {
    const float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14;
    return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
    vec3 bg = vec3(0.004, 0.006, 0.012);
    vec3 hdr = bg + texture(u_scene, v_uv).rgb + u_bloom_strength * texture(u_bloom, v_uv).rgb;
    vec3 srgb = pow(aces_film(hdr * u_exposure), vec3(1.0 / 2.2));
    float noise = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    fragColor = vec4(clamp(srgb + (noise - 0.5) / 255.0, 0.0, 1.0), 1.0);
}
"""


# ============================================================================
# 4. KAMERA & RENDER-LOOP
# ============================================================================

def perspective(fovy_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fovy_deg) * 0.5)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0], m[1, 1] = f / aspect, f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def look_at(eye, target, up=(0.0, 1.0, 0.0)) -> np.ndarray:
    eye, target, up = np.array(eye, np.float32), np.array(target, np.float32), np.array(up, np.float32)
    z = (eye - target); z /= np.linalg.norm(z)
    x = np.cross(up, z); x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4, dtype=np.float32)
    m[0, :3], m[1, :3], m[2, :3] = x, y, z
    m[0, 3], m[1, 3], m[2, 3] = -np.dot(x, eye), -np.dot(y, eye), -np.dot(z, eye)
    return m


def render_video(act: int, width: int, height: int, fps: int, duration_s: float,
                 out_path: str, use_nvenc: bool, json_fez: str | None, json_kingston: str | None):
    fez_data = load_qpu_backend_data(json_fez, "fez")
    king_data = load_qpu_backend_data(json_kingston, "kingston")
    if act in (4, 6):
        print(f"  Datenquelle ibm_fez:      {fez_data['source']}")
        print(f"  Datenquelle ibm_kingston: {king_data['source']}")

    ctx = moderngl.create_standalone_context(backend="egl")

    hdr_tex = ctx.texture((width, height), 4, dtype="f2")
    hdr_fbo = ctx.framebuffer(color_attachments=[hdr_tex])
    bw, bh = width // 2, height // 2
    bloom_a = ctx.texture((bw, bh), 4, dtype="f2")
    bloom_b = ctx.texture((bw, bh), 4, dtype="f2")
    bloom_a.filter = bloom_b.filter = (moderngl.LINEAR, moderngl.LINEAR)
    fbo_a, fbo_b = ctx.framebuffer([bloom_a]), ctx.framebuffer([bloom_b])
    out_tex = ctx.texture((width, height), 3, dtype="u1")
    out_fbo = ctx.framebuffer([out_tex])

    prog_fil = ctx.program(vertex_shader=FILAMENT_VERT, fragment_shader=FILAMENT_FRAG)
    prog_blur = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=BLUR_FRAG)
    prog_tone = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=TONEMAP_FRAG)

    quad_vbo = ctx.buffer(np.array([0.0, -1.0, 1.0, -1.0, 0.0, 1.0, 1.0, 1.0], np.float32).tobytes())
    fs_vbo = ctx.buffer(np.array([-1.0, -1.0, 1.0, -1.0, -1.0, 1.0, 1.0, 1.0], np.float32).tobytes())
    vao_blur = ctx.vertex_array(prog_blur, [(fs_vbo, "2f", "in_pos")])
    vao_tone = ctx.vertex_array(prog_tone, [(fs_vbo, "2f", "in_pos")])

    vcodec = (
        ["-c:v", "hevc_nvenc", "-rc", "constqp", "-qp", "16", "-pix_fmt", "yuv420p"]
        if use_nvenc else
        ["-c:v", "libx265", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p"]
    )
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0",
        *vcodec, "-movflags", "+faststart", out_path
    ], stdin=subprocess.PIPE)

    total_frames = int(fps * duration_s)
    proj = perspective(42.0, width / height, 0.1, 100.0)
    print(f"Rendere Akt {act} ({width}x{height} @ {fps}fps, {total_frames} Frames) -> {out_path}")

    for frame in range(total_frames):
        t = frame / max(1, total_frames - 1)

        if act == 3:
            alpha = t * t * (3.0 - 2.0 * t)
            seg_data = build_act3_geometry(q=13, alpha=alpha)
            ang = 0.6 * math.pi * t
            view = look_at((4.6 * math.cos(ang), 1.2 * math.sin(ang * 0.5), 4.6 * math.sin(ang)), (0.0, 0.0, 0.0))
        elif act == 4:
            seg_data = build_act4_geometry(t, fez_data, king_data)
            ang = -0.35 + 0.70 * t
            view = look_at((5.8 * math.sin(ang), 2.1 - 0.5 * t, 5.8 * math.cos(ang)), (0.0, 0.0, 0.0))
        elif act == 5:
            seg_data = build_act5_geometry(q=53, progress=min(1.0, t * 1.35))
            tilt = max(0.0, (t - 0.55) / 0.45)
            ts = tilt * tilt * (3.0 - 2.0 * tilt)
            view = look_at((0.0, -2.4 * ts, 3.1 - 0.6 * ts), (0.0, 0.0, 0.0))
        else:  # Akt 6
            seg_data = build_act6_geometry(t, fez_data, king_data)
            ang = -0.28 + 0.56 * t
            view = look_at((5.4 * math.sin(ang), 1.45, 5.4 * math.cos(ang)), (0.0, -0.1, 0.0))

        mvp = (proj @ view).T.copy()

        hdr_fbo.use()
        ctx.clear(0.0, 0.0, 0.0, 1.0)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.ONE, moderngl.ONE)

        if len(seg_data) > 0:
            inst_vbo = ctx.buffer(seg_data.tobytes())
            vao_fil = ctx.vertex_array(prog_fil, [
                (quad_vbo, "2f", "in_quad"),
                (inst_vbo, "3f 3f 3f 1f 1f /i", "in_p0", "in_p1", "in_color", "in_energy", "in_width"),
            ])
            prog_fil["u_mvp"].write(mvp.tobytes())
            prog_fil["u_resolution"].value = (float(width), float(height))
            vao_fil.render(moderngl.TRIANGLE_STRIP, instances=len(seg_data))
            vao_fil.release()
            inst_vbo.release()

        ctx.disable(moderngl.BLEND)

        hdr_tex.use(0)
        prog_blur["u_tex"].value = 0
        for _ in range(2):
            fbo_a.use(); prog_blur["u_dir"].value = (1.0, 0.0); vao_blur.render(moderngl.TRIANGLE_STRIP); bloom_a.use(0)
            fbo_b.use(); prog_blur["u_dir"].value = (0.0, 1.0); vao_blur.render(moderngl.TRIANGLE_STRIP); bloom_b.use(0)

        out_fbo.use()
        hdr_tex.use(0); bloom_b.use(1)
        prog_tone["u_scene"].value = 0
        prog_tone["u_bloom"].value = 1
        prog_tone["u_bloom_strength"].value = 0.35
        prog_tone["u_exposure"].value = 1.15
        vao_tone.render(moderngl.TRIANGLE_STRIP)

        raw = out_fbo.read(components=3, alignment=1)
        proc.stdin.write(np.frombuffer(raw, np.uint8).reshape((height, width, 3))[::-1].tobytes())

        if (frame + 1) % fps == 0 or frame == total_frames - 1:
            print(f"  Frame {frame + 1}/{total_frames} ({100.0 * (frame + 1) / total_frames:.1f}%)")

    proc.stdin.close()
    proc.wait()
    ctx.release()
    print("Fertig.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[3, 4, 5, 6], default=6)
    p.add_argument("--preview", action="store_true", help="1920x1080 @ 30fps, 8s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="3840x2160 @ 60fps, 12s")
    p.add_argument("--nvenc", action="store_true", help="NVIDIA Hardware-Encoder nutzen")
    p.add_argument("--json-fez", type=str, default=None, help="Pfad zu EXP-089 ibm_fez Roh-JSON")
    p.add_argument("--json-kingston", type=str, default=None, help="Pfad zu EXP-089 ibm_kingston Roh-JSON")
    args = p.parse_args()

    w, h, fps, dur = (3840, 2160, 60, 12.0) if args.uhd else (1920, 1080, 30, 8.0)
    out_file = f"finite_fiber_act{args.act}_{w}p{fps}.mp4"
    render_video(args.act, w, h, fps, dur, out_file, args.nvenc, args.json_fez, args.json_kingston)
