"""Synthetic numerical checks. No published model scores."""

import pandas as pd
import numpy as np
import pytest
from src.config import config
from src.evaluate import scores
from src.models import train
from src.process import WEATHER


def test_scores():
    s = scores([0, 2, 3, 0], [0, 2, 0, 1], 1)
    assert (
        s["MAE"] == 1 and s["bias"] == -0.5 and s["RMSE"] == pytest.approx(np.sqrt(2.5))
    )
    assert s["POD"] == s["FAR"] == 0.5 and s["CSI"] == pytest.approx(1 / 3)
    assert np.isnan(scores([0], [0], 1)["FAR"])
    assert scores([1, 2, 3], [1, 2, 3], 1)["R2"] == 1


def test_fit(tmp_path):
    c = dict(config(), results=tmp_path, models=tmp_path)
    rng = np.random.default_rng(3)
    df = pd.DataFrame(rng.normal(size=(91, 6)), columns=WEATHER, index=c["days"])
    df["rain_mm"] = rng.poisson(1, 91)
    summary = train(df, c)
    comparison = pd.read_csv(tmp_path / "comparison.csv").set_index("reference")
    assert len(comparison) == 6
    assert comparison.loc["Always zero", "MAE"] == pytest.approx(
        df.rain_mm.tail(19).mean()
    )
    ablation = pd.read_csv(tmp_path / "ablation_predictions.csv")
    assert len(ablation) == 19 and ablation.notna().all().all()
    overall = summary.query("split=='test' and group=='all'")
    assert len(overall) == 5 and overall.n.nunique() == 1
    pred = pd.read_csv(tmp_path / "predictions.csv")
    np.testing.assert_array_equal(pred.Persistence, df.rain_mm.shift().tail(len(pred)))
    assert pred.query("split=='test'").Climatology.nunique() == 1


def test_blocks_and_spells():
    from src.comparison import paired_interval
    from src.analysis import spells

    index = pd.date_range("2000-01-01", periods=90)
    assert paired_interval(pd.Series(-1.0, index=index), 11) == (-1.0, -1.0)
    assert np.isnan(paired_interval(pd.Series(0.0, index=index.delete(7)), 11)[0])
    result = spells(pd.Series([0.0, 0.0, np.nan, 0.0, 1.0, 2.0], index=index[:6]), 1)
    assert result.days.tolist() == [2, 1, 2]
    assert result.type.tolist() == ["Dry", "Dry", "Wet"]
