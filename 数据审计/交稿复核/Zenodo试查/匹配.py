from pathlib import Path
"""对相同地面位置提取另外两套产品，同时读出 EOG 的 3×3 邻域用于检查网格平移。"""
import numpy as np,rasterio as rio,h5py,json,pandas as pd,tempfile,os
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.windows import Window
from 取样 import rows,first,last,years,getname,tags,p
root=p.parents[2]
ns=['宁夏','陕西','河南','江苏','上海']
def spatial():
    tables=[tags(getname(y,'head').read_bytes()) for y in years]
    assert all(np.array_equal(t[k],tables[0][k]) for t in tables for k in [33550,33922,256,257])
    t=tables[0];l,h=t[33922][3:5];sx,sy=t[33550][:2]
    x=l+(np.arange(first,last)+.5)*sx
    y=h-(np.array(rows)+.5)*sy
    feat=json.loads(next((root/'data').rglob('中国_省.geojson')).read_text(encoding='utf-8-sig'))['features']
    fs=sorted([f for f in feat if f['properties']['gb'][3:5] not in ('','54','71','81','82')],key=lambda f:f['properties']['gb'])
    pairs=[(a['geometry'],next((i for i,n in enumerate(ns,1) if a['properties']['name'].startswith(n)),0)) for a in fs]
    m=rasterize(pairs,out_shape=(2400,last-first),transform=from_origin(l+first*sx,h-3255*sy,sx,sy),dtype='uint8')[np.array(rows)-3255]
    rr,cc=np.where(m>0)
    return dict(r=rr,c=cc,code=m[rr,cc],lon=x[cc],lat=y[rr])
def main():
    b=spatial()
    X,Y=b['lon'],b['lat']
    print('省序',ns,'样本数',np.bincount(b['code']))
    cache=next(d for d in [Path(tempfile.gettempdir())/'vnl27',Path.home()/'AppData/Local/Temp/vnl27'] if (d/'2016.tif').exists())
    na=p.parent/'NASA试查'
    for y in years:
        with rio.open(cache/f'{y}.tif') as f:
            col=np.floor((X-f.transform.c)/f.transform.a).astype(int)
            row=np.floor((Y-f.transform.f)/f.transform.e).astype(int)
            c0=col.min()-1;r0=row.min()-1
            img=f.read(1,window=Window(c0,r0,col.max()+2-c0,row.max()+2-r0))
            near=np.array([img[row-r0+j,col-c0+k] for j in [-1,0,1] for k in [-1,0,1]])
            b[f'E{y}']=np.maximum(near,0)
        m=np.full(len(X),np.nan,np.float32)
        for k in [28,29,30]:
            mask=(X>=k*10-180)&(X<k*10-170)
            ii=np.floor((40-Y[mask])*240).astype(int)
            jj=np.floor((X[mask]+180-k*10)*240).astype(int)
            with h5py.File(next((na/'原始影像').glob(f'VNP46A4.A{y}001.h{k}v05.*.h5'))) as f:
                g=f['HDFEOS/GRIDS/VIIRS_Grid_DNB_2d/Data Fields']
                key='AllAngle_Composite_Snow_Free'
                v=g[key][:][ii,jj];q=g[key+'_Quality'][:][ii,jj]
                v[(q==255)|(v<0)]=np.nan
                m[mask]=v
        b[f'N{y}']=m
        print(y,len(m),np.isnan(m).sum(),flush=True)
    np.savez_compressed(p/'同位置参考样本.npz',**b)
if __name__=='__main__':main()


