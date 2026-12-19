"""仅查询 NASA CMR 公开目录，按本项目省界检查年度瓦片是否齐全，不下载影像。"""
import json,re,requests,concurrent.futures,time
from pathlib import Path
from shapely.geometry import shape,box
import pandas as pd
p=Path(__file__).resolve().parent
features=json.loads(next((p.parents[1]/'data').rglob('中国_省.geojson')).read_text(encoding='utf-8-sig'))['features']
provs=[shape(a['geometry']) for a in features if a['properties']['gb'][3:5] not in ('','54','71','81','82')]
assert len(provs)==30
tiles={f'h{h:02}v{v:02}' for h in range(36) for v in range(18) if any(g.intersects(box(h*10-180,80-v*10,h*10-170,90-v*10)) for g in provs)}
print(sorted(tiles),flush=True)
def check(y):
    params=dict(short_name="VNP46A4",version="2",temporal=f"{y}-06-10T00:00:00Z,{y}-06-11T00:00:00Z",bounding_box="70,0,140,60",page_size=500)
    for i in range(3):
        try:
            r=requests.get("https://cmr.earthdata.nasa.gov/search/granules.json",params=params,timeout=25)
            r.raise_for_status()
            rows=r.json()['feed']['entry']
            assert len(rows)==int(r.headers['CMR-Hits'])<500
            break
        except Exception:
            if i==2:raise
            time.sleep(2)
    data=[]
    for item in rows:
        url=next(x['href'] for x in item['links'] if x['href'].startswith('https://') and x['href'].endswith('.h5'))
        tile=re.search(fr'VNP46A4.A{y}001.(h\d+v\d+).002.',url)[1]
        if tile in tiles:data.append([y,tile,item['id'],item.get('granule_size'),url])
    print(y,len(data),tiles-{a[1] for a in data},flush=True)
    return data
with concurrent.futures.ThreadPoolExecutor(4) as e:
    d=pd.DataFrame([row for chunk in e.map(check,range(2013,2024)) for row in chunk],columns=['year','tile','CMR_ID','CMR_size_MB','url'])
d.CMR_size_MB=pd.to_numeric(d.CMR_size_MB)
assert not d.duplicated(['year','tile']).any()
d=d.sort_values(['year','tile'])
d.to_csv(p/'NASA_VNP46A4目录核查.csv',encoding='utf-8-sig',index=False)
print(d.groupby('year').CMR_size_MB.agg(['size','sum']))
print(d.CMR_size_MB.sum(),len(tiles))
with requests.get(d[d.year==2022].iloc[0].url,headers={'Range':'bytes=0-7'},stream=True,allow_redirects=False,timeout=20) as rr:
    from urllib.parse import urlparse
    print(rr.status_code,urlparse(rr.headers.get('location','')).hostname,rr.headers.get('Content-Type'))

