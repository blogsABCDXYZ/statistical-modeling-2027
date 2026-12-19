"""EOG 掩膜年度平均值。复算所有省年、城市集中度，以及两批断点前筛选的稳定像元。"""
from 暗区 import p,root,geo,save
from pathlib import Path
import tempfile,numpy as np,pandas as pd,hashlib,rasterio as rio,sys
from rasterio.features import rasterize
from rasterio.windows import Window
from contextlib import ExitStack
cache=next(d for d in [Path(tempfile.gettempdir())/'vnl27',Path.home()/'AppData/Local/Temp/vnl27'] if (d/'2016.tif').exists())
base=root/'重建2013_2023'
old=pd.read_csv(base/'核查/灯光新旧与敏感性.csv').set_index(['province','year'])
ps={a['properties']['gb'][3:5]:a for a in geo('省')}
cs={a['properties']['gb']:a for a in geo('市') if a['properties']['gb'][3:5] in ps}
codes=['']+sorted(ps)
city=['']+sorted(cs)
pnames=['']+[next(v for v in old.index.levels[0] if ps[k]['properties']['name'].startswith(v)) for k in codes[1:]]
assert len(set(pnames))==31
box=Window(118*512,9*512,31*512,26*512)
with rio.open(cache/'2013.tif') as f: tr=f.window_transform(box)
def grid(d,keys,dtype):
    return rasterize([(d[k]['geometry'],j) for j,k in enumerate(keys) if j],out_shape=(int(box.height),int(box.width)),transform=tr,dtype=dtype)
def grids():
    return grid(ps,codes,'uint8'),grid(cs,city,'uint16')
def sums(idx,v=None,n=31):return np.bincount(idx,weights=v,minlength=n)
years=list(range(2013,2024))
def hhi(csum,j):
    vals=np.array([csum[k] for k,g in enumerate(city) if g[3:5]==codes[j]])
    return ((vals/vals.sum())**2).sum()
def main():
    P,C=grids()
    delta=float((p/'偏移量.txt').read_text())
    counts=np.zeros((11,31,8))
    bycity=np.zeros((11,2,len(city)))
    checks=[hashlib.sha256() for _ in years]
    corrected=np.zeros((11,4,31));ksum=np.zeros((2,11,4,31));kcount=np.zeros((2,4,31))
    # 储存位于 2021 年以前已点亮的像元用于后续相同月份的对比
    with ExitStack() as stack:
        imgs=[stack.enter_context(rio.open(cache/f'{y}.tif')) for y in years]
        for f in imgs:assert f.window_transform(box)==tr
        for r in range(0,P.shape[0],512):
            for c in range(0,P.shape[1],512):
                sl=np.s_[r:r+512,c:c+512]
                mask=P[sl]>0
                if not mask.any():continue
                region=P[sl][mask];town=C[sl][mask]
                win=Window(box.col_off+c,box.row_off+r,512,512)
                allx=[]
                for i,src in enumerate(imgs):
                    v=src.read(1,window=win)[mask]
                    checks[i].update(v.tobytes())
                    allx.append(np.maximum(v,0))
                X=np.array(allx)
                for i,y in enumerate(years):
                    x=X[i]
                    corr=np.maximum(x.astype(float)-delta,0) if y>=2017 else x
                    counts[i]+=np.array([sums(region,v) for v in (None,x,corr,x>0,corr>0,x*(X[8]>0),np.maximum(x-(.15 if y>=2017 else 0),0),np.maximum(x-(.20 if y>=2017 else 0),0))]).T
                    bycity[i,0]+=sums(town,x,len(city));bycity[i,1]+=sums(town,corr,len(city))
                for t,start in enumerate([0,5]):
                    pre=X[start:start+3]
                    level=pre.mean(axis=0)
                    stable=(level>=.5)&(pre.std(axis=0)<=.1*level)
                    for group,m in enumerate([stable,stable&(level<2),stable&(level>=2)&(level<10),stable&(level>=10)]):
                        if not m.any():continue
                        z=region[m]
                        kcount[t,group]+=sums(z)
                        for i in range(start+3,start+6):
                            ksum[t,i,group]+=sums(z,X[i,m])
                            if t==0:corrected[i,group]+=sums(z,np.maximum(X[i,m].astype(float)-(delta if i>=4 else 0),0))
            if r%2048==0: print('扫描',r,flush=True)
    result=[];stableout=[]
    for i,y in enumerate(years):
        assert checks[i].hexdigest()==old.xs(y,level=1).全样区像元SHA256.iloc[0]
        for j,nm in enumerate(pnames[1:],1):
            n,s,a,f,b,d,u,w=counts[i,j]
            oh=hhi(bycity[i,0],j);ch=hhi(bycity[i,1],j)
            record=old.loc[nm,y]
            assert n==record.像元数 and np.allclose([s/n,oh],[record.ntl,record.HHI],rtol=1e-9,atol=1e-10)
            result.append(dict(province=nm,year=y,代码=codes[j],像元数=int(n),原均值=s/n,候选均值=a/n,原HHI=oh,候选HHI=ch,
                原正值数=int(f),候选正值数=int(b),归零占原亮点_pct=100*(1-b/f),均值变化_pct=100*(a/s-1),
                固定2021亮区贡献=d/n,扣015均值=u/n,扣020均值=w/n))
    df=pd.DataFrame(result).sort_values(['province','year'])
    for k in ['原均值','候选均值','固定2021亮区贡献','扣015均值','扣020均值']:
        df[k+'同比']=100*df.groupby('province')[k].pct_change()
    df.loc[df.year<2021,'固定2021亮区贡献']=np.nan
    df.loc[df.year<2022,'固定2021亮区贡献同比']=np.nan
    for k in ['原','候选']:
        df[k+'lntl']=np.log1p(df[k+'均值'])
        df[k+'lntl_1']=df.groupby('province')[k+'lntl'].shift()
    assert np.allclose(df['原lntl_1'],[old.loc[n,y].lntl_1 for n,y in zip(df.province,df.year)],equal_nan=True)
    save(df,'年度全省候选')
    for t,y in enumerate([2017,2022]):
        for g,label in enumerate(['全部','弱光','中等','强光']):
            for j,nm in enumerate(pnames[1:],1):
                n=kcount[t,g,j]
                if not n:continue
                x0,x1,x2=ksum[t,y-2014:y-2011,g,j]/n
                c1=corrected[4,g,j]/n if t==0 else np.nan
                stableout.append(dict(候选当年=c1,候选同比=100*(c1/x0-1),province=nm,year=y,等级=label,固定点数=int(n),前一年=x0,当年=x1,后一年=x2,
                    断点增量=x1-x0,后续增量=x2-x1,断点同比=100*(x1/x0-1),后续同比=100*(x2/x1-1)))
    save(stableout,'历史稳定亮区')
    print(df.groupby('year')[['原均值同比','候选均值同比','归零占原亮点_pct','均值变化_pct','固定2021亮区贡献同比']].median().round(4))
    print(pd.DataFrame(stableout).groupby(['year','等级']).median(numeric_only=True).round(4).to_string())
if __name__=='__main__':main()


