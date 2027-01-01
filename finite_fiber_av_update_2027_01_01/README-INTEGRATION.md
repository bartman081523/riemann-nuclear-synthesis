# The Finite Fiber – audiovisuelle Experience / Pipeline-Revision

Basis: `1e02cfb3ffd4bb6e47ed559da3d9d8dfd9a04492`. Eigenständiges zweites Paket. Der ABC/Witt-Forschungspatch ist hierfür nicht erforderlich; beide Patches lassen sich kombinieren. Keine Remote-Aktion.

## Anwenden

ZIP in einen separaten Ordner entpacken; aus dem Haupt-Repo:

```bash
git status --short
git apply --check /pfad/zum/ZIP/finite-fiber-av.patch
git apply /pfad/zum/ZIP/finite-fiber-av.patch
```

Danach **genau einen** Collection-Count-Patch passend zur integrierten Basis wählen (keiner überschreibt den gesamten `claims.py`):
- Ohne ABC/Witt: `git apply --check /pfad/zum/ZIP/av-test-count-standalone.patch` und dann `git apply /pfad/zum/ZIP/av-test-count-standalone.patch` (2286 + 15 → 2301).
- Mit ABC/Witt Revision 2: entsprechender `av-test-count-after-abc.patch` (2292 + 15 → 2307). Beide Varianten wurden auf sauberem bzw. ABC-integriertem Checkout angewendet und getestet.

Die Zahlen sind erwartete Collection-Werte aus der gepinnten Basis plus den tatsächlich gesammelten neuen Tests. Sie werden vom vorhandenen unveränderten Full-CI-Fidelity-Gate geprüft. Wenn inzwischen weitere Tests hinzugekommen sind, keine Count-Patches blind anwenden; den tatsächlichen Gesamtwert mit `python -m pytest tests/ --collect-only -q` neu bestimmen. Kein Gate abschwächen.

Die Repo-Pfadkopien im ZIP sind zur Prüfung. Nicht zusätzlich über den Patch extrahieren.

## Abnahme auf Medienrechner

Details: `render_finite_fiber/AV_INTEGRATION_CHECK_2027-01-01.md`.

- 15 lokale AV-Regressionen grün; 21/21 gemeinsam mit dem ABC/Witt-Modul.
- Sechs kurze Animationen und integrierter Act 6 mit HUD als HEVC-Main10 tatsächlich codiert; kein vollständiger Film, kein vollständiger Manim- oder 4K-NVENC-Test.
- Soundästhetik, vorhandene Frequenzen und Stereo-Panorama beibehalten, gemeinsame Rohdaten für Audio/Video, klar gekennzeichnete simulierte Rausch-/Modellanteile.
- Die statischen Master-HUDs und redaktionellen Captions sind regeneriert. Für aktuelle TTS-SRTs und MP4s die lokalen Quellen und die echte TTS-Laufzeit erneut verwenden. Historische Manifeste und Medien keinesfalls als frisch gerendert ausgeben. Keine neue Musikdatei enthalten.
