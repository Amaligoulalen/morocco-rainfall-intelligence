"""Cross-check exported predictions against daily data, native pixels and fitted dates."""

import argparse
import json
import numpy as np
import pandas as pd
import xarray as xr
from src.config import config, fingerprint
from src.features import design, split


def verify(c: dict) -> None:
    """Fail on missing dates, stale outputs, invalid forecasts or inconsistent scores."""
    data = pd.read_parquet(c["processed"] / "daily.parquet")
    result = c["results"]
    run = json.loads((result / "experiment.json").read_text())
    if run["data_hash"] != fingerprint(data) or run["run"] != c["key"]:
        raise ValueError("Daily data or configuration has changed since training")
    pd.testing.assert_index_equal(data.index, c["days"])
    with xr.open_dataarray(c["processed"] / "rain.nc") as grid:
        weights = np.cos(np.deg2rad(grid.lat.values))
        regional = np.average(
            grid.values.mean(axis=2, dtype=float), axis=1, weights=weights
        )
        np.testing.assert_allclose(
            data.rain_mm, regional, rtol=1e-6, atol=1e-8, equal_nan=True
        )
    pred = pd.read_csv(result / "predictions.csv", index_col=0, parse_dates=True)
    labels = split(design(data), c)
    pd.testing.assert_series_equal(
        pred.split, labels[labels != "train"], check_freq=False
    )
    np.testing.assert_allclose(pred.actual, data.rain_mm.loc[pred.index])
    np.testing.assert_allclose(pred.Persistence, data.rain_mm.shift(1).loc[pred.index])
    training = data.rain_mm.loc[labels[labels == "train"].index]
    monthly = training.groupby(training.index.month).mean()
    np.testing.assert_allclose(
        pred.Climatology,
        [monthly.get(day.month, training.mean()) for day in pred.index],
    )
    models = pred.columns.drop(["actual", "split"])
    if not np.isfinite(pred[models]).all().all() or (pred[models] < 0).any().any():
        raise ValueError("Invalid model predictions")
    if run["gru_enabled"] != ("GRU" in models):
        raise ValueError("Inconsistent GRU setting")
    summary = pd.read_csv(result / "metrics.csv").query("group=='all'")
    for period, rows in pred.groupby("split"):
        table = summary[summary.split == period].set_index("model").loc[models]
        errors = rows[models].sub(rows.actual, axis=0)
        np.testing.assert_array_equal(table.n, np.full(len(models), len(rows)))
        for k, values in {
            "MAE": errors.abs().mean(),
            "RMSE": np.sqrt(errors.pow(2).mean()),
            "bias": errors.mean(),
        }.items():
            np.testing.assert_allclose(table[k], values, rtol=1e-5, atol=1e-7)
        print(f"{period} verified for {len(models)} models and {len(rows)} dates")
    print(f"{c['key']} verified against {len(data)} daily rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--period", choices=["pilot", "study"], default="pilot")
    verify(config(parser.parse_args().period))
