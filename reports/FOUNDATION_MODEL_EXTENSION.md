# From a regional series to atmospheric representations

**Research proposal only.** No pretrained model was downloaded, run or fine-tuned. A regional mean removes spatial structure. Neither checkpoint accepts this project's daily Parquet table directly.

## What changes

Our linear and tree models learn a mapping from local daily summaries using only this experiment. A weather transformer first learns spatial representations on a much larger collection. It encodes patches of meteorological fields, allowing context such as an upstream Atlantic disturbance to inform a local estimate. Transfer requires compatible channels, sampling, scaling and spatial geometry. A pretrained embedding does not guarantee improved skill on sparse precipitation.

### NASA–IBM Prithvi WxC

The [official repository](https://github.com/NASA-IMPACT/Prithvi-WxC) and [2.3B model card](https://huggingface.co/ibm-nasa-geospatial/Prithvi-WxC-1.0-2300M) describe 160 MERRA-2 variables, two input timestamps and one output state. Masked reconstruction and forecasting are pretraining tasks. Local and global attention operate on windowed tokens. Follow the selected release's data loader for surface and pressure-level ordering, time separation, lead, static fields, normalization and MERRA-2 climatology. Do not substitute five ERA5 fields without a tested adapter. Start with matching MERRA-2 fields on the native checkpoint grid and a broad domain. Verify supported regional masking and padding before cropping.

2.3 billion parameters alone require roughly 9.2 GB at FP32 or 4.6 GB at two bytes per parameter, before inputs, activations and optimizer state. These are arithmetic lower bounds. This laptop is unsuitable for full training. Use an institutional GPU with measured peak memory, small batches and mixed precision if supported. Even a free Colab session may be insufficient.

### Microsoft ClimaX

The [official guide](https://microsoft.github.io/ClimaX/usage/) documents CMIP6 pretraining across five datasets, checkpoints at 5.625° and 1.40625°, and ERA5 forecasting adaptation. The [model implementation](https://github.com/microsoft/ClimaX/blob/main/src/climax/arch.py) takes batches of gridded inputs [batch, variables, height, width], channel names and a lead per example. Variable-specific patch embeddings are aggregated with attention before spatial processing. Targets are also spatial tensors. Use the supported vocabulary, exact normalization, time-step convention, grid and patch size from the matching configuration. Standard examples include 500 hPa geopotential, 850 hPa temperature and 2 m temperature. A regional precipitation head requires new supervision. Even the finer pretraining spacing exceeds this pilot box. Upsampling cannot reconstruct missing local detail.

## Proposed controlled experiment

1. Freeze the present splits and archive a common list of valid target dates. Audit pretraining dates for overlap and document any exposure. If possible add genuinely later data. Match input availability and accumulation windows across methods.
2. Assemble a larger Atlantic–Maghreb grid with pressure-level moisture, winds, temperature, geopotential and static orography as required. Check grid orientation, longitude seam, temporal cadence, units and missingness. Maintain IMERG at native resolution for verification, conserving depth when area averaging.
3. Cache frozen embeddings per issue time on GPU. Train a small regional pooling head with a nonnegative output. Compare with a matched raw-field baseline to isolate the value of pretraining from additional inputs. Evaluate a compact spatial CNN as a further control.
4. With more data, adapt a few attention projections with low-rank updates or train small adapters. Select rank, learning rate and stopping point on validation. Report trainable parameters, GPU hours, memory, and inference latency. Test spatial transfer by withholding a second Moroccan region.
5. Use physical guidance through nonnegative amounts and a moisture-budget diagnostic. A budget penalty needs column water changes, horizontal moisture flux divergence and evaporation with consistent signs, integration and boundary fluxes. The present surface series cannot close that budget. A physics-informed neural network would additionally enforce specified differential-equation residuals with boundary and initial conditions. No such constraint has been imposed.
6. Report identical paired MAE, RMSE, bias, correlation, R² and event scores, with heavy and seasonal sample sizes. Estimate uncertainty with storm-aware block bootstrap intervals on paired errors. Include negative findings and compare the extra compute against any improvement.

See [ClimaX repository](https://github.com/microsoft/ClimaX) for installation and task configurations. Record exact checkpoint revisions and licences before reuse.
