# EXP 088 — Proof-Carrying Quantum Symmetry & Mersenne-31 Dual-QPU Run

**Commit:** `e574d90` · **Datum:** 2026-12-14  
**Preregistrierung:** [`pt_qpu_proof_carrying_088_prereg.json`](../pt_qpu_proof_carrying_088_prereg.json) · **SHA-256:** `031ade290c9f81c14e4b40ec2cec9f08077edeff51accb5adc419292e9d09ac2`  
**Runner & Ergebnisse:** [`pt_qpu_proof_carrying_088.py`](../pt_qpu_proof_carrying_088.py) · [`pt_qpu_proof_carrying_088_results.json`](../pt_qpu_proof_carrying_088_results.json)  
**Hardware-Rohdaten:** [`pt_qpu_proof_carrying_088_raw_fez.json`](../pt_qpu_proof_carrying_088_raw_fez.json) (`ibm_fez`, Job `dcg4rnism80s73drlma0`, MD5 `736c106b42b18d958f4d5c485dbcc253`) · [`pt_qpu_proof_carrying_088_raw_kingston.json`](../pt_qpu_proof_carrying_088_raw_kingston.json) (`ibm_kingston`, Job `dcg4rtg51mas73dh0seg`, MD5 `04e9889c4944a76b1d3a902f30ce418c`)  
**Regression-Tests:** [`tests/test_exp088_proof_carrying_quantum.py`](../tests/test_exp088_proof_carrying_quantum.py) (4 Tests, `PASSED`)

> [!IMPORTANT]
> **Kein allgemeiner RSA-Angriff:** Die hier untersuchten Moduli $N = 31 = 2^5 - 1$ und $N = 15 = 2^4 - 1$ sind Mersenne-Zahlen, bei denen Multiplikation mit $2^k \bmod N$ exakt einer zyklischen Bit-Rotation entspricht (wie in EXP 083 formal abgegrenzt). EXP 088 prüft ein **Proof-Carrying-Quantum-Protokoll**: Jede Schaltkreis-Identität und Operator-Invariante wird vor dem Hardware-Submit in Lean 4 / Mathlib bewiesen und sowohl gegen markovsche Rauschmodelle als auch gegen zwei reale IBMQ-Heron-QPUs falsifiziert.

---

## 1. Formale Verifikationsschicht (Lean 4 + Mathlib + `v4.37.0-rc1`)

### 1.1 Trust-Level-0 (import-frei, Dual-Kernel)
[`Zeta23/Weil/ProofCarryingQuantumVerified.lean`](../zeta-23-lean-review/Zeta23/Weil/ProofCarryingQuantumVerified.lean) (**0 Importe, 0 `sorry`, 0 Axiome**, verifiziert mit `lean -t 0`, `leanchecker` und `lake build`):
- `mersenne31_mul_pow2_eq_rotl5`: Für alle $k \in \{1, 2, 3, 4\}$ und $x < 32$ ist $(2^k \cdot x) \bmod 31$ (mit Fixpunkt $31$) identisch zur 5-Bit-Linksrotation `rotl5 k x`.
- `swapCycle5_eq_rotl5` & `swapCycle5_matches_mod31`: Da $\gcd(k, 5) = 1$, zerfällt **jede** Potenz $U_{2,31}^{2^j}$ in eine einzige 4-CSWAP-Kette entlang des 5-Zyklus $(0, k, 2k, 3k, 4k) \bmod 5$ statt wiederholter Shifts.
- `order_mod31_of_2_is_5` & `qpe31_nc5_nearest_bins`: $\mathrm{ord}_{31}(2) = 5$ und exakte gerundete QPE-Zentren bei $n_c = 5$ ($Q = 32$): **`[0, 6, 13, 19, 26]`**.
- `mersenne15_anchor_order_4_is_2`: Exakter $N=15, a=4$-Anker ($\mathrm{ord}_{15}(4) = 2$).
- `carmichael561_crt_orders`: Arithmetische CRT-Zerlegung $561 = 3 \cdot 11 \cdot 17$.

### 1.2 Mathlib-Quantenkanal-Brücke (`QuantumChannelMathlibBridge.lean`)
[`Zeta23/Weil/QuantumChannelMathlibBridge.lean`](../zeta-23-lean-review/Zeta23/Weil/QuantumChannelMathlibBridge.lean) (baut mit `Mathlib` + `StarProjectionConjMathlibBridge`, `lake build` 8699 Jobs, nur `[propext, Classical.choice, Quot.sound]`):
- `matrix_unitary_conj_trace`: $\mathrm{Tr}(U P U^*) = \mathrm{Tr}(P)$ für unitäre $U \in \mathrm{unitary}(\mathrm{Matrix}\,n\,n\,\mathbb{C})$.
- `matrix_starProj_unitary_invariant` & `matrix_starProj_conj_chain`: Erhalt von `IsStarProjection` und Spur über beliebige Listen unitärer Schaltkreisschichten.
- `kraus_conj_selfAdjoint` & `kraus_cptp_trace_preserve`: Selbstadjungiertheit und CPTP-Spurerhaltung ($\sum_k E_k^* E_k = 1$) allgemeiner Kraus-Kanäle.
- `perm_matrix_mem_unitary`: Jede endliche Permutation liefert eine unitäre Permutationsmatrix.

Zusätzlich wurde über `lake env lean --stdin` gegen das lokal aktualisierte **`mathlib4` (`v4.37.0-rc1`)** in `/home/julian/mathlib4` bestätigt, dass `upgraded_mathlib_unitary_conj_trace` sowie `@IsStarProjection.conjugate_of_nonneg_of_le` kompatibel sind.

---

## 2. Schaltkreis-Design & ISA-Tiefen (`opt_level=3, seed=7`, je 4000 Shots)

Vor dem Hardware-Submit prüfte Qiskit die exakte unitäre Übereinstimmung aller vier $N=31$-Schichtoperatoren sowie des $N=15$-Ankers gegen die in Lean bewiesenen Rotationen (`all_n31_exact = True`, `n15_anchor_unitary_exact = True`).

| Arm | Schaltkreis | `CZ`-Gatter (beide QPUs) | ISA-Tiefe `ibm_fez` | ISA-Tiefe `ibm_kingston` |
|---|---|---:|---:|---:|
| `arm0` | `arm0_n31_qpe_structural` (1-Zyklus 4-CSWAP, $n_c=5$) | **354** | **968** | **963** |
| `arm1` | `arm1_n31_qpe_neg_ctrl_a1` (Negativkontrolle $a=1$) | **30** | **108** | **105** |
| `arm2` | `arm2_starproj_conj_shallow` (`IsStarProjection` flach) | **6** | **25** | **25** |
| `arm3` | `arm3_starproj_conj_deep` (`IsStarProjection` tief) | **24** | **53** | **53** |
| `arm4` | `arm4_n15_qpe_structural_anchor` ($N=15, a=4$) | **101** | **270** | **273** |

---

## 3. Messergebnisse: Ideal vs. Noisy Aer vs. Reale Dual-QPU

### 3.1 Numerischer Überblick

| Metrik | Ideal Aer | Noisy Aer (`ibm_fez`) | **Reale QPU `ibm_fez`** (`dcg4rnism80s73drlma0`) | Noisy Aer (`ibm_kingston`) | **Reale QPU `ibm_kingston`** (`dcg4rtg51mas73dh0seg`) |
|---|---:|---:|---:|---:|---:|
| `arm0` `exact5_mass` (`[0,6,13,19,26]`, Null `0.15625`) | `0.7835` | `0.4295` ($z=47.60$) | **`0.18125`** ($z=\mathbf{+4.355}$) | `0.51425` ($z=62.36$) | **`0.14800`** ($z=-1.437$) |
| `arm0` `nonzero_comb_mass` (`[6,13,19,26]`) | `0.58175` | `0.3115` | **`0.13200`** | `0.3665` | **`0.10300`** |
| `arm0` `comb_pm1_mass` | `0.94525` | `0.6800` | **`0.47375`** | `0.74275` | **`0.41450`** |
| `arm1` Neg-Ctrl `bin0_mass` / `nonzero_comb` | `1.000` / `0.0` | `0.89275` / `0.00475` | **`0.83850` / `0.00575`** | `0.9035` / `0.0020` | **`0.74400` / `0.01225`** |
| `arm2` `starproj_shallow` $f_0$ | `1.000` | `0.9570` | **`0.93025`** | `0.96725` | **`0.89625`** |
| `arm3` `starproj_deep` $f_0$ ($\Delta F = f_2 - f_3$) | `1.000` (`0.0`) | `0.91375` (`+0.04325`) | **`0.89925` (`+0.03100`)** | `0.93600` (`+0.03125`) | **`0.87625` (`+0.02000`)** |
| `arm4` $N=15$-Anker `peak_mass` (`{0, 8}`) | `1.000` | `0.93425` ($z=154.76$) | **`0.90450`** ($z=\mathbf{149.07}$) | `0.94875` ($z=157.53$) | **`0.91500`** ($z=\mathbf{151.08}$) |

Roh-Peak-Counts bei $N=31$ (`arm0`, je 4000 Shots):
- **`ibm_fez`**: `{0: 197, 6: 140, 13: 142, 19: 147, 26: 99}`
- **`ibm_kingston`**: `{0: 180, 6: 108, 13: 80, 19: 118, 26: 106}`

Roh-Peak-Counts am $N=15$-Anker (`arm4`, je 4000 Shots):
- **`ibm_fez`**: `{0: 1816, 8: 1802}`
- **`ibm_kingston`**: `{0: 1772, 8: 1888}`

### 3.2 Präregistrierte Verdicts (`dual_backend_all_passed = False`)

| Hypothese | Bedingung | `ibm_fez` | `ibm_kingston` | Interpretation |
|---|---|---|---|---|
| `H_088_A1_n31_comb_above_025` | `exact5_mass > 0.25` | **`False`** (`0.18125`) | **`False`** (`0.14800`) | **Falsifikation** der optimistischen `NoiseModel`-Prognose (`0.43`/`0.51`) |
| `H_088_A2_n31_kickback_vs_negctrl` | `arm0_nz > arm1_nz + 0.15` | **`False`** (`+0.12625`) | **`False`** (`+0.09075`) | Fez zeigt schwaches QPE-Signal ($z=+4.355$), bleibt aber unter $+0.15$ |
| `H_088_B1_starproj_shallow_above_080` | `arm2 f0 > 0.80` | **`True`** (`0.93025`) | **`True`** (`0.89625`) | **Bestätigt** auf beiden Heron-QPUs |
| `H_088_B2_starproj_symmetry_breaking` | `arm2 f0 > arm3 f0` | **`True`** (`+0.03100`) | **`True`** (`+0.02000`) | **Bestätigt**: ideale unitäre `IsStarProjection`-Invarianz (`0.0`) bricht durch reales CZ-Rauschen systematisch |
| `H_088_anchor_n15_above_085` | `arm4 peak > 0.85` | **`True`** (`0.90450`) | **`True`** (`0.91500`) | **Bestätigt**: stabile Replikation des $N=15$-Ankers auf beiden Chips |

---

## 4. Wissenschaftliche Einordnung

1. **Beweis-geprüfte Symmetrie als Hardware-Diagnose:** Während im perfekten Mathlib-Modell `IsStarProjection (U * P * star U)` und `Tr` invariant sind ($\Delta F = 0$), macht die Gegenüberstellung eines flachen (`6 CZ`) gegen einen tiefen (`24 CZ`) Konjugations-Schaltkreis exakt diesen Symmetriebruch auf beiden Chips reproduzierbar messbar ($\Delta F = +0.031$ auf `ibm_fez`, $+0.020$ auf `ibm_kingston`).
2. **Klare Grenze markovscher Simulatoren bei Tiefe $\sim 965$:** Trotz maximaler 1-Zyklus-Kompression für $N=31$ (`354 CZ`) überschätzte Qiskits `NoiseModel.from_backend` beide Chips erheblich ($47.6\sigma$ bzw. $62.4\sigma$ vs. real $+4.35\sigma$ auf Fez und Zerfall auf Kingston). Das negative Verdict von `H_088_A1/A2` bleibt als falsifizierte Preregistrierung unverändert stehen.
