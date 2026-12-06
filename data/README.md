# Acquisition and storage

Run commands in the project root in PowerShell. The default ERA5 route is public and for non-commercial research. The pilot covers 91 UTC days. Files are cached under raw/<run ID>. Keep the four JSON responses with their .url sidecars. The CDS option saves monthly NetCDF with request sidecars. The IMERG option saves one spatial subset per UTC day with its URL. Re-running skips completed files. To refresh a corrupt file, move that one file out of the raw directory and repeat download. Configuration changes create separate runs.

## Earthdata access

1. [Register or sign in](https://urs.earthdata.nasa.gov/). In Applications → Authorized Apps, authorize **NASA GESDISC DATA ARCHIVE** if requested. You can also open the [first source granule](https://data.gesdisc.earthdata.nasa.gov/data/GPM_L3/GPM_3IMERGDF.07/2020/01/3B-DAY.MS.MRG.3IMERG.20200101-S000000-E235959.V07B.nc4) while signed in to trigger consent. Cancel the full file transfer.
2. Follow the [user token instructions](https://urs.earthdata.nasa.gov/documentation/for_users/user_token) and generate a token. Enter it locally in the masked prompt below. The alternative is a single token line in the ignored file .earthdata-token in the repository root. Never share this file or paste credentials into a notebook.
3. Run these commands. If authentication fails, check expiry, authorization and account email verification. A 400 or a schema error requires comparing the granule DDS with the variable selection in src/acquire.py. The authenticated pilot subset was verified after [GES DISC application authorization](https://urs.earthdata.nasa.gov/approve_app?client_id=e2WVk8Pw6weeLUKZYOxvTQ).

~~~powershell
$py = ".\.venv\Scripts\python.exe"
$env:EARTHDATA_TOKEN = [System.Net.NetworkCredential]::new('',(Read-Host 'Earthdata token' -AsSecureString)).Password
& $py -m scripts.run_pipeline download --source imerg
& $py -m scripts.run_pipeline inspect
& $py -m scripts.run_pipeline all
Remove-Item Env:EARTHDATA_TOKEN
~~~

## Direct Copernicus alternative

Register at [CDS](https://cds.climate.copernicus.eu/), accept terms on the [single-level dataset download page](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=download) and copy the personal access token from [API setup](https://cds.climate.copernicus.eu/how-to-api). Set era to cds in configs/config.yaml. Use the official home .cdsapirc configuration or these process variables.

~~~powershell
$env:CDSAPI_URL = 'https://cds.climate.copernicus.eu/api'
$env:CDSAPI_KEY = [System.Net.NetworkCredential]::new('',(Read-Host 'CDS token' -AsSecureString)).Password
& .\.venv\Scripts\python.exe -m scripts.run_pipeline all --source era
Remove-Item Env:CDSAPI_KEY
~~~

The regional series lives in processed/<run ID>/daily.parquet and the native rain grid in rain.nc. Raw and processed data stay out of Git. Reports contain summaries and checksums. See [dataset notes](../reports/DATASET_DOCUMENTATION.md) for transformations and attribution.
