// 00_gee_export_monthly.js
// Google Earth Engine Code Editor script (project: anuhya-drought-ee)
// Exports monthly Germany-mean time series and a root-zone soil moisture grid stack
// for the 2018-2020 drought project. Outputs go to Google Drive folder "drought_project".

// ---------- Region: Germany ----------
var germany = ee.FeatureCollection('USDOS/LSIB_SIMPLE/2017')
  .filter(ee.Filter.eq('country_na', 'Germany'));
var geom = germany.geometry();

// ---------- ERA5-Land monthly (1950-2024) ----------
var era = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR')
  .filterDate('1950-01-01', '2025-01-01');
print('ERA5-Land months available:', era.size());

// Root-zone (0-100 cm) soil moisture: layers 0-7, 7-28, 28-100 cm weighted by thickness
var rz = era.map(function (img) {
  var sm = img.select('volumetric_soil_water_layer_1').multiply(7)
    .add(img.select('volumetric_soil_water_layer_2').multiply(21))
    .add(img.select('volumetric_soil_water_layer_3').multiply(72))
    .divide(100).rename('sm_rootzone');
  return sm.addBands(img.select(['total_precipitation_sum', 'temperature_2m', 'potential_evaporation_sum', 'total_evaporation_sum']))
    .copyProperties(img, ['system:time_start', 'system:index']);
});

var eraTS = rz.map(function (img) {
  var m = img.reduceRegion({
    reducer: ee.Reducer.mean(), geometry: geom, scale: 11132, maxPixels: 1e10
  });
  return ee.Feature(null, m)
    .set('date', ee.Date(img.get('system:time_start')).format('YYYY-MM'));
});

Export.table.toDrive({
  collection: eraTS,
  description: 'era5land_germany_monthly_1950_2024',
  folder: 'drought_project',
  fileFormat: 'CSV',
  selectors: ['date', 'sm_rootzone', 'total_precipitation_sum', 'temperature_2m', 'potential_evaporation_sum', 'total_evaporation_sum']
});

// Root-zone soil moisture grid stack for maps (one band per month)
Export.image.toDrive({
  image: rz.select('sm_rootzone').toBands().clip(geom).toFloat(),
  description: 'era5land_sm_rootzone_germany_grid_1950_2024',
  folder: 'drought_project',
  region: geom.bounds(),
  scale: 11132,
  crs: 'EPSG:4326',
  maxPixels: 1e10
});

// ---------- GRACE / GRACE-FO JPL mascons (CRI filtered) ----------
var grace = ee.ImageCollection('NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI')
  .filterDate('2002-01-01', '2025-01-01');

print('GRACE band names:', grace.first().bandNames());
print('GRACE months available:', grace.size());

var graceTS = grace.select('lwe_thickness').map(function (img) {
  var m = img.reduceRegion({
    reducer: ee.Reducer.mean(), geometry: geom, scale: 55660, maxPixels: 1e10
  });
  return ee.Feature(null, m)
    .set('date', ee.Date(img.get('system:time_start')).format('YYYY-MM-dd'));
});

Export.table.toDrive({
  collection: graceTS,
  description: 'grace_mascon_cri_germany_monthly',
  folder: 'drought_project',
  fileFormat: 'CSV',
  selectors: ['date', 'lwe_thickness']
});

// Quick look: summer 2018 root-zone soil moisture
Map.centerObject(geom, 6);
Map.addLayer(rz.filterDate('2018-07-01', '2018-08-01').first().select('sm_rootzone').clip(geom),
  {min: 0.1, max: 0.45, palette: ['8c510a', 'f6e8c3', '01665e']}, 'Root-zone soil moisture, July 2018');
