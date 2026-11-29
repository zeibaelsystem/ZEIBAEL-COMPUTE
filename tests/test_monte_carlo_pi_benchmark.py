"""Offline regression of the actual deterministic Monte Carlo benchmark."""
import unittest
import numpy as np
from scripts.monte_carlo_pi_benchmark import sample, SEED


class MonteCarloContractTests(unittest.TestCase):
    def test_small_nondivisible_chunks_match_independent_scalar_geometry(self):
        total, chunk = 1007, 137
        rng = np.random.default_rng(SEED)
        expected = 0
        for start in range(0, total, chunk):
            size = min(chunk, total - start)
            xs, ys = rng.random(size), rng.random(size)
            expected += sum(float(x)**2 + float(y)**2 <= 1.0 for x, y in zip(xs, ys))
        self.assertEqual(sample(SEED, total, chunk), expected)
        self.assertEqual(sample(SEED, total, chunk), expected)

    def test_zero_total_returns_zero(self):
        self.assertEqual(sample(SEED, 0, 100), 0)

    def test_negative_total_and_invalid_chunk_rejected(self):
        for total, chunk in [(-1, 100), (0, 0), (0, -1), (100, 0), (100, -1)]:
            with self.subTest(total=total, chunk=chunk):
                with self.assertRaises(ValueError):
                    sample(SEED, total, chunk)


if __name__ == "__main__":
    unittest.main()
