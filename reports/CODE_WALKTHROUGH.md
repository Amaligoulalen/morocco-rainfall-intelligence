# Code walkthrough

## Follow one target day

Consider a target dated 20 January. The row timestamp is midnight at the **start** of 20 January. Its lag_1 comes from 19 January. Its three-day rainfall mean uses 17–19 January. The atmospheric fields summarize all hours of 19 January. The target accumulates 20 January. If a required hour is missing the affected field remains null. A dropped calendar day must never move 18 January into yesterday's slot.

## Entry point and storage

| File | What to follow |
|---|---|
| configs/config.yaml | Editable rectangle [west, south, east, north], inclusive dates, provider, rainfall cutoffs, seed and calendar fractions. Keep date strings quoted. |
| src/config.py | config(period, root) reads YAML, validates scope, builds a daily DatetimeIndex, hashes the settings and returns one dictionary c. Each run has raw, processed, figures, results and models directories. The hash separates settings, not source-code revisions. |
| scripts/run_pipeline.py | run(c, stage, source, deep) routes download, inspect, process, analyze, train or all. source controls acquisition only. all may continue with atmospheric data after an Earthdata authorization error. Explicit download fails visibly. train uses existing Parquet. |
| requirements.txt, requirements-lock.txt | Direct requirements and resolved Python 3.11 Windows environment. The separate deep learning file adds optional PyTorch. |
| data/README.md, .gitignore | Document variable names and exclude local credentials, environments, caches and large outputs. No environment file parser runs. |

## Sources to observations

**src/acquire.py** uses requests, urllib3 and optionally cdsapi. nodes(lo, hi, step, origin) converts centre bounds to inclusive integer indices. points(c) returns ERA5 quarter-degree centres. imerg_url(day, bbox) constructs a DAP constraint on daily fields. fetch(session, url, path, token) streams a bounded download, checks format and replaces a temporary file only after the response is complete. download(c, source) reuses cached files. Annual JSON requests minimize API calls. Monthly CDS requests bound NetCDF memory. Daily satellite subsets avoid global files. Authentication travels only in headers.

**src/process.py** uses Xarray to preserve named axes and pandas for calendars. inspect(c) inventories metadata and SHA-256 hashes. hourly_json(path) reads explicit ERA5 point responses and reconstructs u and v. normalize(ds, bbox) standardizes spatial names, longitude and ordering before selection. checked(a, units) checks units and axes. regional(a) applies latitude weights with no silent omission of missing cells. atmosphere(ds, c) converts units, derives speed and reindexes exact UTC hours before aggregation. satellite(ds, c) checks precipitation units, sign, grid centres and dates, then orders axes for maps. process(c) combines files and writes daily.parquet, missing.csv and, when available, rain.nc. The processing unit is the small configured box. Reassess memory before scaling to national grids.

## Observations to estimates

**src/features.py** builds design(daily) with a complete calendar, historical windows, seasonal trigonometry, an eligibility flag and a separate target. split(frame, c) derives chronological labels on the full date range, then retains eligible rows. None of the labels, eligibility flags or targets enter the feature matrix.

**src/models.py** uses pandas, scikit-learn, XGBoost and joblib. train(daily, c, deep) derives dates, fits training means, copies persistence and searches two boosted-tree depths using validation MAE. It fits ordinary least squares, a forest and the selected booster and clips amount outputs to zero. Each validation permutation shuffles just one input column for scoring, never split membership. Read experiment.json, predictions.csv, metrics.csv and importance.csv alongside the fitted models. Load joblib artifacts only from trusted runs.

**src/sequence.py** is imported only on request. gru(features, target, labels, c) standardizes from eligible training rows, stacks seven-row windows, applies a 16-unit gated recurrent layer and a positive Softplus readout. Smooth L1 training uses chronological batches of 32 and Adam. Retain the best validation MAE state, with patience seven and at most 60 epochs. gru.pt includes weights, feature names and scaler parameters. Outputs align with the same validation and test dates as classical fits.

**src/evaluate.py** supplies season(index), scores(actual, predicted, threshold) and evaluate(predictions, c). It computes continuous errors and threshold contingency ratios on each split and subset. Empty groups have n=0. Undefined statistics stay blank. The observations in predictions.csv are satellite estimates. Bias and plotted residuals both use predicted minus reference.

## Estimates to interpretation

**src/analysis.py** uses a noninteractive Matplotlib backend. totals(r, freq) rejects partial calendar totals. analyze(df, c) writes summary tables and figures for available fields. Rainfall charts show timing, monthly and annual depth, wet days, pixel means and descriptive weather associations. diagnostics(c) reads test predictions, error tables and validation importance to create verification.png and results.md. A wide scatter around the identity line signals amount errors. Negative residuals at high amounts suggest underprediction. Compare error magnitudes to the sample counts.

**dashboard/app.py** is a Streamlit reader. It resolves a run, checks for data, and renders Plotly time series, maps and evaluation views. dates() restricts the exploratory display only. chart() centralizes visual defaults. Filtering never retrains a model. The sidebar keeps provider and stage visible. .streamlit/config.toml contains the palette and local browser settings.

**notebooks** follow the same outputs, starting with inventory and coverage, then precipitation totals and seasons, then held-out diagnostics. They rely on the selected Python kernel and processed run. They do not download data.

**tests** use pytest. test_data.py checks coordinate and unit conversion, calendar alignment and future perturbations. test_models.py checks contingency arithmetic and common model dates. test_pipeline.py writes synthetic NetCDF into a temporary directory and exercises the production readers, figures, training and Streamlit pages. test_gru.py runs when the optional dependency is installed. None of these tests creates scientific evidence.

## Debugging order

1. Verify source, bounds and dates in the configuration and inspect the matching inventory.
2. Check missing.csv before removing any rows. Compare a raw hour with the converted components and a pixel with the regional mean.
3. Inspect a single target row by hand, then confirm split counts in experiment.json.
4. Recompute a miss or hit from predictions.csv and compare to metrics.csv. Report small groups and undefined scores plainly.
5. After changing methods, rerun the pipeline and review figures and reports. The configuration hash alone cannot detect code changes.

## Further diagnostics

src/comparison.py receives the selected XGBoost estimator, the feature table, training targets, predictions and configuration. compare clones the estimator for two reduced feature sets, retaining calendar information. It writes ablation_predictions.csv and comparison.csv. paired_interval(delta, seed, block_days) resamples contiguous blocks of paired error differences for sufficiently long, gap-free test periods. See the [interpretation rules](METHODOLOGY.md).

The acquisition module verifies access with the first uncached request, then uses up to four network connections. Training is single-worker. The inventory reader reuses metadata for unchanged file digests and source requests. A daily record fingerprint prevents the dashboard from presenting predictions after the processed observations change. tests/test_download.py simulates denied access and verifies wind conventions without contacting a server.

## Independent checks

After training, run `.venv\Scripts\python -m scripts.verify_results` (add `--period study` for the full record). The verifier reads the processed grid, Parquet table, experiment settings and predictions. It independently averages pixel rows with NumPy, checks the eligible label sequence, reconstructs persistence and training-only climatology, and recomputes MAE, RMSE and bias with pandas for each model on validation and test. It raises on stale inputs, non-finite predictions, negative forecasts or mismatched values. Passing these checks establishes internal consistency, not the accuracy of the satellite retrieval.
