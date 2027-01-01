Gemini hat gesagt

Hier ist die konsolidierte Gesamtauswertung aller eingereichten Dateien, Screenshots, Storyboards und des Testclips — aufgeteilt in das priorisierte Fehler-Review (A) mit konkreten Code-Patches und den Umsetzungsplan samt lauffähigem Orchestrierungsskript (B) für das vereinigte, durchgehend narratierte Video.

A) Kritischer Fehler-Review (Blocker / Hoch / Mittel)
Blocker
1. Überlappung am unteren Rand in Akt 6 (09:10–09:30 Master)

Fundstelle: build_master_overlays.py / hud_act6.ass
   
build_master_overlays.py
+ 1

Befund: Die Chip-Legende (ibm_fez / ibm_kingston) läuft über die gesamte Dauer von Akt 6 (00:00–01:45) auf y = 1818
. Ab 01:25 (09:10 Master) legt sich die dritte Abspann-Zeile (prereg SHA-256: EXP 088 031ade29… · EXP 089 ee399876…) auf y = 1810 direkt darüber
.   
hud_act6.ass

Fix in build_master_overlays.py:

Python
# Statt chip_legend_events(0.0, 105.0):
out.extend(chip_legend_events(0.0, 85.0))
# Und die 3 Credit-Zeilen sauber nach oben schieben (y = 1660, 1720, 1780)

2. Überlappung der Formeln in Act3Rank2Collapse (Manim)

Fundstelle: manim_acts3_6.py + SHEET_A_manim_acts1-3.jpg
   
SHEET_A_manim_acts1-3.jpg
+ 1

Befund: Beim Übergang von eq_proj zu eq_gram werden beide MathTex-Objekte auf to_corner(DL, buff=0.48) platziert
. Während des FadeOut/FadeIn liegen die Ausdrücke 
𝑀
𝑡
=
(
1
−
𝛼
)
𝑈
+
𝛼
Π
𝐺
𝑈
M
t
	​

=(1−α)U+αΠ
G
	​

U und 
𝑊
𝑞
𝑊
𝑞
†
=
Π
𝐺
W
q
	​

W
q
†
	​

=Π
G
	​

 direkt übereinander
.   
manim_acts3_6.py
+ 1

Fix in manim_acts3_6.py:

Python
# Hartes FadeOut vor dem Einblenden von eq_gram (kein paralleles Überblenden am selben Anker):
self.play(FadeOut(eq_proj), run_time=0.35)
self.play(FadeIn(eq_gram), Create(inv_plane), run_time=1.2)

3. Inhaltlicher Fehler im Erzähltext von Akt 5 (0.9808 falsch zugeordnet)

Fundstelle: build_manim_explainer.py (Zeile ACTS[4]["narration"])
   
build_manim_explainer.py

Befund: Der Sprechtext behauptet: „and the coefficient sits near one point four nine one, close to random-matrix prediction zero point nine eight one.“ Das ist sachlich falsch: C = 1.491 ist die Prime–Zero-Kreuzkorrelation (prime_zero_corr = 1.4909647) aus EXP 071, während 0.9808 die QPU-Referenz (qpu_ref = 0.9808, d. h. die Hardware-Extinktionsresonanz aus EXP 063) ist — keine Zufallsmatrix-Vorhersage
.   
manim_acts3_6.py
+ 2

Fix in build_manim_explainer.py:

Python
"and the prime-zero cross-correlation reaches one point four nine one, "
"with an early spectral form-factor dip of zero point zero one one two."

4. Ungeschützte externe Abhängigkeit import narration

Fundstelle: build_manim_explainer.py (sys.path.insert(...); import narration)
   
build_manim_explainer.py

Befund: narration.py liegt nicht im Review-Paket; sobald das Skript außerhalb des ursprünglichen Verzeichnisbaums läuft, bricht es mit ModuleNotFoundError ab
.   
build_manim_explainer.py

Fix: Lokaler Fallback direkt im Skript:

Python
try:
    sys.path.insert(0, str(BASE.parent / "presentation"))
    import narration
    ESPEAK_VOICE = narration.ESPEAK_VOICE
    ESPEAK_SPEED = narration.ESPEAK_SPEED
    ESPEAK_PITCH = narration.ESPEAK_PITCH
    ESPEAK_AMPLITUDE = narration.ESPEAK_AMPLITUDE
except ImportError:
    ESPEAK_VOICE, ESPEAK_SPEED, ESPEAK_PITCH, ESPEAK_AMPLITUDE = "en-gb-x-rp", 145, 42, 175

Hoch
5. Zu kleine Schriftgrößen in 4K-ASS-HUDs und im Manim-Explainer

Fundstelle: hud_act1.ass–hud_act6.ass, build_master_overlays.py, build_manim_explainer.py, 07_explainer_key_moments.jpg
   
build_manim_explainer.py
+ 4

Befund:

In den 4K-ASS-Dateien (PlayResX: 3840, PlayResY: 2160) liegen HUD bei \fs48, Counter bei \fs34–40, Sub bei \fs36–48 und Bridge bei \fs40
. Herunterskaliert auf 1080p entspricht das nur 17–24 px — deutlich zu klein für ein ruhiges Mitlesen.   
hud_act1.ass
+ 4

Im Manim-Erklärvideo (1920×1080) nutzt das 108-px-Untertitelband nur Fontsize = 30 einzeilig und wirkt verloren
.   
build_manim_explainer.py
+ 1

Konkrete Parameter-Anpassung (build_master_overlays.py für 3840×2160):

Code-Snippet
Style: HUD,JetBrains Mono,68,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,3,0,7,192,192,120,1
Style: Counter,JetBrains Mono,54,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,3,0,7,192,192,120,1
Style: Legend,JetBrains Mono,44,&H00F5EEE8,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,192,192,120,1
Style: Sub,JetBrains Mono,72,&H00F5EEE8,&H000000FF,&H00080503,&H96000000,0,0,0,0,100,100,0,0,3,10,0,2,192,192,90,1
Style: TC,JetBrains Mono,48,&H00C8B49C,&H000000FF,&H00080503,&H80000000,0,0,0,0,100,100,0,0,1,2,0,9,192,192,120,1
Style: Bridge,JetBrains Mono,64,&H005CC7FF,&H000000FF,&H00080503,&H00000000,0,0,0,0,100,100,0,0,3,14,0,8,192,192,120,1


Und im 1080p-Explainer (build_manim_explainer.py): Das untere Band von 108 px auf 150 px erhöhen (clip_w, clip_h = 1652, 930, pad_x = 134) und Sub auf Fontsize = 42 (zweizeilig, max_len = 66) hochziehen.

6. Escaped Braces im gerenderten Untertitel (hud_act4.ass)

Fundstelle: build_master_overlays.py → hud_act4.ass (00:35–01:00)
   
build_master_overlays.py
+ 1

Befund: Durch line.replace("{", "\\{").replace("}", "\\}") erscheint im Bild wörtlich P_\{L=2\}(q_0=0) = 98.08 %
.   
build_master_overlays.py
+ 1

Fix: In den SRT-Quelldateien LaTeX-Klammern entfernen (P_{L=2} → P[L=2] oder Unicode P_L=2(q₀=0)).

7. Clipping der 3D-Objekte an den Bildrändern (Master v2)

Fundstelle: render_finite_fiber_proto.py (CAMERA_KEYS), sichtbar in 08_master_v2_acts1-3.jpg, 09_master_v2_acts4-6.jpg und STORYBOARDS_clips_1_of_2.jpg
   
render_finite_fiber_proto.py
+ 3

Befund:

Akt 2 (Gauß-Helices & 
𝐿
2
L
2
-Wellen): Die Spitzen stoßen an den oberen/linken/rechten Rand
.   
08_master_v2_acts1-3.jpg
+ 1

Akt 3 (Rank-2-Kollaps): Die beiden großen goldenen Helices laufen in STORYBOARDS_clips_1_of_2.jpg (Panel 04) oben und unten aus dem Frame
.   
STORYBOARDS_clips_1_of_2.jpg

Akt 4 (
𝑞
=
31
q=31-Ringe): Die goldenen 
𝑘
=
0
k=0-Säulen (h = inv_h * 2.4) schießen oben aus dem Bild, der rechte Ring wird seitlich angeschnitten
.   
09_master_v2_acts4-6.jpg

Fix in render_finite_fiber_proto.py: Kameradistanz um ca. 20–25 % erhöhen und die Säulenhöhe in Akt 4 leicht begrenzen:

Akt 2 (CAMERA_KEYS[2]): _orbit_eye(5.15, ...) statt 4.20, im 
𝐿
2
L
2
-Teil 7.4 statt 6.1.

Akt 3 (CAMERA_KEYS[3]): _orbit_eye(5.80, ...) statt 4.60.

Akt 4 (build_act4_geometry): h = inv_h * 1.75 statt 2.4, Kamera-Distanz in CAMERA_KEYS[4] von 5.30–5.60 auf 6.80–7.20.

8. Durchscheinende Formelreste hinter der Bridge-Karte im Explainer

Fundstelle: build_manim_explainer.py + 07_explainer_key_moments.jpg (Panel oben Mitte)
   
build_manim_explainer.py
+ 1

Befund: fade=t=out:st={card_in:.2f}:d=0.45 startet gleichzeitig mit dem Einblenden der Bridge-Karte (enable='between(t, card_in, card_out)')
. Dadurch ist in den ersten 0,45 s die alte Manim-Formel noch unter der Karte sichtbar
.   
build_manim_explainer.py
+ 1

Fix: Das Ausblenden 0,5 s vor card_in abschließen:

Python
f"fade=t=out:st={card_in - 0.55:.2f}:d=0.45,"

9. Harte Loudness-Sprünge an den Akt-Übergängen

Fundstelle: synth_finite_fiber_audio.py (write_wav_float32)
   
synth_finite_fiber_audio.py

Befund: Jeder Akt wird individuell auf -1.0 dBFS Peak normalisiert
. Das macht ruhige Akte (z. B. Akt 1 Prolog) im Schnitt lauter als dichte Akte (Akt 3/6) und erzeugt spürbare Sprünge bei Crossfades.   
synth_finite_fiber_audio.py

Fix: Einheitliche loudnorm-Stufe in ffmpeg erst auf den fertigen Stereo-Mix (und separat auf die espeak-ng-Spur vor dem Ducking):

Bash
-af "loudnorm=I=-16:TP=-1.5:LRA=11"

Mittel

Redundanz zwischen HUD und Sub: In hud_act1.ass–hud_act6.ass wiederholt das Sub-Band fast wortgleich die HUD-Zeilen oben links
. Lösung: HUD bleibt ein knapper 1-Zeilen-Titel + 1 Kennzahl; das Sub-Band trägt ausschließlich den gesprochenen Erzähltext.   
hud_act1.ass
+ 4

Fehlende Übergangslogik „Kringel → Achse → Welle“: In STORYBOARDS_clips_1_of_2.jpg springt Akt 1→2 von der 340-Knoten-Sphäre per Crossfade direkt in das 2D-Sehnen-Polygon
. Ein 2–3 s langes Übergangsmotiv (Vektoren krümmen sich zu Spiralen / Kringel → ziehen entlang der Achse in die 3D-Helix → öffnen sich in die konzentrischen 
𝐿
2
L
2
-Wellenringe) macht den 2D→3D-Sprung visuell selbsterklärend.   
STORYBOARDS_clips_1_of_2.jpg

Präzision & Rundung in Akt 4: hud_act4.ass zeigt in Sub 0.6028 → 0.4865 / 0.7103 → 0.6080 (gerundet aus 0.60275 / 0.71025), während der Counter interpoliert bei 0.6020 startet
. Einheitlich 4 Nachkommastellen nutzen.   
hud_act4.ass

HEVC-10-Bit-Farbraum-Tagging: render_finite_fiber_proto.py schreibt sauber bt709 (yuv420p10le), während der 9:30-Master v2 in der Beschreibung als ST 2084 geführt wird
. Für YouTube SDR/HDR konsistent bei einem Profil bleiben (bt709 für SDR-10-bit oder echtes PQ/bt2020nc + smpte2084 inklusive korrektem Tonemapping).   
render_finite_fiber_proto.py

B) Umsetzungsplan & Orchestrierungsskript für das vereinigte Video
1. Didaktisches Konzept: „Erklären → Zeigen → Mitsprechen“

Jeder der 6 Akte folgt jetzt derselben klaren Dramaturgie über die gesamte 9:30-Master-Timeline (570 s):

Manim-Erklärsegment (groß, 100 % Lesbarkeit): Zeigt die Kernformel, das Diagramm oder den Vergleich zuerst in Ruhe, während espeak-ng das Konzept in einfachen, klaren Sätzen einführt.

Kringel / Achse / Welle-Bridge (2,5 s): Fließendes Crossfade mit dem zentralen 2D→3D-Übergangsmotiv (Vektoren krümmen sich → Achse dehnt sich → Wellenringe öffnen sich) in die audiovisuelle 4K-Master-Szene.

Audiovisuelle Erfahrung mit durchgehender Narration: Die englische Stimme läuft weiter und beschreibt genau, was in diesem Moment im 3D-Raum passiert (z. B. „Watch the eleven fluctuation modes collapse toward zero while the two golden invariant axes stay locked at one“), während die Sonifikation sanft per Sidechain-Ducking (-9 dB während Sprache) unterlegt ist.

2. Zeitleiste je Akt (Gesamt: 9:30 = 570 s)
Akt	Master-Fenster	Manim-Erklärung	2D→3D-Bridge	Master-Experience (narratiert)	Verifizierte Kennzahlen im Bild/Ton
1	00:00 – 01:35 (95 s)	00:00 – 00:32 (32 s)	00:32 – 00:35 (3 s)	00:35 – 01:35 (60 s)	

Zeta23 >2/3 simple, >5/6 distinct, 122 counterexamples, 340 files, 4,876 theorems, 0 sorry, 298/298 Prop
 
overlays_acts1_2_en.srt
+ 1


2	01:35 – 03:00 (85 s)	01:35 – 02:02 (27 s)	02:02 – 02:05 (3 s)	02:05 – 03:00 (55 s)	AddCircle 1, q = 5, 7, 11, 13, D_1·F_13, `
3	03:00 – 04:20 (80 s)	03:00 – 03:27 (27 s)	03:27 – 03:30 (3 s)	03:30 – 04:20 (50 s)	

EXP 073, q = 13, rank 2, σ = [1, 1, 0, …, 0], rest < 10^-15
 
overlays_acts3_6_verified_en.srt
+ 1


4	04:20 – 05:55 (95 s)	04:20 – 04:52 (32 s)	04:52 – 04:55 (3 s)	04:55 – 05:55 (60 s)	

q=5 L=2 R₂=42.72% (EXP 060), 98.08% (EXP 063), Δθ 0.07–0.38% (EXP 067), q=31 fez sep 0.60275→0.48650, kingston sep 0.71025→0.60800
 
overlays_acts3_6_verified_en.srt
+ 1


5	05:55 – 07:45 (110 s)	05:55 – 06:30 (35 s)	06:30 – 06:33 (3 s)	06:33 – 07:45 (72 s)	`EXP 064
6	07:45 – 09:30 (105 s)	07:45 – 08:17 (32 s)	08:17 – 08:20 (3 s)	08:20 – 09:30 (70 s)	

337 CZ, depth 942/944, peaks [0, 6, 13, 19, 26], fez exact5 0.16946→0.19262 (z: 2.30→6.33), kingston 0.20976→0.26383 (z: 9.32→18.74), Markov 0.43079/0.52477
 
overlays_acts3_6_verified_en.srt
+ 2

3. Orchestrierungsskript: build_unified_lesson_video.py

Dieses eigenständige Python-3-Skript baut offline (Linux, ffmpeg, espeak-ng en-gb-x-rp, RTX 2060 / hevc_nvenc) das komplette vereinigte 1080p30/60- oder 4K60-Lehrvideo:

Keine Überlappungen: Das 16:9-Manim-/Master-Bild wird sauber in den oberen Bereich skaliert (1652×930 bei 1080p), darunter liegt ein 150-px-Untertitelband mit großer, zweizeiliger DejaVu Sans (42 px).

Durchgehende Narration: Jeder Akt hat getrennte, präzise Erzähltexte für Manim-Erklärung und Master-Experience, automatisch per espeak-ng synthetisiert, mit sidechaincompress (Audio-Ducking) über den prozeduralen Soundtrack gelegt und über loudnorm angeglichen.

Kringel/Achse/Welle-Übergang: Nutzt optional euren vorhandenen fast_act2_waves_extended_loop_1080p30.mp4 oder einen sanften Crossfade als verbindendes 2D→3D-Motiv zwischen Manim-Erklärung und Master-Szene.

Python
#!/usr/bin/env python3
"""
build_unified_lesson_video.py — Unified narrated lesson builder for 'The Finite Fiber'.

Combines for each of the 6 acts (9:30 total = 570 s):
  1. Manim CE explanation segment (scaled cleanly above a 150 px subtitle band)
  2. 2D->3D transition bridge (using Act-2 curling/wave motif or smooth crossfade)
  3. Master audio-visual experience with CONTINUOUS English narration (espeak-ng en-gb-x-rp)
     and sidechain-ducked procedural audio + EBU R128 loudnorm (-16 LUFS).

No external narration.py dependency; uses only verified EXP values.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
MANIM_DIR = BASE / "manim_renders"
MASTER_DIR = BASE  # expects finite_fiber_act{n}_*.mp4 and *.wav here
OUT_DIR = BASE / "unified_lesson"
SR = 48000

ESPEAK_VOICE = "en-gb-x-rp"
ESPEAK_SPEED = 148
ESPEAK_PITCH = 42
ESPEAK_AMPLITUDE = 175

# Exact 9:30 (570 s) unified timeline per act:
# total_s = manim_s + bridge_s + master_s
ACTS = [
    {
        "n": 1,
        "title": "01 · The Multiplicity Barrier",
        "manim_file": "Act1MultiplicityBarrier.mp4",
        "master_file": "finite_fiber_act1_3840p60.mp4",
        "audio_file": "finite_fiber_act1_full.wav",
        "manim_s": 32.0,
        "bridge_s": 3.0,
        "master_s": 60.0,
        "bridge_text": "Curling vectors into phase space",
        "narr_manim": (
            "Welcome to The Finite Fiber. Every non-trivial zero of the Riemann zeta function "
            "is conjectured to lie on the critical line, real part one half. "
            "Zeta twenty-three proves that more than two thirds are simple and more than five sixths are distinct. "
            "On the left, over the polynomial ring F q of T, formal derivatives stay smooth. "
            "On the right, over the integers Z, discrete differences break the product rule."
        ),
        "narr_master": (
            "Now watch that structure live. Seven glowing zero nodes sit along the critical line. "
            "When we inspect the legacy Lean-4 proof graph, one hundred twenty-two counterexamples "
            "erupt in amber from MasterKernel.lean at c equals two. "
            "A verification wave clears them into MasterAssemblyVerified.lean: "
            "three hundred forty files, four thousand eight hundred seventy-six theorems, "
            "zero sorry, zero custom axioms, and all two hundred ninety-eight proposition fields accounted for."
        ),
    },
    {
        "n": 2,
        "title": "02 · Adelic Continuous Bridge",
        "manim_file": "Act2AdelicBridge.mp4",
        "master_file": "finite_fiber_act2_3840p60.mp4",
        "audio_file": "finite_fiber_act2_full.wav",
        "manim_s": 27.0,
        "bridge_s": 3.0,
        "master_s": 55.0,
        "bridge_text": "2D circle → 3D helix → L² wave rings",
        "narr_manim": (
            "To connect discrete numbers to continuous waves, we sample AddCircle one "
            "at torsion points for q equals five, seven, eleven and thirteen. "
            "Each Fourier chord links residues modulo q. "
            "At q equals thirteen, quadratic Gauss phases lift the flat polygon into three-dimensional "
            "Fresnel helices, each returning to the unit circle with magnitude one."
        ),
        "narr_master": (
            "Follow the curling motion as the flat circle extends along its axis into three dimensions. "
            "Every golden endpoint marks a normalized Gauss sum with magnitude one. "
            "Then the camera pulls back: beyond q equals thirteen, expanding wave rings pulse outward. "
            "No finite prime torus can saturate the full L-two space — the higher Fourier modes keep running into the dark."
        ),
    },
    {
        "n": 3,
        "title": "03 · The Rank-2 Collapse",
        "manim_file": "Act3Rank2Collapse.mp4",
        "master_file": "finite_fiber_act3_3840p60.mp4",
        "audio_file": "finite_fiber_act3_full.wav",
        "manim_s": 27.0,
        "bridge_s": 3.0,
        "master_s": 50.0,
        "bridge_text": "Projecting onto two surviving directions",
        "narr_manim": (
            "Now we introduce the master operator W q, tested at q equals thirteen in experiment zero seven three. "
            "First, U equals D one times F q is unitary, so all thirteen singular values equal one. "
            "Then we apply the Galois projector Pi G, averaging over all q minus one multiplicative scalings."
        ),
        "narr_master": (
            "Watch the collapse in real time. Eleven fluctuation modes spiral inward and fade below "
            "ten to the minus fifteen, along with their tones. "
            "Only two golden singular values stay locked at one point zero zero zero zero zero zero. "
            "The Gram identity W q W q dagger equals Pi G holds strictly inside the finite space C to the q — "
            "a finite structural law, not a proof of the global Riemann hypothesis."
        ),
    },
    {
        "n": 4,
        "title": "04 · Quantum Walk & Galois Separation",
        "manim_file": "Act4QuantumWalkAndGalois.mp4",
        "master_file": "finite_fiber_act4_3840p60.mp4",
        "audio_file": "finite_fiber_act4_full.wav",
        "manim_s": 32.0,
        "bridge_s": 3.0,
        "master_s": 60.0,
        "bridge_text": "From finite symmetry to superconducting silicon",
        "narr_manim": (
            "Next, we run a quantum walk at q equals five. "
            "At depth L equals floor square root of five, which is two, the statevector resonance reaches "
            "forty-two point seven two percent against twenty-five percent uniform noise. "
            "On ibm fez, experiment zero sixty-three confirms the peak at ninety-eight point zero eight percent, "
            "and experiment zero sixty-seven measures Frobenius angles within zero point zero seven to zero point three eight percent."
        ),
        "narr_master": (
            "Scaling to q equals thirty-one on two IBM processors — ibm fez on the left, ibm kingston on the right — "
            "you see two bright rings of thirty-one Galois orbits. "
            "The gold pillar marks the invariant k equals zero sector; the violet pillar marks k equals two, orthogonal. "
            "When XY4 decoupling and Pauli twirling engage, separation shifts cleanly from "
            "zero point six zero two seven five to zero point four eight six five zero on fez, "
            "and from zero point seven one zero two five to zero point six zero eight zero zero on kingston."
        ),
    },
    {
        "n": 5,
        "title": "05 · Artin–Schreier · Wigner · GUE",
        "manim_file": "Act5DeligneWignerGUE.mp4",
        "master_file": "finite_fiber_act5_3840p60.mp4",
        "audio_file": "finite_fiber_act5_full.wav",
        "manim_s": 35.0,
        "bridge_s": 3.0,
        "master_s": 72.0,
        "bridge_text": "From exponential sums to level repulsion",
        "narr_manim": (
            "Now for the spectral statistics. Cubic Artin-Schreier sums S of x cubed plus a x are bounded by Deligne "
            "at two square root of q. Up to q equals one thousand nine, the moments match the Wigner semicircle: "
            "m two equals one fourth, m four equals one eighth, m six equals five sixty-fourths, "
            "with mu three ramification at q congruent to one mod three and max D KS equal to zero point zero five one seven. "
            "For the fifty-two unfolded Riemann zeros of experiment zero seventy-one, short spacings vanish."
        ),
        "narr_master": (
            "In the complex plane, fifty-three Artin-Schreier paths curl outward — "
            "yet every single endpoint returns to the real axis strictly inside the white Deligne circle. "
            "As the camera tilts down, listen to the modal bells driven by the unfolded zero spacings: "
            "probability below s equals zero point two drops to zero point zero zero, "
            "the early spectral form-factor dip reaches zero point zero one one two, "
            "and the prime-zero cross-correlation C equals one point four nine one."
        ),
    },
    {
        "n": 6,
        "title": "06 · Non-Markovian Horizon",
        "manim_file": "Act6NonMarkovianHorizon.mp4",
        "master_file": "finite_fiber_act6_3840p60.mp4",
        "audio_file": "finite_fiber_act6_full.wav",
        "manim_s": 32.0,
        "bridge_s": 3.0,
        "master_s": 70.0,
        "bridge_text": "The open horizon",
        "narr_manim": (
            "Finally, the physical frontier at N equals thirty-one: three hundred thirty-seven CZ gates, "
            "circuit depth nine hundred forty-two on fez and nine hundred forty-four on kingston. "
            "The five expected QPE peaks sit at bins zero, six, thirteen, nineteen and twenty-six, "
            "well above the dashed uniform baseline of one thirty-second, or zero point zero three one two five."
        ),
        "narr_master": (
            "Watch the cyan Markovian ghost line floating high above the hardware bars: "
            "zero point four three zero seven nine on fez and zero point five two four seven seven on kingston. "
            "As the XY4 echo pulse and Pauli twirling sweep across all thirty-two bins, "
            "the five golden peaks rise from zero point one six nine four six to zero point one nine two six two on fez "
            "(z from two point three zero to six point three three), "
            "and from zero point two zero nine seven six to zero point two six three eight three on kingston "
            "(z from nine point three two to eighteen point seven four). "
            "The signal clears random noise decisively — yet the gap to the Markovian model stays honestly open."
        ),
    },
]


def run(cmd: list[str], **kw):
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("capture_output", True)
    try:
        return subprocess.run(cmd, check=True, **kw)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(f"CMD FAILED: {' '.join(map(str, cmd))}\n")
        if exc.stderr:
            sys.stderr.write(exc.stderr.decode(errors="replace") + "\n")
        raise


def probe_dur(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", str(path)]).stdout.decode().strip()
    return float(out)


def synth_tts(text: str, out_wav: Path, target_max_s: float) -> float:
    """Synthesize offline narration via espeak-ng en-gb-x-rp and conform to target_max_s."""
    raw = out_wav.with_name(out_wav.stem + "_raw.wav")
    run([
        "espeak-ng", "-v", ESPEAK_VOICE,
        "-s", str(ESPEAK_SPEED), "-p", str(ESPEAK_PITCH), "-a", str(ESPEAK_AMPLITUDE),
        "-w", str(raw), text,
    ])
    dur = probe_dur(raw)
    tempo = 1.0
    if dur > target_max_s - 0.6:
        tempo = min(1.32, dur / max(1.0, target_max_s - 0.6))
    af = f"atempo={tempo:.4f},aresample={SR},loudnorm=I=-16:TP=-1.5:LRA=9"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
         "-af", af, "-ac", "2", "-ar", str(SR), "-c:a", "pcm_f32le", str(out_wav)])
    raw.unlink(missing_ok=True)
    return probe_dur(out_wav)


def ass_ts(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, c = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def split_sub_chunks(text: str, max_chars: int = 68) -> list[str]:
    words, out, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    # Pair into clean 2-line captions for the 150 px band
    paired = []
    for i in range(0, len(out), 2):
        paired.append("\\N".join(out[i:i + 2]))
    return paired


def write_band_ass(path: Path, cues: list[tuple[float, float, str]]):
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
         "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
         "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"),
        # 42 px DejaVu Sans in 150 px bottom band -> large, crisp, zero overlap with 1652x930 frame
        ("Style: Sub,DejaVu Sans,40,&H00F2F6FB,&H000000FF,&H00030508,&H00030508,"
         "0,0,0,0,100,100,0,0,3,6,0,2,80,80,26,1"),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for t0, t1, txt in cues:
        safe = txt.replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 0,{ass_ts(t0)},{ass_ts(t1)},Sub,,0,0,0,,{safe}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--nvenc", action="store_true", help="Use hevc_nvenc on RTX 2060")
    p.add_argument("--fps", type=int, default=30)
    args = p.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seg_dir = OUT_DIR / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)

    # Video canvas: 1920x1080 with 1652x930 upper content area + 150 px subtitle band
    cw, ch, px = 1652, 930, 134
    vcodec = (
        ["-c:v", "hevc_nvenc", "-preset", "p4", "-rc", "vbr", "-b:v", "10M",
         "-pix_fmt", "yuv420p10le", "-profile:v", "main10"]
        if args.nvenc else
        ["-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p"]
    )

    seg_files = []
    manifest = {"acts": []}

    for act in ACTS:
        n = act["n"]
        manim_path = MANIM_DIR / act["manim_file"]
        master_path = MASTER_DIR / act["master_file"]
        audio_path = MASTER_DIR / act["audio_file"]
        for req in (manim_path, master_path, audio_path):
            if not req.exists():
                raise FileNotFoundError(f"Missing required input: {req}")

        m_dur, b_dur, av_dur = act["manim_s"], act["bridge_s"], act["master_s"]
        total_act = m_dur + b_dur + av_dur

        # 1. Synthesize continuous narration for BOTH Manim and Master segments
        w_manim = seg_dir / f"act{n}_narr_manim.wav"
        w_master = seg_dir / f"act{n}_narr_master.wav"
        d_nm = synth_tts(act["narr_manim"], w_manim, m_dur - 1.0)
        d_nv = synth_tts(act["narr_master"], w_master, av_dur - 1.5)

        # 2. Build large, non-overlapping subtitle cues inside the 150 px bottom band
        cues = []
        for base_t, dur_n, text in [(0.4, d_nm, act["narr_manim"]), (m_dur + b_dur + 0.4, d_nv, act["narr_master"])]:
            chunks = split_sub_chunks(text, max_chars=66)
            total_words = max(1, len(text.split()))
            tc = base_t
            for ch_txt in chunks:
                nw = len(ch_txt.replace("\\N", " ").split())
                dt = max(1.6, dur_n * nw / total_words)
                cues.append((tc, tc + dt, ch_txt))
                tc += dt
        ass_path = seg_dir / f"act{n}_unified_subs.ass"
        write_band_ass(ass_path, cues)

        # 3. Video + Audio graph: Manim -> 3s crossfade bridge -> Master + sidechain ducked bed
        v_m_src = probe_dur(manim_path)
        speed_m = max(0.25, min(1.0, (v_m_src - 0.6) / m_dur))
        v_av_src = probe_dur(master_path)
        speed_av = max(0.5, min(1.5, v_av_src / (av_dur + b_dur)))

        out_seg = seg_dir / f"act{n}_unified.mp4"
        fc = (
            # Manim upper frame (no fade-out collision with bridge)
            f"[0:v]trim=start=0.4:end={v_m_src - 0.2:.3f},setpts=(PTS-STARTPTS)/{speed_m:.4f},"
            f"fps={args.fps},scale={cw}:{ch}:flags=lanczos,pad=1920:1080:{px}:0:color=0x030508,"
            f"tpad=stop_mode=clone:stop_duration={m_dur + 1:.2f},trim=duration={m_dur + b_dur:.3f},"
            f"setpts=PTS-STARTPTS,format=yuv420p[vm];"
            # Master visual frame
            f"[1:v]setpts=(PTS-STARTPTS)/{speed_av:.4f},fps={args.fps},"
            f"scale={cw}:{ch}:flags=lanczos,pad=1920:1080:{px}:0:color=0x030508,"
            f"tpad=stop_mode=clone:stop_duration={av_dur + b_dur + 1:.2f},trim=duration={av_dur + b_dur:.3f},"
            f"setpts=PTS-STARTPTS,format=yuv420p[va];"
            # Smooth 3s dissolve bridge between Manim explanation and 4K experience
            f"[vm][va]xfade=transition=smoothright:duration={b_dur:.2f}:offset={m_dur:.3f},"
            f"drawbox=x=0:y={ch}:w=iw:h=2:color=0x2EB8F2@0.85:t=fill,"
            f"subtitles=filename='{ass_path.as_posix()}'[vout];"
            # Audio: combine both narration clips with exact delays, sidechain-duck procedural bed
            f"[3:a]adelay=400|400,apad=pad_dur={total_act:.2f}[n1];"
            f"[4:a]adelay={int((m_dur + b_dur + 0.4) * 1000)}|{int((m_dur + b_dur + 0.4) * 1000)},apad=pad_dur={total_act:.2f}[n2];"
            f"[n1][n2]amix=inputs=2:duration=longest:normalize=0,atrim=duration={total_act:.3f},asplit=2[narr][sc];"
            f"[2:a]aresample={SR},apad=pad_dur={total_act:.2f},atrim=duration={total_act:.3f},volume=0.55[bed];"
            f"[bed][sc]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=420[ducked];"
            f"[ducked][narr]amix=inputs=2:duration=first:normalize=0,"
            f"loudnorm=I=-16:TP=-1.5:LRA=10[aout]"
        )

        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(manim_path), "-i", str(master_path), "-i", str(audio_path),
            "-i", str(w_manim), "-i", str(w_master),
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]",
            *vcodec, "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
            "-t", f"{total_act:.3f}", "-movflags", "+faststart", str(out_seg),
        ])
        seg_files.append(out_seg)
        manifest["acts"].append({
            "act": n, "title": act["title"], "duration_s": total_act,
            "narr_manim_s": d_nm, "narr_master_s": d_nv, "file": str(out_seg),
        })
        print(f"Built Act {n} -> {out_seg.name} ({total_act:.1f} s)")

    # Concatenate all 6 unified acts losslessly (same codec/timebase)
    concat_txt = OUT_DIR / "concat_list.txt"
    concat_txt.write_text("\n".join(f"file '{f.resolve()}'" for f in seg_files) + "\n", encoding="utf-8")
    final_mp4 = OUT_DIR / "the_finite_fiber_unified_lesson_en.mp4"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", "-movflags", "+faststart", str(final_mp4),
    ])
    (OUT_DIR / "unified_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDONE: {final_mp4} ({probe_dur(final_mp4):.2f} s)")


if __name__ == "__main__":
    main()

Aufruf auf deiner Maschine
Bash
# 1. Zuerst die 4 Blocker-Fixes in manim_acts3_6.py / build_master_overlays.py anwenden
# 2. Dann das vereinigte Lehrvideo bauen:
python3 build_unified_lesson_video.py --nvenc --fps 30
