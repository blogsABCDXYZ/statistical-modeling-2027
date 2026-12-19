"""GFZ 参考点原始月度中位数的配对估计。所有标定资料截止 2017 年。"""
from pathlib import Path
import pandas as pd,numpy as np,json,zipfile,shapely
from shapely.geometry import shape
p=Path(__file__).resolve().parent
root=p.parents[2]
def geo(t):
    return [g for g in json.loads(next((root/'data').rglob('中国_'+t+'.geojson')).read_text(encoding='utf-8-sig'))['features'] if g['properties']['gb'][3:5] not in ('','54','71','81','82')]
def save(data,name):
    pd.DataFrame(data).to_csv(p/(name+'.csv'),encoding='utf-8-sig',index=False,float_format='%.11g')
def main():
    source=p/'GFZ原始.zip'
    if not source.exists():
        import requests
        r=requests.get("https://datapub.gfz-potsdam.de/download/10.5880.GFZ.1.4.2020.003jnvre/2020-003_Coesfeld-et-al_Data.zip",timeout=65)
        r.raise_for_status();source.write_bytes(r.content)
    z=zipfile.ZipFile(source)
    a=pd.read_csv(z.open(next(s for s in z.namelist() if 'median_monthly_values' in s)),index_col=0)
    a['省份']=''
    for i in geo('省'):
        m=shapely.contains_xy(shape(i['geometry']),a.lon.values,a.lat.values)
        a.loc[m,'省份']=i['properties']['name']
    a=a[a.省份!=''].sort_values(['lon grid','lat grid']).copy()
    assert len(a)==32
    # 以经度相邻的格网列分组，留出完整经度带
    a['组别']=np.where((a['lon grid']//5).astype(int)%2==0,'估计','空间留出')
    val={y:a[[f'{y}-{j:02d}' for j in range(1,13)]].values for y in range(2013,2020)}
    hist=np.stack([val[y] for y in (2014,2015,2016)])
    import warnings
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore','All-NaN slice encountered')
        baseline=np.nanmedian(hist,axis=0)
    baseline[np.sum(np.isfinite(hist),axis=0)<2]=np.nan
    calc=[]
    for y in [2013,2014,2015,2016,2017,2018,2019]:
        v=val[y];gap=v-baseline
        dy=v-val[y-1] if y>2013 else v*np.nan
        for k,(idx,row) in enumerate(a.iterrows()):
            def med(v):return np.nanmedian(v) if np.isfinite(v).sum()>=6 else np.nan
            calc.append(dict(id=idx,lon=row.lon,lat=row.lat,province=row.省份,组别=row.组别,year=y,可配月数=np.isfinite(gap[k]).sum(),站点年中位=med(v[k]),同月相对基准=med(gap[k]),同月较上年=med(dy[k])))
    d=pd.DataFrame(calc)
    train=d[(d.year==2017)&(d.组别=='估计')].同月相对基准.dropna()
    b=train.median()
    assert 0<b<0.4
    d['扣后相对基准']=d.同月相对基准-(d.year>=2017)*b
    d['扣后较上年']=d.同月较上年-(d.year==2017)*b
    save(d,'暗区逐点复核')
    rows=[]
    for (g,y),s in d.groupby(['组别','year']):
        rows.append(dict(组别=g,year=y,点数=s.同月相对基准.count(),同月差中位=s.同月相对基准.median(),扣后中位=s.扣后相对基准.median(),原平均绝对差=s.同月相对基准.abs().mean(),扣后平均绝对差=s.扣后相对基准.abs().mean(),较上年中位=s.同月较上年.median(),扣后较上年中位=s.扣后较上年.median()))
    save(rows,'暗区分组结果')
    print(pd.DataFrame(rows).round(4).to_string(index=False))
    print('全部站点同比中位数',d.groupby('year').同月较上年.median().round(5))
    print('估计',b,'去一点范围',min(train.drop(k).median() for k in train.index),max(train.drop(k).median() for k in train.index))
    print('点数',a.组别.value_counts())
    (p/'偏移量.txt').write_text(str(b))
if __name__=='__main__':main()

