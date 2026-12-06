# Morocco Rainfall Intelligence

**Next-day precipitation prediction over the Marrakech plain using NASA GPM IMERG and ERA5**

[Research report](reports/RESEARCH_REPORT.md) · [Methods](reports/METHODOLOGY.md) · [Data and provenance](reports/DATASET_DOCUMENTATION.md) · [Predictions](reports/results/study-7f19080d9f/predictions.csv) · [Code walkthrough](reports/CODE_WALKTHROUGH.md)

Can recent satellite rainfall and atmospheric conditions improve next-day estimates of regional rainfall over persistence and monthly climatology? This retrospective study compares six methods on **2,191 consecutive days from 2018 to 2023**. It evaluates both rainfall amount and the ability to detect wet days.

**XGBoost reduced root mean squared error by 27% relative to persistence** on the 439-day holdout. Persistence still had lower mean absolute error. The GRU achieved the lowest mean absolute error among the six methods, yet it detected only 4 of 32 wet days.

![Daily, monthly, annual and seasonal precipitation over the Marrakech plain, 2018–2023](reports/figures/study-7f19080d9f/rainfall.png)

*The study region recorded 177 wet days and 30 days with at least 10 mm of estimated rainfall. Six annual totals provide a short record for assessing climate trends.* [Spatial distribution](reports/figures/study-7f19080d9f/spatial.png) · [Atmospheric history](reports/figures/study-7f19080d9f/history.png)

## Study design

| Component | Specification |
|---|---|
| Domain | Marrakech plain, Tensift region, Morocco · 31.38–31.82° N, 8.32–7.88° W |
| Target | Area-weighted daily precipitation estimated by NASA IMERG Final V07, 16 cells at 0.1° |
| Predictors | Lagged rainfall, trailing means and maxima, calendar phase, temperature, dew point, pressure and wind from four 0.25° ERA5 grid centres |
| Forecast window | Next UTC calendar day, using observations through the end of the previous day |
| Training | 14 January 2018 – 6 August 2021 · 1,301 dates after 13 warm-up days |
| Validation | 7 August 2021 – 18 October 2022 · 438 dates |
| Test | 19 October 2022 – 31 December 2023 · 439 dates |

Each product is aggregated on its own grid using cosine-latitude weights. The models share the same target dates. Training determines preprocessing parameters, validation selects XGBoost depth and GRU stopping time, and the held-out period measures performance. The [91-day pilot](reports/results/pilot-7f19080d9f/results.md) falls within the main training period.

## Held-out results

MAE, RMSE and bias are in mm/day. A wet day has at least 1 mm of precipitation. POD measures the fraction of wet days detected, FAR the fraction of wet forecasts that were false alarms, and CSI the fraction of hits among all observed or predicted wet events.

| Model | MAE | RMSE | R² | Pearson | Bias | POD | FAR | CSI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Persistence | 0.468 | 1.588 | -0.620 | 0.190 | 0.000 | 0.281 | 0.719 | 0.164 |
| Climatology | 0.819 | 1.344 | -0.159 | 0.079 | 0.365 | 0.469 | 0.899 | 0.090 |
| Linear | 0.693 | 1.265 | -0.027 | 0.309 | 0.286 | 0.531 | 0.830 | 0.148 |
| Forest | 0.626 | 1.324 | -0.126 | 0.508 | 0.329 | 0.531 | 0.750 | 0.205 |
| XGBoost | 0.603 | 1.158 | 0.139 | 0.506 | 0.265 | 0.438 | 0.745 | 0.192 |
| GRU | 0.370 | 1.175 | 0.113 | 0.392 | -0.134 | 0.125 | 0.750 | 0.091 |

The random forest had the highest CSI, with 17 hits and 51 false alarms. A post-hoc check illustrates the influence of the 407 dry days. Predicting zero every day would yield an MAE of 0.312 mm/day and miss every wet event. Only three heavy days occurred during testing, limiting conclusions about extreme rainfall.

[All scores by season and intensity](reports/results/study-7f19080d9f/metrics.csv) · [Model settings](reports/results/study-7f19080d9f/experiment.json) · [Validation feature importance](reports/results/study-7f19080d9f/importance.csv)

### What does each data source contribute?

Keeping the calendar features and XGBoost settings fixed, removing ERA5 increased MAE by 0.057 mm/day. Removing rainfall history increased it by 0.053 mm/day. Both 95% paired block bootstrap intervals included zero, so the added value of combining the sources remains uncertain. [Source comparisons and intervals](reports/results/study-7f19080d9f/comparison.csv)

![Test predictions, residuals, errors by season and intensity, and validation feature importance](reports/figures/study-7f19080d9f/verification.png)

## Reproduce the experiment

The linked figures, predictions and score tables can be inspected directly on GitHub. To rebuild them, use Python 3.11 x64 and PowerShell from the repository root. The six-model experiment includes the CPU build of PyTorch.

~~~powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --timeout 120 -r requirements-lock.txt
& $py -m pip install --timeout 120 -r requirements-deep-learning.txt
& $py -m pip check
& $py -m pytest -q
~~~

Follow the [Earthdata access instructions](data/README.md) for IMERG. The default ERA5 route uses Open-Meteo with the ERA5 model selected explicitly. The configuration also supports Copernicus CDS. Run the pilot first, then the six-year study.

~~~powershell
& $py -m scripts.run_pipeline all --gru
& $py -m scripts.run_pipeline all --period study --gru
& $py -m scripts.verify_results --period study
& $py -m streamlit run dashboard/app.py --server.address 127.0.0.1
~~~

Open the [local dashboard](http://127.0.0.1:8501). For a lighter five-model run, omit the deep-learning installation and the `--gru` flag. For an atmospheric pilot without Earthdata access, use `& $py -m scripts.run_pipeline all --source era` in a fresh checkout. The dashboard reads locally processed files.

## Architecture

```mermaid
flowchart LR
  A[IMERG Final subsets] --> C[Validate native grids]
  B[ERA5 via Open-Meteo or CDS] --> C
  C --> D[UTC daily Parquet and rain grid]
  D --> E[Historical analysis]
  D --> F[Shifted features]
  F --> G[Chronological fits]
  G --> H[Held-out metrics and diagnostics]
  E --> I[Streamlit]
  H --> I
```

The [configuration](configs/config.yaml) controls dates, geographic bounds, provider, thresholds and seed. Downloaders reuse cached regional subsets. The [study inventory](reports/results/study-7f19080d9f/inventory.json) records source requests, metadata and SHA-256 checksums. The [notebooks](notebooks/) cover data inspection, precipitation analysis and model verification.

## Limitations and research directions

IMERG is a satellite-derived estimate with retrieval uncertainty. The study rectangle captures part of the Tensift region and smooths localized storms. Final IMERG and ERA5 publication delays limit this evaluation to retrospective use. The supplied IMERG random error field contained unusually high values. We retained it for audit and excluded it from modeling. [Quality review](reports/DATASET_DOCUMENTATION.md)

Next steps include independent rain-gauge validation, additional temporal holdouts and an experiment testing whether spatial context improves detection. The [foundation model proposal](reports/FOUNDATION_MODEL_EXTENSION.md) describes how to evaluate Prithvi WxC and ClimaX against these baselines.

## Data credits

- NASA GES DISC, [GPM IMERG Final daily V07](https://doi.org/10.5067/GPM/IMERGDF/DAY/07).
- Copernicus Climate Change Service, [ERA5 hourly data on single levels](https://doi.org/10.24381/cds.adbb2d47), accessed through [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api).
