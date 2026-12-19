"""按原研究的两阶段非期望超效率 SBM、方向分、Huber 岭回归与五因素分解复算。"""
import numpy as np
import pandas as pd
from scipy.optimize import linprog,minimize
from itertools import permutations
from math import comb
keys=['province','year']
fields=['Population','Capital','energy_total','GDP_constant','Carbon']
features=['ind','urb','rd','open','es','lnKY','lnEY','lnYP']
growth=['人口','资本','实际GDP','燃烧量','碳能比']
opts={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9}
s=np.array([1.,1.,1.,-1.,1.])
mask=np.array([[bool(b&(1<<k)) for k in range(5)] for b in range(32)])
order=list(permutations(range(5)))
paths=np.array([[0]+list(np.cumsum([1<<k for k in p])) for p in order])
inds=np.argsort(order,axis=1)
def period(x,start,end):
    yrs=x.index.get_level_values('year')
    return x.loc[(yrs>=start)&(yrs<=end)]

def fit_pred(X,Y,T,std=True):
    # 设计矩阵不含当年信息。每个输出方程各自从训练目标计算 Huber 阈值。
    mu=X.mean(axis=0)
    sd=X.std(axis=0,ddof=0) if std else np.ones(X.shape[1])
    sd[sd<1e-9]=1.
    Z=np.c_[np.ones(len(X)),(X-mu)/sd]
    test=np.c_[np.ones(len(T)),(T-mu)/sd]
    L=np.eye(Z.shape[1])*.1*len(X);L[0,0]=0
    result=[]
    for y in Y.T:
        b=np.linalg.solve(Z.T@Z+L,Z.T@y)
        c=max(1e-8,1.345*1.4826*np.median(np.abs(y-np.median(y))))
        for it in range(300):
            w=np.clip(c/np.maximum(abs(y-Z@b),1e-12),0,1)
            Zw=Z.T*w
            bb=np.linalg.solve(Zw@Z+L,Zw@y)
            change=np.max(abs(bb-b));b=bb
            if change<1e-11:break
        if change>=1e-11:raise ArithmeticError('Huber 迭代未收敛')
        result.append(test@b)
    return np.array(result).T

def forecast_frame(x):
    Z=x[features[:5]].copy()
    Z['lnKY']=np.log(x.Capital/x.GDP_constant)
    Z['lnEY']=np.log(x.energy_total/x.GDP_constant)
    Z['lnYP']=np.log(x.GDP_constant/x.Population)
    Y=np.log(x[['Population','Capital','GDP_constant','energy_total']])
    Y['F']=np.log(x.Carbon/x.energy_total)
    return Z.groupby(level=0).shift(),Y.groupby(level=0).diff()

def pred(x,Z,Y,yr,start=2014,which=features,std=True):
    z=period(Z[which],start,yr-1)
    zp=Z[which].xs(yr,level='year')
    gy=Y.loc[z.index]
    assert len(z)==30*(yr-start)
    assert z.notna().all().all() and gy.notna().all().all() and zp.notna().all().all()
    inc=fit_pred(z.to_numpy(),gy.to_numpy(),zp.to_numpy(),std)
    last=x[fields].xs(yr-1,level='year')
    assert last.index.equals(zp.index)
    # P K Y E F 增量依次还原 P K E Y C，最后一项必须同时包含 E 和 F。
    e=inc[:,[0,1,3,2,3]]
    e[:,4]+=inc[:,4]
    return last.to_numpy()*np.exp(e)

def ddf(v,ref):
    # 最大化 beta，允许负值。分数为 1-beta。双对偶界和互补松弛自检。
    A=ref/v
    n=len(A)
    z=linprog(np.r_[np.zeros(n),-1],A_ub=np.c_[(A*s).T,np.ones(5)],b_ub=s,
              A_eq=np.r_[np.ones(n),0][None,:],b_eq=[1],bounds=[(0,None)]*n+[(None,None)],method='highs',options=opts)
    if not z.success:raise ValueError(z.message)
    price=-z.ineqlin.marginals
    assert price.min()>-1e-7 and abs(price.sum()-1)<1e-7
    assert abs(s@price-np.min((A*s)@price)+z.fun)<1e-7
    assert abs(np.min(s*(1-z.x[:n]@A))+z.fun)<1e-7
    return 1+z.fun

def recover(last,pred):
    v=last*np.exp(pred[:,[0,1,3,2,3]])
    v[:,4]*=np.exp(pred[:,4])
    assert (v>0).all() and np.isfinite(v).all()
    return v

def second_fit(X,Y,new,penalty=.1,huber=True):
    """从目标函数求解，交叉检验迭代重加权实现，并记录观测权重。"""
    mu=X.mean(axis=0);sd=X.std(axis=0);sd[sd<1e-9]=1.
    Z=np.c_[np.ones(len(X)),(X-mu)/sd]
    test=np.c_[np.ones(len(new)),(new-mu)/sd]
    b=[];info=[]
    for y in Y.T:
        c=max(1e-8,1.345*1.4826*np.median(np.abs(y-np.median(y)))) if huber else np.inf
        def obj(a):
            e=Z@a-y
            q=np.clip(e,-c,c)
            return ((q*(e-.5*q)).mean()+.5*penalty*(a[1:]@a[1:]),Z.T@q/len(Z)+penalty*np.r_[0,a[1:]])
        ini=np.linalg.lstsq(Z,y,rcond=None)[0]
        opt=minimize(obj,ini,jac=True,method='BFGS',options={'gtol':1e-12,'maxiter':1000})
        a=opt.x
        grad=max(abs(obj(a)[1]))
        assert grad<5e-9,grad
        w=np.minimum(1.,c/np.maximum(abs(Z@a-y),1e-14))
        b.append(test@a);info.append((mu,sd,a,w,c,grad))
    return np.array(b).T,info

def decompose(base,tip,ref):
    # 同一笔省年的两个五维实数向量。燃烧量变化会按当前因子同步改变排放。
    x=np.where(mask,tip,base)
    vectors=x[:,[0,1,3,2,4]]
    vectors[:,4]*=x[:,3]
    V=np.array([sb(a,ref) for a in vectors])
    assert np.isfinite(V).all()
    marginal=np.take_along_axis(np.diff(V[paths],axis=1),inds,axis=1)
    phi=marginal.mean(axis=0)
    assert abs(sum(phi)-(V[-1]-V[0]))<1e-8
    # 第二种算法直接枚举子集，检验排列权重及贡献合计。
    by_set=np.array([sum((V[b|(1<<k)]-V[b])/(5*comb(4,b.bit_count())) for b in range(32) if not mask[b,k]) for k in range(5)])
    assert np.max(abs(by_set-phi))<1e-8
    return [V[0],V[-1],V[-1]-V[0],*phi,*marginal.min(axis=0),*marginal.max(axis=0)]

def factor(v):return np.array([v[0],v[1],v[3],v[2],v[4]/v[2]])

def reweight(x,bad=True):
    """输入已除以被评估值。保留普通与超效率两阶段及 VRS，按实际投入和产出项数归一。"""
    n,h=x.shape
    q=1+int(bad)
    m=h-q
    sign=np.ones(h);sign[m]=-1.
    constraints=np.c_[x.T,-np.ones(h)]*sign[:,None]
    vrs=np.r_[np.ones(n),-1.]
    norm=np.r_[(x[:,m]-x[:,m+1])/2,1.] if bad else np.r_[x[:,m],0.]
    o=linprog(np.r_[x[:,:m].mean(axis=1),0.],A_ub=constraints,b_ub=np.zeros(h),A_eq=np.vstack([vrs,norm]),b_eq=[0.,1.],method='highs')
    if o.success and o.fun<1.-1e-8:return o.fun
    assert o.success or o.status==2
    o=linprog(np.r_[np.zeros(n),1.,np.ones(m)/m,np.zeros(q)],A_ub=np.c_[constraints,-np.eye(h)],b_ub=np.zeros(h),
          A_eq=np.vstack([np.r_[vrs,np.zeros(h)],np.r_[np.zeros(n),1.,np.zeros(m),-np.ones(q)/q]]),b_eq=[0.,1.],method='highs')
    assert o.success
    return o.fun

def sb(pt,ref,crs=False,details=False):
    """传入已去除被评价单元的参照矩阵。普通阶段不可行或有效时转入超效率阶段。"""
    A=(ref/pt).T
    n=len(ref)
    U=np.c_[A,-np.ones(5)]*s[:,None]
    balance=np.r_[np.ones(n),-1.]
    E=np.r_[.5*(A[3]-A[4]),1.][None,:]
    if not crs:E=np.vstack([E,balance])
    def lp(c,u,e):
        z=linprog(c,A_ub=u,b_ub=np.zeros(len(u)),A_eq=e,b_eq=np.eye(len(e))[0],
                method='highs',bounds=(0,None),options=opts)
        if not z.success and z.status!=2:raise RuntimeError(z.message)
        return z
    z=lp(np.r_[A[:3].mean(0),0.],U,E)
    stage='普通'
    if not z.success or z.fun>=1-1e-8:
        stage='超效率'
        E=np.r_[np.zeros(n),1.,np.zeros(3),-.5,-.5][None,:]
        if not crs:E=np.vstack([E,np.r_[balance,np.zeros(5)]])
        z=lp(np.r_[np.zeros(n),1.,np.ones(3)/3,0.,0.],np.c_[U,-np.eye(5)],E)
        if not z.success:raise RuntimeError(z.message)
    assert z.x[n]>0 and z.fun>0
    if not details:return z.fun
    w=z.x[:n]/z.x[n]
    if not crs:assert abs(w.sum()-1)<1e-6
    return z.fun,w,stage
def frozen(vals,ref,metric=sb):
    return np.array([metric(row,ref) for row in vals])

