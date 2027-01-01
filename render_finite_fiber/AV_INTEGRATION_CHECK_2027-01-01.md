# The Finite Fiber: integrierter Pipeline-Check

Basis: `1e02cfb3ffd4bb6e47ed559da3d9d8dfd9a04492`. Die sechs Akte, musikalisch-sonifikatorische Ästhetik, vorhandenen Farben, Klangzuordnung, Stereo-Panorama Fez/Kingston und die Nutzerexperimente bleiben erhalten. Keine neue Musikdatei, kein Commit/Push, keine neuen Copyright-Vermerke. Das ABC/Witt-Arbeitspaket ist unabhängig.

## Ergänzungen über die beiden Teilreviews hinaus

- `exp089_counts.py` liest dieselben kanonischen Rohzählungen für Audio, GPU und Manim. Backendkennung, sämtliche notwendigen Histogramme, Bin-Index, ganzzahlige nichtnegative Counts und Quellen-SHA256 werden geprüft. Bei fehlenden/inkonsistenten Rohdaten kein stiller Ersatz als reale QPU-Daten; eine explizit als illustrativ gekennzeichnete **Modell**verteilung ist weiterhin erlaubt. Das Roh-Modellaggregat (.4195/.50225) wird für die Rohbalken und Sonifikation verwendet, das RO-korrigierte Modellaggregat (.43079/.52477) ausschließlich als entsprechend eingeordneter Vergleich.
- Deutsche und englische redaktionelle Master-Captions korrigiert (RH ist Vermutung, 298 gebuchte Annahmen, Kingston-Separation, 5/32 statt 1/32 für fünf Bins, beobachtete endliche Stichprobe statt Nullwahrscheinlichkeit). Master-HUD, HUD-only-Overlays und statische SRT-Ausgaben aus diesen Quellen neu erzeugt. Die bereits veröffentlichten TTS-/Video-Manifeste bleiben historische Aufzeichnungen; keine erfundenen neuen TTS-Dauern.
- Act 4: Seitenmaßstab trennt Statevector (0–35 s), die separate EXP063-Messung (35–60 s) und das Dual-QPU-Galois-Experiment (ab 60 s); stabile Rank-2-Skala zeigt kleine Werte statt sie fälschlich als <10^-15 zu etikettieren.
- Manim lädt EXP071 jetzt aus dem tatsächlichen Repo-Pfad und weist ungültige Daten ab; 52 Nullstellen liefern 51 Abstände. Kein synthetisches Ersatzhistogramm als "EXP 071" beschriftet.

## Reproduzierbarkeit

Die Tests sind offline, starten keine QPU-Jobs und erzeugen keine Musik. Die bestehenden Tonfrequenzen, Hüllkurven und Stereo-Zuordnung bleiben unverändert. Der synthetische Rauschträger wird vom gemessenen Histogramm moduliert, ist kein Mikrofonmitschnitt.

```bash
python -m pytest -q -rs tests/test_finite_fiber_audio_narration.py tests/test_finite_fiber_visual_pipeline.py
python render_finite_fiber/build_master_overlays.py
python render_finite_fiber/build_unified_lesson_video.py --script-review render_finite_fiber/revised_narration.md
python render_finite_fiber/render_finite_fiber_proto.py --act 6 --size 640x360 --fps 3 --duration 1 --out /tmp/finite-fiber-qa.mp4 --ass render_finite_fiber/hud_act6.ass
ffprobe -v error -show_entries stream=codec_name,pix_fmt,width,height,nb_frames -of json /tmp/finite-fiber-qa.mp4
```

15 integrierte Regressionstests bestanden (mit NumPy, FFmpeg und ModernGL 5.13). Python-Module kompiliert, `git diff --check` bestanden. Redaktionelle Quellen unverändert durch Generator, generierte statische HUD/SRT aktualisiert. Sechs 640×360/3fps/1s-Previews wurden in der visuellen Teilprüfung tatsächlich per Software-EGL/libx265 codiert; zusätzlich nach Integration mit gemeinsamer Datenquelle und regeneriertem ASS Act 6 erneut geprüft. Resultat: HEVC Main10 yuv420p10le, 3 Frames und beide Quellen-SHA256 im Manifest. Der Loop-Test mit Stille als Signal ergab Audio und Video jeweils genau 2.600 s (vorher 1.368 s Audio). Das ist kein Hörtest der bestehenden Musik und kein fertiger Film.

Die vorhandenen Manim- und Master-Video-/Audiodateien sind absichtlich nicht in Git enthalten. Full Manim, 4K-NVENC, erneute Sprachsynthese mit tatsächlich gemessenen Dauern und abschließende Hör-/Bildabnahme müssen auf Julians Medienrechner erfolgen. Weitere QPU-Zeit ist nicht nötig. Der genaue Gesamt-CI-Testzähler muss mit vollständigen gepinnten Abhängigkeiten geprüft werden.

Lesbare Narration: `revised_narration.md`; Detailanalysen: `AV_REVIEW_2027-01-01.md` und `VISUAL_PIPELINE_REVIEW.md`. Die Teilberichte beschreiben deren Zwischenstände; die integrierte Version in diesem Dokument hat bei Abweichungen Vorrang.
