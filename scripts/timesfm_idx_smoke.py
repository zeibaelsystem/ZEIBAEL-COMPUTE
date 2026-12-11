#!/usr/bin/env python3
"""Public-safe TimesFM 2.5 inference smoke test for ZEIBAEL IDX research.

This validates model loading and tensor contracts only. Synthetic input is used;
it is not a trading backtest and must never be presented as evidence of alpha.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import numpy as np

MODEL_ID = "google/timesfm-2.5-200m-pytorch"
HORIZON = 12
CONTEXT = 512


def validate_forecast(point: Any, quantiles: Any, horizon: int = HORIZON) -> dict[str, Any]:
    point_array = np.asarray(point, dtype=np.float64)
    quantile_array = np.asarray(quantiles, dtype=np.float64)
    if point_array.shape != (1, horizon):
        raise ValueError(f"point forecast shape must be (1, {horizon})")
    if quantile_array.shape != (1, horizon, 10):
        raise ValueError(f"quantile forecast shape must be (1, {horizon}, 10)")
    if not np.isfinite(point_array).all() or not np.isfinite(quantile_array).all():
        raise ValueError("forecast contains non-finite values")
    ordered = quantile_array[0, :, 1:]
    if np.any(np.diff(ordered, axis=1) < -1e-7):
        raise ValueError("quantile forecasts are not monotonically ordered")
    return {
        "point_shape": list(point_array.shape),
        "quantile_shape": list(quantile_array.shape),
        "finite": True,
        "quantiles_ordered": True,
        "median_matches_point": bool(np.allclose(point_array[0], quantile_array[0, :, 5], atol=1e-4, rtol=1e-4)),
    }


def make_public_fixture() -> np.ndarray:
    """Deterministic synthetic log returns; no private or market data."""
    index = np.arange(CONTEXT, dtype=np.float32)
    cycle = 0.0007 * np.sin(index / 17.0) + 0.0003 * np.cos(index / 41.0)
    drift = 0.00005 * np.sin(index / 83.0)
    return (cycle + drift).astype(np.float32)


def write_result(result: dict[str, Any], output_dir: str | os.PathLike[str]) -> Path:
    """Write into the runner's reviewed ZEIBAEL_OUTPUT_DIR/files contract."""
    target = Path(output_dir) / "files" / "timesfm_smoke.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return target


def run_smoke() -> dict[str, Any]:
    import timesfm

    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(
        MODEL_ID,
        torch_compile=False,
    )
    model.compile(
        timesfm.ForecastConfig(
            max_context=CONTEXT,
            max_horizon=HORIZON,
            normalize_inputs=True,
            per_core_batch_size=1,
            use_continuous_quantile_head=True,
            infer_is_positive=False,
            fix_quantile_crossing=True,
        )
    )
    point, quantiles = model.forecast(
        horizon=HORIZON,
        inputs=[make_public_fixture()],
    )
    validation = validate_forecast(point, quantiles)
    result = {
        "status": "success",
        "purpose": "inference_smoke_only",
        "model_id": MODEL_ID,
        "context_points": CONTEXT,
        "horizon_points": HORIZON,
        "input_kind": "deterministic_synthetic_log_returns",
        **validation,
        "median_forecast_log_returns": np.asarray(point)[0].astype(float).tolist(),
    }
    output_dir = os.environ.get("ZEIBAEL_OUTPUT_DIR")
    if output_dir:
        write_result(result, output_dir)
    print("ZEIBAEL_TIMESFM_SMOKE=" + json.dumps(result, separators=(",", ":")))
    return result


if __name__ == "__main__":
    run_smoke()
