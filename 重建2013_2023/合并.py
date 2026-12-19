"""所有连接仅用省份和年份，参比期固定。缺清单则只生成缺口工作表。"""
from pathlib import Path
import pandas as pd,numpy as np,subprocess,sys,hashlib
root=Path(__file__).resolve().parent
d=root.parent/'data'; audit=root.parent/'数据审计'; out=root/'核查'; data=root/'面板'
keys=['province','year']
def read(path):
    frame=pd.read_csv(path).set_index(keys).sort_index()
    assert frame.index.is_unique
    return frame
def export(df,file):df.to_csv(file,encoding='utf-8-sig',float_format='%.15g')
def one(n):return next(d.rglob(n))
old=read(audit/'省年逐项复核.csv')
pr=old.index.get_level_values(0).unique()
ix=pd.MultiIndex.from_product([pr,range(2013,2024)],names=keys)
a=old[['Population','urb','rd','open','ind','GDP_constant','现价GDP','二产增加值','进出口亿元']].copy()
a.loc[old.ind超舍入误差,'ind']=old.loc[old.ind超舍入误差,'ind复算'].round(4)
extra=read(audit/'扩年可获字段试算_非完整面板.csv').rename(columns={'GDP2015价':'GDP_constant'})
z=pd.read_csv(root/'补充源/2013年鉴汇总.csv',index_col='province').rename(columns={'GDP_2013':'现价GDP','第二产业_2013':'二产增加值'})
z['进出口亿元']=z.贸易万美元_2013*6.1932/10000
z['open']=z.进出口亿元/z.现价GDP
z['ind']=z.二产增加值/z.现价GDP
z['GDP_constant']=extra.xs(2014,level=1).GDP_constant*100/z.GDP指数_2014
z['year']=2013
z=z.set_index('year',append=True)
a=pd.concat([a,extra[a.columns],z[a.columns]],verify_integrity=True).sort_index()
assert a.index.equals(ix) and np.isfinite(a).all().all()
assert (a.ind-a.二产增加值/a.现价GDP).abs().max()<.00005001 and (a.open-a.进出口亿元/a.现价GDP).abs().max()<.00005001
k=pd.read_excel(one('各省资本存量数据*年*.xlsx'),header=None)
def block(i):
    mat=k.iloc[i-1:i+29,:25].set_index(0).astype(float)
    mat.index.name='province';mat.columns=pd.Index(range(2000,2024),name='year')
    return mat
I,P=block(3),block(37)
P[2000]=100
fix=read(audit/'投资代理年鉴摘录.csv')
P.update(fix.价格指数.unstack())
real=I/(P/100).cumprod(axis=1)
K=real.copy()
K[2000]=real[2001]/(.1096+real.T.pct_change().loc[2001:2005].mean())
for y in range(2001,2024): K[y]=K[y-1]*.8904+real[y]
a['Capital']=K.stack()
assert np.allclose(a.loc[old.index,'Capital'],old.按年鉴价格递推) and np.allclose(a.loc[extra.index,'Capital'],extra.资本按年鉴价格估算)
export(pd.concat([I.stack(),P.stack(),real.stack(),K.stack()],axis=1,keys=['名义投资','价格指数','实际投资','Capital']),out/'资本重算.csv')
export(a,out/'控制变量与资本.csv')
light=pd.concat(read(out/f'VNL_{y}.csv') for y in range(2013,2024)).sort_index()
assert light.index.equals(ix) and light.groupby(level=0).像元数.nunique().max()==1
assert np.allclose(light.市界合计与省界之比,1) and np.allclose(light.lntl,np.log1p(light.ntl))
light['lntl_1']=light.lntl.groupby(level=0).shift()
eng='Shanghai Yunnan Nei_Mongol Beijing Jilin Sichuan Tianjin Ningxia_Hui Anhui Shandong Shanxi Guangdong Guangxi Xinjiang_Uygur Jiangsu Jiangxi Hebei Henan Zhejiang Hainan Hubei Hunan Gansu Fujian Guizhou Liaoning Chongqing Shaanxi Qinghai Heilongjiang'.split()
mapping=dict(zip([k.replace('_',' ') for k in eng],pr))
for y in range(2013,2023):
    x=pd.read_csv(one(f'夜间灯光_{y}.csv')).set_index('GID_2')
    assert x.index.is_unique
    if y==2013:count=x.light_count
    for p,g in x.groupby(x.NAME_1.map(mapping)):
        light.loc[(p,y),'旧均值']=np.average(g.light_mean,weights=count.loc[g.index])
assert np.allclose(light.loc[old.index,'旧均值'],old.按2013像元加权)
for name in ['ntl','旧均值','逐像元扣背景敏感性']:
    light[name+'同比']=light[name].groupby(level=0).pct_change(fill_method=None)
export(light,out/'灯光新旧与敏感性.csv')
comp=light.groupby(level=1)[['ntl同比','旧均值同比','逐像元扣背景敏感性同比']].median()
for col in ['ntl同比','旧均值同比']:
    comp[col+'下降省数']=light[col].dropna().lt(0).groupby(level=1).sum()
export(comp,out/'灯光断点.csv')
print(comp.round(4))
for pat in ['01','地理']:
    m=pd.read_csv(one('省际'+pat+'*.csv'),index_col=0).loc[pr,pr]
    if pat=='01':
        m.loc['北京','内蒙古']=m.loc['内蒙古','北京']=0
        export(m,data/'省际邻接_含粤琼.csv')
        m.loc['广东','海南']=m.loc['海南','广东']=0
        export(m,data/'省际邻接_仅陆界.csv')
    else:geo=m
means=a[a.index.get_level_values(1).isin(range(2014,2022))].GDP_constant.groupby(level=0).mean().loc[pr].values
dist=abs(means[:,None]-means)
assert np.count_nonzero(dist)==870
eco=pd.DataFrame(np.divide(1.,dist,where=dist>0,out=np.zeros_like(dist)),index=pr,columns=pr)
for name,m in [('地理',geo),('经济_2014_2021',eco),('经济地理_2014_2021',(geo+eco)/2)]:
    assert np.allclose(m,m.T) and not np.diag(m).any()
    export(m,data/f'省际{name}.csv')
a=a.join(read(out/'能源.csv')[['energy_total','es']]).join(read(out/'排放.csv')[['Carbon']]).join(light[['ntl','lntl','lntl_1','HHI']])
a['用途']=np.select([ix.get_level_values(1)==2013,ix.get_level_values(1)<=2021],['滞后基期','建模'],default='验证')
first='Population Capital energy_total GDP_constant Carbon'.split()
second='ind urb rd open es eff lntl lntl_1'.split()
if a[first+['es']].isna().any().any():
    export(a,out/'缺口工作表.csv')
    print(a.groupby(level=1)[first+['es']].count())
    sys.exit('清单待补，未生成最终面板')
assert np.isfinite(a[first]).all().all() and (a[first]>0).all().all()
export(a[first].reorder_levels([1,0]).sort_index(),data/'第一阶段_基础.csv')
subprocess.run([sys.executable,str(root/'标签复算.py')],check=True)
a=a.join(read(out/'固定参比标签.csv')[['eff']])
a=a[first+second+['ntl','HHI','用途']]
assert a.isna().sum().sum()==30 and a.loc[a.用途=='滞后基期','lntl_1'].isna().all()
assert np.isfinite(a.drop(columns='用途').dropna()).all().all()
assert ((a[['es','HHI','ind','urb','rd']]>0)&(a[['es','HHI','ind','urb','rd']]<=1.00000001)).all().all()
export(a,data/'省级面板_2013_2023.csv')
export(a[second],data/'第二阶段_基础.csv')
export(a.loc[a.用途!='滞后基期',second],data/'第二阶段_滞后一期.csv')
for role,n in [('建模',240),('验证',60)]:
    sub=a[a.用途==role]
    assert len(sub)==n and not sub.isna().any().any()
    export(sub,data/f'{role}.csv')
changes=[]
for col in first+second:
    pair=pd.concat([old[col],a.loc[old.index,col]],axis=1,keys=['原值','修复值'])
    pair['字段']=col;pair['差']=pair.修复值-pair.原值
    changes.append(pair)
export(pd.concat(changes),out/'原240行新旧对照.csv')
print('核验完成',a.groupby('用途').size().to_dict())
