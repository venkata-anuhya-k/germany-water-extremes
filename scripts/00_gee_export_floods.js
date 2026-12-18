// Module B2 - ERA5-Land daily soil moisture and rain around three flash floods
// Run in the Earth Engine Code Editor (project anuhya-drought-ee): paste, click Run,
// then in the Tasks tab click RUN next to the export. The CSV goes to your Google Drive
// (folder "EarthEngine"); move it to data/raw/ in the project folder.
//
// Regions (simple, stated in the notes):
//   Braunsbach 2016: 15 km circle around the town (49.199 N, 9.790 E)
//   Simbach 2016:    15 km circle around the town (48.266 N, 13.023 E)
//   Ahr 2021:        box over the Ahr catchment in the Eifel (6.60-7.20 E, 50.30-50.60 N)
// ERA5-Land cells are about 9-11 km, so the small 2016 catchments are only roughly resolved.

var regions = ee.FeatureCollection([
  ee.Feature(ee.Geometry.Point([9.790, 49.199]).buffer(15000), {event: 'Braunsbach_2016'}),
  ee.Feature(ee.Geometry.Point([13.023, 48.266]).buffer(15000), {event: 'Simbach_2016'}),
  ee.Feature(ee.Geometry.Rectangle([6.60, 50.30, 7.20, 50.60]), {event: 'Ahr_2021'})
]);
Map.centerObject(regions, 6);
Map.addLayer(regions, {color: 'red'}, 'flood regions');

var bands = ['volumetric_soil_water_layer_1', 'volumetric_soil_water_layer_2',
             'volumetric_soil_water_layer_3', 'total_precipitation_sum'];
var col = ee.ImageCollection('ECMWF/ERA5_LAND/DAILY_AGGR')
  .filterDate('1991-01-01', '2025-01-01')
  .select(bands);

var table = col.map(function (img) {
  var date = img.date().format('YYYY-MM-dd');
  return img.reduceRegions({collection: regions, reducer: ee.Reducer.mean(), scale: 11132})
    .map(function (f) { return f.set('date', date).setGeometry(null); });
}).flatten();

print('Days in collection:', col.size());

Export.table.toDrive({
  collection: table,
  description: 'era5land_daily_flood_regions_1991_2024',
  fileFormat: 'CSV',
  selectors: ['event', 'date'].concat(bands)
});
