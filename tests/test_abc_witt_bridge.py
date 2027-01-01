"""Bounded consistency checks, not verification of the full abc conjecture."""
import unittest
from fractions import Fraction
from math import gcd
from src.primequant.abc_witt_bridge import (
    bounded_abc_scan, carry, p_derivation, radical_table, valuation,
)

class TestABCWittBridge(unittest.TestCase):
    def test_radical(self):
        rad = radical_table(1000)
        self.assertEqual(rad[1], 1)
        self.assertEqual(rad[72], 6)
        for n in range(1, 1001):
            self.assertEqual(n % rad[n], 0)
            for d in range(2, 32):
                self.assertNotEqual(rad[n] % (d*d), 0)

    def test_exact_carry_and_product(self):
        for p in (2, 3, 5, 7, 11, 13):
            for a in range(-12, 13):
                for b in range(-12, 13):
                    da, db = p_derivation(a,p), p_derivation(b,p)
                    self.assertEqual(p*da, a-a**p)
                    self.assertEqual(p_derivation(a+b,p), da+db-carry(a,b,p))
                    self.assertEqual(p_derivation(a*b,p),
                                     a**p*db+b**p*da+p*da*db)

    def test_finite_truncation_loses_valuation(self):
        for p in (2, 3, 5, 7, 11, 13):
            for m in range(1, 9):
                x,y = p**m,p**(m+1)
                self.assertEqual(x % (p**m), y % (p**m))
                self.assertNotEqual(valuation(x,p),valuation(y,p))
                self.assertEqual(gcd(1,x),1)
                self.assertEqual(gcd(1,y),1)

    def test_first_witt_digit(self):
        for p in (2,3,5,7,11,13):
            self.assertEqual(p_derivation(p,p) % p,1)
            self.assertEqual(p_derivation(p*p,p) % p,0)

    def test_bounded_scan_against_independent_factorization(self):
        def rad(n):
            r=1
            for d in range(2,n+1):
                if n%d==0:
                    r*=d
                    while n%d==0:
                        n//=d
                if n==1: break
            return r
        scores=[]
        for c in range(2, 41):
            for a in range(1,c//2+1):
                b=c-a
                if gcd(a,b)==1:
                    scores.append(Fraction(c**2,rad(a)*rad(b)*rad(c)) /
                                  (rad(a)*rad(b)*rad(c))**2)
        r=bounded_abc_scan(40,1,2)
        self.assertEqual(r["triples"],len(scores))
        self.assertEqual(Fraction(*r["best_power"]),max(scores))

    def test_invalid_inputs(self):
        for f,args in ((valuation,(0,3)),(valuation,(2,4)),(p_derivation,(3,4)),
                       (carry,(2,3,1)),(bounded_abc_scan,(1,1,1)),
                       (radical_table,(0,))):
            with self.assertRaises(ValueError): f(*args)
