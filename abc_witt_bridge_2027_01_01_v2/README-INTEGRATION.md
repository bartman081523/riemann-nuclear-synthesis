# Riemann ABC/Witt – Revision 2 – Integration für 1e02cfb

**Basis:** `1e02cfb3ffd4bb6e47ed559da3d9d8dfd9a04492` (aktueller Push am 2027-01-01). Dieses Paket ist ein lokaler Änderungsvorschlag, kein Commit und keine Veröffentlichung. Es enthält keine audiovisuelle Änderung; diese folgt separat.

## Integration (bevorzugt: Git-Patch)

Das ZIP in einen separaten Ordner entpacken. Die folgenden Befehle **aus dem Haupt-Repository**, nicht aus dem entpackten Unterordner, ausführen. Beispiel:

```bash
git rev-parse HEAD
git status --short
git apply --check /pfad/zum/entpackten/abc-witt-integration.patch
git apply /pfad/zum/entpackten/abc-witt-integration.patch
python -m unittest tests.test_abc_witt_bridge -v
python -m pytest -q -rs tests/test_abc_witt_bridge.py tests/test_gtw_transfer_discipline_090.py tests/test_gtw_backtranslation_091.py tests/test_gtw_network_transfer_092.py
```

Der Patch legt die neuen Dateien unter `src/primequant/`, `tests/` und `docs/` an. Er ändert den erwarteten Collection-Zähler in `presentation/claims.py` von 2286 auf 2292 (6 neue tatsächlich lokal gesammelte Tests); der vorhandene Strict-Gate bleibt bestehen. Der exakte Gesamtsuite-Zähler muss im vollständigen CI-Setup erneut bestätigt werden. Die Dateikopien im ZIP dienen der Durchsicht; nicht zusätzlich über den Patch extrahieren. Bei bereits teilweise integrierten Dateien zuerst `git diff` prüfen; nicht blind überschreiben.

Der relative Import von `._gfq` und `.stateprep` ist gewollt: die neue Datei gehört in das vorhandene Paket, nicht in einen isolierten ZIP-Unterordner.

## Änderung gegenüber Revision 1

- GTW 090–092 und beide neu hinzugekommenen Lean-Module im Forschungsbericht berücksichtigt.
- Neue Brücke zum präregistrierten Konzept der finiten Präfix-Blindheit erläutert; keine Gleichsetzung mit einem globalen ABC-Beweis.
- Die ursprünglichen Vorabparameter und Ergebnisse bleiben unverändert. Separate Rebase-Provenienz hinzugefügt.
- Beide exakten Scans auf dem neuen Commit erneut ausgeführt und exakt identische Ergebnisse erhalten.
- 6 ABC/Witt-Tests, 75 Tests im kombinierten ABC/GTW-Lauf (5 Skips), zusätzliche 30 Tests in Korpus/Mathlib-Kontakt/Primarithmetik (2 Skips). Aus den Teilprüfungen folgt keine vollständige grüne CI, keine Lean-Kernel-Prüfung aller Module und kein Gesamtbeweis.

## Wissenschaftlicher Status

Die p-Derivationsgleichungen und Restklassen-Kollisionen sind elementare lokale Aussagen. Der Höhe-/Nichtverschwindungssatz bleibt offen. Der neue Rechenbaustein ist nach der Transferdisziplin nicht als `kernelCertified` eingestuft, weil hierfür ein Lean-Beweis samt Kernelprüfung fehlt. Die externe ABC-Theoremverifikation ist getrennt von unserem lokalen Ergebnis. Keine Ansprüche auf Copyright oder Modellidentität hinzugefügt.
