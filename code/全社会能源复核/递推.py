"""重新拟合已有模型。目标年任何实绩不进入本轮拟合及前沿。"""
from 数据 import *
import 滚动
def fold(job):
    k,t=job
    x=cut(inputs(k),t)
    assert len(x)==(t-2013)*30 and x.notna().all().all()
    dfs=滚动.predict(x,t,external().loc[:t].copy())
    if k==BR:
        for d,n,q in zip(dfs[:2],['封存五项','封存得分'],[PCOL,['预测得分','上年分']]):
            base=read(n,AN if t<=2022 else PO).query('year==@t')
            key=KEY+['方法']
            assert (d.set_index(key)[q]-base.set_index(key)[q]).abs().max().max()<1e-8
    print(k,t,flush=True)
    return [df.assign(能源=k) for df in dfs[:5]]
def run():
    jobs=[(k,t) for k in [BR,TO] for t in range(2018,2024)]
    with Pool(max_workers=4) as ex:res=list(ex.map(fold,jobs))
    for a,b in zip(['滚动基础量预测','冻结预测','预测区间','训练参数','训练窗口'],zip(*res)):
        d=pd.concat(b,ignore_index=True)
        d.columns=[n.replace('燃烧能耗','能耗') for n in d.columns]
        put(d,a)
if __name__=='__main__':run()
