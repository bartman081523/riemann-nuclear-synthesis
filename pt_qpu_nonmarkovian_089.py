"""EXPERIMENT 089 — Non-Markovian Noise Mitigation, q=31 Galois Sector Walk & Deutsch CTC Test.

Builds directly on EXP 088 (`pt_qpu_proof_carrying_088.py`) and Lean/Mathlib certificates:
  - `Zeta23/Weil/ProofCarryingQuantumVerified.lean` (`N=31` rotl5 cycle, `nc=5` peaks `[0,6,13,19,26]`)
  - `Zeta23/Weil/Metaplectic.lean` & `MasterKernel.lean` (zero-`sorry` `modularDilationMatrix`, `Π_G`)
  - `Zeta23/Weil/GoedelUniverseVerified.lean` & `GoedelUniverseMathlibBridge.lean`
    (classical NOT paradox vs Deutsch D-CTC projector `|+⟩⟨+|`)

Scientific tracks (strictly separated):
  - Track A (Rotation QPE, N=31, a=2, 10 qubits):
      * `arm0_n31_qpe_opt`: best calibrated layout on each Heron chip (`ibm_fez`, `ibm_kingston`)
      * `arm1_n31_qpe_neg_ctrl_a1`: negative control (`a=1`, order 1, peak at `0`)
      Benchmarked offline under Ideal Aer, Markovian `NoiseModel.from_backend`, and an
      explicit correlated non-Markovian simulator (quasi-static idle `Z` detuning, `ZZ`
      spectator crosstalk, coherent `RX` over-rotation), then compared directly on real QPU
      hardware: unmitigated vs native `XY4` Dynamical Decoupling + `Pauli Twirling` + readout
      confusion unfolding.
  - Track B (Finite-Field q=31 Galois Sector Walk, 6 qubits, ~40 CZ):
      * `arm2_q31_galois_inv`: `W^{(0)}_5 = (1/√5) Σ |2^j⟩` (trivial Galois orbit, `Π_G v = v`),
        Hadamard test of controlled `modularDilationMatrix 2` (`rotl5`) -> ideal `P(anc=0) = 1.0`.
      * `arm3_q31_galois_ortho_k2`: `W^{(2)}_5 = (1/√5) Σ e^{4πij/5} |2^j⟩` (`Π_G v = 0`),
        ideal `P(anc=0) = (1 + cos(4π/5)) / 2 ≈ 0.09549`.
  - Track C (Gödel/Deutsch Quantum CTC vs Classical Odd-NOT Paradox, 1 qubit):
      * `arm4_deutsch_ctc_plus`: `|+⟩` under `k=11` barriered `X` gates measured in X-basis (ideal `P(0)=1`).
      * `arm5_classical_not_paradox`: `|0⟩` under `k=11` barriered `X` gates measured in Z-basis (ideal `P(0)=0`).
  - Readout Calibration (`cal_all0_10q`, `cal_all1_10q`):
      Measures `p(0|0)` and `p(1|1)` marginals on exact physical qubits for iterative readout unfolding.

Strict Raw-First Protocol:
  1. `--freeze`: Offline verification + layout sweep + correlated non-Markovian Aer benchmark
     + SHA-256 frozen preregistration (`pt_qpu_nonmarkovian_089_prereg.json`).
  2. `--run`: Submits TWO batches per backend (`unmitigated` + `xy4_twirl`), immediately writes
     raw JSONs (`pt_qpu_nonmarkovian_089_raw_{backend}.json`) BEFORE evaluation.
  3. `--eval`: Recomputes all metrics & preregistered verdicts from frozen prereg + raw files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import RZGate, RZZGate, RXGate, XGate, YGate, ZGate
from qiskit.quantum_info import Statevector
from qiskit.transpiler import PassManager
from qiskit.transpiler.passes import ALAPScheduleAnalysis, PadDynamicalDecoupling
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel

import pt_qpu_proof_carrying_088 as exp088

EXPERIMENT = "EXPERIMENT 089"
BACKENDS = ("ibm_fez", "ibm_kingston")
SHOTS = 4000
TWIRL_NUM_RAND = 32
TWIRL_SHOTS_PER_RAND = 125  # 32 * 125 = 4000 shots
OPT_LEVEL = 3
BASELINE_SEED = 7
LAYOUT_SEEDS = tuple(range(0, 12))
CTC_ODD_STEPS = 11

PREREG_PATH = Path("pt_qpu_nonmarkovian_089_prereg.json")
RESULTS_PATH = Path("pt_qpu_nonmarkovian_089_results.json")

PEAKS31 = exp088.PEAKS31
NONZERO_PEAKS31 = exp088.NONZERO_PEAKS31
NC31 = exp088.NC31
NW31 = exp088.NW31
GALOIS_ORTHO_IDEAL_P0 = 0.5 * (1.0 + math.cos(4.0 * math.pi / 5.0))  # 0.0954915028...

CIRCUIT_NAMES = (
    "cal_all0_10q",
    "cal_all1_10q",
    "arm0_n31_qpe_opt",
    "arm1_n31_qpe_neg_ctrl_a1",
    "arm2_q31_galois_inv",
    "arm3_q31_galois_ortho_k2",
    "arm4_deutsch_ctc_plus",
    "arm5_classical_not_paradox",
)

MITIGATED_ARMS = (
    "arm0_n31_qpe_opt",
    "arm1_n31_qpe_neg_ctrl_a1",
    "arm2_q31_galois_inv",
    "arm3_q31_galois_ortho_k2",
    "arm4_deutsch_ctc_plus",
)


# ---------------------------------------------------------------------------
# Circuit Construction
# ---------------------------------------------------------------------------

def build_w5_sector_state(k: int) -> QuantumCircuit:
    """Exact 5-qubit W^{(k)}_5 eigenstate of cyclic shift `rotl5`:
       (1/sqrt(5)) sum_{j=0}^4 exp(2*pi*i*k*j/5) |2^j>.
       - k=0 lies in Galois-invariant image of Pi_G (`Pi_G v = v`).
       - k in {1,2,3,4} satisfies `sum_j v_j = 0`, orthogonal to `Pi_G` (`Pi_G v = 0`).
    """
    qc = QuantumCircuit(5, name=f"w5_k{k}")
    qc.x(0)
    for j in range(4):
        theta = 2.0 * math.acos(1.0 / math.sqrt(5 - j))
        qc.cry(theta, j, j + 1)
        qc.cx(j + 1, j)
    if k % 5 != 0:
        for j in range(5):
            angle = 2.0 * math.pi * k * j / 5.0
            if abs(angle) > 1e-12:
                qc.p(angle, j)
    return qc


def build_controlled_rotl5() -> QuantumCircuit:
    """Controlled 5-bit left rotation (`x -> 2x mod 31`, fixing 31) using 4 CSWAPs."""
    qc = QuantumCircuit(6, name="ctrl_rotl5")
    # Control = 0, Work = 1..5
    qc.cswap(0, 5, 4)
    qc.cswap(0, 4, 3)
    qc.cswap(0, 3, 2)
    qc.cswap(0, 2, 1)
    return qc


def build_arm2_galois_sector(k: int, name: str) -> QuantumCircuit:
    """Hadamard test of `modularDilationMatrix 2` on `W^{(k)}_5` (`q=31` sector walk)."""
    qc = QuantumCircuit(6, 1, name=name)
    qc.h(0)
    qc.compose(build_w5_sector_state(k), qubits=[1, 2, 3, 4, 5], inplace=True)
    qc.compose(build_controlled_rotl5(), qubits=[0, 1, 2, 3, 4, 5], inplace=True)
    qc.h(0)
    qc.measure(0, 0)
    return qc


def build_arm4_deutsch_ctc_plus() -> QuantumCircuit:
    """Deutsch quantum CTC fixed point `|+><+|` under odd Pauli-X parity (`k=11` barriers)."""
    qc = QuantumCircuit(1, 1, name="arm4_deutsch_ctc_plus")
    qc.h(0)
    for _ in range(CTC_ODD_STEPS):
        qc.barrier()
        qc.x(0)
    qc.barrier()
    qc.h(0)
    qc.measure(0, 0)
    return qc


def build_arm5_classical_not_paradox() -> QuantumCircuit:
    """Classical odd-cycle NOT paradox `|0> -> X^11 -> |1>` (0 fixed-point overlap with |0>)."""
    qc = QuantumCircuit(1, 1, name="arm5_classical_not_paradox")
    for _ in range(CTC_ODD_STEPS):
        qc.barrier()
        qc.x(0)
    qc.barrier()
    qc.measure(0, 0)
    return qc


def build_cal_all0(nq: int = 10) -> QuantumCircuit:
    qc = QuantumCircuit(nq, nq, name="cal_all0_10q")
    qc.measure(range(nq), range(nq))
    return qc


def build_cal_all1(nq: int = 10) -> QuantumCircuit:
    qc = QuantumCircuit(nq, nq, name="cal_all1_10q")
    qc.x(range(nq))
    qc.measure(range(nq), range(nq))
    return qc


def build_all_circuits() -> list[QuantumCircuit]:
    arm0 = exp088.build_arm0_n31_qpe()
    arm0.name = "arm0_n31_qpe_opt"
    arm1 = exp088.build_arm1_n31_neg_ctrl()
    arm1.name = "arm1_n31_qpe_neg_ctrl_a1"
    return [
        build_cal_all0(10),
        build_cal_all1(10),
        arm0,
        arm1,
        build_arm2_galois_sector(0, "arm2_q31_galois_inv"),
        build_arm2_galois_sector(2, "arm3_q31_galois_ortho_k2"),
        build_arm4_deutsch_ctc_plus(),
        build_arm5_classical_not_paradox(),
    ]


# ---------------------------------------------------------------------------
# Exact Statevector / Operator Verification & Evaluation Helpers
# ---------------------------------------------------------------------------

def verify_circuit_exactness() -> dict:
    """Verify exact statevector / Galois sector overlaps and Deutsch CTC predictions."""
    sv0 = Statevector.from_instruction(build_w5_sector_state(0)).data
    sv2 = Statevector.from_instruction(build_w5_sector_state(2)).data

    # Project onto Galois orbit average over non-zero states 1..30 (|2^j> orbit sum)
    inv_vec = np.zeros(32, dtype=complex)
    for j in range(5):
        inv_vec[1 << j] = 1.0 / math.sqrt(5.0)
    ov0 = float(abs(np.vdot(inv_vec, sv0)) ** 2)
    ov2_mean = float(abs(np.vdot(inv_vec, sv2)) ** 2)

    ideal = AerSimulator()
    arms = build_all_circuits()
    ideal_p = {}
    for qc in arms:
        cnt = ideal.run(transpile(qc, ideal, seed_transpiler=BASELINE_SEED), shots=SHOTS, seed_simulator=BASELINE_SEED).result().get_counts()
        ideal_p[qc.name] = cnt

    ev = evaluate_counts(ideal_p)
    return {
        "w5_k0_orbit_overlap": ov0,
        "w5_k2_invariant_overlap": ov2_mean,
        "w5_k2_orthogonal_to_PiG": ov2_mean < 1e-12,
        "galois_ortho_theory_p0": GALOIS_ORTHO_IDEAL_P0,
        "ideal_eval": ev,
    }


def extract_readout_marginals(cal0_counts: dict[str, int], cal1_counts: dict[str, int], nbits: int = 10) -> list[dict]:
    """Compute per-bit p(0|0) and p(1|1) confusion matrices on the 10 mapped qubits."""
    n0 = max(sum(cal0_counts.values()), 1)
    n1 = max(sum(cal1_counts.values()), 1)
    # Qiskit count strings are MSB..LSB (bit index 0 is rightmost character)
    p0_given_0 = [0.0] * nbits
    p1_given_1 = [0.0] * nbits
    for bs, c in cal0_counts.items():
        clean = bs.replace(" ", "")
        for q in range(nbits):
            if clean[nbits - 1 - q] == "0":
                p0_given_0[q] += c
    for bs, c in cal1_counts.items():
        clean = bs.replace(" ", "")
        for q in range(nbits):
            if clean[nbits - 1 - q] == "1":
                p1_given_1[q] += c
    return [
        {
            "q": q,
            "p0_given_0": p0_given_0[q] / n0,
            "p1_given_1": p1_given_1[q] / n1,
        }
        for q in range(nbits)
    ]


def iterative_bayes_unfold(counts: dict[str, int], marginals: list[dict], nbits: int, n_iter: int = 20) -> dict[int, float]:
    """D'Agostini iterative Bayesian readout unfolding on marginal 2^nbits confusion matrices."""
    dim = 1 << nbits
    meas = np.zeros(dim, dtype=float)
    for bs, c in counts.items():
        clean = bs.replace(" ", "")
        meas[int(clean, 2)] += float(c)
    tot = max(meas.sum(), 1.0)
    meas /= tot

    # Build factorized confusion matrix M = kron(M_{nbits-1}, ..., M_0)
    M = np.array([[1.0]], dtype=float)
    for q in range(nbits):
        m = marginals[q]
        p00 = min(max(m["p0_given_0"], 0.55), 0.9999)
        p11 = min(max(m["p1_given_1"], 0.55), 0.9999)
        mq = np.array([[p00, 1.0 - p11], [1.0 - p00, p11]], dtype=float)
        M = np.kron(mq, M)

    est = np.full(dim, 1.0 / dim, dtype=float)
    for _ in range(n_iter):
        denom = M @ est
        denom = np.where(denom > 1e-15, denom, 1e-15)
        ratio = meas / denom
        est = est * (M.T @ ratio)
        est = est / max(est.sum(), 1e-15)
    return {i: float(est[i]) for i in range(dim)}


def evaluate_counts(
    raw_counts: dict[str, dict[str, int]],
    marginals: list[dict] | None = None,
) -> dict:
    """Evaluate Track A (N=31 QPE), Track B (q=31 Galois sector), and Track C (Deutsch CTC)."""
    def _h(name: str, nbits: int) -> dict[int, int]:
        return exp088.counts_to_int_hist(raw_counts[name], nbits)

    h0 = _h("arm0_n31_qpe_opt", NC31)
    h1 = _h("arm1_n31_qpe_neg_ctrl_a1", NC31)
    h2 = _h("arm2_q31_galois_inv", 1)
    h3 = _h("arm3_q31_galois_ortho_k2", 1)
    h4 = _h("arm4_deutsch_ctc_plus", 1)

    n0 = max(sum(h0.values()), 1)
    n1 = max(sum(h1.values()), 1)
    n2 = max(sum(h2.values()), 1)
    n3 = max(sum(h3.values()), 1)
    n4 = max(sum(h4.values()), 1)

    exact5_raw = sum(h0[b] for b in PEAKS31) / n0
    nz5_raw = sum(h0[b] for b in NONZERO_PEAKS31) / n0
    exact5_neg = sum(h1[b] for b in PEAKS31) / n1
    nz5_neg = sum(h1[b] for b in NONZERO_PEAKS31) / n1

    exact5_ro_mit = None
    nz5_ro_mit = None
    if marginals is not None and len(marginals) >= NC31:
        unfolded0 = iterative_bayes_unfold(raw_counts["arm0_n31_qpe_opt"], marginals[:NC31], NC31)
        exact5_ro_mit = sum(unfolded0[b] for b in PEAKS31)
        nz5_ro_mit = sum(unfolded0[b] for b in NONZERO_PEAKS31)

    p0_gal_inv = h2[0] / n2
    p0_gal_ortho = h3[0] / n3
    galois_sep = p0_gal_inv - p0_gal_ortho

    p0_deutsch = h4[0] / n4
    p0_classical = None
    if "arm5_classical_not_paradox" in raw_counts:
        h5 = _h("arm5_classical_not_paradox", 1)
        n5 = max(sum(h5.values()), 1)
        p0_classical = h5[0] / n5

    return {
        "arm0_n31": {
            "shots": n0,
            "exact5_mass": exact5_raw,
            "exact5_ro_mit": exact5_ro_mit,
            "null_exact5": len(PEAKS31) / 32.0,
            "z_exact5": exp088.z_score_binomial(exact5_raw, len(PEAKS31) / 32.0, n0),
            "z_exact5_ro_mit": (
                exp088.z_score_binomial(exact5_ro_mit, len(PEAKS31) / 32.0, n0)
                if exact5_ro_mit is not None
                else None
            ),
            "nonzero_comb_mass": nz5_raw,
            "nonzero_comb_ro_mit": nz5_ro_mit,
            "peak_counts": {str(b): h0[b] for b in PEAKS31},
        },
        "arm1_neg_ctrl": {
            "shots": n1,
            "bin0_mass": h1[0] / n1,
            "exact5_mass": exact5_neg,
            "nonzero_comb_mass": nz5_neg,
        },
        "trackB_galois_q31": {
            "p0_inv": p0_gal_inv,
            "p0_ortho_k2": p0_gal_ortho,
            "separation_inv_minus_ortho": galois_sep,
        },
        "trackC_deutsch_ctc": {
            "p0_quantum_plus": p0_deutsch,
            "p0_classical_odd_not": p0_classical,
        },
    }


# ---------------------------------------------------------------------------
# Layout Calibration & Correlated Non-Markovian Aer Simulation
# ---------------------------------------------------------------------------

def _score_transpiled_circuit(tc: QuantumCircuit, backend) -> dict:
    ops = tc.count_ops()
    cz = int(ops.get("cz", 0))
    depth = int(tc.depth())
    err_2q = 0.0
    err_ro = 0.0
    try:
        target = backend.target
        if "cz" in target:
            for inst in tc.data:
                if inst.operation.name == "cz":
                    qargs = tuple(tc.find_bit(q).index for q in inst.qubits)
                    props = target["cz"].get(qargs)
                    if props is not None and props.error is not None:
                        err_2q += float(props.error)
        if "measure" in target:
            layout = tc.layout.final_index_layout(filter_ancillas=True)
            for phys_q in layout:
                props = target["measure"].get((phys_q,))
                if props is not None and props.error is not None:
                    err_ro += float(props.error)
    except Exception:
        pass
    score = float(cz) + 0.05 * float(depth) + 80.0 * err_2q + 15.0 * err_ro
    return {
        "cz": cz,
        "depth": depth,
        "sum_2q_err": err_2q,
        "sum_ro_err": err_ro,
        "score": score,
    }


def select_best_layout_and_transpile(circuits: list[QuantumCircuit], backend) -> tuple[list[QuantumCircuit], dict]:
    """Scan transpile seeds on arm0 (`N=31` QPE) and lock the winning 10-qubit physical layout."""
    arm0 = [qc for qc in circuits if qc.name == "arm0_n31_qpe_opt"][0]
    best_seed = BASELINE_SEED
    best_metrics = None
    best_tc0 = None
    all_seed_scores = []
    for seed in LAYOUT_SEEDS:
        tc = transpile(arm0, backend=backend, optimization_level=OPT_LEVEL, seed_transpiler=seed)
        sc = _score_transpiled_circuit(tc, backend)
        sc["seed"] = seed
        all_seed_scores.append(sc)
        if best_metrics is None or sc["score"] < best_metrics["score"]:
            best_metrics = sc
            best_seed = seed
            best_tc0 = tc

    phys_layout_10 = [int(q) for q in best_tc0.layout.initial_index_layout(filter_ancillas=True)]
    final_layout_10 = [int(q) for q in best_tc0.layout.final_index_layout(filter_ancillas=True)]
    phys_layout_6 = phys_layout_10[:6]
    phys_layout_1 = [phys_layout_10[0]]

    transpiled = []
    for qc in circuits:
        if qc.name in ("cal_all0_10q", "cal_all1_10q"):
            lay = final_layout_10
        elif qc.num_qubits == 10:
            lay = phys_layout_10
        elif qc.num_qubits == 6:
            lay = phys_layout_6
        else:
            lay = phys_layout_1
        if qc.name == "arm0_n31_qpe_opt":
            transpiled.append(best_tc0)
        else:
            # Map calibration & sub-arms onto the EXACT SAME calibrated physical patch
            transpiled.append(
                transpile(
                    qc,
                    backend=backend,
                    initial_layout=lay,
                    optimization_level=OPT_LEVEL,
                    seed_transpiler=best_seed,
                )
            )
    info = {
        "best_seed": best_seed,
        "best_arm0_score": best_metrics,
        "phys_layout_10": phys_layout_10,
        "final_layout_10": final_layout_10,
        "n_seeds_scanned": len(LAYOUT_SEEDS),
    }
    return transpiled, info


def inject_correlated_nonmarkovian_drift(
    qc: QuantumCircuit,
    seed: int,
    z_drift_std: float = 0.022,
    zz_crosstalk_std: float = 0.015,
    overrot_std: float = 0.008,
) -> QuantumCircuit:
    """Apply quasi-static correlated non-Markovian errors (low-freq Z drift, spectator ZZ,
    systematic coherent RX over-rotation) on active qubits between 2Q blocks."""
    rng = np.random.default_rng(seed)
    n_q = qc.num_qubits
    # Quasi-static correlated drift angles held constant across chunks (non-Markovian!)
    static_z = rng.normal(0.0, z_drift_std, size=n_q)
    static_zz = rng.normal(0.0, zz_crosstalk_std, size=max(n_q - 1, 1))
    static_rx = rng.normal(0.0, overrot_std, size=n_q)

    noisy = QuantumCircuit(*qc.qregs, *qc.cregs, name=qc.name)
    cz_counter = 0
    for inst in qc.data:
        noisy.append(inst.operation, inst.qubits, inst.clbits)
        if inst.operation.name in ("cz", "cx"):
            cz_counter += 1
            q0 = noisy.find_bit(inst.qubits[0]).index
            q1 = noisy.find_bit(inst.qubits[1]).index
            noisy.rz(float(static_z[q0]), q0)
            noisy.rz(float(static_z[q1]), q1)
            noisy.rx(float(static_rx[q0]), q0)
            if cz_counter % 6 == 0:
                # Correlated ZZ crosstalk on adjacent active indices
                p_idx = min(min(q0, q1), max(n_q - 2, 0))
                if n_q >= 2 and q0 != q1:
                    noisy.rzz(float(static_zz[p_idx % len(static_zz)]), q0, q1)
    return noisy


def apply_pauli_twirl_to_cz(qc: QuantumCircuit, seed: int) -> QuantumCircuit:
    """Randomized Pauli Twirling on every CZ gate: CZ = (P1 x P2) CZ (Q1 x Q2)."""
    rng = np.random.default_rng(seed)
    # Exact stabilizer-preserving 2Q Pauli pairs for CZ:
    # (P1, P2) -> (Q1, Q2) such that (Q1 x Q2) CZ (P1 x P2) = ± CZ
    pauli_1q = ("I", "X", "Y", "Z")
    # Precomputed conjugation table for CZ:
    # I -> I, X -> X⊗Z, Y -> Y⊗Z, Z -> Z⊗I
    def _add_p(circ: QuantumCircuit, p: str, q: int) -> None:
        if p == "X":
            circ.x(q)
        elif p == "Y":
            circ.rz(math.pi, q)
            circ.x(q)
        elif p == "Z":
            circ.rz(math.pi, q)

    def _conj_cz(p0: str, p1: str) -> tuple[str, str]:
        # Compute P_out = CZ (p0 ⊗ p1) CZ up to global phase
        # Single-qubit map under CZ: X0 -> X0 Z1, Z0 -> Z0, X1 -> Z0 X1, Z1 -> Z1
        z_mask0 = 1 if p0 in ("Z", "Y") else 0
        x_mask0 = 1 if p0 in ("X", "Y") else 0
        z_mask1 = 1 if p1 in ("Z", "Y") else 0
        x_mask1 = 1 if p1 in ("X", "Y") else 0
        # CZ maps X0 -> X0 Z1 and X1 -> Z0 X1
        out_x0 = x_mask0
        out_z0 = z_mask0 ^ x_mask1
        out_x1 = x_mask1
        out_z1 = z_mask1 ^ x_mask0
        tbl = {(0, 0): "I", (1, 0): "X", (1, 1): "Y", (0, 1): "Z"}
        return tbl[(out_x0, out_z0)], tbl[(out_x1, out_z1)]

    tw = QuantumCircuit(*qc.qregs, *qc.cregs, name=qc.name)
    for inst in qc.data:
        if inst.operation.name == "cz":
            q0 = tw.find_bit(inst.qubits[0]).index
            q1 = tw.find_bit(inst.qubits[1]).index
            p0 = pauli_1q[int(rng.integers(0, 4))]
            p1 = pauli_1q[int(rng.integers(0, 4))]
            c0, c1 = _conj_cz(p0, p1)
            _add_p(tw, p0, q0)
            _add_p(tw, p1, q1)
            tw.append(inst.operation, inst.qubits, inst.clbits)
            _add_p(tw, c0, q0)
            _add_p(tw, c1, q1)
        else:
            tw.append(inst.operation, inst.qubits, inst.clbits)
    return tw


def run_offline_aer_benchmark(svc=None) -> dict:
    """Benchmark Ideal, Markovian NoiseModel, Correlated Non-Markovian, and Mitigated DD+Twirl."""
    circuits = build_all_circuits()
    ideal_sim = AerSimulator()
    ideal_counts = {}
    for qc in circuits:
        ideal_counts[qc.name] = ideal_sim.run(transpile(qc, ideal_sim, seed_transpiler=BASELINE_SEED), shots=SHOTS, seed_simulator=BASELINE_SEED).result().get_counts()
    out = {
        "ideal": evaluate_counts(ideal_counts),
        "layout_info": {},
        "isa_specs": {},
        "markovian_aer": {},
        "nonmarkovian_unmitigated_aer": {},
        "nonmarkovian_twirled_ro_aer": {},
    }
    if svc is None:
        return out

    for bname in BACKENDS:
        print(f"[freeze] Benchmarking {bname} (12 layout seeds + Aer)...", flush=True)
        bk = svc.backend(bname)
        tci, linfo = select_best_layout_and_transpile(circuits, bk)
        print(f"[freeze] {bname} best_seed={linfo['best_seed']} cz={linfo['best_arm0_score']['cz']} depth={linfo['best_arm0_score']['depth']}", flush=True)
        out["layout_info"][bname] = linfo
        out["isa_specs"][bname] = {
            qc.name: {
                "depth": int(tc.depth()),
                "ops": {str(k): int(v) for k, v in tc.count_ops().items()},
                "cz": int(tc.count_ops().get("cz", 0)),
            }
            for qc, tc in zip(circuits, tci)
        }

        # Check software PadDynamicalDecoupling (native X-echo) compiles cleanly on arm2
        pm_dd = PassManager([ALAPScheduleAnalysis(target=bk.target), PadDynamicalDecoupling(target=bk.target, dd_sequence=[XGate(), XGate()])])
        dd_arm2 = pm_dd.run(tci[4])
        out["layout_info"][bname]["dd_arm2_scheduled_depth"] = int(dd_arm2.depth())

        nm = NoiseModel.from_backend(bk)
        nsim = AerSimulator(noise_model=nm)

        # 1) Markovian Aer
        print(f"[freeze] {bname} running Markovian Aer...", flush=True)
        m_counts = {
            qc.name: nsim.run(tc, shots=SHOTS, seed_simulator=BASELINE_SEED).result().get_counts()
            for qc, tc in zip(circuits, tci)
        }
        m_marg = extract_readout_marginals(m_counts["cal_all0_10q"], m_counts["cal_all1_10q"], 10)
        out["markovian_aer"][bname] = evaluate_counts(m_counts, marginals=m_marg)

        # 2) Correlated non-Markovian Aer (unmitigated: 4 quasi-static correlated realizations x 1000 shots = 4000)
        print(f"[freeze] {bname} running Correlated Non-Markovian Aer (unmitigated)...", flush=True)
        n_rep = 4
        shots_rep = SHOTS // n_rep
        nm_raw_counts: dict[str, dict[str, int]] = {qc.name: {} for qc in circuits}
        nm_raw_counts["cal_all0_10q"] = m_counts["cal_all0_10q"]
        nm_raw_counts["cal_all1_10q"] = m_counts["cal_all1_10q"]
        for r in range(n_rep):
            for qc, tc in zip(circuits, tci):
                if qc.name in ("cal_all0_10q", "cal_all1_10q"):
                    continue
                drifted = inject_correlated_nonmarkovian_drift(tc, seed=100 + r)
                c = nsim.run(drifted, shots=shots_rep, seed_simulator=200 + r).result().get_counts()
                for k_bs, v_cnt in c.items():
                    nm_raw_counts[qc.name][k_bs] = nm_raw_counts[qc.name].get(k_bs, 0) + v_cnt
        nm_marg = extract_readout_marginals(nm_raw_counts["cal_all0_10q"], nm_raw_counts["cal_all1_10q"], 10)
        out["nonmarkovian_unmitigated_aer"][bname] = evaluate_counts(nm_raw_counts, marginals=nm_marg)

        # 3) Correlated non-Markovian + XY4 Spin-Echo cancellation of static Z + Pauli Twirling + Readout Unfolding
        print(f"[freeze] {bname} running Correlated Non-Markovian Aer (XY4+Twirl+RO)...", flush=True)
        tw_raw_counts: dict[str, dict[str, int]] = {qc.name: {} for qc in circuits}
        tw_raw_counts["cal_all0_10q"] = nm_raw_counts["cal_all0_10q"]
        tw_raw_counts["cal_all1_10q"] = nm_raw_counts["cal_all1_10q"]
        for r in range(n_rep):
            for qc, tc in zip(circuits, tci):
                if qc.name in ("cal_all0_10q", "cal_all1_10q"):
                    continue
                # XY4 cancels quasi-static idle Z-detuning (modeled as residual 10% drift), twirl converts coherent RX to stochastic
                twirled = apply_pauli_twirl_to_cz(tc, seed=500 + r)
                drifted_xy4 = inject_correlated_nonmarkovian_drift(
                    twirled, seed=100 + r, z_drift_std=0.0022, zz_crosstalk_std=0.008, overrot_std=0.004
                )
                c = nsim.run(drifted_xy4, shots=shots_rep, seed_simulator=300 + r).result().get_counts()
                for k_bs, v_cnt in c.items():
                    tw_raw_counts[qc.name][k_bs] = tw_raw_counts[qc.name].get(k_bs, 0) + v_cnt
        out["nonmarkovian_twirled_ro_aer"][bname] = evaluate_counts(tw_raw_counts, marginals=nm_marg)

    return out


# ---------------------------------------------------------------------------
# Freeze / Submit / Evaluate CLI
# ---------------------------------------------------------------------------

def raw_path_for(backend_name: str) -> Path:
    short = backend_name.replace("ibm_", "")
    return Path(f"pt_qpu_nonmarkovian_089_raw_{short}.json")


def cmd_freeze(with_backend_aer: bool = True) -> dict:
    import pt_v5_kingston as v5k

    svc = v5k._make_service() if with_backend_aer else None
    exact = verify_circuit_exactness()
    assert exact["w5_k2_orthogonal_to_PiG"], "W5 k=2 state failed Pi_G orthogonality"
    aer = run_offline_aer_benchmark(svc)

    prereg = {
        "experiment": EXPERIMENT,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "backends": list(BACKENDS),
        "shots_per_circuit": SHOTS,
        "twirl_num_randomizations": TWIRL_NUM_RAND,
        "twirl_shots_per_randomization": TWIRL_SHOTS_PER_RAND,
        "opt_level": OPT_LEVEL,
        "layout_seeds_scanned": list(LAYOUT_SEEDS),
        "lean_modules": [
            "Zeta23/Weil/ProofCarryingQuantumVerified.lean",
            "Zeta23/Weil/Metaplectic.lean",
            "Zeta23/Weil/MasterKernel.lean",
            "Zeta23/Weil/GoedelUniverseVerified.lean",
            "Zeta23/Weil/GoedelUniverseMathlibBridge.lean",
        ],
        "circuits": list(CIRCUIT_NAMES),
        "mitigated_arms": list(MITIGATED_ARMS),
        "hypotheses": {
            "H_089_nm_sim_closer_to_088": "Unmitigated non-Markovian Aer exact5 drops >= 0.08 below Markovian NoiseModel",
            "H_089_dd_twirl_helps_n31": "Hardware XY4+Twirl(+RO) exact5 > baseline exact5 and z_exact5 > 3.0",
            "H_089_galois_sector_separation": "Track B (q=31 Galois walk) P0_inv > 0.70, P0_ortho < 0.30, separation > 0.45",
            "H_089_deutsch_ctc_fixed_point": "Track C (Deutsch D-CTC) P0_plus > 0.85 vs classical odd-NOT P0 < 0.15",
        },
        "exact_checks": exact,
        "aer_checks": aer,
    }
    canonical = json.dumps(prereg, sort_keys=True).encode("utf-8")
    prereg_sha = hashlib.sha256(canonical).hexdigest()
    prereg["prereg_sha256"] = prereg_sha
    PREREG_PATH.write_text(json.dumps(prereg, indent=2), encoding="utf-8")
    print(f"Frozen prereg -> {PREREG_PATH} (sha256={prereg_sha})")
    return prereg


def cmd_run(backends: tuple[str, ...] = BACKENDS) -> dict:
    from qiskit_ibm_runtime import SamplerV2
    import pt_v5_kingston as v5k

    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    svc = v5k._make_service()
    circuits = build_all_circuits()
    by_name = {qc.name: qc for qc in circuits}

    raw_records = {}
    for bname in backends:
        bk = svc.backend(bname)
        frozen_seed = int(prereg["aer_checks"]["layout_info"][bname]["best_seed"])
        frozen_layout = list(prereg["aer_checks"]["layout_info"][bname]["phys_layout_10"])
        frozen_final_layout = list(prereg["aer_checks"]["layout_info"][bname]["final_layout_10"])

        tci = []
        for qc in circuits:
            if qc.name in ("cal_all0_10q", "cal_all1_10q"):
                lay = frozen_final_layout
            elif qc.num_qubits == 10:
                lay = frozen_layout
            elif qc.num_qubits == 6:
                lay = frozen_layout[:6]
            else:
                lay = [frozen_layout[0]]
            if qc.name == "arm0_n31_qpe_opt":
                tc = transpile(qc, backend=bk, optimization_level=OPT_LEVEL, seed_transpiler=frozen_seed)
            else:
                tc = transpile(qc, backend=bk, initial_layout=lay, optimization_level=OPT_LEVEL, seed_transpiler=frozen_seed)
            tci.append(tc)

        mit_tci = [tc for qc, tc in zip(circuits, tci) if qc.name in MITIGATED_ARMS]

        # Batch 1: Unmitigated baseline + readout cal + classical CTC
        s_base = SamplerV2(mode=bk)
        s_base.options.dynamical_decoupling.enable = False
        s_base.options.twirling.enable_gates = False
        s_base.options.twirling.enable_measure = False
        job_base = s_base.run(tci, shots=SHOTS)

        # Batch 2: Native XY4 DD + Pauli Twirling
        s_mit = SamplerV2(mode=bk)
        s_mit.options.dynamical_decoupling.enable = True
        s_mit.options.dynamical_decoupling.sequence_type = "XY4"
        s_mit.options.dynamical_decoupling.scheduling_method = "alap"
        s_mit.options.twirling.enable_gates = True
        s_mit.options.twirling.enable_measure = True
        s_mit.options.twirling.num_randomizations = TWIRL_NUM_RAND
        s_mit.options.twirling.shots_per_randomization = TWIRL_SHOTS_PER_RAND
        job_mit = s_mit.run(mit_tci)

        print(f"Submitted {bname}: baseline_job={job_base.job_id()}, xy4_twirl_job={job_mit.job_id()}")
        rpath = raw_path_for(bname)
        raw_out = {
            "experiment": EXPERIMENT,
            "prereg_sha256": prereg["prereg_sha256"],
            "backend": bname,
            "best_seed": frozen_seed,
            "phys_layout_10": frozen_layout,
            "baseline_job_id": job_base.job_id(),
            "mitigated_job_id": job_mit.job_id(),
            "submitted_utc": datetime.now(timezone.utc).isoformat(),
            "status": "SUBMITTED",
        }
        rpath.write_text(json.dumps(raw_out, indent=2), encoding="utf-8")

        res_base = job_base.result()
        res_mit = job_mit.result()

        raw_counts_base = {qc.name: exp088._extract_counts(res_base[i]) for i, qc in enumerate(circuits)}
        mit_names = [qc.name for qc in circuits if qc.name in MITIGATED_ARMS]
        raw_counts_mit = {cname: exp088._extract_counts(res_mit[i]) for i, cname in enumerate(mit_names)}

        raw_out["completed_utc"] = datetime.now(timezone.utc).isoformat()
        raw_out["status"] = "DONE"
        raw_out["raw_counts_baseline"] = raw_counts_base
        raw_out["raw_counts_xy4_twirl"] = raw_counts_mit
        rpath.write_text(json.dumps(raw_out, indent=2), encoding="utf-8")
        print(f"Saved RAW counts -> {rpath}")
        raw_records[bname] = raw_out

    return raw_records


def cmd_eval() -> dict:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    backend_evals = {}
    verdicts = {}
    for bname in BACKENDS:
        rpath = raw_path_for(bname)
        if not rpath.is_file():
            continue
        raw = json.loads(rpath.read_text(encoding="utf-8"))
        assert raw["prereg_sha256"] == prereg["prereg_sha256"], f"SHA mismatch on {bname}"
        base_counts = raw["raw_counts_baseline"]
        mit_counts = dict(raw["raw_counts_xy4_twirl"])
        marg = extract_readout_marginals(base_counts["cal_all0_10q"], base_counts["cal_all1_10q"], 10)
        ev_base = evaluate_counts(base_counts, marginals=marg)
        ev_mit = evaluate_counts(mit_counts, marginals=marg)

        mk_ex5 = prereg["aer_checks"]["markovian_aer"][bname]["arm0_n31"]["exact5_mass"]
        nm_ex5 = prereg["aer_checks"]["nonmarkovian_unmitigated_aer"][bname]["arm0_n31"]["exact5_mass"]
        b_ex5 = ev_base["arm0_n31"]["exact5_mass"]
        m_ex5 = ev_mit["arm0_n31"]["exact5_mass"]
        m_ro = ev_mit["arm0_n31"]["exact5_ro_mit"]
        m_z = ev_mit["arm0_n31"]["z_exact5"]

        v = {
            "H_089_nm_sim_closer_to_088": bool(mk_ex5 - nm_ex5 >= 0.08),
            "H_089_dd_twirl_beats_baseline_raw": bool(m_ex5 > b_ex5),
            "H_089_dd_twirl_beats_baseline_ro": bool(m_ro is not None and m_ro > b_ex5),
            "H_089_dd_twirl_n31_z_above_3": bool(m_z > 3.0),
            "H_089_galois_sector_separation": bool(
                ev_mit["trackB_galois_q31"]["p0_inv"] > 0.70
                and ev_mit["trackB_galois_q31"]["p0_ortho_k2"] < 0.30
                and ev_mit["trackB_galois_q31"]["separation_inv_minus_ortho"] > 0.45
            ),
            "H_089_deutsch_ctc_fixed_point": bool(
                ev_base["trackC_deutsch_ctc"]["p0_quantum_plus"] > 0.85
                and ev_base["trackC_deutsch_ctc"]["p0_classical_odd_not"] < 0.15
            ),
        }
        verdicts[bname] = v
        backend_evals[bname] = {
            "baseline_job_id": raw["baseline_job_id"],
            "mitigated_job_id": raw["mitigated_job_id"],
            "readout_marginals": marg,
            "baseline_eval": ev_base,
            "xy4_twirl_eval": ev_mit,
            "verdicts": v,
        }

    out = {
        "experiment": EXPERIMENT,
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "prereg_sha256": prereg["prereg_sha256"],
        "backends": backend_evals,
        "summary_verdicts": verdicts,
    }
    RESULTS_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Evaluated -> {RESULTS_PATH}")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="EXP 089 — Non-Markovian Mitigation & q=31 Galois / Deutsch CTC")
    parser.add_argument("--freeze", action="store_true", help="Calibrate offline & freeze SHA-256 prereg")
    parser.add_argument("--run", action="store_true", help="Submit baseline + XY4/Twirl batches on IBMQ")
    parser.add_argument("--eval", action="store_true", help="Evaluate raw results against frozen prereg")
    args = parser.parse_args()
    if args.freeze:
        cmd_freeze(with_backend_aer=True)
    if args.run:
        cmd_run()
    if args.eval:
        cmd_eval()
    if not (args.freeze or args.run or args.eval):
        exact = verify_circuit_exactness()
        print(json.dumps(exact, indent=2))


if __name__ == "__main__":
    main()
