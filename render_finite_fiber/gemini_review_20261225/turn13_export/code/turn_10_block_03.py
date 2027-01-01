if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[1, 2, 3, 4, 5, 6], default=1)
    p.add_argument("--preview", action="store_true", help="1920x1080 @ 30fps, 8s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="3840x2160 @ 60fps, 12s")
    p.add_argument("--full", action="store_true", help="Exakte Akt-Länge aus der 9:30-Master-Timeline")
    p.add_argument("--nvenc", action="store_true", help="NVIDIA Hardware-Encoder nutzen")
    p.add_argument("--json-fez", type=str, default=None, help="Pfad zu EXP-089 ibm_fez Roh-JSON")
    p.add_argument("--json-kingston", type=str, default=None, help="Pfad zu EXP-089 ibm_kingston Roh-JSON")
    args = p.parse_args()

    w, h, fps, dur = (3840, 2160, 60, 12.0) if args.uhd else (1920, 1080, 30, 8.0)
    if args.full:
        dur = ACT_FULL_DURATIONS[args.act]
    out_file = f"finite_fiber_act{args.act}_{w}p{fps}.mp4"
    render_video(args.act, w, h, fps, dur, out_file, args.nvenc, args.json_fez, args.json_kingston)
