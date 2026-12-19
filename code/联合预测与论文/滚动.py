"""严格截断后的省级模型。拟合、内层误差、联合情景均在每个目标年的历史面板内生成。"""
from 公共 import *
from scipy.optimize import minimize
import itertools
LAMBDA=.1
def fitjoint(x,y,test,dual=False):
    # R 中各方程变换与此对应。五项缩放后以每行残差长度决定单个权重。
    center=x.mean(axis=0);scale=x.std(axis=0)
    scale[scale<1e-9]=1.
    u=np.c_[np.ones(len(x)),(x-center)/scale]
    v=np.c_[np.ones(len(test)),(test-center)/scale]
    med=np.median(y,axis=0);tau=np.maximum(1e-8,1.4826*np.median(abs(y-med),axis=0))
    z=(y-med)/tau
    a=1.345*np.sqrt(y.shape[1])
    reg=np.eye(u.shape[1])*LAMBDA;reg[0,0]=0
    b=np.linalg.solve(u.T@u+len(x)*reg,u.T@z)
    reg0=b.copy()
    for itr in range(1000):
        r=np.linalg.norm(u@b-z,axis=1)
        w=np.minimum(1,a/np.maximum(r,1e-12))
        ub=u.T*w
        bb=np.linalg.solve(ub@u+len(x)*reg,ub@z)
        d=np.max(abs(bb-b));b=bb
        if d<1e-11:break
    if d>=1e-11:raise ArithmeticError("多元稳健岭未收敛")
    def fun(flat):
        bt=flat.reshape(b.shape)
        eps=u@bt-z;rs=np.linalg.norm(eps,axis=1)
        val=np.mean(np.where(rs<=a,rs**2/2,a*rs-a*a/2))+.5*(bt*(reg@bt)).sum()
        grad=(u.T@(eps*np.minimum(1,a/np.maximum(rs,1e-12))[:,None]))/len(z)+reg@bt
        return val,grad.ravel()
    g=np.max(abs(fun(b.ravel())[1]))
    assert g<1e-8
    diff=np.nan
    if dual:
        alt=minimize(fun,reg0.ravel(),method='BFGS',jac=True,options={'maxiter':600,'gtol':1e-10})
        diff=np.max(abs(v@(alt.x.reshape(b.shape)-b)*tau))
        assert np.max(abs(alt.jac))<1e-6 and diff<1e-7
    return (v@b)*tau+med,w,b,dict(迭代次数=itr+1,平均权重=w.mean(),降权样本=sum(w<1-1e-10),最小权重=w.min(),梯度最大绝对值=g,双解增长最大差=diff)
def direct_history(x,t):
    labels=[];traces=[];rows=[]
    for s in range(2015,t):
        hist=cut(x,s)
        origin=prior(hist,s)
        ref=peer(hist,s).to_numpy()
        real=core.frozen(vyear(x,s)[core.fields].to_numpy(),ref)
        labels.append(real-origin)
        traces.append(real)
        for name,v0,v1 in zip(vyear(x,s).index,origin,real):rows.append([name,s,v0,v1,v1-v0])
    return np.asarray(labels).reshape(-1,1),traces[-1],rows
def components(x,t,ext,dual=True):
    assert years(x).max()==t-1 and list(ext.index)==list(range(2015,t+1))
    v,X,Y,F=oldalgo.learner(x,t)
    assert list(vyear(x,t-1).index)==list(vyear(x,2014).index)
    n=len(Y)
    z=dict(zip(SEEDS,v));R=z['R'];M=z['M'];av=(M+R)*.5
    delta,old,rows=direct_history(x,t)
    assert len(delta)==len(X)
    yz=np.c_[Y,delta]
    dd=core.fit_pred(X,delta,F).ravel()
    z9=np.repeat(ext.loc[2015:t-1].values,30)
    nine=core.fit_pred(np.c_[X,z9],yz,np.c_[F,np.repeat(ext.at[t],30)])
    jt,w,c,record=fitjoint(X,Y,F,dual)
    # 所有误差均为先预测增长或得分变动，再看到历史年结果所得的差。预测目标年份不参与。
    oo=[];audit=[]
    for s in range(2016,t):
        k=30*(s-2015)
        pred=core.fit_pred(X[:k],yz[:k],X[k:k+30])
        oo.append(yz[k:k+30]-pred)
        audit.append([t,s,s-1,k,30])
    err=np.vstack(oo)
    assert len(err)==30*(t-2016)
    cov=np.cov(err.T,ddof=1)
    proj=.5*cov[:,2]/cov[2,2];proj[2]=1.
    assert np.isfinite(proj).all()
    root=Y[-90:,2].reshape(3,30)
    common=np.median(root,axis=1)
    local=.5*np.median(root-common[:,None],axis=0)
    ag,macro=np.median(common),ext.at[t]
    def replace(a):
        f=R.copy();f[:,2]=a;return f
    h=ag+local;g=macro+local
    lev={'R':R,'M':M,'S':np.c_[z['T'][:,:2],av[:,2:4],M[:,4]],'H':replace(h),'J':jt,
         'QH':R+(h-R[:,2])[:,None]*proj[None,:5],'N':replace(macro),'G':replace(g),'R9':nine[:,:5],
         'Q':R+(g-R[:,2])[:,None]*proj[None,:5]}
    direct={'D':dd,'D9':nine[:,5],'DG':dd+proj[5]*(g-R[:,2])}
    assert all(np.isfinite(u).all()for u in lev.values())
    p={'预测年':t,'训练增长样本':n,'内层滚动年':t-2016,'误差样本':len(err),'外部预测发布日期':str(t-1)+'年10月',
       'IMF预测增长百分数':np.expm1(macro)*100,'历史中枢对数增速':ag,**{'传递系数'+j:b for j,b in zip(TARGETS+['直接分差'],proj)},**record}
    return lev,direct,old,err,p,audit,w,rows
def shocks(err,t):
    a=err[:,:5]-np.median(err[:,:5],axis=0)
    gen=np.random.default_rng(20261218+t)
    b=np.column_stack([gen.permutation(z)for z in a.T])
    assert np.array_equal(np.sort(a,axis=0),np.sort(b,axis=0))
    return a,b
def predict(x,t,ext,dual=True):
    lev,direct,old,err,rec,audit,w,rows=components(x,t,ext,dual)
    ref=peer(x,t).values
    last=vyear(x,t-1)
    base=q5(last)
    origin,same=score_lags(x,t)
    values={k:base*np.exp(u)for k,u in lev.items()}
    pred={k:score5(v,ref) for k,v in values.items()}
    pred.update({k:origin+v for k,v in direct.items()})
    pred['得分等权']=(pred['R']+pred['M'])*.5
    pred['上年重算']=origin;pred['上轮得分']=old
    a,b=shocks(err,t)
    cols=KEY+['方法']
    values_out=[];score_out=[];paths=[];diagnostic=[];resid=[];weights=[]
    for n,i in enumerate(last.index):
        for k in LEV:
            q=values[k][n]
            values_out.append([i,t,k,*lev[k][n],*q,q[3]*q[4]])
        for k,shock in [('U',a),('I',b)]:
            sample=values['R'][n]*np.exp(shock)
            for vvv in sample:
                assert np.isfinite(vvv).all() and (vvv>0).all()
            scores=score5(sample,ref)
            low,mid,high=np.quantile(scores,[.1,.5,.9],method='linear')
            if k not in pred:pred[k]=np.empty(30)
            pred[k][n]=mid
            if k=='U':
                if 'U均' not in pred:pred['U均']=np.empty(30)
                pred['U均'][n]=np.mean(scores)
            paths.append([i,t,k,len(scores),low,mid,high,np.mean(scores),np.mean(scores<origin[n]-EPS),np.mean(scores>1+EPS)])
            diagnostic.append([i,t,k,*scores])
    assert set(pred)==set(ALLS)
    for k in ALLS:
        for n,i in enumerate(last.index):score_out.append([i,t,k,pred[k][n],origin[n],same[n],old[n]])
    for n,(rr,aa,bb) in enumerate(zip(err,a,b)):
        resid.append([t,2016+n//30,last.index[n%30],*rr,*aa,*bb])
    for n,wt in enumerate(w):weights.append([t,2015+n//30,last.index[n%30],wt])
    dfs=[pd.DataFrame(values_out,columns=cols+['增量'+q for q in TARGETS]+PCOL),
         pd.DataFrame(score_out,columns=cols+['预测得分','上年分','同前沿上年分','上轮当年核算分']),
         pd.DataFrame(paths,columns=cols+['情景数','下十分位','中位数','上十分位','平均分','低于上年分比例','超效率比例']),
         pd.DataFrame([rec]),pd.DataFrame(audit,columns=['预测年','误差对应年','最后训练年','当轮训练数','当轮验证数']),
         pd.DataFrame(resid,columns=['预测年','误差对应年','误差省份']+['误差'+q for q in TARGETS+['直接分差']]+['同向量'+q for q in TARGETS]+['置换'+q for q in TARGETS]),
         pd.DataFrame(weights,columns=['预测年','估计样本年','省份','多元权重']),
         pd.DataFrame(rows,columns=KEY+['上年分','历史得分','历史分差']).assign(预测年=t)]
    tf=pd.DataFrame(diagnostic,columns=cols+list(range(len(err)))).melt(id_vars=cols,var_name='序号',value_name='情景得分')
    return dfs+[tf]
OUTPUTS=['封存五项','封存得分','封存区间','参数与梯度','训练时间核对','滚动误差向量','多元稳健权重','直接预测训练标签','情景全记录']
def one(args):
    t,x,u=args
    return predict(x,t,u)
def run():
    p=mainx();a=external()
    jobs=[(t,cut(p,t),a.loc[:t].copy())for t in range(2018,2024)]
    with ProcessPoolExecutor(max_workers=4) as ex:results=list(ex.map(one,jobs))
    for where,block in [(AN,results[:5]),(PO,results[5:])]:
        hashes=[]
        for name,arr in zip(OUTPUTS,zip(*block)):
            data=pd.concat(arr,ignore_index=True)
            dump(data,name,where)
            hashes.append([name,len(data),digest(where/(name+'.csv'))])
        dump(pd.DataFrame(hashes,columns=['表','记录数','SHA256']),'预测存档校验',where)
    print('五年主分析和单列年份预测已写出。此步骤未打开 2023 年省级实绩。')
if __name__=='__main__':run()
