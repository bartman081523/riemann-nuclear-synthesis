#!/usr/bin/env python3
"""
The Finite Fiber — 4K HDR ModernGL/GLSL Prototype
Rendert:
  - Akt 3: Rang-2-Kollaps des metaplektischen Master-Operators W_q = Pi_G * D_1 * F_q
  - Akt 5: Kubische Artin-Schreier-Exponentialsummen S(x^3 + a*x) im Deligne-Kreis 2*sqrt(q)

Aufruf:
  python3 render_finite_fiber_proto.py --act 3 --preview          # 1080p 30fps Test
  python3 render_finite_fiber_proto.py --act 5 --4k --nvenc       # 4K 60fps via NVIDIA NVENC
"""

import argparse
import math
import subprocess
import sys
import numpy as np
import moderngl

# ============================================================================
# 1. MATHEMATISCHER KERN (EXAKTE OPERATOREN & EXPONENTIALSUMMEN)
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


def build_act3_geometry(q: int, alpha: float):
    """
    Erzeugt 3D-Filamente für alle q Singulär-Moden beim Übergang U -> W_q.
    Rückgabe: Float32-Array mit Segmenten [p0(3), p1(3), color(3), energy(1), width(1)]
    """
    U, W_q = build_weil_operators(q)
    M_t = (1.0 - alpha) * U + alpha * W_q
    u_mat, s_vals, _ = np.linalg.svd(M_t)

    # Sortierung: die 2 persistenten Rang-2-Moden zuerst
    segments = []
    n_curve = 96
    t_grid = np.linspace(0.0, 2.0 * np.pi, n_curve)

    for mode_idx in range(q):
        sigma = float(s_vals[mode_idx])
        if sigma < 1e-4:
            continue

        vec = u_mat[:, mode_idx]
        # 3D-Helix-Einbettung der komplexen Eigenmode
        angle_offset = 2.0 * np.pi * mode_idx / q
        pts = np.zeros((n_curve, 3), dtype=np.float32)

        for i, th in enumerate(t_grid):
            # Harmonische Synthese aus den q Komponenten des Singulärvektors
            val = 0j
            for k in range(q):
                val += vec[k] * np.exp(1j * (k + 1) * th)
            r_scale = 1.45 * sigma
            x = r_scale * np.real(val) * math.cos(angle_offset) - r_scale * np.imag(val) * math.sin(angle_offset)
            y = r_scale * np.real(val) * math.sin(angle_offset) + r_scale * np.imag(val) * math.cos(angle_offset)
            z = (th / np.pi - 1.0) * (1.8 * sigma)
            pts[i] = (x, y, z)

        # Farbkodierung: persistente Rang-2-Moden (Index 0,1) -> Warmes Gold-Weiß
        # Fluktuationsmoden (Index >= 2) -> Violett/Türkis, verblassend mit sigma
        if mode_idx < 2:
            color = np.array([1.00, 0.78, 0.36], dtype=np.float32)
            energy = 1.6 + 1.8 * alpha
            width = 0.018 + 0.008 * alpha
        else:
            mix = mode_idx / max(1, q - 1)
            color = np.array([
                0.38 * (1.0 - mix) + 0.10 * mix,
                0.22 * (1.0 - mix) + 0.85 * mix,
                0.92 * (1.0 - mix) + 0.78 * mix,
            ], dtype=np.float32)
            energy = 0.95 * (sigma ** 1.5)
            width = 0.012 * sigma

        for i in range(n_curve - 1):
            segments.append(np.concatenate([
                pts[i], pts[i + 1], color,
                np.array([energy, width], dtype=np.float32)
            ]))

    if not segments:
        return np.zeros((0, 11), dtype=np.float32)
    return np.vstack(segments).astype(np.float32)


def build_act5_geometry(q: int, progress: float):
    """
    Erzeugt alle q kubischen Artin-Schreier-Vektorpfade S(x^3 + a*x)
    plus den leuchtenden Deligne-Kreis mit Radius 2*sqrt(q).
    """
    x = np.arange(q, dtype=np.int64)
    scale = 1.0 / (2.0 * math.sqrt(q))  # Normiert Deligne-Kreis auf Radius 1.0
    max_step = max(1, int(progress * q))

    segments = []

    # 1. Deligne-Kreis (Radius = 1.0 im normierten Raum)
    n_circle = 180
    c_angles = np.linspace(0.0, 2.0 * np.pi, n_circle + 1)
    c_col = np.array([0.85, 0.92, 1.00], dtype=np.float32)
    for i in range(n_circle):
        p0 = np.array([math.cos(c_angles[i]), math.sin(c_angles[i]), 0.0], dtype=np.float32)
        p1 = np.array([math.cos(c_angles[i + 1]), math.sin(c_angles[i + 1]), 0.0], dtype=np.float32)
        segments.append(np.concatenate([p0, p1, c_col, np.array([0.85, 0.008], dtype=np.float32)]))

    # 2. Artin-Schreier-Vektorpfade für a = 0 .. q-1
    for a in range(q):
        phases = (x**3 + a * x) % q
        steps = np.exp(2j * np.pi * phases / q)
        path = np.concatenate([[0j], np.cumsum(steps)]) * scale

        # Farbverlauf über a: tiefes Indigo -> Türkis -> Gold
        u = a / max(1, q - 1)
        color = np.array([
            0.18 + 0.80 * (u ** 2),
            0.72 * (1.0 - 0.3 * u) + 0.15 * u,
            0.95 * (1.0 - u) + 0.35 * u,
        ], dtype=np.float32)

        # Leichte z-Staffelung für 3D-Tiefe beim Kameraschwenk
        z_layer = (u - 0.5) * 0.35
        for k in range(max_step):
            p0 = np.array([path[k].real, path[k].imag, z_layer], dtype=np.float32)
            p1 = np.array([path[k + 1].real, path[k + 1].imag, z_layer], dtype=np.float32)
            # Endpunkt leuchtet heller
            e = 0.22 if k < max_step - 1 else 0.75
            segments.append(np.concatenate([p0, p1, color, np.array([e, 0.0055], dtype=np.float32)]))

    return np.vstack(segments).astype(np.float32)


# ============================================================================
# 2. GLSL 4.6 SHADER (FILAMENTE, BLOOM, ACES TONEMAPPING)
# ============================================================================

FILAMENT_VERT = """
#version 460 core

// Pro-Vertex Quad-Koordinaten: x in [0,1], y in [-1,1]
in vec2 in_quad;

// Pro-Instanz Segment-Daten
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

    // Seitenverhältnis-korrigierte Breite im Screen-Space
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
    const float a = 2.51;
    const float b = 0.03;
    const float c = 2.43;
    const float d = 0.59;
    const float e = 0.14;
    return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
    vec3 bg = vec3(0.004, 0.006, 0.012);
    vec3 hdr = bg + texture(u_scene, v_uv).rgb + u_bloom_strength * texture(u_bloom, v_uv).rgb;
    vec3 mapped = aces_film(hdr * u_exposure);
    vec3 srgb = pow(mapped, vec3(1.0 / 2.2));
    float noise = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    srgb += (noise - 0.5) / 255.0;
    fragColor = vec4(clamp(srgb, 0.0, 1.0), 1.0);
}
"""

# ============================================================================
# 3. KAMERA-MATHEMATIK
# ============================================================================

def perspective(fovy_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fovy_deg) * 0.5)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def look_at(eye, target, up=(0.0, 1.0, 0.0)) -> np.ndarray:
    eye = np.array(eye, dtype=np.float32)
    target = np.array(target, dtype=np.float32)
    up = np.array(up, dtype=np.float32)

    z = eye - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)

    m = np.eye(4, dtype=np.float32)
    m[0, :3] = x
    m[1, :3] = y
    m[2, :3] = z
    m[0, 3] = -np.dot(x, eye)
    m[1, 3] = -np.dot(y, eye)
    m[2, 3] = -np.dot(z, eye)
    return m


# ============================================================================
# 4. RENDER-LOOP & FFMPEG-PIPE
# ============================================================================

def render_video(act: int, width: int, height: int, fps: int, duration_s: float, out_path: str, use_nvenc: bool):
    ctx = moderngl.create_standalone_context(backend="egl")

    # HDR-Framebuffer (RGBA16F) + Bloom-Ping-Pong (halbe Auflösung) + Finale 8-Bit Ausgabe
    hdr_tex = ctx.texture((width, height), 4, dtype="f2")
    hdr_fbo = ctx.framebuffer(color_attachments=[hdr_tex])

    bw, bh = width // 2, height // 2
    bloom_a = ctx.texture((bw, bh), 4, dtype="f2")
    bloom_b = ctx.texture((bw, bh), 4, dtype="f2")
    bloom_a.filter = (moderngl.LINEAR, moderngl.LINEAR)
    bloom_b.filter = (moderngl.LINEAR, moderngl.LINEAR)
    fbo_a = ctx.framebuffer(color_attachments=[bloom_a])
    fbo_b = ctx.framebuffer(color_attachments=[bloom_b])

    out_tex = ctx.texture((width, height), 3, dtype="u1")
    out_fbo = ctx.framebuffer(color_attachments=[out_tex])

    prog_fil = ctx.program(vertex_shader=FILAMENT_VERT, fragment_shader=FILAMENT_FRAG)
    prog_blur = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=BLUR_FRAG)
    prog_tone = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=TONEMAP_FRAG)

    # Statisches Unit-Quad für Filamente (Triangle Strip)
    quad_vbo = ctx.buffer(np.array([
        0.0, -1.0,
        1.0, -1.0,
        0.0,  1.0,
        1.0,  1.0,
    ], dtype=np.float32).tobytes())

    # Fullscreen-Quad für Post-Processing
    fs_vbo = ctx.buffer(np.array([
        -1.0, -1.0,  1.0, -1.0, -1.0,  1.0,  1.0,  1.0
    ], dtype=np.float32).tobytes())
    vao_blur = ctx.vertex_array(prog_blur, [(fs_vbo, "2f", "in_pos")])
    vao_tone = ctx.vertex_array(prog_tone, [(fs_vbo, "2f", "in_pos")])

    # FFmpeg-Prozess starten
    vcodec = (
        ["-c:v", "hevc_nvenc", "-rc", "constqp", "-qp", "16", "-pix_fmt", "yuv420p"]
        if use_nvenc else
        ["-c:v", "libx265", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p"]
    )
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps),
        "-i", "pipe:0",
        *vcodec, "-movflags", "+faststart", out_path
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    total_frames = int(fps * duration_s)
    proj = perspective(42.0, width / height, 0.1, 100.0)

    print(f"Rendere Akt {act} ({width}x{height} @ {fps}fps, {total_frames} Frames) -> {out_path}")

    for frame in range(total_frames):
        t = frame / max(1, total_frames - 1)

        if act == 3:
            # Smoothstep Rang-2-Kollaps für q = 13
            alpha = t * t * (3.0 - 2.0 * t)
            seg_data = build_act3_geometry(q=13, alpha=alpha)
            cam_angle = 0.6 * math.pi * t
            eye = (4.6 * math.cos(cam_angle), 1.2 * math.sin(cam_angle * 0.5), 4.6 * math.sin(cam_angle))
            view = look_at(eye, (0.0, 0.0, 0.0))
        else:
            # Akt 5: Artin-Schreier-Pfade (q = 53) im Deligne-Kreis + 3D-Kippbewegung
            progress = min(1.0, t * 1.35)
            seg_data = build_act5_geometry(q=53, progress=progress)
            tilt = max(0.0, (t - 0.55) / 0.45)
            tilt_smooth = tilt * tilt * (3.0 - 2.0 * tilt)
            eye = (0.0, -2.4 * tilt_smooth, 3.1 - 0.6 * tilt_smooth)
            view = look_at(eye, (0.0, 0.0, 0.0), up=(0.0, 1.0, 0.0))

        mvp = (proj @ view).T.copy()  # Column-major für OpenGL

        # 1. HDR-Szene mit additivem Blending rendern
        hdr_fbo.use()
        ctx.clear(0.0, 0.0, 0.0, 1.0)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.ONE, moderngl.ONE)

        if len(seg_data) > 0:
            inst_vbo = ctx.buffer(seg_data.tobytes())
            vao_fil = ctx.vertex_array(
                prog_fil,
                [
                    (quad_vbo, "2f", "in_quad"),
                    (inst_vbo, "3f 3f 3f 1f 1f /i", "in_p0", "in_p1", "in_color", "in_energy", "in_width"),
                ],
            )
            prog_fil["u_mvp"].write(mvp.tobytes())
            prog_fil["u_resolution"].value = (float(width), float(height))
            vao_fil.render(moderngl.TRIANGLE_STRIP, instances=len(seg_data))
            vao_fil.release()
            inst_vbo.release()

        ctx.disable(moderngl.BLEND)

        # 2. Separabler Ping-Pong-Bloom (2 Iterationen)
        hdr_tex.use(0)
        prog_blur["u_tex"].value = 0
        for _ in range(2):
            fbo_a.use()
            prog_blur["u_dir"].value = (1.0, 0.0)
            vao_blur.render(moderngl.TRIANGLE_STRIP)
            bloom_a.use(0)

            fbo_b.use()
            prog_blur["u_dir"].value = (0.0, 1.0)
            vao_blur.render(moderngl.TRIANGLE_STRIP)
            bloom_b.use(0)

        # 3. ACES Filmic Tonemapping
        out_fbo.use()
        hdr_tex.use(0)
        bloom_b.use(1)
        prog_tone["u_scene"].value = 0
        prog_tone["u_bloom"].value = 1
        prog_tone["u_bloom_strength"].value = 0.35
        prog_tone["u_exposure"].value = 1.15
        vao_tone.render(moderngl.TRIANGLE_STRIP)

        # Frame auslesen (vertikal gespiegelt für ffmpeg)
        raw = out_fbo.read(components=3, alignment=1)
        frame_arr = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3))[::-1]
        proc.stdin.write(frame_arr.tobytes())

        if (frame + 1) % fps == 0 or frame == total_frames - 1:
            print(f"  Frame {frame + 1}/{total_frames} ({100.0 * (frame + 1) / total_frames:.1f}%)")

    proc.stdin.close()
    proc.wait()
    ctx.release()
    print("Fertig.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[3, 5], default=3)
    p.add_argument("--preview", action="store_true", help="1920x1080 @ 30fps, 8s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="3840x2160 @ 60fps, 12s")
    p.add_argument("--nvenc", action="store_true", help="NVIDIA Hardware-Encoder nutzen")
    args = p.parse_args()

    if args.uhd:
        w, h, fps, dur = 3840, 2160, 60, 12.0
    else:
        w, h, fps, dur = 1920, 1080, 30, 8.0

    out_file = f"finite_fiber_act{args.act}_{w}p{fps}.mp4"
    render_video(args.act, w, h, fps, dur, out_file, args.nvenc)
