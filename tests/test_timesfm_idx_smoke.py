import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.timesfm_idx_smoke import HORIZON, make_public_fixture, validate_forecast, write_result


class TimesFMIDXSmokeTests(unittest.TestCase):
    def test_fixture_is_deterministic_finite_and_context_sized(self):
        first = make_public_fixture()
        second = make_public_fixture()
        self.assertEqual(first.shape, (512,))
        self.assertTrue(np.isfinite(first).all())
        np.testing.assert_array_equal(first, second)

    def test_accepts_valid_point_and_ordered_quantiles(self):
        point = np.zeros((1, HORIZON))
        quantiles = np.zeros((1, HORIZON, 10))
        for index in range(1, 10):
            quantiles[:, :, index] = (index - 5) / 100
        quantiles[:, :, 5] = point
        result = validate_forecast(point, quantiles)
        self.assertTrue(result["finite"])
        self.assertTrue(result["quantiles_ordered"])
        self.assertTrue(result["median_matches_point"])

    def test_writes_result_under_zeibael_output_contract(self):
        payload = {"status": "success", "purpose": "inference_smoke_only"}
        with tempfile.TemporaryDirectory() as directory:
            target = write_result(payload, directory)
            self.assertEqual(target, Path(directory) / "files" / "timesfm_smoke.json")
            self.assertTrue(target.is_file())
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), payload)

    def test_rejects_wrong_point_shape(self):
        with self.assertRaisesRegex(ValueError, "point forecast shape"):
            validate_forecast(np.zeros((1, 2)), np.zeros((1, HORIZON, 10)))

    def test_rejects_wrong_quantile_shape(self):
        with self.assertRaisesRegex(ValueError, "quantile forecast shape"):
            validate_forecast(np.zeros((1, HORIZON)), np.zeros((1, HORIZON, 9)))

    def test_rejects_non_finite_forecasts(self):
        point = np.zeros((1, HORIZON))
        point[0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "non-finite"):
            validate_forecast(point, np.zeros((1, HORIZON, 10)))

    def test_rejects_crossed_quantiles(self):
        point = np.zeros((1, HORIZON))
        quantiles = np.zeros((1, HORIZON, 10))
        quantiles[:, :, 1:] = np.arange(9, dtype=float)
        quantiles[0, 0, 4] = -1
        with self.assertRaisesRegex(ValueError, "monotonically"):
            validate_forecast(point, quantiles)


if __name__ == "__main__":
    unittest.main()
