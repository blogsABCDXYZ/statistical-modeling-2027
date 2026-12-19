from pathlib import Path
import sys,hashlib
import numpy as np
import pandas as pd
from openpyxl import load_workbook
folder=Path(__file__).resolve().parent
base=folder.parents[1]
r=base/'重建2013_2023'
sys.path.insert(0,str(r))
from 标签复算 import calc
keys=['province','year']
def write(a,name):a.to_csv(folder/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.13g')
def verify():
    for path,h in pd.read_csv(r/'核查/文件指纹.csv').values:
        assert hashlib.sha256((r/path).read_bytes()).hexdigest()==h,path
    for path,size,h in pd.read_csv(folder.parent/'输入文件指纹.csv').values:
        assert hashlib.sha256((base/'data'/path).read_bytes()).hexdigest()==h,path
verify()
f=next((base/'data').rglob('各省资本存量数据*年*.xlsx'))
s=load_workbook(f,data_only=False).worksheets[0]
for i in range(30):
    assert s[f'I{i+136}'].value==f'=AVERAGE(C{i+136}:G{i+136})'
    assert s[f'B{i+171}'].value==f'=C{i+104}/(10.96%+I{i+136})'
    assert s[f'Y{i+204}'].value is None
a=pd.read_csv(r/'面板/省级面板_2013_2023.csv').sort_values(keys).reset_index(drop=True)
idx=a.set_index(keys).index
source=pd.read_excel(f,header=None)
def block(start):
    z=source.iloc[start-1:start+29,:25].set_index(0).astype(float)
    z.columns=range(2000,2024)
    return z.sort_index()
nom,px=block(3),block(37)
px[2000]=100
fix=pd.read_csv(folder.parent/'投资代理年鉴摘录.csv').set_index(keys)
assert np.allclose((nom.T.pct_change().T*100).loc[:,2018:].values,fix.固定资产投资增速百分数.unstack().sort_index().values)
px.update(fix.价格指数.unstack())
def flat(mat):return mat.stack().reindex(idx).to_numpy()
def stocks(start=2000,delta=.1096,flow=0,price=0,scale=1,window=5):
    cash=nom.copy();deflator=px.copy()
    for y in range(2018,2024):cash[y]=cash[y-1]*(nom[y]/nom[y-1]+flow)
    deflator.loc[:,2020:]+=price
    invest=cash/(deflator/100).cumprod(axis=1)
    growth=invest.T.pct_change().loc[start+1:start+window].mean()
    k=pd.DataFrame(index=nom.index)
    k[start]=scale*invest[start+1]/(delta+growth)
    for y in range(start+1,2024):k[y]=k[y-1]*(1-delta)+invest[y]
    assert (k>0).all().all()
    return flat(k)
ref=stocks()
assert np.allclose(ref,a.Capital,rtol=1e-12)
ind=a[keys].copy()
ind['Capital']=ref
ind['初值留存占比_pct']=100*(stocks(scale=2)/ref-1)
for start in [2018,2020]:
    z=(nom/(px/100).cumprod(axis=1)).copy()
    z.loc[:,:start-1]=0
    for y in range(start+1,2024):z[y]+=z[y-1]*.8904
    ind[f'{start}起投资留存占比_pct']=flat(z)/ref*100
write(ind,'资本来源占比')
print(ind.groupby('year').median(numeric_only=True).round(3))
scenarios={'2005重新初始化_价格仍为2000年':{'start':2005},'改用2001至2003平均增速':{'window':3},'初值提高50%':{'scale':1.5},'折旧率9.6%':{'delta':.096},'折旧率12%':{'delta':.12},'2018起年增速加2个百分点':{'flow':.02},'2018起年增速减2个百分点':{'flow':-.02},'2020起价格指数加2点':{'price':2},'2020起价格指数减2点':{'price':-2}}
tables=[];summary=[]
for label,kw in scenarios.items():
    z=a[keys].copy()
    z['情景']=label;z['基准存量']=ref;z['情景存量']=stocks(**kw)
    z['变动_pct']=100*(z.情景存量/ref-1)
    z['基准eff']=a.eff
    z['情景eff']=calc(a.assign(Capital=z.情景存量),a.year.between(2014,2021).values).eff
    z['eff绝对差']=(z.情景eff-z.基准eff).abs()
    assert z.notna().all().all()
    tables.append(z)
    for yr,t in [('全期',z),('建模',z[z.year.between(2014,2021)]),('验证',z[z.year>=2022]),*z.groupby('year')]:
        v=t.变动_pct;w=t.loc[v.abs().idxmax()]
        summary.append([label,yr,len(t),v.median(),v.abs().median(),v.min(),v.max(),w.province,w.year,t.eff绝对差.median(),t.eff绝对差.max()])
write(pd.concat(tables),'资本情景逐省年')
m=pd.DataFrame(summary,columns='情景 范围 行数 变动中位_pct 绝对变动中位_pct 最小变动_pct 最大变动_pct 最大偏离省 最大偏离年 eff绝对差中位 eff绝对差最大'.split())
write(m,'资本情景汇总')
print(m[m.范围.isin(['全期',2013,2023])].round(5).to_string(index=False))

