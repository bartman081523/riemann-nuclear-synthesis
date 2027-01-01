        if act == 1:
            seg_data = build_act1_geometry(t)
            if t < 0.232:
                # Prolog: ruhige Fahrt entlang Re(s) = 1/2
                px = -1.2 + 2.4 * (t / 0.232)
                view = look_at((px * 0.45, 0.42, 4.35), (px * 0.15, 0.0, 0.0))
            elif t < 0.579:
                # Split-Ansicht F_q[T] vs. Z
                u_s = (t - 0.232) / (0.579 - 0.232)
                view = look_at((0.35 * math.sin(u_s * math.pi), 0.65, 5.15), (0.0, -0.05, 0.0))
            else:
                # Orbitalflug um die 340 Lean-4-Knoten
                u_g = (t - 0.579) / (1.0 - 0.579)
                ang = -0.35 + 1.05 * u_g
                view = look_at((4.9 * math.sin(ang), 1.15 - 0.4 * u_g, 4.9 * math.cos(ang)), (0.0, 0.0, 0.0))
        elif act == 2:
            seg_data = build_act2_geometry(t)
            if t < 0.471:
                # AddCircle 1 + diskrete F_q-Abtastung
                ang = 0.45 * math.sin(t * 4.2)
                view = look_at((4.1 * math.sin(ang), 1.15, 4.1 * math.cos(ang)), (0.0, 0.0, 0.0))
            elif t < 0.788:
                # Spiral-Eintauchen in die D_1*F_13-Helices
                u_h = (t - 0.471) / (0.788 - 0.471)
                ang = 0.45 + 1.35 * u_h
                view = look_at((4.2 * math.sin(ang), 1.45 - 0.65 * u_h, 4.2 * math.cos(ang)), (0.0, 0.15, 0.0))
            else:
                # Großer Pullback: endlicher Torus vs. unendliches L^2-Meer
                u_l = _smoothstep(0.788, 1.0, t)
                dist = 4.2 + 5.4 * u_l
                view = look_at((0.85 * math.sin(u_l * 1.4), 1.2 + 2.7 * u_l, dist * math.cos(u_l * 0.45)), (0.0, 0.0, 0.0))
        elif act == 3:
            alpha = t * t * (3.0 - 2.0 * t)
            seg_data = build_act3_geometry(q=13, alpha=alpha)
            ang = 0.6 * math.pi * t
            view = look_at((4.6 * math.cos(ang), 1.2 * math.sin(ang * 0.5), 4.6 * math.sin(ang)), (0.0, 0.0, 0.0))
        # ... Akte 4, 5, 6 unverändert ...
