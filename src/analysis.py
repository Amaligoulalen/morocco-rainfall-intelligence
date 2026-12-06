"""Compact figures and auditable summaries, with no gap filling."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import xarray as xr
from .evaluate import season
from .process import WEATHER

BLUE, TEAL = "#14639b", "#00847e"
UNITS = ["°C", "°C", "hPa", "m/s", "m/s", "m/s"]
TITLES = [
    "2 m temperature",
    "2 m dew point",
    "Sea-level pressure",
    "10 m eastward wind",
    "10 m northward wind",
    "10 m wind speed",
]


def totals(r: pd.Series, freq: str) -> pd.Series:
    groups = r.resample(freq)
    expected = groups.size().index
    counts = (
        expected.days_in_month
        if freq == "MS"
        else np.where(expected.is_leap_year, 366, 365)
    )
    return groups.sum(min_count=1).where(groups.count() == counts)


def save(fig, c: dict, name: str, title: str, rain: bool = False) -> None:
    fig.suptitle(title, fontsize=15, fontweight="bold", color="#102944")
    for ax in fig.axes:
        ax.spines[["right", "top"]].set_visible(False)
        ax.tick_params(labelsize=8)
    source = "Copernicus ERA5" + (
        " via Open-Meteo" if c["era"] == "openmeteo" else " via CDS"
    )
    if rain:
        source += "   /   NASA GPM IMERG Final V07"
    fig.text(
        0.025,
        0.02,
        f"{c['region']}   |   {c[c['period']][0]} to {c[c['period']][1]} UTC   |   {source}",
        fontsize=8,
    )
    fig.tight_layout(rect=(0.01, 0.05, 0.99, 0.97))
    fig.savefig(c["figures"] / (name + ".png"), dpi=155)
    plt.close(fig)


def analyze(df: pd.DataFrame, c: dict) -> None:
    df.describe().T.to_csv(c["results"] / "summary.csv")
    fig, axes = plt.subplots(3, 2, figsize=(11, 7))
    for k, title, unit, ax in zip(WEATHER, TITLES, UNITS, axes.flat):
        ax.hist(df[k].dropna(), bins=18, color=TEAL, edgecolor="white")
        ax.set(xlabel=f"{title} ({unit})", ylabel="Days")
    save(fig, c, "atmosphere", "Distribution of daily regional means")
    fig, axes = plt.subplots(3, 1, figsize=(11, 6), sharex=True)
    for ax, fields, unit in zip(
        axes, [WEATHER[:2], WEATHER[2:3], ["speed_ms"]], ["°C", "hPa", "m/s"]
    ):
        for k, color in zip(fields, [BLUE, TEAL]):
            ax.plot(df.index, df[k], color=color, label=TITLES[WEATHER.index(k)])
        ax.legend(
            frameon=False, loc="lower left", bbox_to_anchor=(0, 1), ncol=2, fontsize=8
        )
        ax.set_ylabel(unit)
    save(fig, c, "history", "Atmospheric conditions  ·  Daily means")
    if "rain_mm" not in df or not df.rain_mm.notna().any():
        return
    r = df.rain_mm
    spells(r, c["wet_mm"]).to_csv(c["results"] / "spells.csv", index=False)
    df.corr()["rain_mm"].drop("rain_mm").rename("same_day_Pearson").to_csv(
        c["results"] / "correlations.csv"
    )
    fig, ax = plt.subplots(2, 2, figsize=(11, 7))
    ax[0, 0].plot(r.index, r, color=BLUE, lw=0.9)
    ax[0, 0].axhline(c["heavy_mm"], ls="--", color=TEAL, label="Heavy threshold")
    ax[0, 0].legend()
    ax[0, 0].set(title="Daily precipitation", ylabel="mm/day")
    locator = mdates.AutoDateLocator(minticks=3, maxticks=6)
    ax[0, 0].xaxis.set_major_locator(locator)
    ax[0, 0].xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    for a, freq, label in [(ax[0, 1], "MS", "Monthly"), (ax[1, 0], "YS", "Annual")]:
        series = totals(r, freq)
        series.to_csv(c["results"] / (label.lower() + ".csv"))
        a.set(title=label + " totals · complete periods", ylabel="mm")
        if not series.notna().any():
            a.text(0.5, 0.5, "No complete period", transform=a.transAxes, ha="center")
            a.set_axis_off()
            continue
        a.bar(series.index, series, width=23 if freq == "MS" else 270, color=TEAL)
        stride = max(1, int(np.ceil(len(series) / 6)))
        ticks = series.index[::stride]
        a.set_xticks(ticks, ticks.strftime("%b %Y" if freq == "MS" else "%Y"))
    stats = (
        r.groupby(season(r.index))
        .agg(["count", "mean", "max"])
        .reindex(["DJF", "MAM", "JJA", "SON"])
        .dropna(subset=["count"])
    )
    stats["wet_days"] = r.ge(c["wet_mm"]).groupby(season(r.index)).sum()
    stats["dry_days"] = stats["count"] - stats.wet_days
    stats.to_csv(c["results"] / "seasonal.csv")
    stats[["dry_days", "wet_days"]].plot.bar(
        ax=ax[1, 1], color=["#b8ccda", BLUE], rot=0, ylabel="Days"
    )
    ax[1, 1].set_ylim(0, 1.28 * max(1, stats[["dry_days", "wet_days"]].max().max()))
    ax[1, 1].legend(["Dry days", "Wet days"], ncol=2, loc="upper center", frameon=False)
    r[r >= c["heavy_mm"]].sort_values(ascending=False).to_csv(
        c["results"] / "heavy.csv"
    )
    save(fig, c, "rainfall", "Precipitation through time", True)
    with xr.open_dataarray(c["processed"] / "rain.nc") as rain:
        fig, ax = plt.subplots(figsize=(8, 5))
        rain.mean("time").plot(ax=ax, cmap="YlGnBu", cbar_kwargs={"label": "mm/day"})
        ax.set(xlabel="Longitude (°E)", ylabel="Latitude (°N)")
        save(fig, c, "spatial", "Mean precipitation · available days per pixel", True)
    fig, axes = plt.subplots(2, 3, figsize=(11, 6))
    for k, title, unit, ax in zip(WEATHER, TITLES, UNITS, axes.flat):
        ax.scatter(df[k], r, s=8, color=TEAL, alpha=0.55)
        ax.set(xlabel=f"{title} ({unit})", ylabel="Rain (mm/day)")
    save(fig, c, "relationships", "Same-day associations · descriptive only", True)


def spells(rain: pd.Series, wet_mm: float) -> pd.DataFrame:
    """Summarize consecutive wet and dry periods, breaking on missing days."""
    rain = rain.asfreq("D")
    state = pd.Series(np.where(rain >= wet_mm, "Wet", "Dry"), index=rain.index)
    state = state.where(rain.notna(), "Missing")
    groups = state.ne(state.shift()).cumsum()
    table = pd.DataFrame(
        {"start": rain.index, "end": rain.index, "type": state, "mm": rain}
    )
    summary = table.groupby(groups).agg(
        start=("start", "min"),
        end=("end", "max"),
        type=("type", "first"),
        days=("mm", "size"),
        depth_mm=("mm", "sum"),
    )
    return summary[summary.type != "Missing"].reset_index(drop=True)


def diagnostics(c: dict) -> None:
    path = c["results"]
    df = pd.read_csv(path / "predictions.csv", index_col=0, parse_dates=True).query(
        "split=='test'"
    )
    scores = pd.read_csv(path / "metrics.csv").query("split=='test'")
    fig, a = plt.subplots(3, 2, figsize=(12, 10))
    df[["actual", "XGBoost"]].plot(ax=a[0, 0], ylabel="mm/day", color=[BLUE, TEAL])
    a[0, 1].scatter(df.actual, df.XGBoost, color=BLUE, s=12)
    high = df[["actual", "XGBoost"]].max().max()
    a[0, 1].plot([0, high], [0, high], "--", color=TEAL)
    a[0, 1].set(xlabel="IMERG (mm/day)", ylabel="XGBoost (mm/day)")
    a[1, 0].scatter(df.actual, df.XGBoost - df.actual, color=TEAL, s=12)
    a[1, 0].axhline(0, color=BLUE)
    a[1, 0].set(xlabel="IMERG (mm/day)", ylabel="Prediction − estimate (mm/day)")
    scores.query("group=='all'").set_index("model")[["MAE", "RMSE"]].plot.bar(
        ax=a[1, 1], rot=15, ylabel="mm/day", color=[BLUE, TEAL]
    )
    scores.query("model=='XGBoost' and group!='all' and n>0").plot.bar(
        x="group", y="MAE", ax=a[2, 0], color=BLUE, rot=15, ylabel="mm/day"
    )
    imp = pd.read_csv(path / "importance.csv", index_col=0).XGBoost
    if imp.abs().max() < 1e-8:
        a[2, 1].text(
            0.5,
            0.5,
            "No measurable change in validation MAE",
            ha="center",
            transform=a[2, 1].transAxes,
        )
        a[2, 1].set_axis_off()
    else:
        imp.loc[imp.abs().nlargest(6).index].sort_values().plot.barh(
            ax=a[2, 1], color=TEAL, xlabel="Validation MAE increase (mm/day)"
        )
    save(fig, c, "verification", "Held-out predictions and validation importance", True)
    table = scores.query("group=='all'").round(4)
    (path / "results.md").write_text(
        "# Test results · "
        + c["key"]
        + "\n\n```text\n"
        + table.to_string(index=False)
        + "\n```\n\n![Diagnostics](../../figures/"
        + c["key"]
        + "/verification.png)\n",
        encoding="utf8",
    )
