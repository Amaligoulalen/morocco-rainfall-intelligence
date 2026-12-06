"""Local, read-only viewer for completed analysis artifacts."""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import xarray as xr
from src.config import config
from src.evaluate import season
from src.analysis import totals, spells, WEATHER, UNITS, TITLES

st.set_page_config(
    page_title="Morocco Rainfall Intelligence", page_icon="🌧️", layout="wide"
)
st.markdown(
    """<style>
[data-testid="stSidebar"] {border-right:1px solid #dce7ef}
[data-testid="stMetric"] {border-top:3px solid #008486;padding:14px;background:#f3f8fa}
.block-container {padding-top:3.6rem;max-width:1380px}
.hero{background:linear-gradient(112deg,#09213b,#103e5b);padding:24px 30px;border-radius:9px;color:white;margin-bottom:22px}
.hero strong{font-size:1.9rem;display:block;letter-spacing:-.7px}
.hero span{font-size:.76rem;letter-spacing:2px;color:#79e3d6;font-weight:600}
</style>""",
    unsafe_allow_html=True,
)
st.sidebar.markdown("### MRI  /  Morocco")
study_ready = (config("study")["results"] / "metrics.csv").exists()
period = st.sidebar.selectbox("Experiment", ["pilot", "study"], index=int(study_ready))
c = config(period)
pages = [
    "Overview",
    "Precipitation Explorer",
    "Geographic Analysis",
    "Atmospheric Analysis",
    "Prediction",
    "Model Evaluation",
    "Research Insights",
]
page = st.sidebar.radio("Workspace", pages)
st.sidebar.caption(
    "NASA GPM IMERG Final V07  ·  0.1°\n\nCopernicus ERA5  ·  0.25°  /  " + c["era"]
)
st.sidebar.caption("Retrospective analysis only  ·  UTC")
st.markdown(
    f'<div class="hero"><span>EARTH OBSERVATION   /   MOROCCO</span><strong>Morocco Rainfall Intelligence</strong>{c["region"]} &nbsp; / &nbsp; {page}</div>',
    unsafe_allow_html=True,
)
path = c["processed"] / "daily.parquet"
results = c["results"]
if not path.exists():
    st.info("No processed observations for this configuration. Run the pipeline first.")
    st.stop()
df = pd.read_parquet(path)
rain = "rain_mm" in df and df.rain_mm.notna().any()
ready = rain and all(
    (results / f).exists()
    for f in ["predictions.csv", "metrics.csv", "importance.csv", "experiment.json"]
)
if ready:
    from src.config import fingerprint

    ready = json.loads((results / "experiment.json").read_text()).get(
        "data_hash"
    ) == fingerprint(df)
w, s, e, n = c["bbox"]
if not rain:
    st.warning(
        "IMERG unavailable. Rainfall estimates, maps and model results are pending Earthdata access."
    )
st.caption(
    f"{df.index[0]:%d %b %Y} – {df.index[-1]:%d %b %Y}   •   {s}° to {n}° N   •   {abs(w)}° {'W' if w < 0 else 'E'} to {abs(e)}° {'W' if e < 0 else 'E'}   •   {c['key']}"
)


def chart(fig: go.Figure, title: str) -> None:
    fig.update_layout(
        title=title,
        template="plotly_white",
        height=375,
        margin=dict(l=12, r=20, t=60, b=15),
        font_color="#163854",
        hovermode="closest",
    )
    st.plotly_chart(fig, use_container_width=True)


def metrics(items: list) -> None:
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(label, value)


def dates() -> pd.DataFrame:
    chosen = st.date_input(
        "UTC interval",
        value=(df.index.min().date(), df.index.max().date()),
        min_value=df.index.min().date(),
        max_value=df.index.max().date(),
    )
    if len(chosen) != 2:
        st.stop()
    return df.loc[str(chosen[0]) : str(chosen[1])]


px.defaults.color_discrete_sequence = [
    "#087f86",
    "#2163a5",
    "#e08439",
    "#67568c",
    "#699635",
    "#993746",
]
if page == "Overview":
    st.subheader("Can recent weather help predict the next day’s rain?")
    st.write(
        "Estimate the next UTC day’s area-average precipitation from prior satellite estimates and atmospheric conditions. The rectangle covers part of the Marrakech plain within the Tensift region."
    )
    metrics(
        [
            ("Calendar days", len(df)),
            ("Complete ERA5 days", df[WEATHER].dropna().shape[0]),
            ("IMERG days", df.rain_mm.count() if rain else 0),
        ]
    )
    if rain:
        r = df.rain_mm
        metrics(
            [
                ("Mean · mm/day", f"{r.mean():.2f}"),
                ("Wet days", int((r >= c["wet_mm"]).sum())),
                ("Maximum · mm/day", f"{r.max():.2f}"),
            ]
        )
        chart(
            px.bar(x=r.index, y=r, labels={"x": "UTC day", "y": "IMERG (mm/day)"}),
            "Daily regional rainfall",
        )
    chart(
        px.line(
            df,
            y=["temp_C", "dew_C"],
            labels={"value": "°C", "date": "UTC day", "variable": "Field"},
        ),
        "Daily temperature and dew point",
    )
    with st.expander("Coverage by field"):
        st.dataframe(df.isna().sum().rename("Missing days"))
elif page == "Atmospheric Analysis":
    d = dates()
    key = st.selectbox(
        "Atmospheric field", WEATHER, format_func=lambda k: TITLES[WEATHER.index(k)]
    )
    label = TITLES[WEATHER.index(key)] + " (" + UNITS[WEATHER.index(key)] + ")"
    chart(px.line(d, y=key, labels={key: label}), "Regional daily mean")
    chart(px.histogram(d, x=key, labels={key: label}), "Distribution of available days")
    if rain:
        chart(
            px.scatter(
                d, x=key, y="rain_mm", labels={key: label, "rain_mm": "IMERG (mm/day)"}
            ),
            "Same-day association · descriptive only",
        )
elif page == "Research Insights":
    st.subheader("Evidence and limits")
    st.write(
        f"Mean daily air temperature was {df.temp_C.mean():.1f} °C across {df.temp_C.count()} available days. This record alone cannot establish a long-term climate trend."
    )
    if ready:
        table = (
            pd.read_csv(results / "metrics.csv")
            .query("split=='test' and group=='all'")
            .set_index("model")
        )
        st.write(
            f"Across {int(table.n.iloc[0])} test days, MAE was {table.loc['XGBoost', 'MAE']:.3f} mm/day for XGBoost, {table.loc['Climatology', 'MAE']:.3f} for climatology and {table.loc['Persistence', 'MAE']:.3f} for persistence."
        )
        held = pd.read_csv(results / "predictions.csv").query("split=='test'")
        wet_count = int((held.actual >= c["wet_mm"]).sum())
        st.write(
            f"Only {wet_count} test days reached {c['wet_mm']} mm. Predicting zero every day gives an MAE of {held.actual.mean():.3f} mm/day and detects no wet days. Read MAE alongside RMSE and wet-day detection."
        )
        if (results / "comparison.csv").exists():
            with st.expander("Input comparisons and weekly block intervals"):
                st.caption(
                    "Negative differences favour full XGBoost. Intervals require at least 70 consecutive test dates."
                )
                st.dataframe(
                    pd.read_csv(results / "comparison.csv")
                    .set_index("reference")[
                        [
                            "MAE",
                            "RMSE",
                            "full_minus_reference_MAE",
                            "lower_95",
                            "upper_95",
                        ]
                    ]
                    .round(3)
                )
    st.write(
        "IMERG blends satellite retrievals with gauge information. Regional averaging can hide intense local rain. Both Final Run and ERA5 arrive after the simulated forecast cutoff."
    )
    st.write(
        "Potential use includes historical water-resource screening. A future study could compare frozen Prithvi WxC or ClimaX embeddings against the same target dates. Neither has been evaluated here."
    )
elif rain and page == "Precipitation Explorer":
    r = dates().rain_mm
    metrics(
        [
            ("Dry", int((r < c["wet_mm"]).sum())),
            ("Wet", int((r >= c["wet_mm"]).sum())),
            ("Heavy", int((r >= c["heavy_mm"]).sum())),
            ("Missing", r.isna().sum()),
        ]
    )
    st.caption(f"Wet ≥ {c['wet_mm']} and heavy ≥ {c['heavy_mm']} mm/day")
    chart(
        px.bar(x=r.index, y=r, labels={"x": "UTC day", "y": "mm/day"}), "Daily rainfall"
    )
    m = totals(r, "MS").dropna()
    if len(m):
        chart(
            px.bar(x=m.index, y=m, labels={"x": "Month", "y": "mm"}), "Complete months"
        )
    st.dataframe(
        r.groupby(season(r.index))
        .agg(["count", "mean", "max"])
        .rename_axis("Season · mm/day")
    )
    st.write("Heavy events · mm/day")
    st.dataframe(r[r >= c["heavy_mm"]].sort_values(ascending=False))
    st.write("Longest consecutive periods within the selection")
    st.dataframe(
        spells(r, c["wet_mm"])
        .sort_values("days", ascending=False)
        .groupby("type")
        .head(5),
        hide_index=True,
    )
elif rain and page == "Geographic Analysis":
    available = df.rain_mm.dropna()
    day = st.selectbox(
        "IMERG date",
        available.index,
        index=int(available.argmax()),
        format_func=lambda x: str(x.date()),
    )
    st.caption(
        "The initial map shows the wettest regional day. The colour scale is fixed across dates."
    )
    with xr.open_dataarray(c["processed"] / "rain.nc") as grid:
        a = grid.sel(time=day)
        fig = go.Figure(
            go.Heatmap(
                x=a.lon.values,
                y=a.lat.values,
                z=a.values,
                colorscale="YlGnBu",
                zmin=0,
                zmax=max(1, float(grid.max())),
                colorbar_title="mm/day",
            )
        )
        fig.add_shape(
            type="rect", x0=w, x1=e, y0=s, y1=n, line=dict(color="#102944", width=2)
        )
        fig.update_xaxes(title="Longitude (°E)")
        fig.update_yaxes(title="Latitude (°N)", scaleanchor="x", scaleratio=1.17)
        chart(fig, "IMERG pixel estimates · study rectangle")
        st.caption(
            "Native 0.1° grid. Boundary denotes the configured box, not a watershed polygon."
        )
elif page in ("Prediction", "Model Evaluation"):
    if not ready:
        st.info("No completed experiment for this run.")
        st.stop()
    pred = pd.read_csv(
        results / "predictions.csv", index_col=0, parse_dates=True
    ).query("split=='test'")
    options = pred.columns.drop(["actual", "split"]).tolist()
    model = st.selectbox("Model", options, index=options.index("XGBoost"))
    st.caption("One UTC day ahead · historical inputs updated daily · delayed products")
    if page == "Prediction":
        chart(
            px.line(pred, y=["actual", model], labels={"value": "mm/day"}),
            "IMERG and held-out predictions",
        )
        fig = px.scatter(
            pred,
            x="actual",
            y=model,
            labels={"actual": "IMERG (mm/day)", model: "Predicted (mm/day)"},
        )
        high = pred[["actual", model]].max().max()
        fig.add_shape(type="line", x0=0, y0=0, x1=high, y1=high, line_dash="dot")
        chart(fig, "Agreement with satellite estimates")
    else:
        group = st.selectbox(
            "Test subset", ["all", "dry", "wet", "heavy", "DJF", "MAM", "JJA", "SON"]
        )
        table = pd.read_csv(results / "metrics.csv")
        st.dataframe(
            table[(table.split == "test") & (table.group == group)]
            .set_index("model")
            .round(3),
            use_container_width=True,
        )
        st.caption(
            "MAE, RMSE and bias in mm/day. Blank values are undefined. Residuals below cover the full test period."
        )
        chart(
            px.scatter(
                x=pred.actual,
                y=pred[model] - pred.actual,
                labels={"x": "IMERG (mm/day)", "y": "Error (mm/day)"},
            ),
            "Residuals",
        )
        imp = pd.read_csv(results / "importance.csv", index_col=0)
        if model in imp:
            chart(
                px.bar(
                    imp[model].sort_values().tail(10),
                    orientation="h",
                    labels={"value": "MAE increase (mm/day)"},
                ),
                "Validation permutation importance",
            )
