"""Independent numeric counterpart and kernel replay of the valuation bridge."""
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from src.primequant.abc_witt_bridge import p_derivation, valuation, radical_table
from src.primequant.abc_witt_valuation import (
    abc_valuation_profile, adaptive_residue_valuation, delta_drop_witness,
    prime_factorization,
)

ROOT = Path(__file__).resolve().parents[1]
LEAN_ROOT = ROOT / "zeta-23-lean-review"
MODULE = "Zeta23.Weil.WittValuationVerified"
SOURCE = LEAN_ROOT / "Zeta23/Weil/WittValuationVerified.lean"


class TestABCWittValuation(unittest.TestCase):
    def test_exact_drop_by_direct_signed_derivation(self):
        for p in (2, 3, 5, 7, 11, 13):
            for k in range(1, 7):
                for u in range(1, 15):
                    if u % p == 0:
                        continue
                    n = p**k * u
                    d = p_derivation(n, p)
                    cert = delta_drop_witness(n, p)
                    self.assertEqual(valuation(d, p), k - 1)
                    self.assertEqual(cert["post_valuation"], k - 1)
                    self.assertEqual(d % p**k, cert["quotient_residue"])

    def test_iterated_drop_until_unit(self):
        for p in (2, 3, 5, 7):
            for k in range(1, 4):
                n = p**k * (p + 1)
                for j in range(k):
                    n = abs(p_derivation(n, p))
                    self.assertEqual(valuation(n, p), k - j - 1)

    def test_large_prime_uses_modular_witness(self):
        p = 999983
        n = p**12 * 17
        cert = delta_drop_witness(n, p)
        self.assertEqual(cert["valuation"], 12)
        self.assertEqual(cert["post_valuation"], 11)
        self.assertEqual(cert["numerator_residue"] % p**12, 0)
        self.assertNotEqual(cert["numerator_residue"], 0)

    def test_adaptive_precision_and_residue_collision(self):
        for p in (2, 3, 5, 7, 11):
            for k in range(8):
                n = p**k * (p + 1)
                for m in range(1, k + 3):
                    self.assertEqual(adaptive_residue_valuation(n, p, m),
                                     None if m <= k else k)
                self.assertEqual(p**k % p**k, p**(k+1) % p**k)

    def test_profile_reconstructs_small_triples(self):
        rad = radical_table(60)
        count = 0
        for c in range(2, 61):
            for a in range(1, c // 2 + 1):
                b = c - a
                if math.gcd(a, b) != 1:
                    continue
                count += 1
                profile = abc_valuation_profile(a, b, c)
                self.assertEqual(profile["radical"], rad[a]*rad[b]*rad[c])
                self.assertEqual(profile["radical"]*profile["excess"], a*b*c)
                self.assertEqual(len(profile["records"]),
                                 len({r["prime"] for r in profile["records"]}))
        self.assertGreater(count, 500)

    def test_known_high_quality_and_invalid(self):
        p = abc_valuation_profile(3, 125, 128)
        self.assertEqual((p["radical"], p["excess"]), (30, 1600))
        self.assertEqual({r["prime"]:r["post_valuation"] for r in p["records"]},
                         {2:6, 3:0, 5:2})
        p = abc_valuation_profile(2, 3**10 * 109, 23**5)
        self.assertEqual(p["radical"], 2*3*109*23)
        self.assertEqual(prime_factorization(1), {})
        for args in ((2, 2, 4), (1, 2, 4), (0, 1, 1)):
            with self.assertRaises(ValueError):
                abc_valuation_profile(*args)
        for args in ((0, 3), (2, 4), (3, 2)):
            with self.assertRaises(ValueError):
                delta_drop_witness(*args)

    @unittest.skipUnless(shutil.which("lean") and shutil.which("leanchecker"),
                         "pinned Lean/leanchecker binaries unavailable")
    def test_lean_kernel_and_independent_replay(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "Zeta23/Weil/WittValuationVerified.olean"
            out.parent.mkdir(parents=True)
            result = subprocess.run(
                ["lean", "-t", "0", "-o", str(out), str(SOURCE)],
                check=True, capture_output=True, text=True, timeout=60, cwd=LEAN_ROOT)
            self.assertNotIn("sorryAx", result.stdout + result.stderr)
            axioms = re.findall(r"depends on axioms: \[(.*?)\]", result.stdout)
            self.assertEqual(len(axioms), 15)
            for line in axioms:
                self.assertLessEqual(set(filter(None, map(str.strip, line.split(",")))),
                                     {"propext", "Quot.sound", "Classical.choice"})
            env = dict(os.environ, LEAN_PATH=td)
            subprocess.run(["leanchecker", MODULE], env=env, cwd=LEAN_ROOT,
                           check=True, capture_output=True, text=True, timeout=60)
