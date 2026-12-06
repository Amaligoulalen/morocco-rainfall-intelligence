"""Small, restartable requests. Raw provider responses remain untouched."""

import json
from concurrent.futures import ThreadPoolExecutor
import logging
import math
import shutil
import os
from pathlib import Path
from urllib.parse import urlencode
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

LOG = logging.getLogger(__name__)
APPROVAL = "https://urs.earthdata.nasa.gov/approve_app?client_id=e2WVk8Pw6weeLUKZYOxvTQ"


class EarthdataAccessError(RuntimeError):
    """Authentication or application authorization is missing."""


ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
NASA = "https://opendap.earthdata.nasa.gov/collections/C2723754864-GES_DISC/granules/"
FIELDS = [
    "temperature_2m",
    "dew_point_2m",
    "pressure_msl",
    "wind_speed_10m",
    "wind_direction_10m",
]
CDS = [
    "2m_temperature",
    "2m_dewpoint_temperature",
    "mean_sea_level_pressure",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
]


def nodes(lo: float, hi: float, step: float, origin: float = 0) -> list:
    return list(
        range(
            math.ceil((lo - origin) / step - 1e-7),
            math.floor((hi - origin) / step + 1e-7) + 1,
        )
    )


def points(c: dict) -> list:
    w, s, e, n = c["bbox"]
    grid = [(y / 4, x / 4) for y in nodes(s, n, 0.25) for x in nodes(w, e, 0.25)]
    if not grid or len(grid) > 25:
        raise ValueError("Use CDS for large boxes or include a 0.25 degree grid centre")
    return grid


def imerg_url(day, bbox: list) -> str:
    """GES DISC daily V07B dimension order is time, lon, lat."""
    w, s, e, n = bbox
    x, y = nodes(w, e, 0.1, -179.95), nodes(s, n, 0.1, -89.95)
    if not x or not y:
        raise ValueError("No IMERG pixels")
    name = (
        f"GPM_3IMERGDF.07%3A3B-DAY.MS.MRG.3IMERG.{day:%Y%m%d}-S000000-E235959.V07B.nc4"
    )
    lon, lat = f"[{x[0]}:1:{x[-1]}]", f"[{y[0]}:1:{y[-1]}]"
    return (
        NASA
        + name
        + f".nc4?time,lon{lon},lat{lat},precipitation[0:1:0]{lon}{lat},randomError[0:1:0]{lon}{lat}"
    )


def fetch(session: requests.Session, url: str, path: Path, token: str = "") -> None:
    if path.exists():
        return
    LOG.info("Fetching %s", path.name)
    headers = {"Authorization": "Bearer " + token} if token else {}
    with session.get(url, headers=headers, timeout=(15, 100), stream=True) as response:
        if token and response.status_code in (401, 403):
            raise EarthdataAccessError(
                f"NASA HTTP {response.status_code}. Check token expiry and review GES DISC terms at {APPROVAL}"
            )
        response.raise_for_status()
        body = bytearray()
        for block in response.iter_content(65536):
            body.extend(block)
            if len(body) > 16_000_000:
                raise ValueError("Unexpectedly large subset")
    if path.suffix == ".json":
        if "hourly" not in json.loads(body):
            raise ValueError("Missing hourly response")
    elif not body.startswith((b"CDF", b"\x89HDF")):
        raise ValueError("Expected NetCDF. Check token and GES DISC authorization")
    tmp = path.with_suffix(".part")
    tmp.write_bytes(body)
    tmp.replace(path)
    path.with_suffix(".url").write_text(url, encoding="utf8")


def client_session() -> requests.Session:
    session = requests.Session()
    session.mount(
        "https://",
        HTTPAdapter(
            max_retries=Retry(
                total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504]
            )
        ),
    )
    return session


def download(c: dict, source: str) -> None:
    days = c["days"]
    session = client_session()
    if source == "imerg":
        if c["period"] == "study":
            # Reuse matching pilot subsets only when the exact constraint matches.
            pilot = c["raw"].with_name(c["key"].replace("study-", "pilot-"))
            for day in days:
                dest = c["raw"] / f"rain-{day:%Y%m%d}.nc"
                cached = pilot / dest.name
                note = cached.with_suffix(".url")
                if (
                    not dest.exists()
                    and cached.exists()
                    and note.exists()
                    and note.read_text() == imerg_url(day, c["bbox"])
                ):
                    shutil.copyfile(cached, dest.with_suffix(".part"))
                    dest.with_suffix(".part").replace(dest)
                    shutil.copyfile(note, dest.with_suffix(".url"))
        token = os.getenv("EARTHDATA_TOKEN", "")
        secret = c["raw"].parents[2] / ".earthdata-token"
        if not token and secret.is_file():
            token = secret.read_text(encoding="utf-8-sig").strip()
        if token and (not token.isascii() or not token.isprintable() or " " in token):
            raise EarthdataAccessError(
                "Expected a single Earthdata token without a Bearer prefix"
            )
        missing = [
            day for day in days if not (c["raw"] / f"rain-{day:%Y%m%d}.nc").exists()
        ]
        if missing and not token:
            raise EarthdataAccessError("EARTHDATA_TOKEN required. See data/README.md")

        def batch(dates):
            with client_session() as connection:
                for day in dates:
                    fetch(
                        connection,
                        imerg_url(day, c["bbox"]),
                        c["raw"] / f"rain-{day:%Y%m%d}.nc",
                        token,
                    )

        # Check authorization before opening concurrent connections.
        batch(missing[:1])
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(batch, [missing[i::4] for i in range(1, 5)]))
    elif c["era"] == "openmeteo":
        for year in days.year.unique():
            dates = days[days.year == year]
            for lat, lon in points(c):
                params = dict(
                    latitude=lat,
                    longitude=lon,
                    start_date=str(dates[0].date()),
                    end_date=str(dates[-1].date()),
                    models="era5",
                    hourly=",".join(FIELDS),
                    elevation="nan",
                    cell_selection="nearest",
                    wind_speed_unit="ms",
                    timezone="GMT",
                )
                fetch(
                    session,
                    ARCHIVE + "?" + urlencode(params),
                    c["raw"] / f"era-{year}-{lat}-{lon}.json",
                )
    else:
        import cdsapi

        client = cdsapi.Client()
        w, s, e, n = c["bbox"]
        for month in days.to_period("M").unique():
            dates = days[days.to_period("M") == month]
            path = c["raw"] / f"era-{month}.nc"
            if not path.exists():
                request = dict(
                    product_type=["reanalysis"],
                    variable=CDS,
                    year=[str(month.year)],
                    month=[f"{month.month:02}"],
                    day=dates.strftime("%d").tolist(),
                    time=[f"{h:02}:00" for h in range(24)],
                    area=[n, w, s, e],
                    data_format="netcdf",
                    download_format="unarchived",
                )
                tmp = path.with_suffix(".part")
                client.retrieve("reanalysis-era5-single-levels", request, str(tmp))
                tmp.replace(path)
                path.with_suffix(".request").write_text(json.dumps(request))
