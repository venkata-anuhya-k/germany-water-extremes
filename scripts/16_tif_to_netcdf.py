"""
16 - ERA5-Land soil-moisture grid: GeoTIFF -> NetCDF, so CDO can read it (Module B6)

Why: CDO (Climate Data Operators) is the standard command-line tool for climate model
and reanalysis output. It reads NetCDF, not GeoTIFF. This script writes the same grid
that script 03 uses (0.1 deg, one band per month, Feb 1950 - Dec 2024, NaN outside
Germany) as a CF-style NetCDF file with a time axis and lat/lon coordinates.

Run:    python scripts/16_tif_to_netcdf.py
Needs:  data/raw/era5land_sm_rootzone_germany_grid_1950_2024.tif
Output: data/raw/era5land_sm_rootzone_germany_1950_2024.nc
Next:   bash scripts/16_cdo_anomalies.sh  (in Linux / WSL), then python scripts/17_compare_cdo_python.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
TIF = ROOT / "data" / "raw" / "era5land_sm_rootzone_germany_grid_1950_2024.tif"
NC = ROOT / "data" / "raw" / "era5land_sm_rootzone_germany_1950_2024.nc"

with rasterio.open(TIF) as src:
    sm = src.read().astype("float32")                  # (months, rows, cols)
    t = src.transform
    names = src.descriptions                           # e.g. '201807_sm_rootzone'
    nodata = src.nodata
if nodata is not None:
    sm[sm == nodata] = np.nan

dates = pd.to_datetime([n[:6] for n in names], format="%Y%m")
rows, cols = sm.shape[1], sm.shape[2]
lon = t.c + t.a * (np.arange(cols) + 0.5)              # cell centres
lat = t.f + t.e * (np.arange(rows) + 0.5)              # north to south (t.e < 0)

ds = xr.Dataset(
    {"sm_rootzone": (("time", "lat", "lon"), sm,
                     {"long_name": "ERA5-Land root-zone soil moisture, 0-100 cm (layers 1-3, thickness-weighted)",
                      "units": "m3 m-3"})},
    coords={"time": dates,
            "lat": ("lat", lat, {"units": "degrees_north", "standard_name": "latitude"}),
            "lon": ("lon", lon, {"units": "degrees_east", "standard_name": "longitude"})},
    attrs={"title": "ERA5-Land root-zone soil moisture, Germany, monthly",
           "source": "Copernicus/ECMWF ERA5-Land via Google Earth Engine (ECMWF/ERA5_LAND/MONTHLY_AGGR)",
           "history": "Converted from GeoTIFF by scripts/16_tif_to_netcdf.py",
           "Conventions": "CF-1.8"})
ds = ds.sortby("lat")                                   # south to north, as CDO prefers
enc = {"sm_rootzone": {"zlib": True, "complevel": 4, "_FillValue": np.float32(-9999.0)},
       "time": {"units": "days since 1950-01-01", "calendar": "standard"}}
NC.parent.mkdir(parents=True, exist_ok=True)
ds.to_netcdf(NC, encoding=enc)

inside = np.isfinite(sm[0]).sum()
print(f"Grid: {len(dates)} months ({dates[0]:%b %Y} - {dates[-1]:%b %Y}), {rows} x {cols} cells, "
      f"{inside} cells in Germany")
print(f"Saved {NC.name} ({NC.stat().st_size / 1e6:.1f} MB)")
