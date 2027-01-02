"""Exact local ABC valuation profiles, corresponding to WittValuationVerified.

The product identity is bookkeeping, not a global height bound. No claim
is made that these integer p-derivations are the external Witt-jet atlas.
"""
from math import gcd
from ._gfq import ist_primzahl
from .abc_witt_bridge import valuation


def prime_factorization(n: int) -> dict[int, int]:
    """Deterministic trial factorization for positive integers."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("positive integer required")
    result = {}
    p = 2
    while p * p <= n:
        if n % p == 0:
            k = 0
            while n % p == 0:
                n //= p
                k += 1
            result[p] = k
        p = 3 if p == 2 else p + 2
    if n > 1:
        result[n] = 1
    return result


def delta_drop_witness(n: int, p: int) -> dict[str, int]:
    """Certify v_p((n-n**p)/p)=v_p(n)-1 using modular exponentiation.

    The numerator residue mod p**(k+1) is a nonzero multiple of p**k.
    Its division by p recovers the signed quotient mod p**k. This avoids
    materializing n**p even for large prime p.
    """
    if n <= 0 or not ist_primzahl(p) or n % p:
        raise ValueError("positive n divisible by prime p required")
    k = valuation(n, p)
    modulus = p ** (k + 1)
    numerator_residue = (n - pow(n, p, modulus)) % modulus
    if numerator_residue % p ** k or not numerator_residue:
        raise ArithmeticError("valuation-drop witness failed")
    quotient_residue = numerator_residue // p
    post = valuation(quotient_residue, p)
    if post != k - 1:
        raise ArithmeticError("quotient valuation mismatch")
    return {"prime": p, "valuation": k, "post_valuation": post,
            "modulus": modulus, "numerator_residue": numerator_residue,
            "quotient_residue": quotient_residue}


def adaptive_residue_valuation(n: int, p: int, depth: int) -> int | None:
    """Return exact valuation if below precision depth; otherwise unknown."""
    if n <= 0 or not ist_primzahl(p) or depth < 1:
        raise ValueError("positive n, prime p and positive depth required")
    r = n % (p ** depth)
    return None if r == 0 else valuation(r, p)


def abc_valuation_profile(a: int, b: int, c: int) -> dict:
    """Exact radical/excess factorization of a primitive positive ABC triple.

    Pairwise coprimality assigns each prime to a unique summand/result.
    This yields abc = radical * excess, but no bound on excess or c.
    """
    if min(a, b, c) < 1 or a + b != c or gcd(a, b) != 1:
        raise ValueError("primitive positive triple a+b=c required")
    records = []
    radical = excess = 1
    for label, n in (("a", a), ("b", b), ("c", c)):
        for p, k in prime_factorization(n).items():
            w = delta_drop_witness(n, p)
            if w["valuation"] != k:
                raise ArithmeticError("factorization and witness disagree")
            records.append({"term": label, **w})
            radical *= p
            excess *= p ** w["post_valuation"]
    if len({r["prime"] for r in records}) != len(records):
        raise ArithmeticError("non-disjoint prime support")
    if radical * excess != a * b * c:
        raise ArithmeticError("ABC valuation reconstruction failed")
    return {"a": a, "b": b, "c": c, "radical": radical, "excess": excess,
            "records": sorted(records, key=lambda x: x["prime"])}
