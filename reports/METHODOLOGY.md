# Experimental protocol

## Estimand and time

At the close of UTC day t−1 estimate the area-average IMERG depth during [t 00:00, t+1 00:00). This is a next-calendar-day accumulation with a 24-hour verification window. It does not impose 24 hours of lead before the window begins. Day t observations are excluded. Final IMERG and ERA5 become available later, so even perfectly aligned data describe a hindsight experiment. An operational design would enforce publication timestamps, replace delayed inputs and retrain.

The 91-day pilot checks handling and throughput. The configured 2018–2023 study spans six annual cycles without global downloads. A single winter and early spring cannot measure annual variability. A larger domain should reassess spatial support and moisture transport.

## Predictors

| Exact names | Construction and hypothesis |
|---|---|
| temp_C, dew_C, spread_C | Previous daily temperature, dew point and their difference. Small depression can indicate a moist boundary layer. |
| mslp_hPa, pressure_change | Yesterday's sea-level pressure and difference from two days ago. Falling pressure may accompany approaching disturbances. |
| u_ms, v_ms, speed_ms | Yesterday's two velocity components and scalar speed. Flow can transport moisture, although these omit vertical structure. |
| lag_1, lag_2, lag_3, lag_7 | IMERG depths one, two, three and seven days before t. Test storm persistence and earlier conditions. |
| mean_3, max_3, mean_7, max_7 | Trailing means and maxima ending t−1. Distinguish sustained rain from isolated peaks. |
| sin_year, cos_year | Target calendar phase with 365 or 366 days. Known in advance and continuous at New Year. |

Features are computed on an unbroken date index before filtering. Every model uses the same eligibility rule of seven consecutive complete feature vectors and a valid target. This costs 13 initial days but allows a matched GRU comparison. Missing values can exclude nearby dates. Report retained counts and investigate selection bias.

## Fits and evaluation

Split the full calendar at floor(0.60 N) and floor(0.80 N) before removing ineligible samples. Train once on the earliest block. At each subsequent origin update lagged inputs with observations through the previous day, keeping fitted parameters fixed. This is rolling one-step evaluation with fixed weights. Validation selects XGBoost depth and optional GRU stopping time. Test remains separate. The pilot may lack entire training months. Monthly climatology uses the training target mean per calendar month and falls back to the pooled training mean for unseen months. Persistence repeats yesterday's depth.

Ordinary least squares tests additive relations. A 100-tree forest (depth 8, minimum leaf 3) tests interactions. Histogram XGBoost uses squared error, 100 trees, learning rate 0.05 and depth 2 or 4 chosen by validation MAE. All amount predictions are clipped at zero. Seed 42 and one worker limit variation. Inspect experiment.json for parameters and split counts. No additional test-driven search. A two-stage occurrence model is deferred until the observed event count justifies additional tuning.

Error is prediction minus IMERG. MAE measures average absolute error, RMSE emphasizes large errors, bias shows direction, R² compares squared error to the evaluation-mean reference, and Pearson measures linear association. Constant series or zero denominators yield undefined values. No MAPE. Wet means ≥1 mm/day and heavy means ≥10 mm/day, pragmatic regional screening thresholds with no claim to local return periods. With hits H, misses M and false alarms F, POD = H/(H+M), FAR = F/(H+F) and CSI = H/(H+M+F). Report all-day event scores first. Conditioning on wet or dry observations makes some ratios trivial. Heavy rows use the same 1 mm occurrence rule, so examine heavy MAE and bias for intensity.

Summaries cover all days, dry, wet, heavy (a subset of wet), DJF, MAM, JJA and SON by verification date. Monthly and annual totals require every calendar day. Permuting one validation feature five times gives mean increase in clipped MAE. Correlated lags and physically unrealistic permutations limit interpretation. Inspect agreement, residuals and sample sizes before ranking models. Negative skill and negative permutation importance are retained.

## Additional comparisons and uncertainty

In comparison.csv, two extra XGBoost fits omit one data source at a time. Both retain the calendar pair. The rain-only variant uses the four lags and four trailing statistics. The atmosphere-only variant uses the six meteorological fields, dew-point spread and pressure change. They reuse the depth selected on validation for the full model. This tests sensitivity to removing information under fixed settings, not optimal performance for each subset. The pilot informed this additional analysis before six-year test evaluation.

The signed contrast is full-model MAE minus the reference MAE. Negative favours the full model. For at least 70 consecutive test days, resample paired daily absolute-error differences in circular seven-day blocks, truncate to the original length, repeat 1,000 times with the configured seed and report the 2.5th and 97.5th percentiles. Weekly blocks accommodate some storm persistence. The intervals are descriptive and conditional on one fitted model, one period and this block length. They omit training uncertainty and may miss longer dependence or seasonality. No interval is reported for the 19-day pilot.

**GRU settings.** The optional CPU model uses seven daily vectors, one 16-unit GRU layer, a scalar Softplus head, Adam at 0.005 and smooth L1 loss. It processes chronological batches of 32, stops after seven epochs without validation MAE improvement or 60 epochs, and restores the best validation state. Training features alone determine scaling. The checkpoint stores normalization and the selected epoch.

**Spells and uncertainty fields.** A spell ends at a threshold crossing or a missing day. A dry day can include trace amounts below 1 mm. quality.csv contains counts and the arithmetic mean of valid pixel-level randomError values for each day. This is a summary of the supplied error field. Spatial covariance would be needed to estimate regional uncertainty. No filtering or reweighting is based on this quantity.

The always-zero row in comparison.csv was added after examining the test imbalance. It is a diagnostic of MAE sensitivity to rare events and was never used to adjust parameters, features, split dates or thresholds. Repeating training yielded identical prediction files.
