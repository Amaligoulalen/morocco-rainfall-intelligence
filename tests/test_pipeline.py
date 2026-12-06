"""Exercise file I/O, plots, training and every page in an isolated synthetic run."""

import numpy as np
import pandas as pd
import xarray as xr
from src import config as cfg
from src.analysis import totals
from scripts.run_pipeline import run
from scripts.verify_results import verify
from test_data import weather, rain_grid


def test_incomplete_totals():
    d = pd.Series(1.0, index=pd.date_range("2020-01-01", periods=58))
    assert totals(d, "MS").iloc[0] == 31
    assert np.isnan(totals(d, "MS").iloc[1])
    assert np.isnan(totals(d, "YS").iloc[0])


def test_end_to_end(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    c = cfg.config()
    c["era"] = "cds"
    for key in ["raw", "processed", "results", "models", "figures"]:
        c[key] = tmp_path / key
        c[key].mkdir()
    ds = xr.concat(
        [
            weather().assign_coords(valid_time=pd.date_range(day, periods=24, freq="h"))
            for day in c["days"]
        ],
        dim="valid_time",
    )
    ds.to_netcdf(c["raw"] / "era-test.nc")
    for i, day in enumerate(c["days"]):
        a = rain_grid(day)
        a["randomError"] = a.precipitation.copy()
        a.precipitation.values[:] = i % 13 if i % 3 == 0 else 0
        a.to_netcdf(c["raw"] / f"rain-{day:%Y%m%d}.nc")
    run(c, "process")
    run(c, "analyze")
    run(c, "train")
    verify(c)
    quality = pd.read_csv(c["results"] / "quality.csv")
    assert quality.valid_pixels.eq(16).all() and quality.error_pixels.eq(16).all()
    assert len(list(c["figures"].glob("*.png"))) == 6
    assert (c["results"] / "results.md").exists()
    monkeypatch.setattr(cfg, "config", lambda period: c)
    app = AppTest.from_file(
        str(cfg.ROOT / "dashboard/app.py"), default_timeout=30
    ).run()
    assert not app.exception
    for page in app.sidebar.radio[0].options:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page


def test_empty_dashboard(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    c = dict(cfg.config(), processed=tmp_path)
    monkeypatch.setattr(cfg, "config", lambda period: c)
    app = AppTest.from_file(
        str(cfg.ROOT / "dashboard/app.py"), default_timeout=30
    ).run()
    assert not app.exception and app.info
