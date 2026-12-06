"""Run identity and local paths."""

import hashlib
import json
from pathlib import Path
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]


def config(period: str = "pilot", root: Path = ROOT) -> dict:
    c = yaml.safe_load((root / "configs/config.yaml").read_text(encoding="utf-8-sig"))
    w, s, e, n = c["bbox"]
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
        raise ValueError("Expected west, south, east, north")
    if c["era"] not in ("cds", "openmeteo") or not 0 < c["wet_mm"] < c["heavy_mm"]:
        raise ValueError("Invalid source or thresholds")
    start, end = c[period]
    days = pd.date_range(start, end, name="date")
    if not len(days):
        raise ValueError("Empty period")
    key = (
        period
        + "-"
        + hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()[:10]
    )
    paths = {
        k: root / v / key
        for k, v in dict(
            raw="data/raw",
            processed="data/processed",
            results="reports/results",
            figures="reports/figures",
            models="artifacts/models",
        ).items()
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return dict(**c, **paths, days=days, period=period, key=key)


def fingerprint(daily: pd.DataFrame) -> str:
    """Bind predictions to exact daily records, including index and column order."""
    values = pd.util.hash_pandas_object(daily, index=True).to_numpy().tobytes()
    return hashlib.sha256(values + repr(list(daily.columns)).encode()).hexdigest()
