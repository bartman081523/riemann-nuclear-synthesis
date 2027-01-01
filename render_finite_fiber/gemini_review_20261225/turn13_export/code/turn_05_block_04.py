import numpy as np

def build_weil_operators(q: int):
    """Exakte lokale Weil-Operatoren F_q, D_1, Pi_G und W_q auf C^q."""
    idx = np.arange(q)
    zeta = np.exp(2j * np.pi / q)

    # 1. Diskrete Fourier-Transformation F_q
    F_q = (zeta ** np.outer(idx, idx)) / np.sqrt(q)

    # 2. Quadratische Gauß-Phase D_1
    D_1 = np.diag(zeta ** ((idx * idx) % q))

    # 3. Galois-Orbit-Projektor Pi_G (Mittelung über M_a für a in F_q*)
    Pi_G = np.zeros((q, q), dtype=np.complex128)
    for a in range(1, q):
        M_a = np.zeros((q, q), dtype=np.complex128)
        for x in range(q):
            M_a[(a * x) % q, x] = 1.0
        Pi_G += M_a
    Pi_G /= (q - 1)

    W_q = Pi_G @ D_1 @ F_q
    return F_q, D_1, Pi_G, W_q

def bake_rank2_collapse_frames(q: int, n_frames: int = 240):
    """
    Interpoliert kontinuierlich zwischen dem unitären Operator U = D_1 F_q
    (alle q Singulärwerte = 1) und dem projizierten Master-Operator W_q = Pi_G U
    (exakt 2 Singulärwerte = 1, q-2 Singulärwerte = 0).
    """
    F_q, D_1, Pi_G, W_q = build_weil_operators(q)
    U = D_1 @ F_q
    frames = []
    for f in range(n_frames):
        # Smoothstep-Übergang für organische Filmbewegung
        t = f / (n_frames - 1)
        alpha = t * t * (3.0 - 2.0 * t)
        M_t = (1.0 - alpha) * U + alpha * W_q
        u_mat, s_vals, vh_mat = np.linalg.svd(M_t)
        frames.append((u_mat, s_vals, vh_mat))
    return frames

def bake_artin_schreier_paths(q: int):
    """
    Berechnet alle q Vektorpfade der kubischen Artin-Schreier-Summen
    S(x^3 + a*x) in der komplexen Ebene (für Akt 5, Deligne-Kreis 2*sqrt(q)).
    """
    x = np.arange(q, dtype=np.int64)
    paths = np.zeros((q, q + 1), dtype=np.complex128)
    for a in range(q):
        phases = (x**3 + a * x) % q
        steps = np.exp(2j * np.pi * phases / q)
        paths[a, 1:] = np.cumsum(steps)
    return paths  # Jeder Endpunkt erfüllt |paths[a, -1]| <= 2 * sqrt(q)
