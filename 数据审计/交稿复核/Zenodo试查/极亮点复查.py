"""仅在已缓存的 EOG 五省全像元上，诊断按样本年度最高值截顶的影响。"""
from 匹配 import *
import pandas as pd
info=pd.read_csv(p/'像元一致性.csv').set_index('year')
ref=pd.read_csv(p.parent/'NASA试查/省年对照.csv').set_index(['province','year'])
fset=json.loads(next((root/'data').rglob('中国_省.geojson')).read_text(encoding='utf-8-sig'))['features']
fs=sorted([f for f in fset if f['properties']['gb'][3:5] not in ('','54','71','81','82')],key=lambda f:f['properties']['gb'])
pairs=[(a['geometry'],next((i for i,n in enumerate(ns,1) if a['properties']['name'].startswith(n)),0)) for a in fs]
cache=next(d for d in [Path(tempfile.gettempdir())/'vnl27',Path.home()/'AppData/Local/Temp/vnl27'] if (d/'2016.tif').exists())
res=[]
for y in years:
    cap=info.loc[y,'Zenodo最大值']
    win=Window(67200,8400,7200,2400)
    with rio.open(cache/f'{y}.tif') as f:
        lab=rasterize(pairs,out_shape=(2400,7200),transform=f.window_transform(win),dtype='uint8')
        e=np.maximum(f.read(1,window=win),0)
    for i,n in enumerate(ns,1):
        v=e[lab==i].astype(float); z=np.minimum(v,cap)
        assert np.isclose(v.mean(),ref.loc[n,y].EOG,rtol=1e-8)
        res.append([n,y,cap,v.size,(v>cap).sum(),v.max(),v.mean(),z.mean(),100*(1-z.mean()/v.mean())])
d=pd.DataFrame(res,columns='province year 试设上限 总像元数 超出数 EOG原最大值 EOG全省 原图仅截顶 截去亮度占比_pct'.split())
for k in ['EOG全省','原图仅截顶']:
    d[k+'同比']=100*d.groupby('province')[k].pct_change().where(d.year.isin([2017,2022,2023]))
d['增速差_百分点']=d.原图仅截顶同比-d.EOG全省同比
d.to_csv(p/'EOG五省全图极亮点诊断.csv',encoding='utf-8-sig',index=False)
print(d[d.province=='宁夏'].round(3).to_string(index=False))
print(d.loc[d.增速差_百分点.abs().idxmax()])

