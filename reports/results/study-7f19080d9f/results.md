# Test results · study-7f19080d9f

```text
split group       model   n    MAE   RMSE      R2  Pearson    bias    POD    FAR    CSI
 test   all Persistence 439 0.4677 1.5883 -0.6197   0.1901  0.0000 0.2812 0.7188 0.1636
 test   all Climatology 439 0.8185 1.3437 -0.1591   0.0785  0.3651 0.4688 0.8993 0.0904
 test   all      Linear 439 0.6928 1.2649 -0.0273   0.3087  0.2859 0.5312 0.8300 0.1478
 test   all      Forest 439 0.6256 1.3241 -0.1257   0.5077  0.3290 0.5312 0.7500 0.2048
 test   all     XGBoost 439 0.6033 1.1583  0.1386   0.5063  0.2649 0.4375 0.7455 0.1918
 test   all         GRU 439 0.3704 1.1751  0.1134   0.3924 -0.1337 0.1250 0.7500 0.0909
```

![Diagnostics](../../figures/study-7f19080d9f/verification.png)
