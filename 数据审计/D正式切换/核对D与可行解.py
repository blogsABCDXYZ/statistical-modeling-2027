"""只读取面板及旧版结果。按每个模型自己的参照集计算可行性，绝不将失败状态补成 1。"""
from pathlib import Path
import numpy as np,pandas as pd,sys
from scipy.optimize import linprog
d=Path(__file__).resolve().parent
root=d.parents[1]
sys.path[:0]=[str(root/'重建2013_2023'),str(d.parent/'北京核查')]
from 标签复算 import score,fields
from 独立复算 import calc
keys=['province','year']
def save(z,f):
    z.to_csv(d/(f+'.csv'),index=False,encoding='utf-8-sig',float_format='%.14g')
def readpanel(home):
    return pd.read_csv(home/'面板/省级面板_燃烧估计_2013_2023.csv').sort_values(keys).reset_index(drop=True)
a=readpanel(root/'同口径2013_2023')
b=readpanel(d/'B基准')
candidate=pd.read_csv(d.parent/'等权复核/固定等权候选面板_非正式.csv').sort_values(keys).reset_index(drop=True)
pd.testing.assert_frame_equal(a,candidate,atol=1e-7,rtol=0)
assert a.drop(columns=['Capital','eff']).equals(b.drop(columns=['Capital','eff']))
old=pd.read_csv(root/'data/最终数据/第一阶段_基础.csv')
audit=pd.read_csv(d.parent/'省年逐项复核.csv')
test=old.merge(audit[keys+['B4原煤','W4直接排放']],on=keys,validate='1:1')
assert len(test)==240 and np.allclose(test.Carbon,test.B4原煤,rtol=1e-7,atol=1e-7)
only=test[old.columns].copy()
only['Carbon']=test.W4直接排放
only2=old.drop(columns='Carbon').merge(a[keys+['Carbon']],on=keys,validate='1:1')
assert len(only2)==240
end=pd.read_csv(d.parent/'投入敏感性/旧软件对照_VRS_同期.csv')
missing=end[end.复算.isna()]
assert len(missing)==11 and missing.软件.eq(1).all()
def margin(ref,x):
    # 在不受上限约束的非负投入松弛下，只需判断总产出相对松弛之和能否严格小于2。
    n=len(ref)
    y=ref[:,3]/x[3];c=ref[:,4]/x[4]
    lp=linprog(np.r_[np.zeros(n),1,1],A_ub=np.array([np.r_[-y,-1,0],np.r_[c,0,-1]]),
        b_ub=[-1,1],A_eq=[np.r_[np.ones(n),0,0]],b_eq=[1],method='highs')
    assert lp.success
    return lp.fun,1-lp.fun/2
rows=[]
for label,data,same in [('旧同期',old,True),('旧同期仅改W4',only,True),('旧同期仅改统一燃烧排放',only2,True),('D固定',a,False),('D同期试算',a,True)]:
    X=data[fields].values
    for j,(v,y) in enumerate(data[keys].values):
        keep=data.year.eq(y).values if same else data.year.between(2014,2021).values
        keep=keep.copy();keep[j]=False
        ref=X[keep]
        val,status=score(ref,X[j])
        outputslack,denom=margin(ref,X[j]) if v=='北京' or not np.isfinite(val) else (None,None)
        if denom is not None:assert (denom>0)==np.isfinite(val)
        if label=='D固定':assert abs(val-data.eff.iloc[j])<1e-7
        rows.append([label,v,y,len(ref),val,status,outputslack,denom])
z=pd.DataFrame(rows,columns=['设定',*keys,'参照数','效率','求解状态','最小相对产出松弛之和','最大可用分母'])
m=z[z.效率.isna()]
oldm=m[m.设定.eq('旧同期')].merge(missing.groupby(keys).agg(端点数=('软件','size'),软件值=('软件','first')).reset_index(),on=keys,validate='1:1')
assert len(oldm)==6 and oldm.端点数.sum()==11
assert len(m[m.设定.eq('旧同期')])==6
save(z,'参照集可行性')
save(oldm,'北京旧版六项')
print(oldm.drop(columns='求解状态').to_string(index=False))
print(z.groupby('设定').效率.agg(['size','count','min','max']))
print(m[m.设定.ne('旧同期')][keys].to_string(index=False))
assert z[z.设定.eq('D固定')].效率.notna().all()
v=a[keys].copy()
v['B资本']=b.Capital;v['D资本']=a.Capital
v['D比B资本变化pct']=100*(a.Capital/b.Capital-1)
v['B效率']=b.eff;v['D效率']=a.eff
v['分差']=a.eff-b.eff
v['D的CRS对照']=calc(a[keys+fields],False)
assert v.D的CRS对照.notna().all()
v=v[v.year.ge(2014)].copy()
for k in ['B效率','D效率','D的CRS对照']:
    v[k+'名次']=v.groupby('year')[k].rank(method='min',ascending=False)
v['D比B上升位数']=v.B效率名次-v.D效率名次
save(v,'正式逐年名次与B对照')
rank=[]
for start,stop in [(2014,2023),(2014,2021),(2022,2023)]:
    u=v[v.year.between(start,stop)].groupby('province')[['B效率','D效率','D的CRS对照']].mean()
    w=u.join(u.rank(ascending=False,method='min').add_suffix('名次')).sort_values('D效率名次').reset_index()
    w['时段']=str(start)+'—'+str(stop)
    rank.append(w)
    print(start,stop,w.loc[w.province.eq('青海')].to_string(index=False))
save(pd.concat(rank),'正式分期均值名次')
print('名次变化条数、最大移动、平均绝对分差、最大绝对分差',v.D比B上升位数.ne(0).sum(),v.D比B上升位数.abs().max(),v.分差.abs().mean(),v.分差.abs().max())
print('2023资本变化',v[v.year.eq(2023)].D比B资本变化pct.describe())


comp=test.query("province=='北京'")[keys+['B4原煤','W4直接排放']].merge(only2[keys+['Carbon']],on=keys,validate='1:1').rename(columns={'Carbon':'统一燃烧排放'})
save(comp.merge(z.query("province=='北京'").pivot(index=keys,columns='设定',values='效率').reset_index(),on=keys),'北京仅改排放试验')
print(comp.tail(1).to_string(index=False))
