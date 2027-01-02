# ABC/Witt Phase 2 — Integration für 07722fe

Basis: 07722fe353228a5c6c6c4f0a86052c9260475381. Eigenständiges Folgepaket auf dem bereits integrierten ABC/Witt-V2 und AV-Stand. Kein Remote-Write.

ZIP in einen separaten Ordner entpacken; aus dem Haupt-Repository:

    git rev-parse HEAD
    git status --short
    git apply --check /pfad/zum/ZIP/abc-witt-valuation-phase2.patch
    git apply /pfad/zum/ZIP/abc-witt-valuation-phase2.patch
    python -m unittest tests.test_abc_witt_valuation -v
    python tools/abc_witt_valuation_probe.py

Wenn Dateien bereits integriert sind, zuerst den Diff prüfen und nicht blind überschreiben. Die Repo-Pfadkopien im ZIP sind zur Durchsicht, nicht zusätzlich über den Patch extrahieren.

Der Patch integriert WittValuationVerified.lean (15 beliebig quantifizierte Theoreme, 4 Definitionen, keine neuen Axiome oder angenommenen Props), den exakten Rechenbaustein, Experimente, Dokumentation und sieben neue Tests. Die aktuelle Korpuszählung ist 341/4891; frühere EXP 090–092 werden weiterhin an ihrer eingefrorenen Basis verglichen, nicht durch neue historische Messwerte umgedeutet. Der erwartete Collection-Zähler steigt 2307 → 2314, die bestehende Live-Fidelity-Prüfung bleibt erhalten. Bei einem anderen aktuellen Testumfang muss der tatsächliche Collection-Wert im vollständigen CI-Setup neu ermittelt werden.

## Abnahme
- Neuer Lean-Baustein mit exakt gepinntem Lean v4.33.0-rc2 und leanchecker erfolgreich geprüft; Axiom-Ausgaben liegen im ZIP.
- 102 gezielte Tests bestanden, sechs Ressourcen-Skips; keine vollständige Mathlib- oder CI-Prüfung lokal behauptet.
- Die unabhängigen Python-Checks und das Probe-Ergebnis sind reproduzierbar.

Der nächste Forschungsschritt ist in docs/abc_witt_valuation_phase2_2027-01-02.md präzisiert. Diese Arbeit ist eine lokale, formal geprüfte Bewertungsbrücke. Der globale Höhen-/Witt-Verschwindungssatz bleibt offen.
