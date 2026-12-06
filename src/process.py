"""Convert provider grids to daily, area-weighted UTC records."""

import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
from .acquire import FIELDS, points, nodes

WEATHER = ["temp_C", "dew_C", "mslp_hPa", "u_ms", "v_ms", "speed_ms"]


def normalize(ds: xr.Dataset, bbox: list) -> xr.Dataset:
    """Select cell centres in a non-wrapping rectangle on [-180, 180)."""
    ds = ds.rename(
        {
            k: v
            for k, v in {
                "latitude": "lat",
                "longitude": "lon",
                "valid_time": "time",
            }.items()
            if k in ds.dims
        }
    )
    ds = ds.assign_coords(lon=(ds.lon.astype(float) + 180) % 360 - 180)
    for dim in ("time", "lat", "lon"):
        if ds.get_index(dim).has_duplicates or ds.get_index(dim).hasnans:
            raise ValueError(f"Duplicate or missing {dim}")
        ds = ds.sortby(dim)
    if (abs(ds.lat) > 90).any() or not np.isfinite(ds.lon).all():
        raise ValueError("Invalid coordinates")
    w, s, e, n = bbox
    ds = ds.sel(lat=slice(s - 1e-5, n + 1e-5), lon=slice(w - 1e-5, e + 1e-5))
    if not all(ds.sizes.values()):
        raise ValueError("Empty selection")
    return ds


def regional(a: xr.DataArray) -> xr.DataArray:
    """Return a complete-cell cosine-weighted regional mean at each time."""
    return a.weighted(np.cos(np.deg2rad(a.lat))).mean(("lat", "lon"), skipna=False)


def checked(a: xr.DataArray, units: tuple) -> xr.DataArray:
    if a.attrs.get("units") not in units or set(a.dims) != {"lat", "lon", "time"}:
        raise ValueError(
            f"Unexpected units or dimensions for {a.name}: {a.attrs}, {a.dims}"
        )
    if np.isinf(a).any():
        raise ValueError("Infinite observations")
    return a


def hourly_json(path: Path) -> xr.Dataset:
    raw = json.loads(path.read_bytes())
    if raw["utc_offset_seconds"] or [raw["hourly_units"][k] for k in FIELDS] != [
        "°C",
        "°C",
        "hPa",
        "m/s",
        "°",
    ]:
        raise ValueError("Expected UTC and metric Open-Meteo fields")
    t, d, p, speed, angle = [np.array(raw["hourly"][k], dtype=float) for k in FIELDS]
    if (speed < 0).any() or (angle < 0).any() or (angle > 360).any():
        raise ValueError("Invalid wind")
    rad = np.deg2rad(angle)
    arrays = [
        t + 273.15,
        d + 273.15,
        p * 100,
        -speed * np.sin(rad),
        -speed * np.cos(rad),
    ]
    ds = xr.Dataset(
        {
            k: ("time", a, {"units": u})
            for k, a, u in zip(
                ["t2m", "d2m", "msl", "u10", "v10"],
                arrays,
                ["K", "K", "Pa", "m/s", "m/s"],
            )
        },
        coords={"time": pd.to_datetime(raw["hourly"]["time"])},
    )
    return ds.expand_dims(lat=[raw["latitude"]], lon=[raw["longitude"]])


def atmosphere(ds: xr.Dataset, c: dict) -> pd.DataFrame:
    """Reduce a native atmospheric grid to complete daily UTC field means."""
    ds = normalize(ds, c["bbox"])
    if (ds.time.to_index().floor("h") != ds.time.to_index()).any():
        raise ValueError("Non-hourly timestamp")
    t, d = (checked(ds[k], ("K",)) - 273.15 for k in ("t2m", "d2m"))
    p = checked(ds.msl, ("Pa",)) / 100
    u, v = (checked(ds[k], ("m/s", "m s**-1", "m s-1")) for k in ("u10", "v10"))
    if ((p <= 0) | (d > t + 2)).any():
        raise ValueError("Check pressure and dew point")
    weather = xr.Dataset(dict(zip(WEATHER, [t, d, p, u, v, np.hypot(u, v)])))
    hourly = regional(weather).to_dataframe()[WEATHER]
    hours = pd.date_range(
        c["days"][0], c["days"][-1] + pd.Timedelta(hours=23), freq="h"
    )
    if not hourly.index.isin(hours).all():
        raise ValueError("Outside configured dates")
    hourly = hourly.reindex(hours)
    daily = hourly.resample("D")
    return daily.mean().where(daily.count() == 24).rename_axis("date")


def satellite(ds: xr.Dataset, c: dict) -> xr.DataArray:
    """Validate IMERG daily depths and retain native cells for mapping."""
    ds = normalize(ds, c["bbox"])
    a = checked(ds.precipitation, ("mm/day", "mm day-1", "mm d-1", "mm"))
    if (a < 0).any():
        raise ValueError("Negative precipitation")
    w, s, e, n = c["bbox"]
    for coord, lo, hi, base in [(a.lat, s, n, -89.95), (a.lon, w, e, -179.95)]:
        expected = base + 0.1 * np.array(nodes(lo, hi, 0.1, base))
        if len(coord) != len(expected) or not np.allclose(
            coord, expected, atol=2e-5, rtol=0
        ):
            raise ValueError("Wrong IMERG grid")
    dates = a.time.to_index()
    if isinstance(dates, xr.CFTimeIndex):
        dates = pd.DatetimeIndex([pd.Timestamp(v.year, v.month, v.day) for v in dates])
    days = dates.normalize()
    if days.has_duplicates or not days.isin(c["days"]).all():
        raise ValueError("Invalid daily timestamps")
    return a.assign_coords(time=days).transpose("time", "lat", "lon")


def inspect(c: dict) -> list:
    """Inventory source metadata without leaking credentials."""
    records = []
    inventory = c["results"] / "inventory.json"
    cached = {}
    if inventory.exists():
        cached = {
            r["file"]: r for r in json.loads(inventory.read_text(encoding="utf8"))
        }
    for path in sorted(c["raw"].glob("*")):
        if path.suffix not in (".json", ".nc"):
            continue
        row = dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        for suffix in (".url", ".request"):
            sidecar = path.with_suffix(suffix)
            if sidecar.exists():
                row["request"] = sidecar.read_text(encoding="utf8")
        prior = cached.get(path.name)
        if (
            prior
            and prior["sha256"] == row["sha256"]
            and prior.get("request") == row.get("request")
        ):
            records.append(prior)
            continue
        if path.suffix == ".json":
            obj = json.loads(path.read_bytes())
            row.update(
                {
                    k: obj[k]
                    for k in ("latitude", "longitude", "hourly_units", "timezone")
                }
            )
            row.update(hours=len(obj["hourly"]["time"]))
        else:
            with xr.open_dataset(path) as ds:
                row.update(
                    dims=dict(ds.sizes),
                    attributes={
                        k: ds.attrs[k]
                        for k in (
                            "title",
                            "DOI",
                            "BeginDate",
                            "EndDate",
                            "ProductionTime",
                            "institution",
                            "source",
                        )
                        if k in ds.attrs
                    },
                    variables={
                        k: dict(v.attrs, fill=v.encoding.get("_FillValue"), dims=v.dims)
                        for k, v in ds.variables.items()
                    },
                )
        records.append(row)
    tmp = inventory.with_suffix(".part")
    tmp.write_text(json.dumps(records, indent=2, default=str), encoding="utf8")
    tmp.replace(inventory)
    return records


def process(c: dict) -> pd.DataFrame:
    """Validate cached inputs and write native IMERG and matched regional data."""
    parts = []
    for path in sorted(c["raw"].glob("era-*.*")):
        if path.suffix == ".nc" and c["era"] == "cds":
            with xr.open_dataset(path) as ds:
                parts.append(ds.load())
        if path.suffix == ".json" and c["era"] == "openmeteo":
            parts.append(hourly_json(path))
    if not parts:
        raise FileNotFoundError("No ERA5 inputs. Run download first.")
    grid = xr.combine_by_coords(parts, combine_attrs="drop_conflicts")
    if c["era"] == "openmeteo":
        expected = points(c)
        if len(parts) != len(expected) * len(c["days"].year.unique()) or set(
            expected
        ) != {(float(y), float(x)) for y in grid.lat.values for x in grid.lon.values}:
            raise ValueError("Missing or displaced ERA5 grid points")
    daily = atmosphere(grid, c)
    pixels = []
    quality = []
    for path in sorted(c["raw"].glob("rain-*.nc")):
        with xr.open_dataset(path) as ds:
            a = satellite(ds, c).load()
            if a.sizes["time"] != 1 or path.stem != "rain-" + a.time.to_index()[
                0
            ].strftime("%Y%m%d"):
                raise ValueError("IMERG date mismatch")
            pixels.append(a)
            if "randomError" in ds:
                err = checked(
                    normalize(ds, c["bbox"]).randomError,
                    ("mm/day", "mm day-1", "mm d-1"),
                )
                if (err < 0).any():
                    raise ValueError("Negative random error magnitude")
                quality.append(
                    {
                        "date": a.time.to_index()[0],
                        "valid_pixels": int(a.count()),
                        "error_pixels": int(err.count()),
                        "mean_pixel_random_error_mm_day": float(err.mean()),
                    }
                )
    if quality:
        pd.DataFrame(quality).to_csv(c["results"] / "quality.csv", index=False)
    if pixels:
        rain = xr.concat(pixels, "time", join="exact").reindex(time=c["days"].values)
        rain.attrs.update(units="mm/day", source="NASA GPM_3IMERGDF.07")
        rain.to_netcdf(c["processed"] / "rain.nc")
        daily["rain_mm"] = regional(rain).values
    daily.to_parquet(c["processed"] / "daily.parquet")
    selection = {
        k: c[k]
        for k in (
            "region",
            "bbox",
            "era",
            "period",
            "key",
            "wet_mm",
            "heavy_mm",
            "seed",
            "train_fraction",
            "validation_fraction",
        )
    }
    selection["dates"] = c[c["period"]]
    (c["results"] / "selection.json").write_text(
        json.dumps(selection, indent=2), encoding="utf8"
    )
    daily.isna().sum().rename("missing_days").to_csv(c["results"] / "missing.csv")
    inspect(c)
    return daily
