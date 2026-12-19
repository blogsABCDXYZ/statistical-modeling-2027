from pathlib import Path
import sys,pandas as pd,numpy as np
b=Path(__file__).resolve().parent;r=b.parents[1];sys.path.insert(0,str(b.parent/'北京核查'))
from 独立复算 import calc,keys,linprog,score
p=r/('省级资本暂存' if '--stage' in sys.argv else '同口径2013_2023')
def save(t,n):t.to_csv(b/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.14g')
before=pd.read_csv(b/'本轮基准.csv')
after=pd.read_csv(p/'面板/省级面板_燃烧估计_2013_2023.csv')
assert after[keys].equals(before[keys]) and before.drop(columns=['eff','Capital']).equals(after.drop(columns=['eff','Capital']))
fields=['Population','Capital','energy_total','GDP_constant','Carbon']
base=after[['year','province']+fields].copy()
orig=before[base.columns].copy()
base[base.year.between(2014,2021)].sort_values(['year','province']).to_csv(b/'DEARun地方修订八期.csv',index=False,encoding='utf-8-sig')
k=pd.read_csv(p/'核查/资本递推.csv')
z=pd.read_csv(b/'本轮基准资本.csv')
k['本轮前投资']=z.名义投资
k['投资变动百分数']=100*(k.名义投资/k.本轮前投资-1)
save(k,'逐年投入变化')
print(k.query("year==2023 & abs(本轮存量变动_pct)>1e-7").sort_values('本轮存量变动_pct')[['province','本轮存量变动_pct','证据类别']].round(3))
def rank(t):return t.round(8).rank(method='min',ascending=False)
def rankyr(t):return t.groupby(base.year).transform(rank)
def hybrid(old,new,vrs):
    X=old[fields].to_numpy(float)
    Y=new[fields].to_numpy(float)
    ref=old.year.between(2014,2021).values
    return np.array([score(X[ref&(np.arange(len(X))!=i)]/x,vrs) for i,x in enumerate(Y)])

def weights(f,eff,rule):
 vals=[]
 for i in np.flatnonzero((eff<1-1e-8)&(f.year.values>=2014)):
    h=f[f.year.between(2014,2021)&(f.index!=i)]
    z=h[fields].values.T/f.loc[i,fields].values.astype(float)[:,None]
    ub=np.c_[z,-np.ones(len(z))]*np.array([1,1,1,-1,1])[:,None]
    eq=np.r_[.5*(z[3]-z[4]),1][None,:]
    if rule=='VRS':eq=np.vstack([eq,np.r_[np.ones(len(h)),-1]])
    sol=linprog(np.r_[z[:3].mean(axis=0),0.],A_ub=ub,b_ub=np.zeros(5),A_eq=eq,b_eq=([1,0] if rule=="VRS" else [1]),method='highs')
    assert sol.success and abs(sol.fun-eff[i])<1e-7
    l=sol.x[:-1]/sol.x[-1]
    for j in np.flatnonzero(l>1e-8):
        vals.append([f.province[i],f.year[i],eff[i],h.iloc[j].province,h.iloc[j].year,l[j],l[j]/sum(l),l[j]*h.iloc[j].GDP_constant/(l@h.GDP_constant)])
 return pd.DataFrame(vals,columns='province year 效率 参照省 参照年 权重 权重占比 参照产出份额'.split())
stats=[];peers=[];detail=[];ten=[];diag=[]
alt={}
for name,vs in [('青海沿用旧值',['青海']),('宁夏沿用旧值',['宁夏']),('两省沿用旧值',['青海','宁夏'])]:
    u=base.copy();m=u.province.isin(vs);u.loc[m,'Capital']=orig.loc[m,'Capital'];alt[name]=u
cf=k.pivot(index='province',columns='year',values='名义投资')
px=k.pivot(index='province',columns='year',values='投资价格')
grow=pd.read_csv(b.parent/'源表追核/180项增速复录.csv').pivot(index='province',columns='year',values='年鉴表10_7增速')/100+1
nat=pd.read_csv(p/'核查/投资与全国序列对照_不强制缩放.csv').set_index('year').全国GFCF_亿元.pct_change()+1
for name in ['青海2019起仅增速外推','尾年全国与本省增速几何均值','仅替换2018起金额','跨版按2017比例回溯']:
    sim=cf.copy()
    if name.startswith('仅替换'):sim.loc[:,:2017]=z.pivot(index='province',columns='year',values='名义投资').loc[:,:2017]
    if name.startswith('跨版'):
        for v in k.query('跨版接续 and year==2017').province:
            sim.loc[v,:2016]*=cf.loc[v,2017]/z[(z.province==v)&(z.year==2017)].名义投资.item()
    for y in range(2018,2024):
        if name.startswith('青海') and y>=2019:sim.loc['青海',y]=sim.loc['青海',y-1]*grow.loc['青海',y]
        if name.startswith('尾年'):
            vs=k.query("year==@y and 证据类别=='增速外推'").province
            sim.loc[vs,y]=sim.loc[vs,y-1]*np.sqrt(nat[y]*grow.loc[vs,y])
    real=sim/(px/100).cumprod(axis=1)
    stock=real.copy()
    stock[2000]=real[2001]/(.1096+real.T.pct_change().loc[2001:2005].mean())
    for y in range(2001,2024):stock[y]=stock[y-1]*.8904+real[y]
    u=base.copy();u.Capital=stock.stack().reindex(pd.MultiIndex.from_frame(base[keys])).values;alt[name]=u
for rule in ['VRS','CRS']:
 vrs=rule=='VRS'
 rec=base[keys].copy();rec['规模']=rule
 rec['原资本']=orig.Capital;rec['新资本']=base.Capital
 rec['存量变动百分数']=100*(base.Capital/orig.Capital-1)
 for tag,df,ref in [('原',orig,before),('新',base,after)]:
    eff=calc(df,vrs)
    assert np.isfinite(eff).all()
    if vrs:assert np.allclose(eff,ref.eff,atol=1e-7,rtol=0)
    rec[tag]=eff;rec[tag+'名次']=rankyr(rec[tag])
    w=weights(df,eff,rule)
    save(w,rule+tag+'参照明细')
    counts=w.groupby(keys).参照产出份额.sum()
    assert np.allclose(counts,1,atol=1e-7,rtol=0)
    for v,g in w.groupby('参照省'):
        peers.append([rule,tag,v,len(counts),len(g.drop_duplicates(keys)),g.参照产出份额.sum(),100*g.参照产出份额.sum()/len(counts)])
 rec['变动']=rec.新-rec.原
 rec['名次上升']=rec.原名次-rec.新名次
 rec['自身影响']=hybrid(orig,base,vrs)-rec.原
 rec['前沿影响']=rec.变动-rec.自身影响
 assert rec.loc[rec.存量变动百分数.abs()<1e-7,'自身影响'].abs().max()<1e-7
 detail.append(rec)
 t=rec[rec.year>=2014]
 for tag,sub in [('十年',t),('建模',t[t.year<=2021]),('验证',t[t.year>=2022]),*list(t.groupby('year'))]:
    a=sub.loc[sub.变动.abs().idxmax()]
    stats.append([rule,tag,len(sub),sub.原.mean(),sub.新.mean(),sub.变动.mean(),sub.变动.abs().mean(),np.sqrt((sub.变动**2).mean()),sub.变动.abs().gt(1e-7).sum(),sub.名次上升.ne(0).sum(),sub.名次上升.abs().max(),sub.原名次.corr(sub.新名次,method='spearman'),a.province,a.year,a.变动,sub.自身影响.abs().mean(),sub.前沿影响.abs().mean(),((sub.原>=1-1e-8)!=(sub.新>=1-1e-8)).sum()])
 a=t.groupby('province')[['原','新','变动','自身影响','前沿影响']].mean()
 a['原名次']=rank(a.原);a['新名次']=rank(a.新);a['名次上升']=a.原名次-a.新名次
 a['规模']=rule;a['2023存量变动百分数']=t[t.year==2023].set_index('province').存量变动百分数
 ten.append(a.sort_values('新名次').reset_index())
 print(rule,a.原名次.corr(a.新名次,method='spearman'),a.名次上升.ne(0).sum(),a.名次上升.abs().max())
 if vrs:
    for name,df in alt.items():
        e=pd.Series(calc(df,True));m=df.year>=2014
        gap=(e-rec.新)[m];shift=(rankyr(e)-rec.新名次)[m]
        by=rank(e[m].groupby(df.province).mean())-a.新名次
        diag.append([name,e[m].mean(),gap.abs().mean(),gap.abs().max(),shift.ne(0).sum(),shift.abs().max(),by.ne(0).sum(),by.abs().max()])
        rec[name]=e
save(pd.concat(detail),'逐省效率与排名')
save(pd.concat(ten),'十年均值与排名')
save(pd.DataFrame(peers,columns='规模 版本 参照省 低效省年数 涉及省年 参照产出份额合计 参照产出平均占比_pct'.split()),'参照贡献')
save(pd.DataFrame(diag,columns='情景 均值 相对新版平均绝对差 最大绝对差 省年变名次 最大移位 十年变名次 十年最大移位'.split()),'敏感性')
s=pd.DataFrame(stats,columns='规模 时期 省年 原均值 新均值 平均变化 平均绝对变动 均方根变动 效率改变 省年变名次 最大移位 秩相关 极值省 极值年 极值变化 自身平均绝对影响 前沿平均绝对影响 跨越1'.split())
save(s,'比较汇总')
print(s.head(3).round(6).to_string(index=False))
