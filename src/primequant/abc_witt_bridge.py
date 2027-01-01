"""Exact finite arithmetic for an exploratory abc/Witt-coordinate bridge.

No global abc, Artin or Riemann claim. Uses the existing exact prime sieve.
"""
from fractions import Fraction
from math import gcd
from ._gfq import ist_primzahl
from .stateprep import sieve_primes


def radical_table(limit: int) -> list[int]:
    """rad(n) for 1 <= n <= limit: product of distinct prime divisors."""
    if limit < 1:
        raise ValueError("limit must be positive")
    result = [0] + [1] * limit
    for p in sieve_primes(limit):
        for n in range(p, limit + 1, p):
            result[n] *= p
    return result


def valuation(n: int, p: int) -> int:
    if n == 0 or not ist_primzahl(p):
        raise ValueError("nonzero integer and prime required")
    n = abs(n)
    v = 0
    while n % p == 0:
        n //= p
        v += 1
    return v


def p_derivation(n: int, p: int) -> int:
    """delta_p(n) = (n - n**p)/p, integral by Fermat's little theorem."""
    if not ist_primzahl(p):
        raise ValueError("prime required")
    return (n - n**p) // p


def carry(a: int, b: int, p: int) -> int:
    """First Witt carry with sign convention C = ((a+b)^p-a^p-b^p)/p."""
    if not ist_primzahl(p):
        raise ValueError("prime required")
    return ((a + b)**p - a**p - b**p) // p


def bounded_abc_scan(limit: int, eps_num: int, eps_den: int) -> dict:
    """Exhaust primitive positive a <= b, a+b=c <= limit, exact arithmetic.

    Compare S=c**eps_den/rad(abc)**(eps_den+eps_num). S is K**eps_den
    for the least K on this FINITE domain. No global bound inferred.
    """
    if limit < 2 or eps_num <= 0 or eps_den <= 0:
        raise ValueError("limit >= 2 and positive rational epsilon required")
    rad = radical_table(limit)
    count = 0
    best = Fraction(0)
    witness = None
    for c in range(2, limit + 1):
        for a in range(1, c // 2 + 1):
            b = c - a
            if gcd(a, b) != 1:
                continue
            r = rad[a] * rad[b] * rad[c]  # pairwise coprime
            score = Fraction(c**eps_den, r**(eps_num + eps_den))
            count += 1
            if score > best:
                best = score
                witness = (a, b, c, r)
    return {"limit": limit, "epsilon": [eps_num, eps_den], "triples": count,
            "best_power": [best.numerator, best.denominator],
            "witness_a_b_c_rad": witness}
