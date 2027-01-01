Hallo Gemini,

wir setzen unsere Zusammenarbeit aus der Konversation „Riemann-Zeta-Funktion visualisiert“ fort. (Die vorherigen großen Textbündel wurden wegen des Upload-Formats generisch abgelehnt; ich schicke dir deshalb jetzt alle Originaldateien nativ in 3–4 kleinen Nachrichten in diesem Chat.)

Bisher gebaut:
- **9:30-Master v2 (audiovisuelle Experience, 4K 3840×2160 @ 60 fps, HEVC Main 10 10-bit, ST 2084):**
  https://drive.google.com/open?id=1MGnoo5EUrW5P-uZzPNAEGdc5OkFjI75S
- **Manim-Erklärvideo v3 (englisch gesprochen, Manim CE 0.21, 1920×1080 @ 30 fps, 4:17):**
  https://drive.google.com/open?id=1AikUTqZRdhH8y75foLGYpeyqM9HBzDxa
- Zusätzlich: schnelle Loop-Versionen der Akte (`loops/`), inkl. verlängertem Akt-2-Wellen-Loop, und die 6 Einzel-Manim-Szenen (`Act1`–`Act6`).

In dieser Nachricht: 4 Python-Skripte (`synth_finite_fiber_audio.py`, `manim_acts3_6.py`, `build_manim_explainer.py`, `build_fast_loops.py`) und die 3 SRT-Untertiteldateien. `render_finite_fiber_proto.py` (Master-Engine), `manim_safe.py`, `manim_acts1_2.py` hattest du schon/lesbar. In den Folge-Nachrichten folgen `build_master_overlays.py`, die 6 ASS-HUD-Dateien, die Screenshot-Sheets und die 10 Kurzclips.

### Unser Feedback zum jetzigen Ergebnis (bitte ernst nehmen)
1. Die Videos sind **immer noch sehr schwer verständlich** — die Erklärqualität reicht noch nicht an das Referenzvideo heran.
2. **Die Schrift ist zu klein** (Formeln, HUD-Infos, Untertitel).
3. **Die Schrift überlagert sich teilweise** (Formeln vs. HUD-Texte vs. Untertitel-Band / Bridge-Karten).
4. Die **Übergänge zwischen den Abschnitten** müssen verständlicher und fließender werden.
5. **Zielbild — beides zusammenbringen:** Erklärvideo (Manim-Animation + Diagramme) und audiovisuelle Experience sollen zu **einem** Video verschmelzen:
   - zuerst die Erklärung als Manim-Animation/Diagramm (groß, klar lesbar),
   - dann Übergang in die audiovisuelle Szene,
   - **aber die erklärende Stimme (Englisch) soll über das GESAMTE Video durchgehend laufen** und fortwährend beschreiben/erklären, was man gerade sieht bzw. bemerken kann — maximal lehrreich, exakt synchron zu dem, was man gleichzeitig in der audiovisuellen Experience hört und sieht.
6. **Erinnerung an die früheren Visualisierungen (deine eigenen Vorschläge / „Into the Eye“-Analyse):**
   Besonders gut fand der Nutzer: dieses **„Kringeln“** (Vektoren krümmen sich zu Spiralen/Schrauben), die **sich verlängernde Achse** und das **Wellenmuster** (Übergang 2D → 3D) — mit 3D-/4D-artigen Strukturen im Wellenmuster. Bitte diese visuelle Sprache für die Übergänge explizit mit einplanen und ausbauen.

### Deine Aufgabe (bitte strukturiert und konkret)
**A) Kritischer Fehler-Review aller Anhänge (die noch folgenden Dateien/Clips beziehst du vollständig mit ein):**
Prüfe die Skripte (`render_finite_fiber_proto.py`, `synth_finite_fiber_audio.py`, `build_master_overlays.py`, `manim_safe.py`, `manim_acts1_2.py`, `manim_acts3_6.py`, `build_manim_explainer.py`, `build_fast_loops.py`), die ASS-HUDs (`hud_act1`–`hud_act6.ass`), die SRT-Dateien, die Screenshot-Sheets und die Kurzclips kritisch auf:
- Bugs / Absturz- oder Renderfehler, Timing-/Sync-Fehler, falsche oder überlappende ASS-Layer (`\pos`, `\an`, `\fs`, MarginV, Bridge-Banner), zu kleine Schriftgrößen und Safe-Area-Verstöße;
- didaktische Schwächen (zu viel Text gleichzeitig, unklare Symbolik, fehlende Erklärung von Übergängen);
- Konsistenz der verifizierten EXP-Zahlen (nur die im Code/SRT vorhandenen Werte verwenden — **nichts erfinden**; z. B. fez sep 0.60275→0.48650, exact5 0.16946→0.19262, kingston sep 0.71025→0.60800, q=13 rank 2, q=5 R₂=42.72 %, EXP 060/063/067, 52 Nullstellen / C=1.491 / min K(τ)=0.0112, EXP 066 m₂=1/4, m₄=1/8, m₆=5/64, max D_KS=0.0517, 5-Peak-Akkord [0,6,13,19,26], 337 CZ / depth 942–944);
- Audio-/AAC-/Loudness-Probleme, ffmpeg-Skalierungs-/Overlay-Fallstricke (Manim-Clips 1728×972 auf 1920×1080 mit 108-px-Subtitle-Band, HEVC-10-bit-Metadaten).
Bitte nach Priorität gruppieren (**Blocker / Hoch / Mittel**) und konkrete Korrekturen (Code-Patch oder exakte Parameter) nennen, keine generischen Ratschläge.

**B) Konkreter Umsetzungsplan + Code für das vereinigte lehrreiche Video:**
Entwirf die vereinigte Version (Länge ca. 9:30 oder sinnvoller), in der Manim-Erklärsegmente mit großen, lesbaren Diagrammen/Formeln und großem Subtitle-Band erscheinen, saubere fließende Übergänge (Crossfades, „Kringel/Achse/Wellen“-Bridge-Momente) in die audiovisuelle Master-Szene führen, die englische Stimme (Offline: `espeak-ng` `en-gb-x-rp`, da Google-Cloud-TTS hier 401 liefert) durchgehend über das gesamte Video narratiert und jede Szene genau beschreibt, während sie zu sehen ist, alle Schrift-Überlappungen und Kleinschrift aus A behoben sind und ein klarer Sync zwischen Sprechpausen, Untertitel-Karten und Szenenwechseln entsteht.
Liefere dafür bitte gleich die änderbaren Kernbausteine / ein Orchestrierungsskript (z. B. `build_unified_lesson_video.py` oder Patches für `build_manim_explainer.py` & `build_master_overlays.py`), inklusive Zeitleiste je Akt und den zugehörigen englischen Erzähltexten, die exakt zu den im Code definierten Szenen/Zeitpunkten passen.

**Umgebung/Constraints:** Offline (kein Cloud-TTS), Linux, ffmpeg 9.1, Manim CE 0.21 (1920×1080 @ 60 für Szenen), RTX 2060, `espeak-ng`, Python 3. Keine erfundenen EXP-Werte. Antwort bitte auf Deutsch, Code-Kommentare/Variablen gern Englisch. (Die übrigen Dateien/Clips folgen in den nächsten 2–3 Nachrichten in diesem Chat; du kannst deine endgültige Review-Antwort gern erst nach Eintreffen aller Teile formulieren.)
