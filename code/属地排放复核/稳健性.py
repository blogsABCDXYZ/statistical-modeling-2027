"""重建各样本前沿，逐年估计。未用排放网格训练或选择模型。"""
from 三方案 import *
def sensitivity(job):
    label,k,drop,variant=job
    x=inputs(k)
    if variant:
        x['energy_total']=base()[1][variant]
    x=x[~x.index.get_level_values(0).isin(drop)].sort_index()
    assert len(x)==(30-len(drop))*10 and x.notna().all().all()
    h=sn.branch(x,k)
    p=sn.forecast(x,last_year=2022).rename(columns={'燃烧排放':'口径内排放'})
    assert (p.训练截至==p.year-1).all() and (p.参照行数==(30-len(drop))*(p.year-2014)).all()
    if label=='完整':
        orig=get(k,'共同前沿明细').query("规模=='VRS'").set_index(K).sort_index()
        ix=['B','E','G','F']
        np.testing.assert_allclose(h.set_index(K).sort_index()[ix],orig[ix],atol=1e-7,rtol=0)
        ix=K+['方法']
        exp=get(k,'全体预测')
        exp=exp[(exp.规模=='VRS')&(exp.评分=='F')&exp.方法.isin(sn.TARGETS)].set_index(ix).sort_index()
        q=p.set_index(ix).sort_index()
        assert q.index.equals(exp.index)
        for col in ['预测分','实绩分','上年分']:
            np.testing.assert_allclose(q[col],exp[col],rtol=0,atol=1e-7)
    print('重估通过',label,k)
    return h.assign(试验=label,能源=k),p.assign(试验=label,能源=k,评分='F',规模='VRS')
def summarize(results):
    rows=[];pred=[]
    for label in dict.fromkeys(h.试验.iloc[0] for h,p in results):
        sub={h.能源.iloc[0]:h.sort_values(K).reset_index(drop=True) for h,p in results if h.试验.iloc[0]==label}
        for k,d in sub.items():
            m=sub[TO]
            assert d[K].equals(m[K])
            i,j=r.tri(d)
            b,e,g,f,prev=[r.diff(q,i,j,v) for q,v in [(d,'B'),(d,'E'),(d,'G'),(d,'F'),(m,'F')]]
            assert all((z!=0).all() for z in (b,e,g,f,prev))
            delta={}
            if k==TT:
                np.testing.assert_allclose(d[['B','E','G']],m[['B','E','G']],atol=1e-8,rtol=0)
                delta=dict(过程改序=sum(f!=prev),新增=sum((e==prev)&(e!=f)),抵消=sum((e!=prev)&(e==f)))
            rows.append(dict(试验=label,能源=k,省数=d.province.nunique(),同年省对=len(i),一般至清单=sum(b!=f),
                等比至清单=sum(e!=f),等比至清单率=(e!=f).mean(),燃烧代理可复现=sum((e!=f)&(g==f)),
                代理至清单=sum(g!=f),得分均值=d.F.mean(),**delta))
        v=pd.concat([p for h,p in results if h.试验.iloc[0]==label],ignore_index=True)
        pred.append(r.ev.measure(v,'2018至2022')[1].assign(试验=label))
    folder=OUT/'稳健性'
    write(pd.DataFrame(rows),'同样本反转',folder)
    write(pd.concat(pred,ignore_index=True),'同样本预测',folder)
    for i,nm in enumerate(['同样本历史逐项','同样本预测逐项']):
        write(pd.concat([pair[i] for pair in results],ignore_index=True),nm,folder)
def extension(results):
    folder=OUT/'稳健性'
    z,d=[pd.concat(i,ignore_index=True) for i in zip(*results)]
    assert len(z)==13500 and len(d)==9000
    assert (z.训练截至==z.year-1).all()
    write(z,'重训换资本逐项',folder)
    a=pd.concat([r.ev.measure(b,'2018至2022')[1].assign(检查=k) for k,b in z.groupby('检查')],ignore_index=True)
    write(a,'重训换资本汇总',folder)
    write(d,'单项替回仅诊断',folder)
    write(d.groupby(['能源','方法','替回真实量']).agg(原MAE=('原误差','mean'),事后MAE=('事后误差','mean'),减少=('误差减少','mean'),样本数=('province','size')).reset_index(),'单项替回汇总',folder)
def main():
    trials=[('完整',()),('剔除湘新',('湖南','新疆')),('剔除北京',('北京',)),('剔除晋吉琼',('山西','吉林','海南'))]
    jobs=[(label,k,drop,None) for label,drop in trials for k in SCHEMES]
    jobs.extend((v,k,(),v) for v in ['湖南新版增速','新疆约数低','新疆约数高','冲突旧版','山西新版顺推','晋湘新版顺推','上轮历史'] for k in [TO,TT])
    stage=sys.argv[1] if len(sys.argv)>1 else '全部'
    with ProcessPoolExecutor(max_workers=int(os.environ.get('SBM_WORKERS','8'))) as pool:
        if stage in ['重估','全部']:summarize(list(pool.map(sensitivity,jobs)))
        if stage in ['推广','全部']:extension(list(pool.map(gd.one,itertools.product(SCHEMES,PERIOD))))
if __name__=='__main__':main()
