"""论文表 5-4、5-8 的同口径重跑。事后替回从不参与拟合和方法选择。"""
from 重跑 import *
import 外推诊断 as extdiag
import 诊断
from 共用 import score5
M=['D','M','R','H','N','G','Q','上年重算']
V=['人口','资本存量','实际GDP','能耗','碳能比']
OUT=REPORT/'推广复核'
def one(job):
    energy,t=job
    x=input_data(energy)
    # 原算法在每次预测年先按年截断、逐省剔除增长训练行，或用备选存量重建整个训练历史。
    saved=extdiag.mainx
    try:
        extdiag.mainx=lambda:x
        z,_=extdiag.one(t)
    finally:extdiag.mainx=saved
    assert not z.duplicated(KEY+['方法','检查']).any()
    if energy==BR and t<2023:
        old=read('重训与换资本逐省年',extdiag.AUD).query('year==@t')
        key=KEY+['方法','检查']
        old=old.set_index(key).sort_index()
        new=z.set_index(key).sort_index()
        assert len(old)==900 and old.index.equals(new.index)
        assert (old[['预测得分','上年分','核算得分']]-new[['预测得分','上年分','核算得分']]).abs().max().max()<1e-7
    z=z.rename(columns={'预测得分':'预测分','核算得分':'实绩分'})
    z=z[KEY+['检查','方法','预测分','上年分','实绩分']].assign(规模='VRS',评分='F',能源=energy)
    # 保留预测所需的自身历史与完整评价前沿，不能据此声称可零历史地外推。
    z['估计训练行数']=np.where(z.检查=='逐省重训',29,30)*(t-2015)
    z['训练截至']=t-1
    z['参照行数']=30*(t-2014)
    j=read('滚动基础量预测',one_table(energy)).query('year==@t')
    f=read('全体预测',one_table(energy)).query("year==@t and 规模=='VRS' and 评分=='F'")
    ref=peer(cut(x,t),t).to_numpy()
    m=vyear(x,t)
    y=q5(m)
    rows=[];cols=['预测'+v for v in V]
    for method in ['R','M','N','Q']:
        pre=j[j.方法==method].set_index('province').loc[m.index,cols].to_numpy()
        kept=f[f.方法==method].set_index('province').loc[m.index]
        np.testing.assert_allclose(score5(pre,ref),kept.预测分,rtol=0,atol=1e-7)
        np.testing.assert_allclose(score5(y,ref),kept.实绩分,rtol=0,atol=1e-7)
        for i,v in enumerate(V):
            adj=pre.copy()
            adj[:,i]=y[:,i]
            fit=score5(adj,ref)
            a=abs(kept.预测分.values-kept.实绩分.values);b=abs(fit-kept.实绩分.values)
            rows.append(pd.DataFrame(dict(能源=energy,province=m.index,year=t,方法=method,替回真实量=v,核算=kept.实绩分.values,
                    原预测=kept.预测分.values,事后得分=fit,原误差=a,事后误差=b,误差减少=a-b)))
    d=pd.concat(rows,ignore_index=True)
    print('重训、替换、事后诊断通过',job,flush=True)
    return z,d
def run():
    with ProcessPoolExecutor(max_workers=4) as pool:parts=list(pool.map(one,itertools.product([BR,TO],range(2018,2024))))
    z,d=[pd.concat(a,ignore_index=True) for a in zip(*parts)]
    for v in (z,d):v['时期']=np.where(v.year==2023,'2023压力检验','2018至2022')
    o=read('单项替回真实值_仅诊断',诊断.QA).query("方法=='R' and year<=2022").copy()
    o['替回真实量']=o.替回真实量.str.replace('燃烧能耗','能耗',regex=False)
    idx=KEY+['替回真实量']
    old=o.set_index(idx).sort_index()
    cur=d.query("方法=='R' and 能源==@BR and year<=2022").set_index(idx).sort_index()
    assert len(old)==750 and old.index.equals(cur.index),(old.index.difference(cur.index)[:3],o.替回真实量.unique())
    np.testing.assert_allclose(old.事后得分,cur.事后得分,rtol=0,atol=1e-7)
    write(d,'单项替回仅诊断',OUT)
    a=d.groupby(['时期','能源','方法','替回真实量']).agg(原MAE=('原误差','mean'),事后MAE=('事后误差','mean'),减少=('误差减少','mean'),样本数=('province','size')).reset_index()
    write(a,'单项替回汇总',OUT)
    details=[];scores=[]
    for (time,tag),b in z.groupby(['时期','检查']):
        tmp,s,_=ev.measure(b,time)
        details.append(tmp);scores.append(s.assign(检查=tag))
    write(pd.concat(details,ignore_index=True),'重训换资本逐项',OUT)
    write(pd.concat(scores,ignore_index=True),'重训换资本汇总',OUT)
    print('通过 4500 行原口径重训与资本替换、750 行单项事后替回逐笔校验')
if __name__=='__main__':run()
