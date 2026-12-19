"""只读正式表，检验相同历史基数下2018年起统一外推的代价。"""
from pathlib import Path
import sys,pandas as pd,numpy as np,hashlib
b=Path(__file__).resolve().parent
bj=b.parent/'北京核查'
sys.path.insert(0,str(bj))
from 独立复算 import calc
p=b.parents[1]/'同口径2013_2023'
for path,h in pd.read_csv(p/'核查/文件指纹.csv').values:
 assert hashlib.sha256((p/path).read_bytes()).hexdigest()==h
keys=['province','year']
def save(d,name):
 d.to_csv(b/(name+'.csv'),index=False,float_format='%.13g',encoding='utf-8-sig')
def read(f):
 return pd.read_csv(f).set_index(keys).sort_index()
k=read(p/'核查/资本递推.csv')
a=read(p/'面板/省级面板_燃烧估计_2013_2023.csv')
old=read(bj/'修复前基准.csv')
assert a.drop(columns=['Capital','eff']).equals(old.drop(columns=['Capital','eff']))
g=1+read(b.parent/'源表追核/180项增速复录.csv').年鉴表10_7增速.unstack()/100
i=k.名义投资.unstack();price=(k.投资价格.unstack()/100).cumprod(axis=1)
def extend(start):
 z=i.copy()
 for y in range(start+1,2024):z[y]=z[y-1]*g[y]
 return z
def capital(z):
 real=z/price
 s=real.copy()
 s[2000]=real[2001]/(.1096+real.T.pct_change().loc[2001:2005].mean())
 for y in range(2001,2024):s[y]=.8904*s[y-1]+real[y]
 return s.stack()
u=extend(2017)
ku=capital(u)
assert np.allclose(capital(i),k.Capital,atol=1e-7,rtol=0)
assert np.allclose(ku.loc[k.index.get_level_values(1)<=2017],k.Capital.loc[k.index.get_level_values(1)<=2017],atol=1e-7,rtol=0)
direct=k.证据类别.isin(['年鉴原表','年鉴索引']).unstack()
ok=direct.loc[:,2018:].sum(axis=1)
assert ok.sum()==48 and (ok>0).sum()==14
# 留出每省可比序列的末年；另固定起点滚动留出，避免拿同年金额考核自己。
obs=k[direct.stack()&(k.index.get_level_values(1)>2017)][['名义投资','Capital','投资来源']].copy()
obs['统一外推投资']=u.stack();obs['统一外推存量']=ku
obs['投资偏差_pct']=100*(obs.统一外推投资/obs.名义投资-1)
obs['条件存量偏差_pct']=100*(obs.统一外推存量/obs.Capital-1)
obs['2017有可比基数']=obs.index.get_level_values(0)!='青海'
save(obs.reset_index(),'48项金额对照')
w=obs[obs['2017有可比基数']].reset_index()
assert len(w)==47 and w.province.nunique()==13
assert all(d.year.to_list()==list(range(2018,d.year.max()+1)) for v,d in w.groupby('province'))
def m(x):return (len(x),x.province.nunique(),*np.round([x.投资偏差_pct.abs().mean(),x.投资偏差_pct.abs().median(),x.条件存量偏差_pct.abs().mean()],4))
print('同版',m(w),'去北京',m(w[w.province!='北京']),'验证',m(w[w.year>=2022]))
print(w.groupby('province').投资偏差_pct.agg(['min','max','last']).round(2))
rows=[]
for v,d in w.groupby('province'):
 for end in d.year:
    for start in range(2018,end):
        assert direct.loc[v,start:end].all()
        alt=extend(start)
        ih=alt.at[v,end];kh=capital(alt).loc[v,end]
        j=d[d.year==end].iloc[0]
        rows.append([v,start,end,end-start,end==d.year.max(),j.名义投资,j.统一外推投资,ih,j.投资偏差_pct,100*(ih/j.名义投资-1),j.条件存量偏差_pct,100*(kh/j.Capital-1)])
z=pd.DataFrame(rows,columns='province 末次已知 留出年 外推年数 省内末年 参照投资 统一外推 续接外推 统一投资误差_pct 续接投资误差_pct 统一存量误差_pct 续接存量误差_pct'.split())
save(z,'滚动遮盖')
ds=[]
for label,f in [('各省仅留末年',z[z.省内末年&(z.外推年数==1)]),('各省仅留末年去北京',z[z.省内末年&(z.外推年数==1)&(z.province!='北京')]),('2022至2023滚动一年',z[(z.留出年>=2022)&(z.外推年数==1)]),*[(f'滚动{h}年',z[z.外推年数==h]) for h in range(1,6)]]:
 t=f.iloc[:,-4:].abs()
 ds.append([label,len(f),f.province.nunique(),*t.mean(),(t.iloc[:,1]<t.iloc[:,0]).sum(),(t.iloc[:,3]<t.iloc[:,2]).sum()])
t=pd.DataFrame(ds,columns='窗口 省年 省数 统一投资MAPE 续接投资MAPE 统一存量MAPE 续接存量MAPE 续接投资较优数 续接存量较优数'.split())
save(t,'回测汇总')
print(t.round(3).to_string(index=False))
print(z[z.省内末年&(z.外推年数==1)].iloc[:,[0,2,8,9,10,11]].round(2).to_string(index=False))
# 仅改变2018年起的金额路径，另加完全回到旧版作对照。
fields=['Population','Capital','energy_total','GDP_constant','Carbon']
eff=a[['Capital','eff']].rename(columns={'eff':'现行','Capital':'现行存量'})
for name,stock in [('统一外推',ku),('历史也用旧版',old.Capital),('现行复算',a.Capital)]:
 data=a[fields].copy()
 data.Capital=stock.reindex(a.index)
 v=calc(data.reset_index(),True)
 assert np.isfinite(v).all()
 if name=='现行复算':assert np.allclose(a.eff,v,rtol=0,atol=1e-7)
 elif name=='历史也用旧版':assert np.allclose(old.eff,v,rtol=0,atol=1e-7)
 eff[name]=v
eff['统一外推存量']=ku
eff['现行证据']=k.证据类别
eff=eff.reset_index().query('year>=2014').copy()
eff['已获得后期额']=eff.province.map(ok).gt(0)
assert np.allclose(eff.loc[~eff.已获得后期额,'现行存量'],eff.loc[~eff.已获得后期额,'统一外推存量'],atol=1e-7,rtol=0)
def rank(t):return t.round(8).rank(ascending=False,method='min')
s=[];avg=[]
for n in ['现行','统一外推','历史也用旧版']:
 eff[n+'名次']=eff.groupby('year')[n].transform(rank)
 if n=='现行':continue
 for tag,sub in [('十年',eff),('2014—2017',eff[eff.year<=2017]),('2018—2021',eff[eff.year.between(2018,2021)]),('2022—2023',eff[eff.year>=2022]),('有后期额',eff[eff.已获得后期额]),('无后期额',eff[~eff.已获得后期额]),('2018后无后期额',eff[~eff.已获得后期额 & (eff.year>=2018)]),('2018后有后期额',eff[eff.已获得后期额 & (eff.year>=2018)]),('仅2023年',eff[eff.year==2023])]:
    gap=sub[n]-sub.现行
    dr=sub.现行名次-sub[n+'名次']
    s.append([n,tag,len(sub),sub.现行.mean(),sub[n].mean(),gap.mean(),gap.abs().mean(),gap.abs().max(),(gap.abs()>1e-7).sum(),dr.ne(0).sum(),dr.abs().max(),((sub[n]>=1-1e-8)!=(sub.现行>=1-1e-8)).sum()])
 for tag,sub in [('十年',eff),('2018—2023',eff[eff.year>=2018]),('验证',eff[eff.year>=2022])]:
    m=sub.groupby('province')[['现行',n]].mean().rename(columns={n:'对照'})
    m['现行排名']=rank(m.现行);m['对照排名']=rank(m.对照)
    m['改用对照名次上升']=m.现行排名-m.对照排名;m['改用对照效率变化']=m.对照-m.现行
    m['方案']=n;m['年份']=tag;avg.append(m.sort_values('现行排名').reset_index())
    print(n,tag,round(m.现行排名.corr(m.对照排名,method='spearman'),4),m.改用对照名次上升.ne(0).sum(),m.改用对照名次上升.abs().max())
    if tag=='十年' and n=='统一外推':print(m[m.改用对照名次上升.ne(0)].round(4).to_string())
result=pd.DataFrame(s,columns='对照 范围 省年 现行均值 对照均值 对照减现行 平均绝对差 最大绝对差 得分变化 当年排名变化 最大移位 跨越1'.split())
print(result.iloc[:10].round(5).to_string(index=False))
save(result,'效率影响')
save(eff.drop(columns='现行复算'),'年度效率排名')
save(pd.concat(avg),'期间均值排名')
print(eff.loc[(eff.统一外推-eff.现行).abs().idxmax()].to_string())
# 对同一年的可比省份两两配对。每次各遮住一方，两种方向都计算，防止只保留有利的方向。
from itertools import permutations
rows=[]
for year,d in w.groupby('year'):
 prev=extend(year-1);kp=capital(prev)
 for x,y in permutations(d.province,2):
    m=(x,year);n=(y,year)
    row=[year,x,y]
    for ref,uni,one in [(i.stack(),u.stack(),prev.stack()),(k.Capital,ku,kp)]:
        ex=np.log(uni[m]/ref[m]);ey=np.log(uni[n]/ref[n]);short=np.log(one[m]/ref[m])
        row.extend([100*abs(ex-ey),100*abs(ex),100*abs(short)])
    rows.append(row)
pairs=pd.DataFrame(rows,columns='year 遮住省 保留省 投资双外推 投资混用长推 投资混用短推 存量双外推 存量混用长推 存量混用短推'.split())
save(pairs,'省际比值逐对')
ad=[]
for label,ff in [('全期',pairs),('去北京',pairs[(pairs.遮住省!='北京')&(pairs.保留省!='北京')]),*list(pairs.groupby('year'))]:
 ad.append([label,len(ff)//2,*ff.iloc[:,3:].mean(),*ff.iloc[:,3:].groupby(ff.year).mean().mean().iloc[-3:]])
dt=pd.DataFrame(ad,columns=['样本','无向省对年',*pairs.columns[3:],'年份等权存量双外推','年份等权存量混用长推','年份等权存量混用短推'])
print(dt.round(3).to_string(index=False))
save(dt,'省际比值汇总')
print(result.iloc[0]);print(avg[0].改用对照名次上升.ne(0).sum(),avg[0].现行排名.corr(avg[0].对照排名,method='spearman'))
