"""固定几何等权和B、C的复核。不写回现行面板。"""
from pathlib import Path
import pandas as pd,numpy as np,sys,hashlib
b=Path(__file__).resolve().parent;r=b.parents[1];p=r/'数据审计/D正式切换/B基准';q=b.parent/'方案C验证'
sys.path[:0]=[str(r/'重建2013_2023'),str(b.parent/'北京核查')]
from 标签复算 import calc as calc1
from 独立复算 import calc as calc2
def t(n):return pd.read_csv(q/(n+'.csv'))
def save(x,n):x.to_csv(b/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.15g')
def check():
 for d,name in [(p,'核查/文件指纹.csv'),(q,'文件指纹.csv')]:
    for f,h in pd.read_csv(d/name).values:
        assert hashlib.sha256((d/f).read_bytes()).hexdigest()==h,f
check()
keys=['province','year'];fs=['Population','Capital','energy_total','GDP_constant','Carbon']
a=pd.read_csv(p/'面板/省级面板_燃烧估计_2013_2023.csv')
k=pd.read_csv(p/'核查/资本递推.csv').set_index(keys).sort_index()
amt=k.名义投资.unstack();price=(k.投资价格.unstack()/100).cumprod(axis=1)
fai=1+pd.read_csv(b.parent/'源表追核/180项增速复录.csv').pivot(index='province',columns='year',values='年鉴表10_7增速')/100
national=pd.read_csv(p/'核查/投资与全国序列对照_不强制缩放.csv').set_index('year').全国GFCF_亿元
ng=national/national.shift(1)
pars=t('各折参数');mask=k.证据类别.eq('增速外推').unstack()
assert mask.sum().sum()==131
def w(y):return pars.loc[pars.任务.eq('面板'+str(y)),'本省固投权重'].item()
names=['B','C','等权']
raw=t('全部方案投资存量').set_index(keys).sort_index()
def rank(x):return x.round(8).rank(method='min',ascending=False)
scores=a[keys].copy()
cap=k[['证据类别']].copy()
for n in names:
    z=amt.copy()
    for y in range(2018,2024):
        weight={'B':1,'C':w(y),'等权':.5}[n]
        ix=mask[y]
        z.loc[ix,y]=z.loc[ix,y-1]*(fai.loc[ix,y]**weight)*(ng[y]**(1-weight))
        if n=='等权':assert np.allclose(z.loc[ix,y]/z.loc[ix,y-1],np.sqrt(fai.loc[ix,y]*ng[y]),atol=1e-10,rtol=0)
    assert np.allclose(z.values[~mask.values],amt.values[~mask.values])
    real=z/price
    stock=real.copy()
    stock[2000]=real[2001]/(.1096+(real.T.pct_change().loc[2001:2005]).mean())
    for y in range(2001,2024):stock[y]=.8904*stock[y-1]+real[y]
    cap[n+'投资']=z.stack();cap[n+'存量']=stock.stack()
    for typ in ['投资','存量']:assert np.allclose(cap[n+typ],raw[n+typ],rtol=0,atol=1e-6)
    v=a.copy();v.Capital=stock.stack().reindex(pd.MultiIndex.from_frame(v[keys])).values
    f=v[['year','province']+fs]
    eff=calc1(f,f.year.between(2014,2021).to_numpy()).eff
    other=calc2(f,True)
    assert np.isfinite(eff).all() and np.allclose(eff,other,rtol=0,atol=1e-7)
    if n=='B':assert np.allclose(eff,a.eff,rtol=0,atol=1e-7)
    v.eff=eff
    scores[n+'效率']=v.eff
    scores[n+'排名']=v.groupby('year').eff.transform(rank)
    if n=='等权':
        assert v.drop(columns=['Capital','eff']).equals(a.drop(columns=['Capital','eff']))
        save(v,'固定等权候选面板_非正式')
        save(f[f.year.between(2014,2021)].sort_values(['year','province']),'固定等权八期输入')
scores=scores[scores.year>=2014].copy()
assert np.allclose(scores['等权效率'],t('年度效率与名次')['等权'],rtol=0,atol=1e-7)
for n in ['B','C']:
    cap['等权比'+n+'存量变化pct']=100*(cap.等权存量/cap[n+'存量']-1)
    scores['等权比'+n+'分差']=scores.等权效率-scores[n+'效率']
    scores['等权比'+n+'上升名次']=scores[n+'排名']-scores.等权排名
save(cap.reset_index(),'逐年资本对照')
save(scores.merge(cap.reset_index(),on=keys,validate='1:1'),'逐省年效率与排名')
av=[];ss=[];cs=[]
for label,x in [('十年',scores),('建模期',scores[scores.year<=2021]),('验证期',scores[scores.year>=2022]),*list(scores.groupby('year'))]:
    z=x.groupby('province')[[n+'效率' for n in names]].mean()
    for n in names:z[n+'排名']=rank(z[n+'效率'])
    z['时期']=label
    for base in ['B','C']:
        change=(x.等权效率-x[base+'效率'])
        shift=x[base+'排名']-x.等权排名
        z['等权比'+base+'上升名次']=u=z[base+'排名']-z.等权排名
        z['等权比'+base+'分差']=z.等权效率-z[base+'效率']
        ss.append([label,base,len(x),*[x[n+'效率'].mean() for n in names],change.abs().mean(),change.abs().max(),(change.abs()>1e-7).sum(),shift.ne(0).sum(),shift.abs().max(),((x.等权效率>=1-1e-8)!=(x[base+'效率']>=1-1e-8)).sum(),u.ne(0).sum(),u.abs().max(),z[base+'排名'].corr(z.等权排名,method='spearman')])
    if label in ['十年','建模期','验证期']:av.append(z.sort_values('等权排名').reset_index())
for yr,g in cap.reset_index().query('year>=2018').groupby('year'):
    for ref in ['B','C']:
        d=g['等权比'+ref+'存量变化pct']
        cs.append([yr,ref,*[g[n+'存量'].mean() for n in names],d.mean(),d.abs().mean(),d.median(),g.loc[d.idxmin(),'province'],d.min(),g.loc[d.idxmax(),'province'],d.max(),(d>1e-7).sum(),(d< -1e-7).sum()])
s=pd.DataFrame(ss,columns='时期 等权比较基准 数量 B均值 C均值 等权均值 分数平均绝对差 分数最大绝对差 得分变动数 年度排名变化数 年度最大移动 跨过1 均值排名变化数 均值排名最大移动 排名相关'.split())
z=pd.DataFrame(cs,columns='year 等权比较基准 B平均存量 C平均存量 等权平均存量 平均变化pct 平均绝对变化pct 中位变化pct 最低省 最低变化pct 最高省 最高变化pct 增加数 下降数'.split())
save(s,'效率排名汇总');save(z,'资本存量汇总');save(pd.concat(av),'分期均值及名次')
core=av[0].merge(cap.xs(2023,level=1).drop(columns=[n+'投资' for n in names]).add_prefix('2023年'),left_on='province',right_index=True)
core['2018以来外推年数']=core.province.map(mask.sum(axis=1))
save(core,'三十省核心对照')
print(s.head(6).round(5).to_string(index=False))
print(z.tail(2).round(4).to_string(index=False))
print(scores.loc[scores.等权比B分差.abs().nlargest(4).index].round(5).to_string(index=False))
print(core[core['2018以来外推年数']==6].iloc[:,-3:-1].describe().round(4))
sm=t('误差汇总')
sm=sm[sm.方案.isin(names)]
save(sm,'原窗口检验')
# 成对按省比较误差，使用固定折外预测进行重抽样
v=t('遮盖逐项');v=v[v.方案.isin(names)]
rng=np.random.default_rng(20261218);res=[]
for window,sub in v.groupby('窗口'):
    for feat in ['投资偏差pct','存量偏差pct']:
        xx=sub.pivot(index=keys,columns='方案',values=feat).abs().groupby('province').mean()
        for ref in ['B','C']:
            dif=(xx.等权-xx[ref]).to_numpy()
            lo,hi=np.quantile(rng.choice(dif,(10000,len(dif)),replace=True).mean(axis=1),[.025,.975])
            res.append([window,feat,ref,len(xx),sum(dif<0),dif.mean(),lo,hi])
pair=pd.DataFrame(res,columns='窗口 指标 比较基准 省数 等权较优省数 省等权误差差值 下分位 上分位'.split())
save(pair,'省内配对')
print(pair.query("窗口 in ['时间留出','留一省训练期']").round(4).to_string(index=False))
check()
