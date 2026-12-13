"""Exakte Primitive fuer die PQC/RSA-Angriffsflaechen-Batterie (EXPERIMENT 074-078).

Abhaengigkeiten: stdlib + numpy (pyproject: sympy ist bewusst KEINE
Kern-Abhaengigkeit). Alles hier ist deterministisch; Zufall kommt
ausschliesslich ueber einen explizit uebergebenen numpy-Generator herein.

Enthaltene Objekte, jeweils mit der Kategorie, in der sie leben:

* Prime-/Gap-Seite (RSA): ``sieve_primes``, ``primes_in_range`` (segmentiert,
  damit Fenster um 4e9 billig sind), ``prime_gaps``, ``gap_stats``.
* Fermat-Seite (RSA): ``fermat_iterations`` — exakte Schrittzahl des
  Fermat-Faktorisierers (x^2 - N = y^2), ``None`` bei Ueberschreiten des
  Limits. Das ist die Groesse, die H-PQC-074 mit einer groessenangepassten
  Kontrolle vergleicht.
* Ring-/NTT-Seite (PQC): ``two_adic_valuation``, ``primitive_root``,
  ``root_count_xn_plus_1`` (exakte Anzahl der Nullstellen von x^n+1 in
  GF(q), geschlossen ueber d = gcd(n, q-1)), ``admits_complete_negacyclic_ntt``,
  ``negacyclic_mul`` (exakt, x^n+1-Ring), ``field_ntt_negacyclic``
  (Koerper-NTT, nur wenn die 2n-ten Einheitswurzeln existieren) und
  ``complex_odd_spectrum`` (komplexe Auswertung an den ungeraden 2n-ten
  Wurzeln — die Beobachtungsseite eines Angreifers auf Ring-LWE-Samples).
* LWE-Seite: ``whitening_dispersion``, ``sparse_secret``.

Konventionen: Vektoren sind Koeffizientenvektoren (Index = Grad), Laengen
sind Zweierpotenzen, Moduli sind Primzahlen. ``negacyclic_mul`` ist die
Referenz, gegen die ``field_ntt_negacyclic`` in den Tests geprueft wird.
"""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np

__all__ = [
    "sieve_primes",
    "primes_in_range",
    "prime_gaps",
    "gap_stats",
    "fermat_iterations",
    "two_adic_valuation",
    "primitive_root",
    "root_count_xn_plus_1",
    "admits_complete_negacyclic_ntt",
    "negacyclic_mul",
    "field_ntt_negacyclic",
    "centered",
    "complex_odd_spectrum",
    "whitening_dispersion",
    "sparse_secret",
    "is_probable_prime",
    "next_prime_after",
    "is_b_smooth",
    "multiplicative_order_mod",
    "negacyclic_factor_profile",
]


# ---------------------------------------------------------------------------
# Primzahlen und Gaps (RSA-Seite)
# ---------------------------------------------------------------------------

def sieve_primes(limit: int) -> np.ndarray:
    """Alle Primzahlen <= limit als int64-Array."""
    if limit < 2:
        return np.empty(0, dtype=np.int64)
    flags = np.ones(limit + 1, dtype=bool)
    flags[:2] = False
    for p in range(2, math.isqrt(limit) + 1):
        if flags[p]:
            flags[p * p::p] = False
    return np.nonzero(flags)[0].astype(np.int64)


def primes_in_range(lo: int, hi: int, base: Sequence[int] | None = None) -> np.ndarray:
    """Segmentiertes Sieb: alle Primzahlen in [lo, hi].

    Segmentierung ist noetig, weil die Fermat-Fenster der RSA-Arme um
    sqrt(N) mit N ~ 2^40 bei ~1e6 und mit N ~ 2^64 bei ~4e9 liegen —
    ein Vollsieb bis 4e9 waere unnoetig teuer.
    """
    lo = max(2, int(lo))
    hi = int(hi)
    if hi < lo:
        return np.empty(0, dtype=np.int64)
    if base is None:
        base = sieve_primes(math.isqrt(hi) + 1)
    chunks: list[np.ndarray] = []
    block = 1 << 18
    for start in range(lo, hi + 1, block):
        stop = min(start + block - 1, hi)
        flags = np.ones(stop - start + 1, dtype=bool)
        for p in base:
            p = int(p)
            if p * p > stop:
                break
            first = max(p * p, -(-start // p) * p)
            if first > stop:
                continue
            flags[first - start::p] = False
        chunks.append(np.nonzero(flags)[0].astype(np.int64) + start)
    return np.concatenate(chunks) if chunks else np.empty(0, dtype=np.int64)


def prime_gaps(primes: Sequence[int]) -> np.ndarray:
    """Differenzen aufeinanderfolgender Primzahlen (Laenge len-1)."""
    arr = np.asarray(primes, dtype=np.int64)
    return np.diff(arr)


def gap_stats(gaps: Sequence[int]) -> dict:
    """Gap-Statistik: r-Statistik (Consecutive-Ratio), Mittel und Maximum.

    r = mean( min(g_i, g_{i+1}) / max(g_i, g_{i+1}) ) — dieselbe
    Consecutive-Ratio-Statistik, die das Repo in der ZQZ-Familie benutzt;
    sie ist skalenfrei und damit nicht schon durch die Fensterlage
    vorbestimmt.
    """
    g = np.asarray(gaps, dtype=float)
    if g.size < 3:
        return {"n_gaps": int(g.size), "r_stat": float("nan"),
                "mean_gap": float(g.mean()) if g.size else float("nan"),
                "max_gap": float(g.max()) if g.size else float("nan")}
    a, b = g[:-1], g[1:]
    ratio = np.minimum(a, b) / np.maximum(a, b)
    return {
        "n_gaps": int(g.size),
        "r_stat": float(ratio.mean()),
        "mean_gap": float(g.mean()),
        "max_gap": float(g.max()),
    }


def fermat_iterations(N: int, max_steps: int = 50_000_000) -> int | None:
    """Exakte Fermat-Schrittzahl: kleinste t >= 0 mit (ceil(sqrt N)+t)^2 - N quadratisch.

    Rueckgabe ``None``, wenn ``max_steps`` ueberschritten wird (dann ist
    der Fermat-Angriff auf dieses N nicht billig). Die Schrittzahl ist
    (p+q)/2 - ceil(sqrt N) fuer N = p*q.
    """
    N = int(N)
    if N < 4:
        return 0
    x = math.isqrt(N)
    if x * x < N:
        x += 1
    for t in range(max_steps + 1):
        y2 = (x + t) * (x + t) - N
        y = math.isqrt(y2)
        if y * y == y2:
            return t
    return None


# ---------------------------------------------------------------------------
# Ring-/NTT-Seite (PQC)
# ---------------------------------------------------------------------------

def two_adic_valuation(m: int) -> int:
    """2-adische Bewertung v2(m) fuer m > 0."""
    m = int(m)
    if m <= 0:
        raise ValueError("v2 nur fuer m > 0")
    return (m & -m).bit_length() - 1


def primitive_root(q: int) -> int:
    """Kleinste primitive Wurzel mod der Primzahl q (Faktorisierung von q-1)."""
    q = int(q)
    if q == 2:
        return 1
    n = q - 1
    factors: list[int] = []
    d = 2
    rest = n
    while d * d <= rest:
        if rest % d == 0:
            factors.append(d)
            while rest % d == 0:
                rest //= d
        d += 1 if d == 2 else 2
    if rest > 1:
        factors.append(rest)
    for g in range(2, q):
        if all(pow(g, n // p, q) != 1 for p in factors):
            return g
    raise ValueError(f"keine primitive Wurzel fuer q={q}")


def root_count_xn_plus_1(q: int, n: int) -> int:
    """Exakte Anzahl der r in GF(q) mit r^n = -1 (Nullstellen von x^n+1).

    Herleitung: sei g primitiv, r = g^k. r^n = -1 = g^{(q-1)/2} gilt genau
    dann, wenn k*n = (q-1)/2 in Z/(q-1) loesbar ist, also wenn
    d = gcd(n, q-1) die rechte Seite teilt; dann gibt es genau d Loesungen.
    """
    q, n = int(q), int(n)
    d = math.gcd(n, q - 1)
    half = (q - 1) // 2
    return d if half % d == 0 else 0


def admits_complete_negacyclic_ntt(q: int, n: int) -> bool:
    """True gdw. x^n+1 in q Linearfaktoren zerfaellt (vollstaendige NTT)."""
    return root_count_xn_plus_1(q, n) == n


def multiplicative_order_mod(a: int, m: int) -> int:
    """Ordnung von a in (Z/mZ)^* (0, falls a nicht invertierbar ist)."""
    a, m = int(a) % int(m), int(m)
    if m == 1:
        return 1
    if math.gcd(a, m) != 1:
        return 0
    order = 1
    cur = a
    while cur != 1:
        cur = cur * a % m
        order += 1
        if order > m:
            raise RuntimeError("Ordnung nicht gefunden")
    return order


def negacyclic_factor_profile(q: int, n: int) -> dict:
    """Zerlegungsprofil von x^n+1 ueber GF(q) fuer Zweierpotenz-n.

    Die Wurzeln von x^n+1 sind die 2n-ten Einheitswurzeln, die keine n-ten
    sind; jede irreduzible Komponente hat den Grad d = ord_{2n}(q), weil
    genau GF(q^d) die benoetigten Wurzeln enthaelt. Damit ist die Anzahl
    der Komponenten n/d, und ein vollstaendiger n-Punkt-NTT existiert
    genau dann, wenn d == 1.

    Das ist die Groesse, die den Unterschied zwischen ML-KEM (q=3329:
    d = 2, also 128 quadratische Bloecke) und ML-DSA (q = 8380417:
    d = 1, also 256 lineare Bloecke) ausmacht.
    """
    q, n = int(q), int(n)
    d = multiplicative_order_mod(q % (2 * n), 2 * n)
    if d == 0:
        return {"q": q, "n": n, "order_mod_2n": 0,
                "factor_degree": None, "n_factors": None,
                "admits_full_ntt": False, "linear_roots": 0}
    return {"q": q, "n": n, "order_mod_2n": d,
            "factor_degree": d, "n_factors": n // d,
            "admits_full_ntt": d == 1,
            "linear_roots": root_count_xn_plus_1(q, n)}


def negacyclic_mul(a: Sequence[int], b: Sequence[int], q: int) -> np.ndarray:
    """Exakte Multiplikation in (Z/qZ)[x]/(x^n+1).

    x^i * x^j = x^{i+j}, und x^{i+j} = -x^{i+j-n} sobald i+j >= n.
    """
    av = np.asarray(a, dtype=np.int64).copy()
    bv = np.asarray(b, dtype=np.int64).copy()
    n = av.size
    if bv.size != n:
        raise ValueError("Laengen muessen uebereinstimmen")
    out = np.zeros(n, dtype=np.int64)
    for i in range(n):
        ai = int(av[i])
        if ai == 0:
            continue
        if i == 0:
            out += ai * bv
        else:
            out[i:] += ai * bv[:n - i]
            out[:i] -= ai * bv[n - i:]
    return np.mod(out, q)


def field_ntt_negacyclic(a: Sequence[int], b: Sequence[int], q: int,
                         psi: int | None = None) -> np.ndarray:
    """Negative-zklische NTT-Multiplikation ueber einen 2n-ten Einheitswurzel-Traeger.

    Verlangt eine primitive 2n-te Einheitswurzel psi in GF(q)
    (``admits_complete_negacyclic_ntt``). Auswertungspunkte sind
    psi^{2k+1} fuer k = 0..n-1 — genau die Wurzeln von x^n+1 —, also
    A_k = sum_j a_j psi^{(2k+1) j}. Ruecktransformation mit psi^{-1} und
    Faktor n^{-1}. Ergebnis ist bit-identisch zu ``negacyclic_mul``
    (das pruefen die Tests; hier ist die NTT die abgeleitete Groesse).
    """
    q = int(q)
    av = np.mod(np.asarray(a, dtype=np.int64), q)
    bv = np.mod(np.asarray(b, dtype=np.int64), q)
    n = av.size
    if bv.size != n:
        raise ValueError("Laengen muessen uebereinstimmen")
    if psi is None:
        if not admits_complete_negacyclic_ntt(q, n):
            raise ValueError(
                f"q={q} hat keine vollstaendige 2n-te Wurzelstruktur fuer n={n}")
        psi = pow(primitive_root(q), (q - 1) // (2 * n), q)
    psi = int(psi) % q
    exps = (2 * np.arange(n) + 1)
    j = np.arange(n)
    table = np.empty((n, n), dtype=np.int64)
    for k in range(n):
        table[k] = np.array([pow(psi, int(exps[k]) * int(jj), q) for jj in j],
                            dtype=np.int64)
    A = (table @ av) % q
    B = (table @ bv) % q
    C = (A * B) % q
    psi_inv = pow(psi, -1, q)
    inv_table = np.empty((n, n), dtype=np.int64)
    for jj in range(n):
        inv_table[jj] = np.array(
            [pow(psi_inv, int(exps[k]) * jj, q) for k in range(n)],
            dtype=np.int64)
    n_inv = pow(n % q, -1, q)
    return (inv_table @ C) % q * n_inv % q


def centered(b: Sequence[int], q: int) -> np.ndarray:
    """Symmetrische Darstellung in [-q/2, q/2) als float-Array."""
    bv = np.mod(np.asarray(b, dtype=np.int64), q).astype(np.float64)
    return np.where(bv > q / 2, bv - q, bv)


def complex_odd_spectrum(b: Sequence[int], q: int) -> np.ndarray:
    """Komplexe Auswertung an den ungeraden 2n-ten Wurzeln (Wurzeln von x^n+1).

    Das ist die Beobachtungsseite eines Angreifers: er sieht den
    Koeffizientenvektor, zentriert ihn (sonst dominiert q/2 das Spektrum)
    und wertet an den n Nullstellen von x^n+1 aus. Kein Koerper, nur
    komplexe FFT — deshalb auch fuer Moduli ohne Wurzelstruktur definiert.
    """
    bv = centered(b, q)
    n = bv.size
    padded = np.zeros(2 * n, dtype=np.float64)
    padded[:n] = bv
    return np.fft.fft(padded)[1::2]


def whitening_dispersion(a: Sequence[int], b: Sequence[int], q: int) -> float:
    """Dispersions-Statistik nach Whitening mit a: S = bhat / ahat.

    Bei b = a*s + e ist S_k = s_hat_k + e_hat_k / a_hat_k. Ist das Secret
    duenn besetzt (ternary, wenige Terme), hat |S| eine andere Form als bei
    dichtem Secret. Die Statistik ist der Variationskoeffizient von |S|
    (skalenfrei). Rueckgabe nan, wenn ein a_hat_k verschwindet.
    """
    A = complex_odd_spectrum(a, q)
    B = complex_odd_spectrum(b, q)
    denom = np.abs(A) ** 2
    if np.any(denom == 0.0):
        return float("nan")
    S = B * np.conj(A) / denom
    mag = np.abs(S)
    rms = math.sqrt(float((mag ** 2).mean()))
    if rms == 0.0:
        return float("nan")
    return float((mag / rms).std())


# ---------------------------------------------------------------------------
# Zahlentheorie-Hilfen (stdlib-only: der Runner haengt nur an numpy)
# ---------------------------------------------------------------------------

_MR_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)


def is_probable_prime(n: int) -> bool:
    """Deterministischer Miller-Rabin fuer n < 3.3e24 mit fester Basenliste.

    Fuer den hier benutzten Bereich (n < 2^64) ist die Basisliste
    (2..41) beweisbar ausreichend; darueber ist das Ergebnis nur ein
    Wahrscheinlichkeitstest und wird als solcher auch nicht verwendet.
    """
    n = int(n)
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    for p in small:
        if n % p == 0:
            return n == p
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in _MR_BASES:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def next_prime_after(n: int) -> int:
    """Kleinste Primzahl > n."""
    n = int(n)
    cand = n + 1
    if cand <= 2:
        return 2
    if cand % 2 == 0:
        cand += 1
    while not is_probable_prime(cand):
        cand += 2
    return cand


def is_b_smooth(m: int, bound: int) -> bool:
    """True gdw. alle Primfaktoren von m <= bound sind.

    Reines Herausdividieren bis bound — keine vollstaendige Faktorisierung
    noetig, weil nur die B-Glaettheit gefragt ist.
    """
    m = int(m)
    if m <= 1:
        return True
    for p in sieve_primes(int(bound)):
        p = int(p)
        while m % p == 0:
            m //= p
        if m == 1:
            return True
    return m == 1


def sparse_secret(n: int, w: int, rng: np.random.Generator) -> np.ndarray:
    """Ternäres Secret mit genau w Nichtnull-Eintraegen (+-1)."""
    s = np.zeros(n, dtype=np.int64)
    idx = rng.choice(n, w, replace=False)
    s[idx] = rng.choice(np.array([-1, 1], dtype=np.int64), w)
    return s


# ---------------------------------------------------------------------------
# EXPERIMENT 079-081: Dichte, Kosten und Largeness (Aufbau auf H-PQC-077)
# ---------------------------------------------------------------------------

__all__ += [
    "ntt_friendly_prime_count",
    "karatsuba_mult_count",
    "block_cost",
    "block_decomposition_costs",
    "cardinality_statistic",
    "largeness_ratio",
]


def ntt_friendly_prime_count(n: int, budget_bits: int, primes=None) -> dict:
    """Zaehlt Primzahlen q < 2^budget mit q == 1 (mod 2n) auf einem Primzahlen-Array.

    ``primes`` muss alle Primzahlen < 2^budget_bits enthalten. Rueckgabe
    enthaelt Zaehlung, Dichte und den Vergleich mit der Dirichlet-Vorhersage
    1/phi(2n) = 1/n (fuer Zweierpotenzen n, weil phi(2n) = n).

    Traeger von H-PQC-079: die Menge der NTT-freundlichen Moduli ist NICHT
    leer, sondern hat positive Dichte 1/n — und 1/n faellt exponentiell im
    Sicherheitsparameter log2(n).
    """
    n, m = int(n), 2 * int(n)
    if primes is None:
        primes = sieve_primes((1 << budget_bits) - 1)
    arr = np.asarray(primes, dtype=np.int64)
    total = int(arr.size)
    hits = int(((arr - 1) % m == 0).sum())
    density = hits / total if total else float("nan")
    predicted = 1.0 / n
    return {
        "n": n, "two_n": m, "budget_bits": int(budget_bits),
        "pi_budget": total, "count": hits,
        "density": density, "predicted_density": predicted,
        "density_ratio": density / predicted if predicted else float("nan"),
    }


def karatsuba_mult_count(d: int) -> int:
    """Exakte Zahl der Koerpermultiplikationen fuer ein Grad-d-Produkt.

    Basis d <= 1: eine Multiplikation. Sonst 3 * T(d/2) — die klassische
    Karatsuba-Rekursion, exakt gezaehlt (keine Asymptotik, keine Konstante
    erfunden).
    """
    d = int(d)
    if d <= 1:
        return 1
    return 3 * karatsuba_mult_count(d // 2)


def block_cost(d: int, algorithm: str = "karatsuba") -> int:
    """Multiplikationskosten EINES irreduziblen Blocks vom Grad d."""
    d = int(d)
    if algorithm == "schoolbook":
        return d * d
    if algorithm == "karatsuba":
        return karatsuba_mult_count(d)
    raise ValueError(f"unbekannter Algorithmus: {algorithm}")


def block_decomposition_costs(q: int, n: int,
                              algorithms=("schoolbook", "karatsuba")) -> dict:
    """Kosten der Multiplikation in GF(q)[x]/(x^n+1) ueber die Blockzerlegung.

    Aus H-PQC-077: x^n+1 zerfaellt in k = n/d Bloecke vom Grad d mit
    d = ord_{2n}(q). Eine Ringmultiplikation ist das komponentenweise Produkt
    der k Blockmultiplikationen, also k * cost(d).
    """
    prof = negacyclic_factor_profile(q, n)
    d, k = prof["factor_degree"], prof["n_factors"]
    out = {"q": int(q), "n": int(n), "d": d, "k": k,
           "admits_full_ntt": prof["admits_full_ntt"], "costs": {}}
    if d is None:
        return out
    for algo in algorithms:
        out["costs"][algo] = {"per_block": block_cost(d, algo),
                              "total": k * block_cost(d, algo)}
    out["costs"]["full_ntt_reference"] = {
        "per_block": 1, "total": n * int(math.log2(n))}
    return out


def cardinality_statistic(values) -> dict:
    """Paarweise Kollisionen — die einfachste kombinatorische Statistik.

    Fuer n unabhaengige uniforme Werte aus [0, M) ist die erwartete Zahl
    kollidierender Paare C(n,2)/M. Genau diese Groesse ist das
    Lernziel-Kriterium des Natural-Proofs-Barriers (Razborov-Rudich 1997):
    eine "grosse" Eigenschaft muss auf Zufallsfunktionen mit nicht
    vernachlaessigbarer Wahrscheinlichkeit zutreffen.
    """
    arr = np.asarray(values, dtype=np.int64)
    n = int(arr.size)
    if n < 2:
        return {"n": n, "pairs": 0, "collisions": 0, "rate": float("nan")}
    _, counts = np.unique(arr, return_counts=True)
    coll = int(sum(int(c) * (int(c) - 1) // 2 for c in counts))
    pairs = n * (n - 1) // 2
    return {"n": n, "pairs": pairs, "collisions": coll,
            "rate": coll / pairs if pairs else float("nan")}


def largeness_ratio(predicate_accept_rate: float, uniform_rate: float) -> float:
    """Largeness-Verhaeltnis: wie viel haeufiger trifft das Praedikat zu?

    Razborov-Rudich verlangen fuer ein "natural" Proof-System, dass die
    Eigenschaft auf einer zufaelligen Funktion mit Wahrscheinlichkeit
    >= 1/poly zutrifft. Ein Verhaeltnis nahe 1 heisst: das Praedikat
    unterscheidet nicht, ist also nicht gross und als Beweiswerkzeug
    unbrauchbar.
    """
    if uniform_rate <= 0:
        return float("inf")
    return float(predicate_accept_rate) / float(uniform_rate)
