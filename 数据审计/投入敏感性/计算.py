from pathlib import Path
import numpy as np,pandas as pd,sys
from scipy.optimize import linprog
p=Path(__file__).resolve().parent
root=p.parents[1];keys=['province','year']
m=root/'同口径2013_2023/面板'
a=pd.read_csv(p.parent/'北京核查/修复前基准.csv')
b=pd.read_csv(p.parent/'资本补证/分层候选_不入面板.csv')
d=a.merge(b[keys+['正式存量','分层存量','分层性质']],on=keys,how='left',validate='1:1')
assert len(d)==330 and (d.groupby('year').size()==30).all() and d.正式存量.notna().sum()==210
assert np.allclose(d.dropna(subset=['正式存量']).Capital,d.正式存量.dropna())
d['B资本']=d.Capital.where(~d.分层性质.isin(['地方统计金额','地方末年后组合递推']),d.分层存量)
fields=['Population','Capital','energy_total','GDP_constant','Carbon']
def data(k):
    f=d[['year','province']+fields].copy()
    if k=='C':del f['Capital']
    if k=='B':f['Capital']=d.B资本
    return f
def export():
    for k in 'ABC':
        data(k).query('2014<=year<=2021').sort_values(['year','province']).to_csv(p/f'{k}.csv',index=False,encoding='utf-8-sig')
def score(X,vrs):
    n,h=X.shape;l=h-2
    Y=X.T
    cons=np.c_[Y,-np.ones(h)]*np.r_[np.ones(l),-1,1][:,None]
    eq=np.r_[.5*(Y[l]-Y[l+1]),1][None,:]
    weights=np.r_[np.ones(n),-1]
    if vrs:eq=np.vstack([eq,weights])
    sol=linprog(np.r_[Y[:l].mean(axis=0),0.],A_ub=cons,b_ub=np.zeros(h),A_eq=eq,b_eq=np.r_[1.,np.zeros(int(vrs))],method='highs')
    if sol.success and sol.fun<1-1e-8:return sol.fun
    if not sol.success and sol.status!=2:raise ValueError(sol.message)
    eq=np.r_[np.zeros(n),1,np.zeros(l),-.5,-.5][None,:]
    if vrs:eq=np.vstack([eq,np.r_[weights,np.zeros(h)]])
    r=linprog(np.r_[np.zeros(n),1,np.ones(l)/l,0.,0.],A_ub=np.c_[cons,-np.eye(h)],b_ub=np.zeros(h),A_eq=eq,b_eq=np.r_[1.,np.zeros(int(vrs))],method='highs')
    if r.status==2:return np.nan
    assert r.success,r.message
    return r.fun
def calc(f,vrs,mode='固定'):
    X=f.drop(columns=keys).to_numpy(float)
    assert (X>0).all() and np.isfinite(X).all()
    ref=f.year.between(2014,2021).values if mode=='固定' else np.ones(len(X),bool)
    return np.array([score(X[ref&(np.arange(len(X))!=i)&((f.year.values==f.year.iloc[i]) if mode=='同期' else True)]/x,vrs) for i,x in enumerate(X)])
if __name__=='__main__':
    export()
    old=pd.read_csv(root/'data/最终数据/第一阶段_基础.csv')[keys+fields]
    for rule in ['CRS','VRS']:
        oldres=pd.read_excel(next((root/'data/最终数据/结果_第一阶段_基础').glob('结果_超*'+rule+'*.xlsx')))
        for mode,label in [('全局','e-g-t'),('同期','e-t-t')]:
            z=old[keys].copy();z['复算']=calc(old,rule=='VRS',mode)
            both=[]
            for offset,col in enumerate([label,label+'+1' if mode=='全局' else 'e-t+1-t+1']):
                f=oldres[['province',col]].rename(columns={col:'软件'}).copy()
                f['year']=oldres.year.str[:4].astype(int)+offset
                both.append(f)
            check=pd.concat(both).merge(z,on=keys,validate='m:1')
            assert len(check)==420
            check['绝对差']=abs(check.复算-check.软件)
            print(rule,mode,check.绝对差.max(),sum(check.绝对差>1e-6),flush=True)
            print(check.isna().sum().to_dict())
            check.to_csv(p/f'旧软件对照_{rule}_{mode}.csv',index=False,encoding='utf-8-sig')
        for mode in ['固定','全期']:
            t=d[keys+['用途','Capital','B资本']].copy()
            for k in 'ABC':
                t[k]=calc(data(k),rule=='VRS',mode)
                if rule=='VRS' and mode=='固定' and k=='A':assert np.allclose(t[k],d.eff,rtol=0,atol=1e-7)
            print(t.isna().sum().to_dict())
            t.to_csv(p/f'分数_{rule}_{mode}.csv',index=False,encoding='utf-8-sig')
            print(rule,mode,t[list('ABC')].mean().values,flush=True)
