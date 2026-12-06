# Test results · pilot-7f19080d9f

```text
split group       model  n     MAE    RMSE       R2  Pearson    bias  POD    FAR    CSI
 test   all Persistence 19  4.0844  8.4110  -0.8381   0.0809  0.0005  0.2 0.8000 0.1111
 test   all Climatology 19  2.4346  6.6416  -0.1461      NaN -2.3713  0.0    NaN 0.0000
 test   all      Linear 19 10.1964 22.0550 -11.6384   0.1165  6.6632  0.4 0.7143 0.2000
 test   all      Forest 19  2.4868  6.5669  -0.1205   0.1771 -2.2234  0.0    NaN 0.0000
 test   all     XGBoost 19  2.4197  6.0901   0.0363   0.4116 -1.5897  0.8 0.5000 0.4444
 test   all         GRU 19  2.4410  6.6328  -0.1431  -0.1121 -2.3335  0.0    NaN 0.0000
```

![Diagnostics](../../figures/pilot-7f19080d9f/verification.png)
