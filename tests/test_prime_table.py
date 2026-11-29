# -*- coding: utf-8 -*-
"""Test suite for PrimeTable10e10 and memory-mapped bitset queries."""

import subprocess
import tempfile
from pathlib import Path
import pytest

from src.primequant.prime_table import PrimeTable10e10, REPO_ROOT, EXPORT_BIN


@pytest.fixture(scope="module")
def sample_bitset(tmp_path_factory):
    """Generate a temporary 1M limit bitset for fast test execution."""
    tmp_dir = tmp_path_factory.mktemp("primes_test")
    bitset_path = tmp_dir / "primes_1m.bitset"

    # Ensure binary exists
    if not EXPORT_BIN.exists():
        src_path = REPO_ROOT / "src" / "primequant" / "export_primes_10e10.c"
        cmd = ["gcc", "-O3", "-march=native", "-fopenmp", str(src_path), "-lm", "-o", str(EXPORT_BIN)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        assert res.returncode == 0, f"Compilation failed: {res.stderr}"

    cmd = [str(EXPORT_BIN), "bitset", str(bitset_path), "1000000"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"Generation failed: {res.stderr}"
    assert bitset_path.exists()
    assert bitset_path.stat().st_size == (1000000 // 16)
    return bitset_path


def test_prime_table_basic_primes(sample_bitset):
    """Verify known primes in the 1M range."""
    with PrimeTable10e10(sample_bitset) as pt:
        # Single digit primes
        assert pt.is_prime(2) is True
        assert pt.is_prime(3) is True
        assert pt.is_prime(5) is True
        assert pt.is_prime(7) is True

        # Multi-digit primes
        assert pt.is_prime(11) is True
        assert pt.is_prime(13) is True
        assert pt.is_prime(17) is True
        assert pt.is_prime(19) is True
        assert pt.is_prime(23) is True
        assert pt.is_prime(97) is True
        assert pt.is_prime(999983) is True  # largest prime < 1,000,000


def test_prime_table_composites(sample_bitset):
    """Verify composites, evens, and edge cases."""
    with PrimeTable10e10(sample_bitset) as pt:
        # Non-primes < 2
        assert pt.is_prime(-5) is False
        assert pt.is_prime(0) is False
        assert pt.is_prime(1) is False

        # Even numbers
        assert pt.is_prime(4) is False
        assert pt.is_prime(6) is False
        assert pt.is_prime(8) is False
        assert pt.is_prime(100) is False
        assert pt.is_prime(999984) is False

        # Odd composites
        assert pt.is_prime(9) is False
        assert pt.is_prime(15) is False
        assert pt.is_prime(21) is False
        assert pt.is_prime(25) is False
        assert pt.is_prime(27) is False
        assert pt.is_prime(49) is False
        assert pt.is_prime(999981) is False
        assert pt.is_prime(999985) is False


def test_prime_table_not_open_error(sample_bitset):
    """Ensure accessing an unopened table raises RuntimeError."""
    pt = PrimeTable10e10(sample_bitset)
    with pytest.raises(RuntimeError):
        pt.is_prime(7)
