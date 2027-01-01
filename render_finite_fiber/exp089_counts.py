"""One strict source for measured EXP-089 histogram data across sound and image.

Model distributions, readout-corrected aggregate values and measured raw counts
are different evidence classes. Only the canonical bundled shot archives enter
this loader. No external credential, API or hardware submission is used.
"""
from pathlib import Path
import hashlib
import json

PEAK_BINS = (0, 6, 13, 19, 26)
MARKOV_RAW = {"fez": .4195, "kingston": .50225}
MARKOV_RO = {"fez": .43079, "kingston": .52477}


def decode_counts(counts, width):
    """Integer counts, exact width binary encoding or canonical decimal index."""
    if not isinstance(counts, dict) or not counts:
        raise ValueError("empty or invalid count histogram")
    out = [0] * (1 << width)
    seen = set()
    for key, value in counts.items():
        kc = str(key).strip()
        if len(kc) == width and set(kc) <= {"0", "1"}:
            idx = int(kc, 2)
        elif kc.isdecimal() and str(int(kc)) == kc:
            idx = int(kc)
        else:
            raise ValueError(f"invalid {width}-bit index: {key!r}")
        if (not 0 <= idx < len(out) or idx in seen or
                isinstance(value, bool) or not isinstance(value, int) or value < 0):
            raise ValueError(f"invalid/duplicate count bin: {key!r}={value!r}")
        seen.add(idx)
        out[idx] = value
    if not sum(out):
        raise ValueError("count histogram has zero shots")
    return out


def load_archived_counts(backend, path=None):
    if backend not in MARKOV_RAW:
        raise ValueError(f"unknown EXP-089 backend {backend!r}")
    path = Path(path) if path else Path(__file__).with_name(
        f"pt_qpu_nonmarkovian_089_raw_{backend}.json")
    payload = path.read_bytes()
    try:
        raw = json.loads(payload)
        if raw.get("backend") not in (backend, f"ibm_{backend}"):
            raise ValueError(f"incorrect backend for {path.name}")
        result = {"source": path.name, "input_sha256": hashlib.sha256(payload).hexdigest()}
        for name, suffix in (("raw_counts_baseline", "base"), ("raw_counts_xy4_twirl", "mit")):
            block = raw[name]
            counts = decode_counts(block["arm0_n31_qpe_opt"], 5)
            total = sum(counts)
            result[f"counts_{suffix}"] = counts
            result[f"raw_{suffix}_exact5"] = sum(counts[b] for b in PEAK_BINS) / total
            for arm, label in (("arm2_q31_galois_inv", "inv"), ("arm3_q31_galois_ortho_k2","ortho")):
                c = decode_counts(block[arm], 1)
                result[f"galois_{label}_{suffix}"] = c[0] / sum(c)
        return result
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"Invalid EXP-089 archive {path.name}: {exc}") from exc
