"""额外检查替换对市级灯光份额 HHI 的影响。先核对 EOG 复算值。"""
from pathlib import Path
import rasterio as rio,numpy as np,pandas as pd,json,tempfile,h5py
from rasterio.features import rasterize
from rasterio.windows import Window
from rasterio.transform import from_origin
p=Path(__file__).resolve().parent
root=p.parents[2]
def load(key):
    return {g['properties']['gb']:g for g in json.loads(next((root/'data').rglob('中国_'+key+'.geojson')).read_text(encoding='utf-8-sig'))['features'] if g['properties']['gb'][3:5] not in ('','54','71','81','82')}
ps=load('省')
cs={k:v for k,v in load('市').items() if k[3:5] in {z[3:5] for z in ps}}
ids=sorted(cs)
def city(t):
    a=rasterize([(cs[k]['geometry'],j) for j,k in enumerate(ids,1)],out_shape=(2400,7200),transform=t,dtype='uint16')
    ok=rasterize([(v['geometry'],1) for v in ps.values()],out_shape=a.shape,transform=t,dtype='uint8')
    a[ok==0]=0
    return a
c=Path(tempfile.gettempdir())/'vnl27'
win=Window(67200,8400,7200,2400)
with rio.open(c/'2016.tif') as f:
    eg=city(f.window_transform(win))
ng=city(from_origin(100,40,1/240,1/240))
def sums(img,cells):
    return np.bincount(cells.ravel(),weights=np.maximum(img,0).ravel(),minlength=len(ids)+1)[1:]
base=pd.read_csv(root/'重建2013_2023/核查/灯光新旧与敏感性.csv').set_index(['province','year'])
a=pd.read_csv(p/'CMR校验值.csv')
rows=[]
for y,b in a.groupby('year'):
    with rio.open(c/f'{y}.tif') as f:
        e=sums(f.read(1,window=win),eg)
    x=np.full(eg.shape,np.nan,np.float32)
    for i in b.itertuples():
        if not (p/'原始影像'/i.文件名).exists():continue
        with h5py.File(p/'原始影像'/i.文件名) as f:
            k=int(i.tile[1:3])-28
            g=f['HDFEOS/GRIDS/VIIRS_Grid_DNB_2d/Data Fields']
            key='AllAngle_Composite_Snow_Free'
            v=g[key][:]
            v[(v<0)|(g[key+'_Quality'][:]==255)]=np.nan
            x[:,2400*k:2400*(k+1)]=v
    r=sums(np.where(np.isfinite(x),x,0),ng) if b.文件名.map(lambda f:(p/'原始影像'/f).exists()).all() else np.full(len(ids),np.nan)
    for n in ['上海','江苏','宁夏','河南','陕西']:
        code=next(k[3:5] for k,v in ps.items() if v['properties']['name'].startswith(n))
        selected=np.array([k[3:5]==code for k in ids])
        def hhi(z):
            v=z[selected]
            return np.sum((v/v.sum())**2)
        assert np.isclose(hhi(e),base.loc[n,y].HHI,atol=1e-9,rtol=1e-8),(n,hhi(e),base.loc[n,y].HHI)
        if np.isfinite(hhi(r)):rows.append([n,y,selected.sum(),hhi(e),hhi(r),hhi(r)-hhi(e)])
df=pd.DataFrame(rows,columns='province year 市域数 EOG_HHI NASA_HHI HHI差'.split())
df.to_csv(p/'集中度对照.csv',encoding='utf-8-sig',index=False)
print(df.round(6).to_string(index=False))


