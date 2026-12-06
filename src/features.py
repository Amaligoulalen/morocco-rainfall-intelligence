"""All rows are indexed by the target UTC day, not the issue day."""

import numpy as np
import pandas as pd
from .process import WEATHER


def design(daily: pd.DataFrame) -> pd.DataFrame:
    """Make calendar lags before discarding gaps. Retain a gap-safe sequence mask."""
    if not daily.index.equals(pd.date_range(daily.index.min(), daily.index.max())):
        raise ValueError("Require unique complete calendar index")
    r = daily.rain_mm
    if (r < 0).any() or np.isinf(daily.to_numpy()).any():
        raise ValueError("Invalid observation")
    x = daily[WEATHER].shift(1).copy()
    x["spread_C"] = x.temp_C - x.dew_C
    x["pressure_change"] = x.mslp_hPa.diff()
    for lag in (1, 2, 3, 7):
        x[f"lag_{lag}"] = r.shift(lag)
    for window in (3, 7):
        past = x.lag_1.rolling(window)
        x[f"mean_{window}"] = past.mean()
        x[f"max_{window}"] = past.max()
    phase = (
        2 * np.pi * (x.index.dayofyear - 1) / np.where(x.index.is_leap_year, 366, 365)
    )
    x["sin_year"], x["cos_year"] = np.sin(phase), np.cos(phase)
    # Same seven consecutive feature rows for every model, including optional GRU.
    x["eligible"] = x.notna().all(axis=1).rolling(7).sum().eq(7) & r.notna()
    x["target"] = r
    return x


def split(frame: pd.DataFrame, c: dict) -> pd.Series:
    """Fixed calendar boundaries, independent of missing values."""
    a, b = c["train_fraction"], c["validation_fraction"]
    if not 0 < a < a + b < 1:
        raise ValueError("Invalid fractions")
    i = np.arange(len(frame))
    labels = pd.Series(
        np.select(
            [i < int(len(i) * a), i < int(len(i) * (a + b))],
            ["train", "validation"],
            default="test",
        ),
        index=frame.index,
        name="split",
    )
    labels = labels[frame.eligible]
    if min((labels == k).sum() for k in ["train", "validation", "test"]) < 5:
        raise ValueError("Too few complete cases per split")
    return labels
