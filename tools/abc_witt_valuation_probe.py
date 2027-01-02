"""Replay a fixed, exploratory local ABC/Witt validation grid."""
import argparse
import hashlib
import json
from math import gcd
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.primequant.abc_witt_bridge import p_derivation, valuation, radical_table
from src.primequant.abc_witt_valuation import (
    abc_valuation_profile, adaptive_residue_valuation, delta_drop_witness,
)

PLAN = ROOT / "docs/abc_witt_valuation_probe_plan_2027-01-02.json"


def replay():
    raw = PLAN.read_bytes()
    plan = json.loads(raw)
    cases = precision_checks = triples = prime_records = 0
    for p in plan["primes"]:
        for k in range(plan["depths"][0], plan["depths"][1] + 1):
            for u in range(plan["units"][0], plan["units"][1] + 1):
                if u % p == 0:
                    continue
                n = p**k * u
                d = p_derivation(n, p)
                cert = delta_drop_witness(n, p)
                assert valuation(d, p) == cert["post_valuation"] == k - 1
                assert d % p**k == cert["quotient_residue"]
                cases += 1
                for m in range(1, k + 3):
                    assert adaptive_residue_valuation(n, p, m) == (
                        None if m <= k else k)
                    precision_checks += 1
    rad = radical_table(plan["abc_limit"])
    for c in range(2, plan["abc_limit"] + 1):
        for a in range(1, c // 2 + 1):
            b = c - a
            if gcd(a, b) != 1:
                continue
            prof = abc_valuation_profile(a, b, c)
            assert prof["radical"] == rad[a] * rad[b] * rad[c]
            assert prof["radical"] * prof["excess"] == a * b * c
            triples += 1
            prime_records += len(prof["records"])
    anchor = plan["large_prime_anchor"]
    p, k, u = anchor["prime"], anchor["valuation"], anchor["unit"]
    cert = delta_drop_witness(p**k * u, p)
    assert cert["post_valuation"] == k - 1
    return {
        "plan_sha256": hashlib.sha256(raw).hexdigest(),
        "scope": plan["scope"],
        "direct_signed_delta_checks": cases,
        "precision_checks": precision_checks,
        "abc_limit": plan["abc_limit"],
        "primitive_triples": triples,
        "local_prime_records": prime_records,
        "large_prime_anchor": cert,
        "all_checks_passed": True,
        "global_abc_proof": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = json.dumps(replay(), indent=2) + "\n"
    if args.out:
        args.out.write_text(text)
    print(text, end="")
