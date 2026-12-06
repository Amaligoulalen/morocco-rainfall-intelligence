"""Matched source ablations and uncertainty for holdout MAE differences."""

import numpy as np
import pandas as pd
from sklearn.base import clone
from xgboost import XGBRegressor
from .evaluate import scores


def paired_interval(delta: pd.Series, seed: int, block_days: int = 7) -> tuple:
    """Percentiles of resampled paired differences, conditional on the fitted models."""
    n = len(delta)
    contiguous = delta.index.equals(pd.date_range(delta.index.min(), periods=n))
    if not contiguous or n < 10 * block_days:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    # Circular blocks allow each observation equal inclusion probability.
    starts = rng.integers(n, size=(1000, (n + block_days - 1) // block_days))
    samples = (starts[:, :, None] + np.arange(block_days)) % n
    means = delta.to_numpy()[samples.reshape(1000, -1)[:, :n]].mean(axis=1)
    return tuple(np.quantile(means, [0.025, 0.975]))


def compare(
    model: XGBRegressor,
    features: pd.DataFrame,
    target: pd.Series,
    predictions: pd.DataFrame,
    c: dict,
) -> None:
    """Keep dates, seed and selected depth fixed. Remove one evidence source at a time."""
    test = predictions.query("split=='test'").drop(columns="split").copy()
    rain = [k for k in features if k.startswith(("lag_", "mean_", "max_"))]
    calendar = ["sin_year", "cos_year"]
    subsets = {
        "Rain + calendar": rain + calendar,
        "Atmosphere + calendar": [k for k in features if k not in rain],
    }
    for label, columns in subsets.items():
        fitted = clone(model).fit(features.loc[target.index, columns], target)
        test[label] = fitted.predict(features.loc[test.index, columns]).clip(0)
    rows = []
    # Post-hoc imbalance diagnostic, never used for model selection.
    test["Always zero"] = 0.0
    for name in ["XGBoost", *subsets, "Persistence", "Climatology", "Always zero"]:
        delta = (test.XGBoost - test.actual).abs() - (test[name] - test.actual).abs()
        low, high = paired_interval(delta, c["seed"])
        rows.append(
            dict(
                reference=name,
                **scores(test.actual, test[name], c["wet_mm"]),
                full_minus_reference_MAE=delta.mean(),
                lower_95=low,
                upper_95=high,
            )
        )
    pd.DataFrame(rows).to_csv(c["results"] / "comparison.csv", index=False)
    test[["actual", "XGBoost", *subsets]].to_csv(
        c["results"] / "ablation_predictions.csv"
    )
