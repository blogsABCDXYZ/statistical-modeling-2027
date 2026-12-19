"""对照求解。输入按目标的原始数据归一化。全程使用双精度，CSV 按 17 位有效数字保存。"""
from pathlib import Path
import sys,os,hashlib,json
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[key]='1'
LOC=Path(__file__).resolve().parent
TOP=LOC.parents[1]
sys.path.insert(0,str(TOP/'code/联合预测与论文'))
from 公共 import mainx,core,read,dump,digest,KEY,ROOT,HI,REPO,BASE,PAPER,AN
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from concurrent.futures import ProcessPoolExecutor as Pool

DOCUMENTED=PAPER/'有效性复核'
V=Path(os.environ.get('SBM_AUDIT_OUTPUT',str(DOCUMENTED)))
# 离线重放可跳过外部网格。原始的汇总结果不写入版本库。
WITH_GRID=os.environ.get('SBM_AUDIT_GRID','1')!='0'
T=V/'复算表'
B=V/'核对输入'
FIG=V/'图'
for p in (V,T,B,FIG):p.mkdir(exist_ok=True,parents=True)
KLE=core.fields
SCALES=['VRS','CRS']
EPS=1e-8
TOL=1e-7
FORMS=['B','E','F']
def tbl(n):return read(n,T)
def export(q,n):dump(q,n,T)
def input_table(n):return read(n,B)
def frame():
    z=core.period(mainx(),2014,2022).reset_index()
    assert len(z)==270 and z.groupby('year').size().eq(30).all()
    assert z.groupby('province').size().eq(9).all() and not z.duplicated(KEY).any()
    return z
def arr(z):return z[KLE].to_numpy(dtype=float)
def sign(x,e=EPS):
    a=np.asarray(x)
    return np.where(a>e,1,np.where(a<-e,-1,0))
def rho(x,y):
    a=pd.Series(np.asarray(x)).rank().to_numpy()
    b=pd.Series(np.asarray(y)).rank().to_numpy()
    return np.corrcoef(a,b)[0,1] if a.std()>0 and b.std()>0 else np.nan
def rank(df,col,g='year'):
    return df.groupby(g)[col].rank(method='average',ascending=False)
def mkr(v,form):
    if form=='E':return v[:,[0,1,2,3,2]]
    if form=='F' or form=='R':return v
    if form=='B':return v[:,:4]
    if form=='KL':return v[:,[0,1,3]]
    if form=='KLC':return v[:,[0,1,3,4]]
    raise ValueError(form)
def lp(cost,A,b,C=None,d=None,inf=False,free=None):
    z=linprog(cost,A_ub=A,b_ub=b,A_eq=C,b_eq=d,
              bounds=(0,None) if free is None else free,method='highs-ds',options=core.opts)
    if not z.success:
        if inf and z.status==2:return None
        raise ArithmeticError(z.message)
    # 对偶间隙和最小约束残差。自由变量仅用于方向模型。
    dual=z.ineqlin.marginals@b
    if d is not None:dual+=z.eqlin.marginals@d
    assert abs(dual-z.fun)<TOL and np.min(z.ineqlin.residual)>-TOL
    if d is not None:assert np.max(abs(z.eqlin.residual))<TOL
    return z
def score(a,scale,form,ordinary=False,wb=.5):
    """R 与 B 同目标，R 加排放上限。B/E/F 等允许以超效率作第二阶段。返回得分、原尺度权重、阶段及诊断。"""
    n,h=a.shape
    bad=form in ('R','E','F','KLC')
    penalize=bad and form!='R'
    m=h-1-int(bad)
    assert m in [2,3] and scale in SCALES and (form!='R' or ordinary)
    s=np.ones(h);s[m]=-1
    A=np.column_stack([a.T,-np.ones(h)])*s[:,None]
    assert 0<wb<1
    omega=np.array([1-wb,wb]) if penalize else np.ones(1)
    D=np.r_[(1-wb)*a[:,m]-wb*a[:,m+1],2*wb] if penalize else np.r_[a[:,m],0.]
    V=np.r_[np.ones(n),-1.]
    C=np.vstack([D,V]) if scale=='VRS' else D[None,:]
    z=lp(np.r_[a[:,:m].mean(1),0.],A,np.zeros(h),C,np.eye(len(C))[0],inf=not ordinary)
    first='不可行' if z is None else ('有效' if z.fun>=1-EPS else '低于一')
    relax=not ordinary and first!='低于一'
    if relax:
        q=h-m
        D=np.r_[np.zeros(n),1.,np.zeros(m),-omega]
        C=np.vstack([D,np.r_[V,np.zeros(h)]]) if scale=='VRS' else D[None,:]
        z=lp(np.r_[np.zeros(n),1.,np.ones(m)/m,np.zeros(q)],
             np.c_[A,-np.eye(h)],np.zeros(h),C,np.eye(len(C))[0])
    assert z.x[n]>0 and z.fun>0
    w=z.x[:n]/z.x[n]; p=w@a
    assert w.min()>-TOL and (scale=='CRS' or abs(w.sum()-1)<TOL)
    if relax:
        slack=np.maximum((p-1)*s,0)
        assert np.max(abs(slack-z.x[n+1:]/z.x[n]))<TOL
        N=1+slack[:m].mean(); D=1-omega@slack[m:]
    else:
        assert np.max((p-1)*s)<TOL
        N=p[:m].mean(); D=2*wb+(1-wb)*p[m]-wb*p[m+1] if penalize else p[m]
    assert D>0 and abs(N/D-z.fun)<TOL
    return float(z.fun),w,first,float(D),p
def dependent(a,scale):
    """含自身，限定三投入不增、GDP 不降，求最小可比燃烧排放比。"""
    C=np.ones((1,len(a))) if scale=='VRS' else None
    z=lp(a[:,4],(a[:,:4]*[1,1,1,-1]).T,np.array([1,1,1,-1]),C,[1.] if C is not None else None)
    assert 0<z.fun<=1+TOL
    return z.fun
def ddf(a,scale):
    """方向为等比例收缩投入、扩张 GDP，并在五维下等比例收缩排放。"""
    n,h=a.shape;s=np.ones(h);s[3]=-1.
    C=np.r_[np.ones(n),0][None,:] if scale=='VRS' else None
    z=lp(np.r_[np.zeros(n),-1.],np.c_[(a*s).T,np.ones(h)],s,C,[1.] if C is not None else None,
         free=[(0,None)]*n+[(None,None)])
    return 1+z.fun
def batch(df,scale,forms=FORMS,scope='全期',ext=False):
    z=df.reset_index(drop=True)
    v=arr(z);n=len(z);yr=z.year.to_numpy();ids=np.arange(n);lst=[]
    assert np.all(np.isfinite(v)) and v.min()>0
    for i in ids:
        mask=ids!=i
        if scope=='同期':mask&=yr==yr[i]
        elif scope=='序贯':mask&=yr<=yr[i]
        elif scope!='全期':raise ValueError(scope)
        A=v[mask]/v[i];cnt=int(mask.sum())
        r=dict(省序=i,规模=scale,参照数=cnt)
        for form in forms:
            a=mkr(A,form)
            sc,w,stat,d,p=score(a,scale,form)
            r[form]=sc
            if ext:
                incl=np.vstack([a,np.ones(a.shape[1])])
                ordinary=score(incl,scale,form,True)[0]
                assert abs(min(1.,sc)-ordinary)<TOL
                r['普通'+form]=min(1.,ordinary)
                r[form+'首阶段']=stat
                r[form+'原分母']=d
                r[form+'参照权重和']=w.sum()
                r[form+'权重正数']=(w>EPS).sum()
                if form in FORMS:
                    r['方向'+form]=ddf(a,scale)
                    r[form+'组合排放比']=w@A[:,4]
                    r[form+'组合能耗比']=w@A[:,2]
        if ext:
            A0=np.vstack([A,np.ones(5)])
            r['R'],_,_,_,p=score(A0,scale,'R',True)
            r['R组合排放比']=p[4]
            r['单项最小排放比']=dependent(A0,scale)
            assert r['R']>=r['普通B']-TOL and abs(r['方向B']-r['方向E'])<TOL
            assert r['方向F']>=r['方向B']-TOL
        lst.append(r)
    out=pd.concat([z,pd.DataFrame(lst)],axis=1)
    for f in forms:out[f+'名次']=rank(out,f)
    if ext:
        for t in ['普通B','普通E','普通F','R','方向B','方向E','方向F','单项最小排放比']:
            # 先把理论同为 1 的值对齐，防止容差产生虚假名次。
            out.loc[(out[t]-1).abs()<EPS,t]=1.
            out[t+'名次']=rank(out,t)
    return out.drop(columns='省序')
def independent(a,scale,f):
    """不做 Charnes–Cooper 线性化。直接在原尺度对分式作 Dinkelbach 迭代。"""
    n,h=a.shape;m=3;q=h-m;assert f in FORMS
    s=np.ones(h);s[m]=-1.
    for relax in (False,True):
        if not relax:
            A=(a*s).T
            un=a[:,:m].mean(1);u0=0.
            vn=a[:,3] if q==1 else .5*(a[:,3]-a[:,4]);v0=0. if q==1 else 1.
        else:
            A=np.c_[(a*s).T,-np.eye(h)]
            un=np.r_[np.zeros(n),np.ones(m)/m,np.zeros(q)];u0=1.
            vn=np.r_[np.zeros(n+m),-np.ones(q)/q];v0=1.
        C=np.r_[np.ones(n),np.zeros(len(un)-n)][None,:] if scale=='VRS' else None
        val=100. if relax else 0.
        # CRS 普通问题的参照权重受投入上界限制。超效率问题以正目标系数惩罚过量放松。
        for it in range(80):
            z=lp(un-val*vn,A,s,C,[1.] if C is not None else None,inf=not relax)
            if z is None:break
            D=vn@z.x+v0;N=un@z.x+u0
            if D<=0 and relax:
                # 只需找一个分母为正且目标更优的解，以严格正的下界再解。
                z=lp(un-val*vn,np.vstack([A,-vn]),np.r_[s,v0-1e-8],C,[1.] if C is not None else None)
                D=vn@z.x+v0;N=un@z.x+u0
            assert D>0
            if abs(N-val*D)<1e-10:
                if relax or N/D<1-EPS:return N/D,it+1,relax
                break
            val=N/D
        else:raise ArithmeticError('原始分式迭代超限')
    raise ArithmeticError('分式无解')
