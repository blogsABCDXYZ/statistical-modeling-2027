"""仅用于重建效率数据字段。先用旧表作逐行回归测试，再固定建模期参比集。"""
from pathlib import Path
import pandas as pd,numpy as np
from scipy.optimize import linprog
root=Path(__file__).resolve().parent
keys=['province','year']; fields='Population Capital energy_total GDP_constant Carbon'.split()
def score(ref,target):
    # 各列除以被评价值。以 t 作线性分式变换，强制 sum(lambda) = t。
    A=(ref/target).T
    n=len(ref)
    result=linprog(np.r_[A[:3].mean(axis=0),0.],A_ub=np.c_[A,-np.ones(5)]*np.array([1,1,1,-1,1])[:,None],b_ub=np.zeros(5),
        A_eq=np.array([np.r_[np.ones(n),-1],np.r_[.5*(A[3]-A[4]),1]]),b_eq=[0,1],method='highs')
    if result.success and result.fun<1-1e-8:return result.fun,'常规'
    if not result.success and result.status!=2:raise ValueError(result.message)
    # 有效单元或训练前沿外的单元。松弛变量分别为投入超额、产出不足、非期望产出超额。
    sup=linprog(np.r_[np.zeros(n),1,np.ones(3)/3,0.,0.],
        A_ub=np.c_[np.c_[A,-np.ones(5)]*np.array([1,1,1,-1,1])[:,None],-np.eye(5)],b_ub=np.zeros(5),
        A_eq=np.array([np.r_[np.ones(n),-1,np.zeros(5)],np.r_[np.zeros(n),1,0,0,0,-.5,-.5]]),b_eq=[0,1],method='highs')
    if not sup.success:return np.nan,sup.message
    return sup.fun,'超效'
def calc(frame,train):
    X=frame[fields].to_numpy(float)
    assert np.isfinite(X).all() and (X>0).all()
    rows=[score(X[train & (np.arange(len(X))!=i)],x) for i,x in enumerate(X)]
    a=frame[keys].copy()
    a['eff'],a['类型']=zip(*rows)
    return a
if __name__=='__main__':
    original=pd.read_csv(root.parent/'数据审计/省年逐项复核.csv')
    test=calc(original,np.ones(len(original),bool))
    test['原标签']=original.eff
    test['绝对差']=(test.eff-original.eff).abs()
    test.to_csv(root/'核查/标签旧表复现.csv',index=False,encoding='utf-8-sig')
    print(test.groupby('类型').绝对差.agg(['max','median','count']))
    print(test.nlargest(5,'绝对差'))
    assert test.绝对差.max()<1e-6 and test.eff.notna().all()
    path=root/'面板/第一阶段_基础.csv'
    if path.exists():
        a=pd.read_csv(path)
        train=a.year.between(2014,2021).values
        assert train.sum()==240 and len(a)==330
        b=calc(a,train)
        assert np.isfinite(b.eff).all() and b.eff.min()>0
        b.to_csv(root/'核查/固定参比标签.csv',index=False,encoding='utf-8-sig')
