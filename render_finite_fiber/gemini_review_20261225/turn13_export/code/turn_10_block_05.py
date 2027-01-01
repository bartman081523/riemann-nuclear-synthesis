if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--act", type=int, choices=[1, 2, 3, 4, 5, 6], default=1)
    p.add_argument("--preview", action="store_true", help="30fps, 8.0s")
    p.add_argument("--4k", dest="uhd", action="store_true", help="60fps, 12.0s")
    p.add_argument("--full", action="store_true", help="Exakte Akt-Länge aus der 9:30-Master-Timeline")
    p.add_argument("--json-fez", type=str, default=None, help="Pfad zu EXP-089 ibm_fez Roh-JSON")
    p.add_argument("--json-kingston", type=str, default=None, help="Pfad zu EXP-089 ibm_kingston Roh-JSON")
    args = p.parse_args()

    fps, dur = (60, 12.0) if args.uhd else (30, 8.0)
    if args.full:
        dur = ACT_FULL_DURATIONS[args.act]
    tag = "full" if args.full else ("2160p60" if args.uhd else "1080p30")
    out_wav = f"finite_fiber_act{args.act}_{tag}.wav"

    fez_data = load_qpu_audio_data(args.json_fez, "fez")
    king_data = load_qpu_audio_data(args.json_kingston, "kingston")

    print(f"Synthetisiere Akt {args.act} ({dur:.1f}s @ {SR} Hz Stereo) -> {out_wav}")
    if args.act == 1:
        audio = synth_act1(dur)
    elif args.act == 2:
        audio = synth_act2(dur)
    elif args.act == 3:
        audio = synth_act3(fps, dur)
    elif args.act == 4:
        audio = synth_act4(dur, fez_data, king_data)
    elif args.act == 5:
        audio = synth_act5(dur)
    else:
        audio = synth_act6(dur, fez_data, king_data)

    write_wav_float32(out_wav, audio)
    print("Fertig.")
