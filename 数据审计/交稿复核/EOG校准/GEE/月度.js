var m=ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG').filterDate('2020-01-01','2024-01-01').sort('system:time_start');
var im=m.select(['avg_rad','cf_cvg']).toBands().unmask(-9999);
function batch(a,b){
var pts=ee.FeatureCollection(ee.List(xy.slice(a,b)).map(function(z){return ee.Feature(ee.Geometry.Point(z));}));
var rows=im.addBands(ee.Image.pixelLonLat()).reduceRegions({collection:pts,reducer:ee.Reducer.first(),crs:m.first().projection()});
var names=ee.List(['longitude','latitude']).cat(im.bandNames());
rows.map(function(f){return ee.Feature(null,{v:f.toDictionary(names).values(names)});}).aggregate_array('v').evaluate(function(v,e){if(e){print('FAILED'+a+e);}else{for(var j=0;j<v.length;j+=40){print('DATA'+(a+j)+'='+JSON.stringify(v.slice(j,j+40)));}}});
}
batch(0,1000);batch(1000,2000);batch(2000,3000);
// 第二次运行时用下一行替换上一行
// batch(3000,4000);batch(4000,5000);batch(5000,6000);
