// 00_gee_export_grid_drivers.js
// Google Earth Engine Code Editor script (project: anuhya-drought-ee)
// Module D: exports monthly precipitation and potential evaporation as grid stacks
// (one band per month, 1950-2024), on the same grid as the root-zone soil moisture stack
// from 00_gee_export_monthly.js. Needed for the spatial test in script 23.
// Outputs go to Google Drive folder "drought_project".

// ---------- Region: Germany (same as the other export scripts) ----------
var germany = ee.FeatureCollection('USDOS/LSIB_SIMPLE/2017')
  .filter(ee.Filter.eq('country_na', 'Germany'));
var geom = germany.geometry();

// ---------- ERA5-Land monthly (1950-2024) ----------
var era = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR')
  .filterDate('1950-01-01', '2025-01-01');
print('ERA5-Land months available (expect 899 or 900):', era.size());

// Same grid settings as the soil moisture stack, so the cells line up one to one
function exportStack(band, name) {
  Export.image.toDrive({
    image: era.select(band).toBands().clip(geom).toFloat(),
    description: name,
    folder: 'drought_project',
    region: geom.bounds(),
    scale: 11132,
    crs: 'EPSG:4326',
    maxPixels: 1e10
  });
}

// Units stay as in ERA5-Land (metres per month); script 23 converts them to mm
exportStack('total_precipitation_sum', 'era5land_precip_germany_grid_1950_2024');
exportStack('potential_evaporation_sum', 'era5land_pet_germany_grid_1950_2024');

// Quick look: July 2018 precipitation
Map.centerObject(geom, 6);
Map.addLayer(era.filterDate('2018-07-01', '2018-08-01').first().select('total_precipitation_sum').clip(geom),
  {min: 0, max: 0.12, palette: ['f6e8c3', '5ab4ac', '01665e']}, 'Precipitation, July 2018 (m)');
