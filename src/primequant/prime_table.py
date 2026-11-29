# -*- coding: utf-8 -*-
"""High-Performance Prime Table & Memory-Mapped Query Interface for 10^10 Primes.

Copyright (c) 2026 riemann-nuclear-synthesis research consortium.
Provides O(1) membership lookup for any integer up to 10^10 using the 625 MB bitset.
"""

import mmap
import subprocess
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[2]
BIN_DIR = REPO_ROOT / "bin"
EXPORT_BIN = BIN_DIR / "export_primes"
DEFAULT_BITSET_PATH = REPO_ROOT / "data" / "primes_10e10.bitset"


class PrimeTable10e10:
    """Memory-mapped O(1) lookup table for all 455,052,511 primes up to 10^10."""

    def __init__(self, bitset_path: Optional[Path] = None):
        self.path = Path(bitset_path) if bitset_path else DEFAULT_BITSET_PATH
        self._file = None
        self._mmap: Optional[mmap.mmap] = None

    def ensure_generated(self, target: int = 10_000_000_000):
        """Generate the bitset file locally using the fast OpenMP C binary."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            if not EXPORT_BIN.exists():
                src_path = REPO_ROOT / "src" / "primequant" / "export_primes_10e10.c"
                cmd_compile = ["gcc", "-O3", "-march=native", "-fopenmp", str(src_path), "-lm", "-o", str(EXPORT_BIN)]
                res = subprocess.run(cmd_compile, capture_output=True, text=True)
                if res.returncode != 0:
                    raise RuntimeError(f"Failed to compile export_primes: {res.stderr}")

            cmd = [str(EXPORT_BIN), "bitset", str(self.path), str(target)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"Failed to generate bitset: {res.stderr}")

    def open(self):
        """Open the memory-mapped file for zero-copy read access."""
        if not self.path.exists():
            raise FileNotFoundError(f"Bitset file not found at {self.path}. Run ensure_generated() first.")
        self._file = open(self.path, "rb")
        self._mmap = mmap.mmap(self._file.fileno(), 0, access=mmap.ACCESS_READ)

    def close(self):
        """Close the mmap handle."""
        if self._mmap:
            self._mmap.close()
            self._mmap = None
        if self._file:
            self._file.close()
            self._file = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def is_prime(self, n: int) -> bool:
        """Query if n is prime in O(1) time."""
        if n < 2:
            return False
        if n == 2:
            return True
        if n % 2 == 0:
            return False
        if n >= 10_000_000_000:
            raise ValueError(f"Number {n} exceeds 10^10 ceiling")

        if not self._mmap:
            raise RuntimeError("Table is not open. Use with PrimeTable10e10() context manager.")

        odd_idx = (n - 1) // 2
        byte_idx = odd_idx // 8
        bit_idx = odd_idx % 8
        byte_val = self._mmap[byte_idx]
        return bool(byte_val & (1 << bit_idx))
