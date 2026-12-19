from pathlib import Path
import numpy as np,pandas as pd
p=Path(__file__).resolve().parent
def save(t,name):
    path=p/(name+'.csv')
    df=pd.DataFrame(t)
    if path.exists():
        prev=pd.read_csv(path)
        pd.testing.assert_frame_equal(df,prev,check_dtype=False,rtol=1e-8,atol=1e-8)
    df.to_csv(path,index=False,encoding='utf-8-sig',float_format='%.10g')
pts=pd.read_csv(p/'年图样点.csv')
raw=np.loadtxt(p/'GEE6000.txt',delimiter=',')
assert raw.shape==(6000,98) and np.isfinite(raw).all() and len(np.unique(raw[:,:2],axis=0))==6000
assert np.abs(raw[:,:2]-pts[['x','y']].values).max()<.00001
assert (pts.groupby('province').size()==200).all()
rad=raw[:,2::2].reshape(6000,4,12)
n=raw[:,3::2].reshape(6000,4,12)
assert (n>=0).all() and (n%1==0).all()
ann=pts[['2020','2021','2022','2023']].values
grp=pd.read_csv(p.parent/'2022因子逐省试验.csv').query('year==2022').set_index('province')
b=grp.备选因子.iloc[0]
regions=list(pts.groupby('province').indices.items())
quality=[]
for nm,i in regions+[('全部样点',np.arange(6000))]:
 for k in range(4):
    for m in range(12):
        h=n[i,k,m];r=rad[i,k,m]
        quality.append([nm,2020+k,m+1,len(i),sum(h==0),sum((h==0)&(r==0)),sum((h>0)&(r==0)),sum((h>0)&(r<0)),h.mean(),np.mean(r[h>0]) if h.any() else np.nan])
qc=pd.DataFrame(quality,columns='province year month 样点数 无观测 无观测且零 有观测且零 有观测且负 平均有效次数 有效均值'.split())
save(qc,'月度观测质量')
out=[]
for nm,i in regions:
 for subset,months in [('同8月',[1,2,3,4,6,10,11,12]),('剔除七八',[1,2,3,4,5,6,9,10,11,12]),('全年',list(range(1,13)))]:
  for cutoff,method in [(1,'等权'),(3,'等权'),(1,'最少次数加权')]:
    low=n[i].min(axis=1)
    ok=(low>=cutoff)&np.isin(np.arange(1,13),months)
    w=ok*(1 if method=='等权' else low)
    for delta in [0,float((p.parent/'偏移量.txt').read_text())]:
        a=np.maximum(ann[i]-delta,0).mean(0)
        r=rad[i] if delta==0 else np.maximum(rad[i]-delta,0)
        x=(r*w[:,None,:]).sum((0,2))/w.sum()
        for t in range(1,4):
            out.append([nm,grp.loc[nm,'分组'],subset,cutoff,method,delta,2020+t,ok.sum(),ok.sum()/(len(i)*len(months)),a[t],x[t],100*(a[t]/a[t-1]-1),100*(x[t]/x[t-1]-1),100*(a[t]/a[1]-1),100*(x[t]/x[1]-1)])
cols='province 分组 月份 最低次数 权重 偏移 year 有效对数 配对比例 年均 月合成 年同比 月同比 年累计 月累计'.split()
v=pd.DataFrame(out,columns=cols)
save(v,'同点同月逐省')
stat=[]
for key,g in v.groupby(['月份','最低次数','权重','偏移']):
    f=g.query("year==2022 and 分组=='拟合'")
    factor=np.median((100+f.月同比)/(100+f.年同比))
    for y,h in g.groupby('year'):
        t=h[h.分组=='空间留出']
        def loss(a):
            d=((100+t.年同比)*a-100-t.月同比).abs()
            return d.mean(),(d+1e-10<(t.年同比-t.月同比).abs()).sum()
        ratio=(100+h.月同比)/(100+h.年同比)
        power={2021:0,2022:1,2023:-1}[y]
        stat.append([*key,y,h.配对比例.median(),h.年同比.median(),h.月同比.median(),ratio.median(),factor,loss(1)[0],*loss(b**power),*loss(factor**power),np.mean(np.abs((t.年累计+100)*(b if y==2023 else 1)-100-t.月累计)),np.mean(abs(t.年累计-t.月累计))])
s=pd.DataFrame(stat,columns='月份 最低次数 权重 偏移 year 中位配对率 年同比 月同比 当年隐含倍率 拟合倍率 原MAE 旧因子仅改22MAE 改善省数 重拟仅改22MAE 重拟改善省数 持续改至23累计MAE对照 原累计MAE'.split())
save(s,'留出检验')

# 估计省际离散程度。保留2023年相对2021年的累计差，检验持续抬升的影响。
persist=[]
for key,g in v.groupby(['月份','最低次数','权重','偏移']):
    for y in [2022,2023]:
        t=g[(g.year==y)&(g.分组=='空间留出')]
        factor=(100+t.月累计)/(100+t.年累计)
        before=(t.年累计-t.月累计).abs()
        after=((100+t.年累计)*b-100-t.月累计).abs()
        persist.append([*key,y,len(t),sum(factor>1),*factor.quantile([.25,.5,.75]),before.mean(),after.mean(),sum(after<before)])
ps=pd.DataFrame(persist,columns='月份 最低次数 权重 偏移 year 留出省数 月累计更高省数 累计倍率P25 累计倍率中位 累计倍率P75 累计原差 累计持续调整差 持续改善省数'.split())
save(ps,'持续调整复核')
assert len(ps)==36 and (ps.留出省数==15).all()
print(ps.query("偏移>0 and year==2023").round(4).to_string(index=False))

