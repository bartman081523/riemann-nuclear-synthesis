"""EXPERIMENT 088 — Proof-Carrying Quantum Symmetry & Mersenne-31 Dual-QPU Run.

Connects our Lean 4 + Mathlib certificates directly to live IBMQ execution on
BOTH 156-qubit Heron processors (`ibm_fez` and `ibm_kingston`):

1. Lean-4 Trust-Level-0 certificates (`Zeta23/Weil/ProofCarryingQuantumVerified.lean`):
   - Exact Mersenne N = 31 (nw = 5) modular-shift identity: for all k in {1..4}
     and x in 0..31, (2^k * x mod 31, fixing 31) == 5-bit left rotation rotl5(k, x).
   - Single-cycle 4-SWAP compression (`swapCycle5`): because gcd(k, 5) = 1 for all
     k in {1..4}, every U_{2,31}^{2^j} compiles to a SINGLE 4-CSWAP 5-cycle instead of
     repeating k shifts -> ~354 CZ gates (well inside the 1221 CZ budget, vs ~1937+ CZ
     for a single dense 5-qubit QSD unitary).
   - Order r = ord_{31}(2) = 5 -> nearest integer nc=5 QPE comb [0, 6, 13, 19, 26].
   - Anchor N = 15, a = 4 (r = 2, bins [0, 8]), tied to EXP 084 (0.9187 on ibm_fez).

2. Mathlib certificates (`Zeta23/Weil/QuantumChannelMathlibBridge.lean`):
   - `IsStarProjection` and `Matrix.trace` are strictly invariant under arbitrary
     unitary conjugations `U * P * star U`, and permutation oracles induce unitary
     matrices in `unitary (Matrix n n ℂ)`.
   - Arms `arm2_starproj_conj_shallow` vs `arm3_starproj_conj_deep` prepare the same
     4-qubit entangled Star-Projector P under shallow vs 3-layer non-commuting
     unitary conjugation U_k across a transpiler barrier, quantifying physical CZ
     breaking of an exact Mathlib equivalence on real QPU hardware.

Strict Raw-First Protocol:
  1. `--freeze`: Verify exact operator identities & Aer ideal/noisy controls, compute
     ISA-transpiled gate counts on each backend, and freeze prereg JSON with SHA-256.
  2. `--run`: Transpile identically (optimization_level=3, seed_transpiler=7), submit
     one batched 5-circuit SamplerV2 job per backend (`ibm_fez`, `ibm_kingston`), and
     persist raw counts + job IDs BEFORE any verdict evaluation.
  3. `--eval`: Recompute all metrics against the frozen prereg rules.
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
from qiskit.circuit.library import QFTGate
from qiskit.quantum_info import Operator
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel

EXPERIMENT = "EXPERIMENT 088"
BACKENDS = ("ibm_fez", "ibm_kingston")
SHOTS = 4000
TRANSPILE_SEED = 7
OPT_LEVEL = 3

# Lean-certified discrete parameters (ProofCarryingQuantumVerified.lean)
N31 = 31
A31 = 2
NW31 = 5
NC31 = 5
ORDER31 = 5
PEAKS31 = (0, 6, 13, 19, 26)
NONZERO_PEAKS31 = (6, 13, 19, 26)

N15 = 15
A15 = 4
NW15 = 4
NC15 = 4
PEAKS15 = (0, 8)

STAR_PROJ_QUBITS = 4

PREREG_PATH = Path("pt_qpu_proof_carrying_088_prereg.json")
RESULTS_PATH = Path("pt_qpu_proof_carrying_088_results.json")

CIRCUIT_NAMES = (
    "arm0_n31_qpe_structural",
    "arm1_n31_qpe_neg_ctrl_a1",
    "arm2_starproj_conj_shallow",
    "arm3_starproj_conj_deep",
    "arm4_n15_qpe_structural_anchor",
)


def raw_path_for(backend_name: str) -> Path:
    suffix = backend_name.replace("ibm_", "")
    return Path(f"pt_qpu_proof_carrying_088_raw_{suffix}.json")


# ---------------------------------------------------------------------------
# Discrete Arithmetic & Lean-Certified Circuit Builders
# ---------------------------------------------------------------------------

def rotl5(k: int, x: int) -> int:
    s = k % 5
    return ((x * (1 << s)) % 32) + (x // (1 << (5 - s)))


def swap_cycle5_indices(k: int) -> list[tuple[int, int]]:
    """Return 4 SWAP pairs for single-cycle U_{2^k, 31} matching Lean `swapCycle5`."""
    k_mod = k % 5
    if k_mod == 0:
        return []
    c = [(i * k_mod) % 5 for i in range(5)]
    return [(c[i], c[i - 1]) for i in range(4, 0, -1)]


def build_n31_work_unitary(k: int) -> QuantumCircuit:
    qc = QuantumCircuit(NW31, name=f"U31_pow2_{k}")
    for a, b in swap_cycle5_indices(k):
        qc.swap(a, b)
    return qc


def build_arm0_n31_qpe() -> QuantumCircuit:
    qc = QuantumCircuit(NC31 + NW31, NC31, name="arm0_n31_qpe_structural")
    qc.x(NC31)  # |x = 1> on work register
    qc.h(range(NC31))
    for j in range(NC31):
        k = pow(2, j, 5)
        for a, b in swap_cycle5_indices(k):
            qc.cswap(j, NC31 + a, NC31 + b)
    qc.append(QFTGate(NC31).inverse(), range(NC31))
    qc.measure(range(NC31), range(NC31))
    return qc


def build_arm1_n31_neg_ctrl() -> QuantumCircuit:
    """Identity oracle control (a = 1, r = 1): same H + IQFT + readout baseline."""
    qc = QuantumCircuit(NC31 + NW31, NC31, name="arm1_n31_qpe_neg_ctrl_a1")
    qc.x(NC31)
    qc.h(range(NC31))
    qc.barrier()
    qc.append(QFTGate(NC31).inverse(), range(NC31))
    qc.measure(range(NC31), range(NC31))
    return qc


def build_starproj_conj_arm(depth_layers: int, name: str) -> QuantumCircuit:
    """Prepare 4-qubit GHZ Star-Projector P = |psi><psi|, conjugate by U (with barrier),
    uncompute U* and P-basis so ideal return probability P(|0000>) = 1.000."""
    n = STAR_PROJ_QUBITS
    qc = QuantumCircuit(n, n, name=name)
    # Prepare |psi> = (|0000> + |1111>)/sqrt(2)
    qc.h(0)
    for q in range(n - 1):
        qc.cx(q, q + 1)

    # Unitary conjugation U: always include Hadamard layer so shallow != trivial 0
    u_circ = QuantumCircuit(n)
    u_circ.h(range(n))
    for d in range(depth_layers):
        for q in range(n - 1):
            u_circ.cx(q, q + 1)
            u_circ.rz(0.37 * (d + 1), q + 1)
        u_circ.h(range(n))

    qc.compose(u_circ, inplace=True)
    qc.barrier()
    qc.compose(u_circ.inverse(), inplace=True)

    # Uncompute P-projector basis
    for q in range(n - 2, -1, -1):
        qc.cx(q, q + 1)
    qc.h(0)
    qc.measure(range(n), range(n))
    return qc


def build_arm4_n15_anchor() -> QuantumCircuit:
    """EXP 084 anchor: N=15, a=4 (r=2, peaks at {0, 8}) via 2-shift Fredkin swaps."""
    qc = QuantumCircuit(NC15 + NW15, NC15, name="arm4_n15_qpe_structural_anchor")
    qc.x(NC15)
    qc.h(range(NC15))
    # For j=0 only: 4^{2^0} mod 15 = 4 (two left shifts -> swaps (0,2), (1,3));
    # for j>=1: 4^{2^j} mod 15 = 1 (identity).
    for _ in range(2):
        qc.cswap(0, NC15 + 3, NC15 + 2)
        qc.cswap(0, NC15 + 2, NC15 + 1)
        qc.cswap(0, NC15 + 1, NC15 + 0)
    qc.append(QFTGate(NC15).inverse(), range(NC15))
    qc.measure(range(NC15), range(NC15))
    return qc


def build_all_circuits() -> list[QuantumCircuit]:
    return [
        build_arm0_n31_qpe(),
        build_arm1_n31_neg_ctrl(),
        build_starproj_conj_arm(depth_layers=0, name="arm2_starproj_conj_shallow"),
        build_starproj_conj_arm(depth_layers=3, name="arm3_starproj_conj_deep"),
        build_arm4_n15_anchor(),
    ]


# ---------------------------------------------------------------------------
# Algebraic Verification & Distribution Metrics
# ---------------------------------------------------------------------------

def verify_lean_circuit_equivalences() -> dict:
    """Verify exact Qiskit Operator equality against Lean-certified permutations."""
    n31_matches = {}
    for k in (1, 2, 3, 4):
        op = Operator(build_n31_work_unitary(k)).data
        perm = np.zeros((32, 32), dtype=complex)
        a = pow(2, k, 31)
        for x in range(32):
            y = ((a * x) % 31) if x < 31 else 31
            perm[y, x] = 1.0
        n31_matches[str(k)] = bool(np.allclose(op, perm) and np.allclose(op @ op.conj().T, np.eye(32)))

    qc15 = QuantumCircuit(NW15)
    for _ in range(2):
        for a_q, b_q in ((3, 2), (2, 1), (1, 0)):
            qc15.swap(a_q, b_q)
    op15 = Operator(qc15).data
    perm15 = np.zeros((16, 16), dtype=complex)
    for x in range(16):
        y = ((4 * x) % 15) if x < 15 else 15
        perm15[y, x] = 1.0
    n15_match = bool(np.allclose(op15, perm15) and np.allclose(op15 @ op15.conj().T, np.eye(16)))

    return {
        "n31_cycle_unitaries_exact": n31_matches,
        "all_n31_exact": all(n31_matches.values()),
        "n15_anchor_unitary_exact": n15_match,
    }


def counts_to_int_hist(counts: dict[str, int], nbits: int) -> dict[int, int]:
    hist = {i: 0 for i in range(1 << nbits)}
    for bs, c in counts.items():
        clean = bs.replace(" ", "")
        hist[int(clean, 2)] += int(c)
    return hist


def z_score_binomial(p_obs: float, p_null: float, n: int) -> float:
    denom = math.sqrt(p_null * (1.0 - p_null) / max(n, 1))
    return (p_obs - p_null) / denom if denom > 0 else 0.0


def evaluate_backend_counts(raw_counts: dict[str, dict[str, int]]) -> dict:
    """Compute exact metrics and preregistered hypotheses from raw bitstring counts."""
    h0 = counts_to_int_hist(raw_counts["arm0_n31_qpe_structural"], NC31)
    h1 = counts_to_int_hist(raw_counts["arm1_n31_qpe_neg_ctrl_a1"], NC31)
    h2 = counts_to_int_hist(raw_counts["arm2_starproj_conj_shallow"], STAR_PROJ_QUBITS)
    h3 = counts_to_int_hist(raw_counts["arm3_starproj_conj_deep"], STAR_PROJ_QUBITS)
    h4 = counts_to_int_hist(raw_counts["arm4_n15_qpe_structural_anchor"], NC15)

    n0 = max(sum(h0.values()), 1)
    n1 = max(sum(h1.values()), 1)
    n2 = max(sum(h2.values()), 1)
    n3 = max(sum(h3.values()), 1)
    n4 = max(sum(h4.values()), 1)

    exact5_arm0 = sum(h0[b] for b in PEAKS31) / n0
    nz5_arm0 = sum(h0[b] for b in NONZERO_PEAKS31) / n0
    comb_pm1_arm0 = sum(
        h0[(b + d) % 32]
        for b in PEAKS31
        for d in (-1, 0, 1)
    )
    # Deduplicate ±1 bins cleanly
    comb_pm1_bins = sorted({(b + d) % 32 for b in PEAKS31 for d in (-1, 0, 1)})
    comb_pm1_arm0 = sum(h0[b] for b in comb_pm1_bins) / n0

    bin0_arm1 = h1[0] / n1
    nz5_arm1 = sum(h1[b] for b in NONZERO_PEAKS31) / n1

    f0_shallow = h2[0] / n2
    f0_deep = h3[0] / n3
    delta_f_starproj = f0_shallow - f0_deep

    peak_n15 = sum(h4[b] for b in PEAKS15) / n4

    verdicts = {
        "H_088_A1_n31_comb_above_025": bool(exact5_arm0 > 0.25),
        "H_088_A2_n31_kickback_vs_negctrl": bool(nz5_arm0 > nz5_arm1 + 0.15),
        "H_088_B1_starproj_shallow_above_080": bool(f0_shallow > 0.80),
        "H_088_B2_starproj_symmetry_breaking": bool(f0_shallow > f0_deep),
        "H_088_anchor_n15_above_085": bool(peak_n15 > 0.85),
    }

    return {
        "arm0_n31": {
            "shots": n0,
            "exact5_mass": exact5_arm0,
            "null_exact5": len(PEAKS31) / 32.0,
            "z_exact5": z_score_binomial(exact5_arm0, len(PEAKS31) / 32.0, n0),
            "nonzero_comb_mass": nz5_arm0,
            "comb_pm1_mass": comb_pm1_arm0,
            "peak_counts": {str(b): h0[b] for b in PEAKS31},
        },
        "arm1_neg_ctrl": {
            "shots": n1,
            "bin0_mass": bin0_arm1,
            "nonzero_comb_mass": nz5_arm1,
        },
        "arm2_starproj_shallow": {
            "shots": n2,
            "f0_fidelity": f0_shallow,
        },
        "arm3_starproj_deep": {
            "shots": n3,
            "f0_fidelity": f0_deep,
            "delta_f_shallow_minus_deep": delta_f_starproj,
        },
        "arm4_n15_anchor": {
            "shots": n4,
            "peak_mass": peak_n15,
            "z_vs_null": z_score_binomial(peak_n15, 2.0 / 16.0, n4),
            "peak_counts": {str(b): h4[b] for b in PEAKS15},
        },
        "verdicts": verdicts,
        "all_passed": all(verdicts.values()),
    }


def run_aer_checks(svc=None) -> dict:
    """Run ideal Aer and (when service provided) per-backend NoiseModel checks."""
    circuits = build_all_circuits()
    ideal = AerSimulator()
    ideal_counts = {}
    for qc in circuits:
        t = transpile(qc, ideal, seed_transpiler=TRANSPILE_SEED)
        ideal_counts[qc.name] = ideal.run(t, shots=SHOTS, seed_simulator=TRANSPILE_SEED).result().get_counts()
    out = {"ideal": evaluate_backend_counts(ideal_counts), "isa_specs": {}, "noisy_aer": {}}

    if svc is not None:
        for bname in BACKENDS:
            bk = svc.backend(bname)
            tci = transpile(circuits, backend=bk, optimization_level=OPT_LEVEL, seed_transpiler=TRANSPILE_SEED)
            out["isa_specs"][bname] = {
                qc.name: {
                    "depth": int(tc.depth()),
                    "ops": {str(k): int(v) for k, v in tc.count_ops().items()},
                    "cz": int(tc.count_ops().get("cz", 0)),
                }
                for qc, tc in zip(circuits, tci)
            }
            nm = NoiseModel.from_backend(bk)
            nsim = AerSimulator(noise_model=nm)
            ncounts = {
                qc.name: nsim.run(tc, shots=SHOTS, seed_simulator=TRANSPILE_SEED).result().get_counts()
                for qc, tc in zip(circuits, tci)
            }
            out["noisy_aer"][bname] = evaluate_backend_counts(ncounts)
    return out


# ---------------------------------------------------------------------------
# Freeze / Submit / Evaluate CLI
# ---------------------------------------------------------------------------

def cmd_freeze(with_backend_aer: bool = True) -> dict:
    import pt_v5_kingston as v5k

    svc = v5k._make_service() if with_backend_aer else None
    lean_eq = verify_lean_circuit_equivalences()
    assert lean_eq["all_n31_exact"] and lean_eq["n15_anchor_unitary_exact"]
    aer = run_aer_checks(svc)

    prereg = {
        "experiment": EXPERIMENT,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "backends": list(BACKENDS),
        "shots_per_circuit": SHOTS,
        "opt_level": OPT_LEVEL,
        "transpile_seed": TRANSPILE_SEED,
        "lean_modules": [
            "Zeta23/Weil/ProofCarryingQuantumVerified.lean",
            "Zeta23/Weil/QuantumChannelMathlibBridge.lean",
        ],
        "lean_equivalences_verified": lean_eq,
        "circuits": list(CIRCUIT_NAMES),
        "n31_peaks_nc5": list(PEAKS31),
        "n31_nonzero_peaks": list(NONZERO_PEAKS31),
        "n15_peaks_nc4": list(PEAKS15),
        "hypotheses": {
            "H_088_A1": "arm0 exact5_mass > 0.25 (null 0.15625)",
            "H_088_A2": "arm0 nonzero_comb_mass > arm1 nonzero_comb_mass + 0.15",
            "H_088_B1": "arm2 f0_fidelity > 0.80",
            "H_088_B2": "arm2 f0_fidelity > arm3 f0_fidelity (physical CZ symmetry breaking)",
            "H_088_anchor": "arm4 n15 peak_mass > 0.85",
        },
        "aer_checks": aer,
    }
    canonical = json.dumps(prereg, sort_keys=True).encode("utf-8")
    prereg_sha = hashlib.sha256(canonical).hexdigest()
    prereg["prereg_sha256"] = prereg_sha
    PREREG_PATH.write_text(json.dumps(prereg, indent=2), encoding="utf-8")
    print(f"Frozen prereg -> {PREREG_PATH} (sha256={prereg_sha})")
    return prereg


def _extract_counts(pub_result) -> dict[str, int]:
    """Robustly extract measured classical register bitstrings from SamplerV2 PubResult."""
    data = pub_result.data
    for attr in ("c", "meas"):
        if hasattr(data, attr):
            return dict(getattr(data, attr).get_counts())
    fields = list(vars(data).keys())
    return dict(getattr(data, fields[0]).get_counts())


def cmd_run(backends: tuple[str, ...] = BACKENDS) -> dict:
    from qiskit_ibm_runtime import SamplerV2
    import pt_v5_kingston as v5k

    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    svc = v5k._make_service()
    circuits = build_all_circuits()

    raw_records = {}
    for bname in backends:
        bk = svc.backend(bname)
        tci = transpile(circuits, backend=bk, optimization_level=OPT_LEVEL, seed_transpiler=TRANSPILE_SEED)
        isa_actual = {
            qc.name: {
                "depth": int(tc.depth()),
                "ops": {str(k): int(v) for k, v in tc.count_ops().items()},
                "cz": int(tc.count_ops().get("cz", 0)),
            }
            for qc, tc in zip(circuits, tci)
        }
        # Cross-check CZ count against frozen prereg ISA gate if present
        frozen_isa = prereg.get("aer_checks", {}).get("isa_specs", {}).get(bname)
        if frozen_isa:
            for cname in CIRCUIT_NAMES:
                assert isa_actual[cname]["cz"] == frozen_isa[cname]["cz"], (
                    f"ISA gate mismatch on {bname}/{cname}: {isa_actual[cname]['cz']} != {frozen_isa[cname]['cz']}"
                )

        sampler = SamplerV2(mode=bk)
        job = sampler.run(tci, shots=SHOTS)
        job_id = job.job_id()
        print(f"Submitted {bname}: job_id={job_id}")
        raw_out = {
            "experiment": EXPERIMENT,
            "prereg_sha256": prereg["prereg_sha256"],
            "backend": bname,
            "job_id": job_id,
            "submitted_utc": datetime.now(timezone.utc).isoformat(),
            "shots": SHOTS,
            "isa_actual": isa_actual,
            "status": "SUBMITTED",
        }
        rpath = raw_path_for(bname)
        rpath.write_text(json.dumps(raw_out, indent=2), encoding="utf-8")

        res = job.result()
        counts = {qc.name: _extract_counts(res[idx]) for idx, qc in enumerate(circuits)}
        raw_out["completed_utc"] = datetime.now(timezone.utc).isoformat()
        raw_out["status"] = "COMPLETED"
        raw_out["counts"] = counts
        raw_out["counts_md5"] = hashlib.md5(json.dumps(counts, sort_keys=True).encode()).hexdigest()
        rpath.write_text(json.dumps(raw_out, indent=2), encoding="utf-8")
        print(f"Saved raw counts -> {rpath} (md5={raw_out['counts_md5']})")
        raw_records[bname] = raw_out

    return raw_records


def cmd_eval() -> dict:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    per_backend = {}
    for bname in BACKENDS:
        rpath = raw_path_for(bname)
        raw = json.loads(rpath.read_text(encoding="utf-8"))
        assert raw["prereg_sha256"] == prereg["prereg_sha256"]
        ev = evaluate_backend_counts(raw["counts"])
        ev["job_id"] = raw["job_id"]
        ev["counts_md5"] = raw["counts_md5"]
        ev["isa_actual"] = raw["isa_actual"]
        per_backend[bname] = ev

    cross_passed = all(per_backend[b]["all_passed"] for b in BACKENDS)
    results = {
        "experiment": EXPERIMENT,
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "prereg_sha256": prereg["prereg_sha256"],
        "backends": per_backend,
        "dual_backend_all_passed": cross_passed,
    }
    RESULTS_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Evaluated EXP 088 -> {RESULTS_PATH} (dual_backend_all_passed={cross_passed})")
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--freeze", action="store_true")
    p.add_argument("--run", action="store_true")
    p.add_argument("--eval", action="store_true")
    args = p.parse_args()
    if args.freeze:
        cmd_freeze(with_backend_aer=True)
    if args.run:
        cmd_run()
    if args.eval:
        cmd_eval()
