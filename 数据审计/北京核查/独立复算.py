import numpy as np
from scipy.optimize import linprog
keys=['province','year']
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
