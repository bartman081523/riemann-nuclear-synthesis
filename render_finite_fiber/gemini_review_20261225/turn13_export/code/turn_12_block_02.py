        for x_off, key, screen_x in [(-2.35, "fez", -3.0), (2.35, "kingston", 3.0)]:
            info = EXP089_DATA[key]

            # Basisring (31 Orbits)
            ring = Circle(radius=1.35, color=C_GREY_MID, stroke_width=1.6, stroke_opacity=0.65)
            ring.move_to(np.array([x_off, 0.0, -0.5]))

            # Hintergrund-Orbits (k != 0, 2)
            bg_pillars = VGroup()
            for k in range(31):
                if k in (0, 2):
                    continue
                ang = 2.0 * math.pi * k / 31.0
                px = x_off + 1.35 * math.cos(ang)
                py = 1.35 * math.sin(ang)
                h_bg = 0.22 + 0.08 * math.cos(k * 1.7)
                st = Line(
                    np.array([px, py, -0.5]),
                    np.array([px, py, -0.5 + h_bg]),
                    color=C_CYAN,
                    stroke_width=2.0,
                    stroke_opacity=0.45,
                )
                bg_pillars.add(st)

            # k = 0 (invariant, Gold) & k = 2 (orthogonal, Violett) — Baseline
            ang0, ang2 = 0.0, 4.0 * math.pi / 31.0
            p0_xy = (x_off + 1.35 * math.cos(ang0), 1.35 * math.sin(ang0))
            p2_xy = (x_off + 1.35 * math.cos(ang2), 1.35 * math.sin(ang2))

            h_inv_b = 2.2 * info["galois_inv_base"]
            h_ort_b = 2.2 * info["galois_ortho_base"]
            h_inv_m = 2.2 * info["galois_inv_mit"]
            h_ort_m = 2.2 * info["galois_ortho_mit"]

            col_inv_b = Prism(dimensions=[0.24, 0.24, h_inv_b], fill_color=C_GOLD, fill_opacity=0.90, stroke_width=0.6, stroke_color=C_SOFT_WHITE)
            col_inv_b.move_to(np.array([p0_xy[0], p0_xy[1], -0.5 + h_inv_b * 0.5]))

            col_ort_b = Prism(dimensions=[0.24, 0.24, h_ort_b], fill_color=C_VIOLET, fill_opacity=0.82, stroke_width=0.6, stroke_color=C_VIOLET)
            col_ort_b.move_to(np.array([p2_xy[0], p2_xy[1], -0.5 + h_ort_b * 0.5]))

            # Ziel-Säulen nach XY4 + Pauli Twirling + RO
            col_inv_m = Prism(dimensions=[0.24, 0.24, h_inv_m], fill_color=C_GOLD, fill_opacity=0.95, stroke_width=0.8, stroke_color=C_SOFT_WHITE)
            col_inv_m.move_to(np.array([p0_xy[0], p0_xy[1], -0.5 + h_inv_m * 0.5]))

            col_ort_m = Prism(dimensions=[0.24, 0.24, h_ort_m], fill_color=C_VIOLET, fill_opacity=0.85, stroke_width=0.8, stroke_color=C_TEAL_LIGHT)
            col_ort_m.move_to(np.array([p2_xy[0], p2_xy[1], -0.5 + h_ort_m * 0.5]))

            rings_grp.add(ring, bg_pillars, col_inv_b, col_ort_b)
            mit_objs.append((col_inv_b, col_inv_m, col_ort_b, col_ort_m))

            # Fixiertes Chip-Label (Baseline)
            lbl = VGroup(
                Text(info["label"], font_size=22, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{base}}}} = {info['galois_sep_base']:.4f}",
                    font_size=19,
                    color=C_TEAL_LIGHT,
                ),
            ).arrange(DOWN, buff=0.08).move_to(np.array([screen_x, -2.05, 0.0]))
            chip_labels.add(lbl)

        self.add_fixed_in_frame_mobjects(chip_labels)
        self.move_camera(phi=60 * DEGREES, theta=-90 * DEGREES, zoom=0.72, run_time=1.8)
        self.play(
            FadeIn(eq_q31),
            FadeIn(legend_q31),
            FadeIn(rings_grp),
            FadeIn(chip_labels),
            run_time=1.8,
        )
        self.wait(0.9)

        # XY4 + Pauli Twirling + RO Überblendung
        mit_badge = Text("XY4 DD + Pauli Twirling + RO", font_size=20, color=C_ORANGE).to_corner(UR, buff=0.36).shift(DOWN * 0.42)
        chip_labels_mit = VGroup()
        for (_, key, screen_x) in [(-2.35, "fez", -3.0), (2.35, "kingston", 3.0)]:
            info = EXP089_DATA[key]
            lbl_m = VGroup(
                Text(info["label"], font_size=22, color=C_SOFT_WHITE, weight=LIGHT),
                MathTex(
                    rf"\text{{sep}}_{{\text{{XY4+RO}}}} = {info['galois_sep_mit']:.4f}",
                    font_size=19,
                    color=C_GOLD,
                ),
            ).arrange(DOWN, buff=0.08).move_to(np.array([screen_x, -2.05, 0.0]))
            chip_labels_mit.add(lbl_m)

        self.add_fixed_in_frame_mobjects(mit_badge, chip_labels_mit)
        mit_anims = [
            Transform(ib, im) for (ib, im, _, _) in mit_objs
        ] + [
            Transform(ob, om) for (_, _, ob, om) in mit_objs
        ]
        self.play(
            FadeIn(mit_badge),
            FadeOut(chip_labels),
            FadeIn(chip_labels_mit),
            *mit_anims,
            run_time=2.0,
        )
        self.begin_ambient_camera_rotation(rate=0.14)
        self.wait(1.8)
        self.stop_ambient_camera_rotation()

        # Sauberes FadeOut aller 3D- und HUD-Objekte am Ende von Akt 4
        self.play(
            FadeOut(header),
            FadeOut(tc),
            FadeOut(eq_q31),
            FadeOut(legend_q31),
            FadeOut(mit_badge),
            FadeOut(chip_labels_mit),
            FadeOut(rings_grp),
            run_time=1.0,
        )
