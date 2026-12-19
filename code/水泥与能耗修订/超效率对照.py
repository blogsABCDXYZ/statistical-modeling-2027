"""相同 VRS 参照下，只运行现有 Super 分支。没有把它当成统一模型。"""
from 重算 import *
from scipy.optimize import linprog
def only_super(pt,ref):
    n=len(ref)
    a=(ref/pt).T
    ub=np.c_[np.c_[a,-np.ones(5)]*np.array([1,1,1,-1,1])[:,None],-np.eye(5)]
    eq=np.array([np.r_[np.zeros(n),1.,np.zeros(3),-.5,-.5],np.r_[np.ones(n),-1.,np.zeros(5)]])
    z=linprog(np.r_[np.zeros(n),1.,np.ones(3)/3,0.,0.],A_ub=ub,b_ub=np.zeros(5),A_eq=eq,b_eq=[1.,0.],
              method='highs',bounds=(0,None),options=r.core.opts)
    assert z.success
    return z.fun
def run():
    out=[]
    for k in SCHEMES:
        x=inputs(k).query('year>=2014').sort_index()
        a=x[r.core.fields].to_numpy()
        scores=get(k,'共同前沿明细' if (t.DET/k/'共同前沿明细.csv').exists() else '共同前沿VRS').query("规模=='VRS'").set_index(K).sort_index()
        assert scores.index.equals(x.index)
        only=np.array([only_super(pt,np.delete(a,j,axis=0)) for j,pt in enumerate(a)])
        np.testing.assert_allclose(only,np.maximum(1,scores.F),rtol=0,atol=1e-7)
        q=scores[['F']].rename(columns={'F':'现行分'}).assign(单跑超效率分=only,压到1=np.abs(only-1)<1e-8,能源=k).reset_index()
        assert len(q)==270
        print(k,sum(q.压到1),sum(q.现行分<1-1e-8),q.现行分.min(),sum(q.groupby('year').压到1.sum().apply(lambda j:j*(j-1)//2)))
        out.append(q)
    z=pd.concat(out,ignore_index=True)
    write(z,'只运行超效率分支对照')
    write(z.groupby(['能源','year']).agg(原低于1=('现行分',lambda x:(x<1-1e-8).sum()),单跑并列1=('压到1','sum'),丢失省对=('压到1',lambda x:x.sum()*(x.sum()-1)//2)).reset_index(),'只运行超效率分支汇总')
if __name__=='__main__':run()
