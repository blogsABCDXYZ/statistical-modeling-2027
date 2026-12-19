"""仅重读已有样区缓存，逐像元核对掩膜后正值与亮度变化。需先完成重建2013_2023的光栅提取。"""
from pathlib import Path
import sys,hashlib
from contextlib import ExitStack
import numpy as np,pandas as pd,rasterio as rio
from rasterio.windows import Window
p=Path(__file__).resolve().parent
base=p.parents[1]/'重建2013_2023'
sys.path.insert(0,str(base))
from 灯光汇总 import P,box,pnames,cache,tr
src=pd.read_csv(base/'核查/灯光新旧与敏感性.csv').set_index(['year','province'])
years=list(range(2013,2024))
d=np.zeros((11,31,8))
hashes=[hashlib.sha256() for i in years]
with ExitStack() as ex:
    imgs=[ex.enter_context(rio.open(cache/f'{y}.tif')) for y in years]
    assert all(im.window_transform(box)==tr for im in imgs)
    for r in range(0,P.shape[0],512):
        for c in range(0,P.shape[1],512):
            ps=P[r:r+512,c:c+512];mask=ps>0
            if not mask.any():continue
            idx=ps[mask]
            win=Window(box.col_off+c,box.row_off+r,512,512)
            lat=tr.f+tr.e*(r+np.where(mask)[0]+.5)
            area=np.cos(np.deg2rad(lat))
            def count(v=None):return np.bincount(idx,weights=v,minlength=31)
            prev=None
            for i,im in enumerate(imgs):
                u=im.read(1,window=win)[mask]
                hashes[i].update(u.tobytes())
                x=np.maximum(u,0).astype(float)
                d[i,:,:5]+=np.array([count(),count(x>0),count(x),count(area*x),count(area)]).T
                if prev is not None:
                    d[i,:,5:]+=np.array([count((x-prev)*((prev>0)&(x>0))),count(x*(prev==0)),count(-prev*(x==0))]).T
                prev=x
res=[]
for i,y in enumerate(years):
    assert hashes[i].hexdigest()==src.loc[y].全样区像元SHA256.iloc[0]
    for j,pr in enumerate(pnames[1:],1):
        row=src.loc[y,pr]
        n,k,s,t,a,b,g,l=d[i,j]
        assert np.isclose(s/n,row.ntl,rtol=1e-10)
        den=d[i-1,j,2] if i else np.nan
        res.append([pr,y,100*k/n,s/k,s/n,t/a,100*(t/a/(s/n)-1),100*row.ntl同比,100*b/den,100*g/den,100*l/den,100*(g+l)/den,100*row.逐像元扣背景敏感性同比,100*row.旧均值同比])
df=pd.DataFrame(res,columns='province year 正值像元百分比 正值像元均值 全省均值 近似面积加权均值 面积加权相对差百分比 全省同比百分比 连续为正贡献百分点 新转正贡献百分点 转零贡献百分点 正零转换净贡献百分点 扣背景情景同比百分比 旧表同比百分比'.split())
assert np.allclose(df.全省同比百分比,df.连续为正贡献百分点+df.正零转换净贡献百分点,equal_nan=True)
df.to_csv(p/'灯光逐省年分解.csv',encoding='utf-8-sig',index=False)
s=df.groupby('year').median(numeric_only=True)
s['同比下降省数']=df.dropna(subset=['全省同比百分比']).groupby('year').全省同比百分比.apply(lambda x:(x<0).sum())
s.to_csv(p/'灯光分解年度中位数.csv',encoding='utf-8-sig')
print(s.iloc[:,[0,6,7,10,11,12,13]].round(3).to_string())
print(df.iloc[df.面积加权相对差百分比.abs().argmax(),:7])

