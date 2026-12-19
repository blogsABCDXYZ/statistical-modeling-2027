from 暗区 import p,save
import numpy as np,pandas as pd
x=pd.read_csv(p/'三年同像元.csv')
a=pd.read_csv(p/'月图重组对照.csv').query('分区=="历史亮区"')
b=pd.read_csv(p/'2022因子逐省试验.csv').备选因子.iloc[0]
assert len(x)==1080
assert (x.groupby('province').历史亮点数.first().sort_index()==a.groupby('province').像元数.first().sort_index()).all()
sets={'全部可用月':range(1,13),'剔除7和8月':[1,2,3,4,5,6,9,10,11,12],'同8个月':[1,2,3,4,6,10,11,12]}
rows=[];allres=[]
for group,months in sets.items():
    for threshold in [0,.5,.7]:
        t=x[x.month.isin(months)&(x.匹配比例>=threshold)&(x.同月匹配数>0)]
        g=t.groupby(['province','year']).agg(可用月数=('month','size'),同像元均值=('匹配均值','mean')).reset_index()
        q=a[['province','year','分组','年图同比','年图相对2021']].merge(g[g.可用月数>=6],on=['province','year'],validate='1:1')
        q['月份']=group
        q['最低匹配比例']=threshold
        q['匹配同比']=q.groupby('province').同像元均值.pct_change()*100
        q['匹配累计']=(q.同像元均值/q.groupby('province').同像元均值.transform('first')-1)*100
        fit=q[(q.year==2022)&(q.分组=='拟合')]
        mult=np.exp(np.median(np.log((100+fit.匹配累计)/(100+fit.年图相对2021))))
        q['重估因子']=mult
        q['原差']=(q.年图相对2021-q.匹配累计).abs()
        q['持续调整差']=((q.年图相对2021+100)*b-100-q.匹配累计).abs().where(q.year!=2021,0)
        allres.append(q)
        for y in [2022,2023]:
            d=q[(q.year==y)&(q.分组=='空间留出')]
            rows.append(dict(月份=group,最低匹配比例=threshold,year=y,重估因子=mult,总省数=len(q[q.year==y]),留出省数=len(d),同比中位=q[q.year==y].匹配同比.median(),留出原累计差=d.原差.mean(),留出持续调整差=d.持续调整差.mean(),改善省数=(d.原差>d.持续调整差).sum()))
save(pd.concat(allres),'三年匹配诊断')
save(rows,'三年匹配汇总')
print(pd.DataFrame(rows).round(4).to_string(index=False))
print(x[x.year==2022].groupby('month').匹配比例.agg(['min','median','max']).round(4))
