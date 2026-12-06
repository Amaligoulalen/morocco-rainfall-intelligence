"""Synthetic software fixtures only."""

import numpy as np
import pandas as pd
import xarray as xr
import pytest
from src.process import atmosphere, normalize, satellite, regional, WEATHER
from src.features import design, split
from src.config import config
from src.acquire import imerg_url


def weather():
    coords = dict(
        valid_time=pd.date_range("2020-01-01", periods=24, freq="h"),
        latitude=[31.75, 31.5],
        longitude=[352.0, 351.75],
    )
    return xr.Dataset(
        {
            k: (tuple(coords), np.full((24, 2, 2), v, dtype=float), {"units": u})
            for k, v, u in zip(
                ["t2m", "d2m", "msl", "u10", "v10"],
                [290, 280, 101000, 3, 4],
                ["K", "K", "Pa", "m s**-1", "m s**-1"],
            )
        },
        coords=coords,
    )


def test_atmosphere():
    ds = weather()
    c = config()
    np.testing.assert_allclose(normalize(ds, c["bbox"]).lon, [-8.25, -8])
    df = atmosphere(ds, c)
    np.testing.assert_allclose(df.iloc[0], [16.85, 6.85, 1010, 3, 4, 5])
    assert df.iloc[1].isna().all()
    ds.t2m.values[3, 0, 0] = np.nan
    assert np.isnan(atmosphere(ds, c).temp_C.iloc[0])
    with pytest.raises(ValueError):
        normalize(ds.assign_coords(latitude=[31.5, 31.5]), c["bbox"])
    ds.msl.attrs["units"] = "bar"
    with pytest.raises(ValueError):
        atmosphere(ds, c)


def rain_grid(day):
    return xr.Dataset(
        {
            "precipitation": (
                ("time", "lon", "lat"),
                np.ones((1, 4, 4)),
                {"units": "mm/day"},
            )
        },
        coords=dict(
            time=[day],
            lon=[-8.25, -8.15, -8.05, -7.95],
            lat=[31.45, 31.55, 31.65, 31.75],
        ),
    )


def test_rain():
    c = config()
    day = c["days"][0]
    ds = rain_grid(day)
    assert "precipitation[0:1:0][1717:1:1720][1214:1:1217]" in imerg_url(day, c["bbox"])
    assert regional(satellite(ds, c)).item() == pytest.approx(1)
    ds.precipitation.values[0, 1, 0] = np.nan
    assert np.isnan(regional(satellite(ds, c)).item())
    ds.precipitation.values[0, 1, 0] = -1
    with pytest.raises(ValueError):
        satellite(ds, c)


def test_future_and_splits():
    c = config()
    d = pd.DataFrame(1.0, index=c["days"], columns=WEATHER + ["rain_mm"])
    a = design(d)
    d.iloc[40:] = 99
    b = design(d)
    pd.testing.assert_frame_equal(a.iloc[:41, :-1], b.iloc[:41, :-1])
    assert b.lag_1.iloc[41] == 99 and b.mean_3.iloc[41] == pytest.approx(101 / 3)
    d.iloc[40] = np.nan
    assert not design(d).eligible.iloc[40:54].any()
    labels = split(a, c)
    assert labels.unique().tolist() == ["train", "validation", "test"]
    assert labels.index.is_monotonic_increasing
    with pytest.raises(ValueError):
        design(d.drop(d.index[2]))
