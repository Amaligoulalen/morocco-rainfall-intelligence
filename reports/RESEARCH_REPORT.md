# Satellite-Based Precipitation Analysis and Machine Learning Prediction over Morocco Using NASA GPM and ERA5 Data

**Retrospective regional study · Marrakech plain, Morocco**

## 1. Abstract

We evaluated next-day precipitation estimates over the Marrakech plain using six years of GPM IMERG Final and ERA5 data. Among 439 held-out days, XGBoost achieved the lowest RMSE (1.158 mm/day) and the GRU the lowest MAE among six models (0.370 mm/day). The forest had the highest critical success index (0.205). Only 32 days reached 1 mm and three reached 10 mm. A zero forecast lowered MAE further while missing all wet days. Combining atmospheric and precipitation history improved boosted-tree point estimates of MAE relative to either source alone, but paired uncertainty intervals included zero. The results support separate assessment of amount and occurrence.

## 2. Introduction

Precipitation is intermittent. A model can obtain small average errors by predicting little rain yet miss the days that matter most for water management. A credible regional experiment must quantify both amount errors and event detection.

## 3. Research motivation

Can historical satellite precipitation and atmospheric state reduce next-day area-average error relative to persistence and training climatology? One hypothesis is that pressure changes and moisture add information beyond rain history. Source-removal experiments assess their incremental information under fixed model settings.

## 4. Related work

IMERG combines multiple satellite retrievals with a gauge adjustment [1]. ERA5 reconstructs atmospheric states by assimilation [2]. Tang et al. [3] compare multiple precipitation products, motivating caution about the reference itself. ClimaX and Prithvi WxC [4,5] offer a possible route to spatial context beyond simple lags.

## 5. Study area

The rectangle spans 31.38–31.82° N and 8.32–7.88° W around Marrakech in the Tensift region. Its small footprint keeps downloads tractable and gives a local water-resources use case. It excludes much of the mountain catchment. Results cannot describe the entire basin or Morocco.

## 6. Data sources

The January–March 2020 pilot uses explicitly selected ERA5 through Open-Meteo [6]. Four locations returned 2,184 hourly timestamps each, including 29 February. The target was downloaded as authenticated NASA GPM IMERG Final daily V07B spatial subsets. All 16 selected pixels were available across the pilot. The longer study used the identical provider and rectangle for 2018–2023, covering 210,336 hourly point records and 35,056 daily precipitation pixels. All seven regional fields passed complete-day checks. See the [study inventory](results/study-7f19080d9f/inventory.json), [pilot inventory](results/pilot-7f19080d9f/inventory.json) and [dataset notes](DATASET_DOCUMENTATION.md).

## 7. Methodology

Cosine-weight native grid centres separately, then aggregate full UTC days. Predict the next day's IMERG regional depth with rain lags, trailing statistics, prior-day temperature, dew point, pressure and wind plus calendar phase. See the [protocol](METHODOLOGY.md) for the precise cutoff, missing-data rules and feature definitions.

## 8. Experimental setup

We used consecutive 60%, 20% and 20% calendar blocks to compare persistence, training climatology, linear regression, random forest and XGBoost on common dates. The 16-unit GRU used identical target dates. In the main study, training covered 14 January 2018–6 August 2021 (1,301 eligible dates after 13 warm-up days), validation 7 August 2021–18 October 2022 (438 dates) and testing 19 October 2022–31 December 2023 (439 dates). XGBoost depth 2 beat depth 4 on validation MAE (0.664 versus 0.684). GRU early stopping retained epoch 23. The pilot falls inside the main training interval. It is not an independent replication. [Experimental configuration](results/study-7f19080d9f/experiment.json)

## 9. Results

### Atmospheric pilot

All six fields had 91 complete daily values. The regional mean dew point was 3.93 °C, mean sea-level pressure was 1021.71 hPa and mean scalar wind speed was 1.77 m/s. [Daily distribution summary](results/pilot-7f19080d9f/summary.csv) · [Missing counts](results/pilot-7f19080d9f/missing.csv)

![Daily ERA5 evolution](figures/pilot-7f19080d9f/history.png)

**Figure 1.** January averaged 10.74 °C, February 16.00 °C and March 15.58 °C. Mean sea-level pressure decreased from 1024.65 hPa in January to 1016.81 hPa in March. These are differences within one quarter.

![Distributions of regional daily fields](figures/pilot-7f19080d9f/atmosphere.png)

**Figure 2.** Signed wind components vary around smaller means than scalar speed because opposing flows cancel. The distribution of daily averages cannot describe gusts or within-day extremes.

### Precipitation and model verification

The pilot total was 49.16 mm, with 6 wet days and 85 days below 1 mm. The longest dry spell lasted 52 days (22 January–13 March). Just one day reached 10 mm. February contributed about 0.07 mm to the regional total. [Monthly depths](results/pilot-7f19080d9f/monthly.csv) · [Spells](results/pilot-7f19080d9f/spells.csv)

Training used 41 eligible dates, validation 18 and test 19. No validation day reached the wet threshold. The 13–31 March holdout had five wet days. Errors and bias are in mm/day. Dashes indicate undefined values.

| Model | MAE | RMSE | R² | Pearson | Bias | POD | FAR | CSI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Persistence | 4.084 | 8.411 | -0.838 | 0.081 | 0.001 | 0.200 | 0.800 | 0.111 |
| Climatology | 2.435 | 6.642 | -0.146 | — | -2.371 | 0.000 | — | 0.000 |
| Linear | 10.196 | 22.055 | -11.638 | 0.116 | 6.663 | 0.400 | 0.714 | 0.200 |
| Forest | 2.487 | 6.567 | -0.120 | 0.177 | -2.223 | 0.000 | — | 0.000 |
| XGBoost | 2.420 | 6.090 | 0.036 | 0.412 | -1.590 | 0.800 | 0.500 | 0.444 |
| GRU | 2.441 | 6.633 | -0.143 | -0.112 | -2.333 | 0.000 | — | 0.000 |

![Pilot forecast verification](figures/pilot-7f19080d9f/verification.png)

**Figure 3.** XGBoost detected four of five wet days with four false alarms. On 23 March it predicted 1.95 mm against 27.09 mm estimated by IMERG. That one miss dominates its squared error. The full and atmosphere-only boosted models gave identical predictions in this test. The dry validation set makes the importance ranking uninformative. The pilot is too short for a stable skill estimate. [Forecasts](results/pilot-7f19080d9f/predictions.csv) · [Matched comparisons](results/pilot-7f19080d9f/comparison.csv)

### Six-year rainfall distribution

![Regional precipitation](figures/study-7f19080d9f/rainfall.png)

**Figure 4.** Annual regional depths were 328.75, 240.70, 170.83, 165.18, 140.39 and 107.86 mm from 2018 to 2023. These six decreasing values describe the selected period. They do not establish a long-term climate trend. The record contains 177 wet days and 2,014 days below 1 mm. The longest sub-threshold spell was 105 days, 31 May–12 September 2021. Mean daily estimates were 0.84 mm in MAM, 0.70 in DJF, 0.48 in SON and 0.09 in JJA. [Annual totals](results/study-7f19080d9f/annual.csv) · [Seasonal counts](results/study-7f19080d9f/seasonal.csv) · [Spells](results/study-7f19080d9f/spells.csv)

![Mean daily precipitation by pixel](figures/study-7f19080d9f/spatial.png)

**Figure 5.** Pixel means ranged from approximately 0.46 to 0.62 mm/day. The northeast pixel had the largest mean. Sixteen cells cannot resolve individual valleys or explain the spatial gradient. The [weather scatter plots](figures/study-7f19080d9f/relationships.png) show concentrations near zero and weak same-day linear associations, including eastward wind (r = 0.19) and pressure (r = −0.17). These are descriptive correlations.

### Primary comparison

All dates are paired. Amount errors and bias are in mm/day. [Row-level estimates](results/study-7f19080d9f/predictions.csv) · [All metrics](results/study-7f19080d9f/metrics.csv)

| Model | MAE | RMSE | R² | Pearson | Bias | POD | FAR | CSI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Persistence | 0.468 | 1.588 | -0.620 | 0.190 | 0.000 | 0.281 | 0.719 | 0.164 |
| Climatology | 0.819 | 1.344 | -0.159 | 0.079 | 0.365 | 0.469 | 0.899 | 0.090 |
| Linear | 0.693 | 1.265 | -0.027 | 0.309 | 0.286 | 0.531 | 0.830 | 0.148 |
| Forest | 0.626 | 1.324 | -0.126 | 0.508 | 0.329 | 0.531 | 0.750 | 0.205 |
| XGBoost | 0.603 | 1.158 | 0.139 | 0.506 | 0.265 | 0.438 | 0.745 | 0.192 |
| GRU | 0.370 | 1.175 | 0.113 | 0.392 | -0.134 | 0.125 | 0.750 | 0.091 |

![Model diagnostics](figures/study-7f19080d9f/verification.png)

**Figure 6.** On 407 dry days MAE was 0.149 for the GRU and 0.468 for XGBoost. On 32 wet days these became 3.191 and 2.322 respectively. XGBoost overestimated dry-day amounts by 0.454 on average and underestimated wet-day amounts by 2.137. Its seasonal MAEs were 0.816 (DJF, n=121), 0.821 (MAM, n=92), 0.293 (JJA, n=92) and 0.475 (SON, n=134). Low summer errors coincide with smaller typical amounts.

Only three heavy test events occurred. On 8 December 2022, IMERG estimated 11.34 mm and XGBoost predicted 8.67. On 14 December it estimated 11.24 while XGBoost predicted 0.82, missing even the wet-day threshold. On 24 February 2023 the corresponding values were 10.10 and 10.50. The heavy-day XGBoost MAE was 4.494 mm/day. These cases illustrate failures and successes without demonstrating reliable tail performance.

### Input contribution and detection

Full XGBoost achieved MAE 0.603 versus 0.660 with rainfall history and calendar alone and 0.656 with atmosphere and calendar alone. Weekly block resampling gave 95% intervals of [−0.150, 0.024] and [−0.127, 0.014] mm/day for the respective differences. Neither establishes an unambiguous gain. Compared with climatology the difference was −0.215 [−0.330, −0.102]. Compared with persistence it was +0.136 [−0.003, 0.252]. These intervals condition on the fitted models. [Matched comparisons](results/study-7f19080d9f/comparison.csv)

The largest increases in validation MAE after permutation were 0.018 mm/day for wind speed, 0.014 for one-day lagged rain and 0.013 for the three-day mean. Wind may reflect transport and recent rain may indicate an ongoing weather system. Correlated variables share information and permutation can create unrealistic inputs. [Validation importance](results/study-7f19080d9f/importance.csv)

## 10. Discussion

Persistence beat the learned tabular models on all-day MAE, while XGBoost reduced RMSE relative to persistence by about 27%. The GRU detected 4 of 32 wet days, XGBoost 14 and the forest 17. The forest produced 51 false alarms alongside those 17 hits. As a post-hoc diagnostic, always predicting zero gave an MAE of 0.312 and RMSE of 1.286 with zero hits. This explains why an MAE-only ranking would be misleading. The wetter early years and drier late record may contribute to positive bias for training climatology and tree models.

In the pilot, March combined higher mean dew point (6.45 °C versus February's 2.31 °C) with lower pressure. This motivates testing atmospheric predictors. It does not establish that rainfall increased or that either variable predicts tomorrow's rainfall. Local convergence, vertical motion and movement of upstream systems are absent from the feature table.

## 11. Limitations

The supplied randomError field deserves further investigation. Although all 16 values were present on every date, their mean reached 4,705.83 in the declared mm/day units on 26 March 2019, when the regional precipitation estimate was 36.14 mm. The raw, undecoded NetCDF field confirmed the unusually high values. We applied no speculative correction, excluded this variable from modeling and did not interpret it as calibrated regional uncertainty. [Daily quality audit](results/study-7f19080d9f/quality.csv)

Provider rounding affects reconstructed winds. Spatial averaging hides localized extremes. IMERG retrieval and gauge errors, terrain, delayed release, short evaluation samples and changing climate can affect apparent performance. Complete-case selection may bias event frequencies.

## 12. Future research

Validate the target against independent gauges where possible, repeat across independent time periods, evaluate an occurrence–amount model, test sensitivity to block length and test [pretrained spatial representations](FOUNDATION_MODEL_EXTENSION.md).

## 13. Conclusion

Historical information provided some skill for amount prediction under squared error. XGBoost reduced RMSE relative to both scientific baselines, while the GRU minimized MAE among the six methods and missed most wet days. The source comparison is inconclusive and the three heavy test events cannot establish operational reliability.

## 14. References

1. Huffman et al. (2023). [GPM IMERG Final daily V07](https://doi.org/10.5067/GPM/IMERGDF/DAY/07). NASA GES DISC.
2. Copernicus Climate Change Service. [ERA5 hourly data on single levels](https://doi.org/10.24381/cds.adbb2d47).
3. Tang et al. (2020). [Have satellite precipitation products improved over the last two decades?](https://doi.org/10.1016/j.rse.2020.111697) Remote Sensing of Environment, 240.
4. Microsoft Research. [ClimaX](https://github.com/microsoft/ClimaX).
5. NASA–IBM. [Prithvi WxC](https://github.com/NASA-IMPACT/Prithvi-WxC).
6. Open-Meteo. [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), CC BY 4.0. Regional aggregation and transformations by this project.
