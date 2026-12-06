"""Optional, synthetic sequence check."""

import numpy as np
import pandas as pd
import pytest
from src.config import config
from src.process import WEATHER
from src.features import design, split
from src.sequence import gru


def test_gru(tmp_path):
    pytest.importorskip("torch")
    c = dict(config(), models=tmp_path)
    rng = np.random.default_rng(42)
    daily = pd.DataFrame(
        rng.random((91, 7)), index=c["days"], columns=WEATHER + ["rain_mm"]
    )
    frame = design(daily)
    labels = split(frame, c)
    result = gru(frame.drop(columns=["target", "eligible"]), frame.target, labels, c)
    assert len(result) == (labels != "train").sum()
    assert np.isfinite(result).all() and min(result) >= 0
    assert (tmp_path / "gru.pt").exists()
