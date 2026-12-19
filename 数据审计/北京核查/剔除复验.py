import pandas as pd,numpy as np,sys
from pathlib import Path
b=Path(__file__).resolve().parent
p=b.parents[1]/('北京修订暂存' if '--stage' in sys.argv else '同口径2013_2023')
from 上轮快照 import frozen
if p.name=='同口径2013_2023':p=frozen()
from 独立复算 import calc
a=pd.read_csv(b/'各省效率修订.csv')
t=pd.read_csv(p/'面板/省级面板_燃烧估计_2013_2023.csv')
data=t.loc[(t.province!='北京')&(t.year>=2014),['year','province','Population','Capital','energy_total','GDP_constant','Carbon']].reset_index(drop=True)
out=[]
for rule in ['VRS','CRS']:
    u=a[(a.规模==rule)&(a.province!='北京')&(a.year>=2014)].reset_index(drop=True)
    u=u[['province','year','原','新']].copy()
    assert data[['province','year']].equals(u[['province','year']])
    u['剔除']=calc(data,rule=='VRS')
    assert np.isfinite(u.剔除).all()
    for k in ['原','新','剔除']:u[k+'排名']=u.groupby('year')[k].rank(ascending=False)
    for k in ['原','新']:
        print(rule,k,u[k].mean(),u.剔除.mean(),(u.剔除-u[k]).abs().mean(),(u[k+'排名']-u.剔除排名).abs().mean())
    u['规模']=rule;out.append(u)
pd.concat(out).to_csv(b/'剔除北京复验.csv',index=False,encoding='utf-8-sig')
w=pd.read_csv(b/'北京能源对照.csv')
assert w[[c+'差' for c in ['原煤','汽油','煤油','柴油','天然气','天然气供热','天然气发电']]].abs().max().max()<.01001
bj=pd.read_csv(b/'北京逐燃料复算.csv')
h=bj[bj.year.isin([2019,2021])].pivot(index='品种',columns='year',values='估计Mt')
print(h.loc['煤油',2021]-h.loc['煤油',2019],h[2021].sum()-h[2019].sum())
print(a[(a.规模=='VRS')&(a.year>=2014)&(a.提升.abs()>=5)])
print((a[(a.规模=='VRS')&(a.year>=2014)&(a.province!='北京')].分差.abs()>1e-6).sum())

