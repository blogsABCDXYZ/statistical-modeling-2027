"""比较三组年对，固定 2018—2020 亮区另用全省作对照。"""
from 暗区 import p,save
import numpy as np,pandas as pd
z=pd.concat([pd.read_csv(fn) for sub in ('分月','对照分月') for fn in sorted((p/sub).glob('*.csv'))],ignore_index=True)
assert len(z)==52*240
a=pd.read_csv(p/'年度全省候选.csv')
train=a[a.year==2021].sort_values('代码').province.to_list()[::2]
rows=[]
schemes={'全部12月':list(range(1,13)),'剔除8月':[x for x in range(1,13) if x!=8],'剔除7和8月':[x for x in range(1,13) if x not in [7,8]],'同8个月':[1,2,3,4,6,10,11,12]}
out=[]
for region,d in [('全省',z),('历史亮区',z[z.历史常亮==1])]:
    q=d.groupby(['province','year','month'])[['辐亮度和','像元数']].sum()
    x=(q.辐亮度和/q.像元数).unstack()
    assert x.shape==(120,13) and x.notna().all().all()
    if region=='全省':assert np.allclose(x[0],a.query('year>=2020').set_index(['province','year']).sort_index().原均值)
    for k,mm in schemes.items():
        t=x[[0]].rename(columns={0:'年图'}).copy()
        t['月图']=x[mm].mean(axis=1)
        u=t.groupby(level=0).pct_change().dropna().reset_index()
        u['分区']=region
        u['月份']=k
        u['年图同比']=u.年图*100
        u['月图同比']=u.月图*100
        u['对数差']=np.log1p(u.月图)-np.log1p(u.年图)
        u['分组']=np.where(u.province.isin(train),'拟合','空间留出')
        out.append(u.drop(columns=['年图','月图']))
        for y,g in u.groupby('year'):
            fit=g[g.分组=='拟合']
            v=g[g.分组=='空间留出']
            f=np.exp(fit.对数差.median())
            err=(v.年图-v.月图).abs()*100
            err1=((1+v.年图)*f-(1+v.月图)).abs()*100
            rows.append(dict(分区=region,月份=k,year=y,原年图同比中位=g.年图同比.median(),月图同比中位=g.月图同比.median(),倍率=f,估计上调_pct=100*(f-1),全样本偏差_pct=100*np.expm1(g.对数差.median()),留出原差=err.mean(),留出调整差=err1.mean(),改善省数=(err1<err).sum()))
save(pd.concat(out),'换版前后逐省比较')
r=pd.DataFrame(rows)
save(r,'换版前后比较')
print(r.round(3).to_string(index=False))
assert np.isclose(r.query('分区=="历史亮区" and 月份=="同8个月" and year==2022').倍率.iloc[0],pd.read_csv(p/'2022因子逐省试验.csv').备选因子.iloc[0])


