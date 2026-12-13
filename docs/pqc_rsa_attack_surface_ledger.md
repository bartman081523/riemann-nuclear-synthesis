# Experiment-Ledger 074–078: RSA-/PQC-Angriffsflächen

**Datum:** 2026-12-05
**Status:** `MEASURED_AND_DECIDED`
**QPU-Sekunden:** 0 (vollständig klassisch)
**Prereg-Freeze (SHA-256):** `b35dbdc0b18332bc77da17904dc778feef875c27a84f441554d4ee98f5b37591`

---

## 1. Frage

Der Auftrag war zweiteilig:

1. Lässt sich mit dem Methodenbestand dieses Repos (Consecutive-Ratio-/Gap-Statistik, Fermat-Nachbarschaftsgeometrie, zyklotomische 2-adische Wurzelstruktur, Whitening-Spektroskopie) RSA oder ein PQC-Kandidat **angreifen**?
2. Welche PQC-Designs sind gegen **genau diese** Observablen stabil?

Die entscheidende Konstruktionsentscheidung: der **Null-Befund ist der billige Ausgang**, ein Angriff ist die starke Behauptung. Jeder Arm hat deshalb eine ex ante gefrorene Schwelle, die ein Angriffssignal *erreichen muss* — nicht eine Schwelle, hinter der man im Nachhinein „kein Signal" erklärt.

---

## 2. Artefakte

| Rolle | Datei |
| :--- | :--- |
| Exakte Primitive (stdlib + numpy) | [`src/primequant/pqc.py`](../src/primequant/pqc.py) |
| Runner (Freeze/RAW/Decide) | [`pt_pqc_rsa_attack_074.py`](../pt_pqc_rsa_attack_074.py) |
| Gefrorenes Prereg | [`pt_pqc_rsa_attack_074_prereg.json`](../pt_pqc_rsa_attack_074_prereg.json) |
| Rohdaten (verdictfrei) | [`pt_pqc_rsa_attack_074_raw.json`](../pt_pqc_rsa_attack_074_raw.json) |
| Auswertung | [`pt_pqc_rsa_attack_074_results.json`](../pt_pqc_rsa_attack_074_results.json) |
| Tests (43) | [`tests/test_pt_pqc_rsa_attack_074.py`](../tests/test_pt_pqc_rsa_attack_074.py) |
| Positivkontrollen (15) | [`tests/test_pqc_positive_controls.py`](../tests/test_pqc_positive_controls.py) |

---

## 3. Ergebnisse

### Arm A — H-PQC-074: Gap-Statistik im Fermat-Fenster

**Verdict: `H_PQC_074_REFUTED_NO_SIGNAL`**

Fenster ±1200 um `sqrt(N)`, je 40 Semiprimes pro Bitlänge, Vergleich gegen eine **größenangepasste** Kontrolle (gleiche Bitlänge, zufälliges Zentrum).

| Bits | n | Δr | Separation |
| :--- | :--- | :--- | :--- |
| 32 | 40 | −0.00596 | 1.37 σ |
| 40 | 40 | −0.00373 | 0.68 σ |
| 48 | 40 | −0.00651 | 1.38 σ |

Schwelle war |Δr| ≥ 0.01 **und** ≥ 3 σ. Kein Gitterpunkt erreicht sie.

> [!IMPORTANT]
> Der erste Pilotlauf hatte einen scheinbaren Effekt von −2.33 σ. Der verschwand vollständig gegen eine *größenangepasste* Kontrolle (Sep. 0.05–0.48 σ). Das war ein **Magnitude-Konfundierung**, kein Semiprime-Effekt. Ohne diese Kontrolle hätten wir hier einen Ausreißer als Befund verkauft.

### Arm B — H-PQC-075: Vorhersagbarkeit der Fermat-Kosten

**Verdict: `H_PQC_075_REFUTED_NOT_PREDICTABLE`**

200 Semiprimes à 40 Bit, Fermat-Schrittzahl *t* (Median 3996) gegen drei Gap-Observablen.

| Observable | Spearman ρ | p |
| :--- | :--- | :--- |
| `mean_gap` bei `sqrt(N)` | −0.191 | 0.0066 |
| `r_stat` bei `sqrt(N)` | +0.134 | 0.058 |
| `r_stat` bei p | −0.071 | 0.321 |

`mean_gap` ist **statistisch signifikant** (p = 0.0066) — aber |ρ| = 0.191 liegt weit unter der gefrorenen Schwelle 0.30. Das ist der ehrlichste Datenpunkt des ganzen Blocks: der Effekt existiert, ist aber zu klein, um einen Angriff zu tragen.

### Arm C — H-PQC-076: p−1-Glätteilheit (P−1-Methode)

**Verdict: `H_PQC_076_REFUTED_NOT_DISCRIMINABLE`**

| Bits | n | davon glatt | AUC | 95%-CI |
| :--- | :--- | :--- | :--- | :--- |
| 32 | 150 | 21 | 0.356 | [0.242, 0.471] |
| 40 | 150 | 5 | 0.437 | [0.188, 0.710] |

Schwelle war AUC ≥ 0.75 **mit** CI-Untergrenze > 0.60. Bei 32 Bit liegt die AUC signifikant **unter** 0.5 — die Observable zeigt in die Gegenrichtung, was bei n = 21 positiven Fällen eher Rauschen als Struktur ist. Bei 40 Bit ist die Klasse mit 5 von 150 fast degeneriert (CI-Breite 0.52).

### Arm D — H-PQC-077: Wurzelstruktur / vollständige negazyklische NTT

**Verdict: `H_PQC_077_PROVEN_FULL_NTT_AT_D1_ONLY`**

Die Aussage ist arithmetisch, nicht statistisch: `x^n+1` zerfällt über GF(q) genau dann vollständig, wenn `ord_{2n}(q) = 1`; sonst in `n/d` Komponenten vom Grad `d`.

| Satz | q | n | v₂(q−1) | ord₂ₙ(q) | Faktoren | Grad | volle NTT |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| ML-KEM-768 | 3329 | 256 | 8 | **2** | **128** | 2 | **nein** |
| ML-DSA-65 | 8380417 | 256 | 13 | 1 | 256 | 1 | ja |
| Toy (negazyklisch) | 12289 | 64 | 12 | 1 | 64 | 1 | ja |

Für n = 32 und n = 16 wurde das Profil zusätzlich gegen `sympy.factor_list` über GF(q) geprüft (identische Gradverteilung).

> [!WARNING]
> Dieser Arm ist **kein Blindtest**. Das Profil für n = 64 war vor dem Freeze bekannt und die 2-adische Bedingung ohnehin. Das ist im Prereg unter `prior_exposure_declaration` offen deklariert, und der Verdict-Name sagt `PROVEN`, nicht `DISCOVERED`. Ein Blindtest-Label wäre hier eine Fälschung.

### Arm E — H-PQC-078: Whitening-Dispersion gegen dünn besetzte Secrets

**Verdict: `H_PQC_078_REFUTED_NOT_SEPARABLE`**

Ring-LWE-Samples `b = a·s + e` mit n = 64, q = 12289 (volle NTT-Struktur vorhanden), je 60 Proben pro Klasse, ternäres Rauschen mit Gewicht 2.

| Secret-Gewicht w | AUC vs. dichtes Secret (w=32) |
| :--- | :--- |
| 2 | 0.485 |
| 8 | 0.517 |
| 32 | 0.540 |

Alle Werte liegen im Rauschband um 0.5 (Schwelle 0.75). Die Whitening-Statistik trägt in diesem Regime **keine** Information über die Secret-Gewichtsklasse.

### Arm F — H-PQC-078-META: Stabilitätskriterium

**Verdict: `H_PQC_078_META_STABILITY_CRITERION_HELD`**

Alle Arm-D-Profile sind konsistent mit der geschlossenen Formel (`profile_consistent` für alle drei Sätze).

---

## 4. Antwort auf die Ausgangsfrage

**Angriff:** Keiner der vier statistischen Angriffsvektoren trägt. `any_attack_signal = false`. Die Gap-Statistik um `sqrt(N)` ist gegen eine größenangepasste Kontrolle nicht unterscheidbar; sie sagt die Fermat-Kosten nur mit |ρ| < 0.20 vorher; sie trennt p−1-glatte Primzahlen nicht (AUC 0.36–0.44); und die Whitening-Dispersion trennt Secret-Gewichtsklassen nicht (AUC 0.49–0.54).

**Stabilität:** Das einzige *tragende* Resultat ist struktureller Natur und überträgt sich von RSA auf PQC, weil es eine **arithmetische Invariante des Trägers** ist und keine Verteilungseigenschaft der Koeffizienten:

> Ein Angriffs-Observable ist gegen den Wechsel RSA → PQC genau dann stabil, wenn es an der Wurzelstruktur des Trägerrings hängt, nicht an der Koeffizientenverteilung.

Konkret: ML-KEM-768 (q = 3329) hat **keine** vollständige NTT — `x^256+1` zerfällt nur in 128 quadratische Blöcke, weil `ord_512(3329) = 2`. ML-DSA-65 (q = 8380417) hat sie. Das ist eine Design-Aussage, die man prüfen kann, bevor man eine Primitive baut — und genau die Art von Aussage, die dieses Repo beitragen kann.

---

## 5. Instrumentenkritik (Positivkontrollen)

Ein REFUTED ist nur so viel wert wie die Sensitivität des Instruments. In [`tests/test_pqc_positive_controls.py`](../tests/test_pqc_positive_controls.py) sind deshalb 15 Positivkontrollen registriert, die bekannt-positive Signale in dieselben Funktionen injizieren. Zwei davon haben **echte Defekte im Messaufbau** aufgedeckt:

1. **Absturz bei perfekter Korrelation.** `spearman` rief `math.atanh(1.0)` und warf `ValueError`. Ein perfekt monotones Signal hätte den Runner zum Absturz gebracht. Behoben: |ρ| ≥ 1 liefert jetzt p = 0.
2. **Sättigung der Whitening-Statistik.** Die Dispersion ist bei w = 1 exakt 0, springt dann auf ~0.81 und bleibt für w = 2…64 konstant (0.811 unabhängig vom Rauschgewicht). Grund: `a_hat` kann beliebig klein werden (min/median bis 0.115), der Nenner ist schlecht konditioniert. **Das erklärt mechanistisch, warum Arm E scheitern musste** — es ist eine Grenze des Instruments, nicht eine Eigenschaft der Kryptographie.

Nach dem Bugfix wurde die Auswertung neu gefahren: die Verdicts sind bit-identisch zu vorher (verifiziert gegen eine Kopie der Vor-Fix-Datei).

> [!NOTE]
> Punkt 2 ist die ehrlichste Aussage dieses Blocks: Arm E hätte mit einem besser konditionierten Whitening (z. B. Beschränkung auf die oberen |a_hat|-Quantile) womöglich ein Signal gefunden. Ein Pilot mit den oberen 50 % erreichte AUC 0.485–0.584 — immer noch unter der Schwelle 0.75, aber die Aussage „Whitening trägt keine Information" ist auf *dieses* Whitening beschränkt.

---

## 6. Was hier NICHT gezeigt ist

- **Kein RSA-Bruch.** Gezeigt ist, dass *diese* Observablen keine Information tragen — nicht, dass RSA sicher ist.
- **Keine PQC-Sicherheitsaussage.** Arm D sagt etwas über die *Ringarithmetik*, nichts über Gitter-Härte oder Sicherheitsniveaus.
- **Arm D ist kein Blindtest** (siehe Warnung oben).
- **Skalen.** Die RSA-Arme laufen bei 32–48 Bit. Bei 2048-Bit-Moduli sind Fenster um `sqrt(N)` ~ 2³² Gaps breit; die Statistik dort ist mit diesem Aufbau nicht gemessen.

---

## 7. Reproduktion

```bash
venv/bin/python pt_pqc_rsa_attack_074.py --freeze   # Prereg + SHA-256 (nur einmal)
venv/bin/python pt_pqc_rsa_attack_074.py --run      # RAW, verdictfrei
venv/bin/python pt_pqc_rsa_attack_074.py --decide    # Auswertung gegen die Schwelle
venv/bin/pytest tests/test_pt_pqc_rsa_attack_074.py -q
```

Der Runner importiert **nur** `primequant` (stdlib + numpy). Statistik (Spearman, AUC, Bootstrap) ist lokal implementiert, damit kein Bewertungspfad an einer optionalen Abhängigkeit hängt; scipy wird ausschließlich im Test als Anker-Oracle benutzt.

---

## 8. Erforschungs-Tree

```mermaid
graph TD
    Q["Frage: RSA/PQC mit Repo-Methoden angreifbar?"] --> A["A: Gap-Statistik vs. Größenkontrolle"]
    Q --> B["B: Fermat-Kosten vorhersagbar?"]
    Q --> C["C: p−1-Glätte unterscheidbar?"]
    Q --> D["D: Wurzelstruktur / volle NTT"]
    Q --> E["E: Whitening trennt Secret-Gewicht?"]

    A --> A0["Δr ≈ 0, max 1.38σ → REFUTED"]
    B --> B0["max |ρ| = 0.191 → REFUTED"]
    C --> C0["AUC 0.36–0.44 → REFUTED"]
    E --> E0["AUC 0.49–0.54 → REFUTED"]

    D --> D1["ML-KEM: ord₂ₙ=2 → 128 quadratische Blöcke"]
    D --> D2["ML-DSA: ord₂ₙ=1 → 256 linear"]
    D1 --> F["Stabilitätskriterium: arithmetische Invariante trägt"]
    D2 --> F

    A0 --> F
    B0 --> F

    F --> N1["Offen: 2048-Bit-Skala ungemessen"]
    F --> N2["Offen: Gitter-Härte nicht berührt"]
```

---

## 9. Schwächen-Register

| ID | Schwäche | Status |
| :--- | :--- | :--- |
| SA-PQC-1 | RSA-Arme nur 32–48 Bit, nicht 2048 Bit | offen, quantifiziert: bei 64 Bit ~4·10⁷ Fermat-Schritte |
| SA-PQC-2 | Arm D ist Re-Externalisierung bekannten Wissens, kein Blindtest | deklariert |
| SA-PQC-3 | Arm C bei 40 Bit mit 5/150 fast degeneriert | eingestuft |
| SA-PQC-4 | Arm E nur ein Parameter-Satz (n=64); n=256 ungemessen | offen |
| SA-PQC-5 | Kein Bezug zu Gitter-Härteannahmen (SVP/CVP) | außerhalb des Scopes |
| SA-PQC-6 | Whitening-Statistik sättigt ab w = 2 (Nenner schlecht konditioniert) | Instrumentengrenze, dokumentiert |
| SA-PQC-7 | `spearman` stürzte bei \|ρ\| = 1 ab (vor dem Fix) | behoben, Positivkontrolle sichert es ab |
