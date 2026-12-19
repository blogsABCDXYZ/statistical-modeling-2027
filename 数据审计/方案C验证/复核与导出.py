from pathlib import Path
import pandas as pd,numpy as np,sys,hashlib
b=Path(__file__).resolve().parent;r=b.parents[1]
p=r/'数据审计/D正式切换/B基准'
sys.path.insert(0,str(r/'重建2013_2023'))
from 标签复算 import calc
keys=['province','year']
def t(n):return pd.read_csv(b/(n+'.csv'))
def save(d,n):d.to_csv(b/(n+'.csv'),encoding='utf-8-sig',float_format='%.15g',index=False)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for f,h in pd.read_csv(p/'核查/文件指纹.csv').values:assert sha(p/f)==h
f=t('各折参数')
for v in f.itertuples():
 train=v.训练清单.split(',') if v.训练数 else []
 assert len(train)==v.训练数
 assert all(int(j[-4:])<=min(2021,v.训练截止) and j[:-4] not in str(v.排除省).split('、') for j in train)
assert f.query("任务=='省外'").排除省.nunique()==13
assert f.query("任务=='早期省外'").排除省.nunique()==30
k=t('全部方案投资存量')
ef=t('年度效率与名次')
a=pd.read_csv(p/'面板/省级面板_燃烧估计_2013_2023.csv')
merged=a.merge(k,on=keys,validate='1:1')
assert len(merged)==330 and np.allclose(merged.B存量,a.Capital,rtol=0,atol=1e-6)
cols=keys+['Population','Capital','energy_total','GDP_constant','Carbon']
for n in ['A','B','C']:
 z=a.copy()
 z.Capital=merged[n+'存量']
 z.eff=calc(z[cols],z.year.between(2014,2021).values).eff
 assert np.allclose(z[z.year>=2014].eff,ef[n],rtol=0,atol=1e-7)
 if n=='C':
    save(z,'C候选面板_非正式')
    save(z[z.year.between(2014,2021)][['year','province']+cols[2:]].sort_values(['year','province']),'C候选八期输入')
 assert z.drop(columns=['eff','Capital']).equals(a.drop(columns=['eff','Capital']))
assert (k.证据类别=='增速外推').sum()==131
assert np.allclose(k.query("证据类别!='增速外推'").C投资,k.query("证据类别!='增速外推'").B投资,atol=1e-6,rtol=0)
nat=pd.read_csv(p/'核查/投资与全国序列对照_不强制缩放.csv').set_index('year').全国GFCF_亿元
g=pd.read_csv(b.parent/'源表追核/180项增速复录.csv').set_index(keys).年鉴表10_7增速
for v,d in k.groupby('province'):
 dd=d.set_index('year')
 for y in range(2018,2024):
    if dd.at[y,'证据类别']!='增速外推':continue
    w=f[f.任务.eq('面板'+str(y))].本省固投权重.item()
    est=dd.at[y-1,'C投资']*(1+g.loc[v,y]/100)**w*(nat[y]/nat[y-1])**(1-w)
    assert abs(est-dd.at[y,'C投资'])<1e-6
known=k.query("year>=2018 and 证据类别 in ['年鉴原表','年鉴索引']").groupby('province').size()
s=t('分期均值排名').query("期间=='十年'").set_index('province')
c=k[k.year==2023].set_index('province')
s['2018起直接金额数']=known.reindex(s.index,fill_value=0)
s['2023存量C比B变动pct']=c.C相对B存量变动pct
s['年度最大移位']=ef.groupby('province').C比B上升名次.apply(lambda x:x.abs().max())
s['年度换位次数']=ef.groupby('province').C比B上升名次.apply(lambda x:x.ne(0).sum())
s['2023效率变化']=ef.query('year==2023').set_index('province').C比B效率变化
s=s[['2018起直接金额数','A','B','C','A名次','B名次','C名次','C比B效率变化','C比B上升名次','年度换位次数','年度最大移位','2023存量C比B变动pct','2023效率变化']]
assert (s['2018起直接金额数']==0).sum()==16 and (s.loc[s['2018起直接金额数']==0,'2023存量C比B变动pct']>0).all()
save(s.reset_index(),'30省核心对照')
u=k.merge(g.reset_index(),on=keys,validate='1:1')
u['分组']=np.select([u.证据类别.eq('增速外推'),u.province.eq('青海'),u.year.le(2021)],['待补','青海另列','留省训练'],default='时间留出')
v=u.groupby('分组').年鉴表10_7增速.agg(数量='size',平均='mean',最低='min',最高='max',负增长数=lambda s:(s<0).sum())
save(v.reset_index(),'增速样本分布')
print(v)
print('省外隔离、历史时点、131处投资、330行效率、正式文件指纹通过')
paths=[x for x in sorted(b.iterdir()) if x.is_file() and x.suffix in ['.csv','.py','.jpg','.png','.md'] and x.name!='文件指纹.csv']
save(pd.DataFrame([[x.name,sha(x)] for x in paths],columns=['文件','sha256']),'文件指纹')

