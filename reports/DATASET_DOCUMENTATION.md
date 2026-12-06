# Data dictionary and provenance

## Satellite target

[Huffman et al. (2023), GPM IMERG Final Precipitation L3 1 day 0.1° × 0.1° V07](https://doi.org/10.5067/GPM/IMERGDF/DAY/07), NASA GES DISC. Short name GPM_3IMERGDF, collection C2723754864-GES_DISC, daily V07B files. [Mission background](https://gpm.nasa.gov/data/imerg) and [catalog](https://www.earthdata.nasa.gov/data/catalog/ges-disc-gpm-3imergdf-07). These are public NASA Earth science data distributed through Earthdata Login. Retain product attribution, version, access date and DOI with derived work. See the [NASA policy](https://www.earthdata.nasa.gov/engage/open-data-services-software/data-use-policy) and granule notices before redistribution.

IMERG merges microwave and infrared information, with gauge adjustment in the Final product. It estimates precipitation, including uncertainty in timing, intensity and complex terrain. Gauge adjustment does not make it independent of gauges. Final latency makes it suitable for retrospective studies.

The requested geographic grid uses longitude centres −179.95° eastward and latitude centres −89.95° northward in 0.1° steps. Select precipitation and randomError for the same UTC day, using time, longitude, latitude slices. The latter quantifies random uncertainty and cannot correct systematic bias. Retain it in raw NetCDF, outside model inputs. The quality.csv summary reports pixel counts and the mean of the error magnitudes. This is not a standard error for the regional mean. V07 estimates daily depth from the mean of valid half-hourly rates multiplied by 24. The daily mm/day value integrated over one day has the same numerical magnitude in mm. Do not multiply it by 24 again. Partial sampling can still matter. The software accepts daily depth or compatible daily rate metadata only.

CMR confirmed the first pilot filename. The first authenticated subset confirmed a 4 × 4 grid and both variables in mm/day with declared fill −9999.9. The NetCDF4 files are read with Xarray and h5netcdf. Actual fill markers, attributes, dimensions and SHA-256 digests are recorded by inspect in inventory.json. Xarray masks declared missing values under CF decoding. Any remaining negative rainfall is rejected. Never guess a fill code or replace missing pixels with zero.

## Atmospheric inputs

[Copernicus Climate Change Service, ERA5 hourly single levels](https://doi.org/10.24381/cds.adbb2d47). Contains modified Copernicus Climate Change Service information, processed for this study. The [CDS catalogue](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels) lists a CC-BY licence. Neither the European Commission nor ECMWF is responsible for this use. Reanalysis blends observations with numerical models and data assimilation. The regular 0.25° output grid is distinct from the effective atmospheric resolution.

Both experiments use [Open-Meteo historical weather](https://open-meteo.com/en/docs/historical-weather-api), explicitly selecting era5, nearest cell, GMT, no elevation correction, and metric units. Credit Open-Meteo under [CC BY 4.0 and service terms](https://open-meteo.com/en/terms). The free endpoint is for non-commercial use. Reported point values are rounded. Do not mix providers silently. CDS is preferred when native wind components or archive metadata are required.

| Daily field | CDS input | Public API route | Meaning |
|---|---|---|---|
| temp_C | t2m K minus 273.15 | temperature_2m °C | near-surface thermal state |
| dew_C | d2m K minus 273.15 | dew_point_2m °C | moisture proxy |
| mslp_hPa | msl Pa divided by 100 | pressure_msl hPa | synoptic pressure |
| u_ms | u10 m/s | −speed × sin(direction) | eastward velocity |
| v_ms | v10 m/s | −speed × cos(direction) | northward velocity |
| speed_ms | hypot(u,v) | wind_speed_10m m/s via components | scalar wind intensity |

Meteorological wind direction is the direction **from** which wind blows, clockwise from north. Convert degrees to radians. Compute speed hourly before averaging, because opposite winds can cancel in a vector mean. ERA5 precipitation is excluded. No elevation covariate is included because a single fixed regional elevation has no temporal variation.

## Alignment and provenance

Each grid is averaged independently with cosine-latitude weights on centres in the rectangle. This approximates cell areas on regular geographic grids. No interpolation, extrapolation or artificial sharpening. Sixteen IMERG centres and four ERA5 centres are expected, with different effective edge footprints. Grid cells can extend beyond the rectangle. The daily timestamp denotes the start of the UTC calendar day. Each field requires all selected cells and 24 hourly records, or all cells in the daily satellite field. Calendar gaps stay null. The inventory, sidecar URLs or CDS requests, configuration, dependency lock and summary tables support auditing. A later provider revision may change hashes.




## Checks on the six-year archive

Accessed 5 December 2026. All 2,191 daily files had 16 valid precipitation cells and 16 nonmissing randomError cells. The 26 March 2019 raw file contains pixel error values from 1,490.50 to 8,041.42 in the supplied mm/day units, compared with precipitation from 17.17 to 53.29 mm/day. There was no scale_factor or add_offset on the error field. Its physical interpretation remains unresolved. Retain original units, seek provider clarification before any uncertainty analysis and never treat this field as a weight by default. See the [NASA IMERG application FAQ](https://gpm.nasa.gov/sites/default/files/2025-02/FAQ%20for%20IMERG%20V07%20Applications%20Users_202502.pdf) and [quality summary](results/study-7f19080d9f/quality.csv).
