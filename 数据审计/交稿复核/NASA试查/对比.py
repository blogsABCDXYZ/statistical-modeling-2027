"""按同一套省界和像元中心提取，分别检查观测质量、网格定义和时间可比性。"""
from pathlib import Path
import numpy as np,pandas as pd,h5py,hashlib,json,tempfile
from rasterio.features import rasterize
from rasterio.transform import from_origin
import rasterio as rio
from rasterio.windows import Window
p=Path(__file__).resolve().parent
root=p.parents[2]
eog=pd.read_csv(root/'重建2013_2023/核查/灯光新旧与敏感性.csv').set_index(['province','year'])
files=pd.read_csv(p/'CMR校验值.csv')
years=sorted(files.year.unique())
ns=['宁夏','陕西','河南','江苏','上海']
shps=json.loads(next((root/'data').rglob('中国_省.geojson')).read_text(encoding='utf-8-sig'))['features']
shps=sorted([f for f in shps if f['properties']['gb'][3:5] not in ('','54','71','81','82')],key=lambda f:f['properties']['gb'][3:5])
pairs=[(f['geometry'],next((j for j,n in enumerate(ns,1) if f['properties']['name'].startswith(n)),0)) for f in shps]
def mask(t):
    return rasterize(pairs,out_shape=(2400,7200),transform=t,dtype='uint8')
tr=from_origin(100,40,1/240,1/240)
# 检验 HDF-EOS 网格外框定义与一维经纬度作为点坐标两种方式
base=mask(tr)
alt=mask(from_origin(100-1/480,40+1/480,1/240,1/240))
cache=Path(tempfile.gettempdir())/'vnl27'
win=Window(67200,8400,7200,2400)
with rio.open(cache/'2016.tif') as src:
    tt=src.window_transform(win)
    aligned=mask(tt)
def mean(x):return float(np.mean(x,dtype=np.float64)) if x.size else np.nan
def pct(x):return 100*mean(x)
def h5check(f,md):
    with f.open('rb') as h:return hashlib.file_digest(h,'md5').hexdigest()==md
def save(data,name):
    pd.DataFrame(data).to_csv(p/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.10g')
results=[];meta=[];arrays={};counts=[]
for y in years:
    with rio.open(cache/f'{y}.tif') as src:
        assert src.window_transform(win)==tt
        E=np.maximum(src.read(1,window=win),0)
    for j,n in enumerate(ns,1):
        row=eog.loc[n,y]
        z=E[aligned==j]
        assert z.size==row.像元数 and np.isclose(mean(z),row.ntl,rtol=1e-8),(n,y,z.size,row.像元数,mean(z),row.ntl)
    X=np.full(base.shape,np.nan,np.float32); Q=np.full(base.shape,255,np.uint8); C=np.full(base.shape,65535,np.uint16)
    N=X.copy(); R=Q.copy()
    seen=set()
    for r in files[files.year==y].itertuples():
        path=p/'原始影像'/r.文件名
        if not path.exists():continue
        assert h5check(path,r.MD5)
        k=int(r.tile[1:3])-28
        with h5py.File(path) as h:
            attrs=h.attrs
            assert attrs['LocalGranuleID'].decode()==path.name and attrs['PlatformShortName']==b'SUOMI-NPP'
            assert int(attrs['WestBoundingCoord'])==100+10*k and int(attrs['NorthBoundingCoord'])==40
            g=h['HDFEOS/GRIDS/VIIRS_Grid_DNB_2d/Data Fields']
            assert np.allclose(g['lat'][:],40-np.arange(2400)/240) and np.allclose(g['lon'][:],100+10*k+np.arange(2400)/240)
            flag=g['DNB_Platform'][:]
            assert np.isin(flag,[0,255]).all()
            meta.append([y,r.tile,attrs['PlatformShortName'].decode(),attrs['PGEVersion'].decode(),int(attrs['NumberofInputGranules']),str(r.MD5),'通过'])
            key='AllAngle_Composite_Snow_Free'
            for target,field in [(X,key),(Q,key+'_Quality'),(C,key+'_Num'),(N,'NearNadir_Composite_Snow_Free'),(R,'NearNadir_Composite_Snow_Free_Quality')]:
                b=g[field]
                assert b.shape==(2400,2400) and b.attrs['scale_factor'].item()==1 and b.attrs['offset'].item()==0
                target[:,2400*k:2400*(k+1)]=b[:]
            seen.add(k)
    for j,n in enumerate(ns,1):
        m=base==j
        if any(m[:,2400*k:2400*(k+1)].any() for k in {0,1,2}-seen):continue
        x=X[m];q=Q[m];c=C[m];z=E[aligned==j];e=E[m]
        assert np.isin(q,[0,1,2,255]).all()
        valid=(x>=0)&np.isfinite(x)&(q!=255)
        good=valid&(q==0)&(c>0)&(c<65535)
        near=(N[m]>=0)&(R[m]==0)
        v=x[valid];adj=X[alt==j];adjq=Q[alt==j]
        arrays[n,y]=(x,good,e,valid)
        results.append(dict(province=n,year=y,EOG=mean(z),NASA=mean(v),NASA优质=mean(x[good]),NASA近天底优质=mean(N[m][near]),NASA坐标点口径=mean(adj[(adj>=0)&(adjq!=255)]),NASA像元数=x.size,EOG像元数=z.size,良好标记_pct=pct(q==0),较差标记_pct=pct(q==1),插补标记_pct=pct(q==2),填充值标记_pct=pct(q==255),可用_pct=pct(valid),优质有观测_pct=pct(good),观测次数中位数=np.median(c[good]),观测次数P10=np.percentile(c[good],10),有效中零值_pct=pct(v==0),优质中零值_pct=pct(x[good]==0),EOG零值_pct=pct(z==0),零值中优质有观测_pct=pct(good[valid&(x==0)]),亮区均值=mean(v[v>0]),EOG亮区均值=mean(z[z>0]),原旧表同比_pct=eog.loc[n,y].旧均值同比*100,EOG扣背景=eog.loc[n,y].逐像元扣背景敏感性,EOG弱光占总量_pct=100*z[z<0.5].sum(dtype=float)/z.sum(dtype=float),NASA弱光占总量_pct=100*v[v<0.5].sum(dtype=float)/v.sum(dtype=float)))
        print(n,y,round(mean(v),5),round(mean(z),5),round(pct(good),2),flush=True)
save(pd.DataFrame(meta,columns='year tile 卫星 PGE版本 输入文件数 MD5 文件核对'.split()),'影像核验')
save(results,'省年对照')


if len(results)<25:raise SystemExit('尚未收齐 25 个省年，先输出完整覆盖省年的核对值。')
df=pd.DataFrame(results).set_index(['province','year'])
changes=[]
def gr(a,b):return 100*(mean(b)/mean(a)-1)
for n in ns:
    fixed=np.logical_and.reduce([arrays[n,y][1] for y in years])
    for y in (2017,2022,2023):
        last=df.loc[n,y-1];now=df.loc[n,y]
        x,g,e,v=arrays[n,y-1]
        X,G,E,V=arrays[n,y]
        a=dict(province=n,year=y)
        for k in ['EOG','NASA','NASA优质','NASA近天底优质','NASA坐标点口径','EOG扣背景','观测次数中位数']:
            a[k+'同比_pct']=100*(now[k]/last[k]-1)
        a['增速差_百分点']=a['NASA同比_pct']-a['EOG同比_pct']
        a['优质交集覆盖_pct']=pct(fixed)
        a['优质交集同比_pct']=gr(x[fixed],X[fixed])
        a['NASA零值变化_百分点']=now.有效中零值_pct-last.有效中零值_pct
        a['EOG零值变化_百分点']=now.EOG零值_pct-last.EOG零值_pct
        for label,u,w,m in [('NASA',x,X,v&V),('EOG同索引',e,E,np.ones_like(g))]:
            pos=m&(u>0)&(w>0)
            den=u[m].sum(dtype=float)
            a[label+'持续为正贡献_百分点']=100*(w[pos].sum(dtype=float)-u[pos].sum(dtype=float))/den
            a[label+'正零转换贡献_百分点']=100*(w[m&(u==0)].sum(dtype=float)-u[m&(w==0)].sum(dtype=float))/den
            assert np.isclose(a[label+'持续为正贡献_百分点']+a[label+'正零转换贡献_百分点'],gr(u[m],w[m]),atol=1e-6)
        changes.append(a)
z=pd.DataFrame(changes)
save(z,'相邻年变化')
save(z.groupby('year').median(numeric_only=True).reset_index(),'变化中位数')
print(z[['province','year','EOG同比_pct','NASA同比_pct','优质交集同比_pct','NASA近天底优质同比_pct','观测次数中位数同比_pct']].round(2).to_string(index=False))
print(z.groupby('year').median(numeric_only=True).round(3).T.to_string())
print(df[['NASA','EOG','优质有观测_pct','观测次数中位数','有效中零值_pct','EOG零值_pct']].round(3).to_string())

weak=[]
for n in ns:
    for y in (2017,2022,2023):
        x,g,e,v=arrays[n,y-1]
        X,G,E,V=arrays[n,y]
        obs=g&G
        on=obs&(x==0)&(X>0)
        a=dict(province=n,year=y,优质转正数=int(on.sum()),优质转正亮度中位数=float(np.median(X[on])),转正中低于1_pct=pct(X[on]<1),转正中低于07_pct=pct(X[on]<.7))
        for cutoff in (0,1,2):
            for label,u,w in [('NASA',x,X),('EOG同索引',e,E)]:
                a[label+str(cutoff)+'同比_pct']=gr(np.where(u[obs]>=cutoff,u[obs],0),np.where(w[obs]>=cutoff,w[obs],0))
        # 持续为正与正零转换在配对优质样本上进一步分解
        a['低于1亮度区间净贡献_百分点']=100*(X[obs&(X<1)].sum(dtype=float)-x[obs&(x<1)].sum(dtype=float))/x[obs].sum(dtype=float)
        weak.append(a)
save(weak,'弱光复查')
print(pd.DataFrame(weak).round(2).to_string(index=False))

