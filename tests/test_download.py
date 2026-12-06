"""Offline tests. Do not contact providers or read real credentials."""

import json
import requests
import pytest
from src.acquire import fetch, EarthdataAccessError, FIELDS
from src.process import hourly_json


def test_access_and_cache(tmp_path, monkeypatch):
    session = requests.Session()
    response = requests.Response()
    response.status_code = 403
    response._content_consumed = True
    monkeypatch.setattr(session, "get", lambda *args, **kwargs: response)
    path = tmp_path / "test.nc"
    with pytest.raises(EarthdataAccessError) as exc:
        fetch(session, "https://example.invalid/", path, "synthetic-secret")
    assert "synthetic-secret" not in str(exc.value)
    assert not path.exists()
    path.write_bytes(b"cached")
    fetch(session, "https://example.invalid/", path)
    assert path.read_bytes() == b"cached"


def test_meteorological_wind(tmp_path):
    raw = {
        "utc_offset_seconds": 0,
        "latitude": 31.5,
        "longitude": -8,
        "hourly_units": dict(zip(FIELDS, ["°C", "°C", "hPa", "m/s", "°"])),
        "hourly": dict(
            time=["2020-01-01T00:00"],
            **dict(zip(FIELDS, [[12], [8], [1020], [4], [90]])),
        ),
    }
    path = tmp_path / "point.json"
    path.write_text(json.dumps(raw))
    data = hourly_json(path)
    assert data.u10.item() == pytest.approx(-4)
    assert abs(data.v10.item()) < 1e-12
    assert data.msl.item() == 102000
