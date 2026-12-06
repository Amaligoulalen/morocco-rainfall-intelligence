"""Continuous and threshold-based verification on common dates."""

import numpy as np
import pandas as pd


def season(index: pd.DatetimeIndex) -> np.ndarray:
    return np.array(["DJF", "MAM", "JJA", "SON"])[index.month % 12 // 3]


def scores(actual, predicted, threshold: float) -> dict:
    y, p = np.asarray(actual, float), np.asarray(predicted, float)
    if y.shape != p.shape or not (np.isfinite(y).all() and np.isfinite(p).all()):
        raise ValueError("Expected matched, finite predictions")
    keys = ("MAE", "RMSE", "R2", "Pearson", "bias", "POD", "FAR", "CSI")
    if not len(y):
        return dict(n=0, **dict.fromkeys(keys, np.nan))
    obs, pred = y >= threshold, p >= threshold
    hits = (obs & pred).sum()
    error = p - y

    def ratio(a, b):
        return a / b if b else np.nan

    return dict(
        n=len(y),
        MAE=np.abs(error).mean(),
        RMSE=np.sqrt((error**2).mean()),
        R2=1 - ratio((error**2).sum(), ((y - y.mean()) ** 2).sum()),
        Pearson=np.corrcoef(y, p)[0, 1] if np.ptp(y) and np.ptp(p) else np.nan,
        bias=error.mean(),
        POD=ratio(hits, obs.sum()),
        FAR=ratio((~obs & pred).sum(), pred.sum()),
        CSI=ratio(hits, (obs | pred).sum()),
    )


def evaluate(predictions: pd.DataFrame, c: dict) -> pd.DataFrame:
    rows = []
    for period, block in predictions.groupby("split"):
        y = block.actual
        masks = {
            "all": y.notna(),
            "dry": y < c["wet_mm"],
            "wet": y >= c["wet_mm"],
            "heavy": y >= c["heavy_mm"],
        }
        masks.update(
            {s: season(block.index) == s for s in ("DJF", "MAM", "JJA", "SON")}
        )
        for group, mask in masks.items():
            for name in block.columns.drop(["actual", "split"]):
                rows.append(
                    dict(
                        split=period,
                        group=group,
                        model=name,
                        **scores(y[mask], block.loc[mask, name], c["wet_mm"]),
                    )
                )
    return pd.DataFrame(rows)
