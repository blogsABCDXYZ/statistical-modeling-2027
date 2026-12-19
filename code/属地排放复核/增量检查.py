"""新增水泥排放的边际影响，异常值定位，固定评分目标的事后对照。"""
from 三方案 import *
S=OUT/'稳健性'
def check_variants(label):
    x=inputs(TT);orig=inputs(TO)
    sh='上海'
    if label=='中点反事实':
        # 仅排查单个零值的杠杆效应，未来年份不能用于历史预测。
        m=x.Carbon-orig.Carbon
        x.loc[(sh,2017),'Carbon']+=(m[sh,2016]+m[sh,2018])/2
    elif label=='文献重叠期':
        for t in range(2016,2020):x.loc[(sh,t),'Carbon']=orig.loc[(sh,t),'Carbon']
    elif label=='零过程上限测试':
        for t in range(2016,2023):x.loc[(sh,t),'Carbon']=orig.loc[(sh,t),'Carbon']
    else:raise ValueError(label)
    v=sn.branch(x,TT).sort_values(K)
    def basehist(k):return get(k,'共同前沿明细').query("规模=='VRS'").sort_values(K)
    b=basehist(TO);c=basehist(TT)
    assert v[K].reset_index(drop=True).equals(b[K].reset_index(drop=True))
    i,j=r.tri(v)
    e,f,g,h=[r.diff(q,i,j,u) for q,u in [(v,'E'),(v,'F'),(b,'F'),(c,'F')]]
    return dict(试验=label,等比至清单=sum(e!=f),过程改序=sum(f!=g),较原属地改序=sum(h!=f),
         最大分差=max(abs(v.F.values-c.F.values)),名次变化=sum(v.F名次.values!=c.F名次.values))
def stage():
    x,y=[inputs(k).query('year>=2014') for k in [TO,TT]]
    a,b=x[r.core.fields].values,y[r.core.fields].values
    assert (a[:,:4]==b[:,:4]).all() and len(a)==270
    scores=[]
    for j,key in enumerate(x.index):
        z=[]
        for pt,ref in [(a,a),(b,a),(a,b),(b,b)]:
            val,_,which=r.core.sb(pt[j],np.delete(ref,j,axis=0),details=True)
            z.extend([val,which])
        scores.append([*key,*z])
    t=pd.DataFrame(scores,columns=K+['原分','原阶段','仅改本省年','本省年阶段','仅改参照','参照阶段','新分','新阶段'])
    t['本省年效应']=(t.仅改本省年-t.原分+t.新分-t.仅改参照)/2
    t['参照效应']=(t.仅改参照-t.原分+t.新分-t.仅改本省年)/2
    t['净变化']=t.新分-t.原分
    t['切换阶段']=t.原阶段!=t.新阶段
    assert np.max(abs(t.本省年效应+t.参照效应-t.净变化))<1e-10
    for k,col in [(TO,'原分'),(TT,'新分')]:
        q=get(k,'省年历史评分').sort_values(K)
        np.testing.assert_allclose(q.得分,t[col],atol=1e-7,rtol=0)
    write(t,'本省变化与参照变化',S)
def control(t):
    # 固定属地目标。用同年份B预测的燃烧量按上年两种排放之比换算，和直接预测C对照。
    tr={k:r.cut(inputs(k),t) for k in SCHEMES}
    mats={k:r.five.learner(s,t)[1:] for k,s in tr.items()}
    for j in [0,2]:
        np.testing.assert_allclose(mats[TO][j],mats[TT][j],atol=1e-12,rtol=0)
        assert set(np.where((abs(mats[TO][j]-mats[BR][j])>1e-12).any(axis=0))[0])=={6}
    np.testing.assert_allclose(mats[TO][1][:,:4],mats[TT][1][:,:4],atol=1e-11,rtol=0)
    out=[]
    for target in SCHEMES:
        s=tr[target];ref=r.peer(s,t).to_numpy()
        last=r.vyear(s,t-1);y=r.滚动.direct_history(s,t)[0];pre=r.滚动.prior(s,t)
        assert len(ref)==30*(t-2014) and len(y)==30*(t-2015)
        test=[]
        for feature in [BR,TO]:
            X,_,F=mats[feature];Y=mats[target][1]
            test.append((feature+'特征','D',pre+r.core.fit_pred(X,y,F).ravel(),None))
            pred=r.core.recover(r.data.arr(last),r.core.fit_pred(X,Y,F))
            test.append((feature+'特征','R',r.core.frozen(pred,ref),pred[:,4]))
        for k in ([TO,TT] if target!=BR else [BR]):
            pred=get(k,'滚动基础量预测').query('year==@t')
            z=r.vyear(tr[k],t-1)
            assert z.index.equals(last.index)
            for m in ['R','M','N','Q']:
                w=pred[pred.方法==m].set_index('province').loc[last.index]
                v=w[['预测人口','预测资本存量','预测能耗','预测实际GDP','预测口径内排放']].values.copy()
                v[:,4]*=last.Carbon.values/z.Carbon.values
                test.append(('本组模型' if k==target else '另一组按上年排放比换算',m,r.core.frozen(v,ref),v[:,4]))
        actual=r.vyear(inputs(target),t)
        assert actual.index.equals(last.index)
        truth=r.core.frozen(r.data.arr(actual),ref)
        check=get(target,'全体预测').query("规模=='VRS' and 评分=='F' and year==@t")
        for variant,m,v,c in test:
            h=check[check.方法==m].set_index('province').loc[last.index]
            np.testing.assert_allclose(truth,h.实绩分,atol=1e-7,rtol=0)
            if variant in ('本组模型',(BR if target==BR else TO)+'特征'):
                np.testing.assert_allclose(v,h.预测分,atol=1e-7,rtol=0)
            out.append(pd.DataFrame(dict(能源=target,对照=variant,year=t,province=last.index,方法=m,规模='VRS',评分='F',训练截至=t-1,
                实绩分=truth,上年分=pre,预测分=v,排放相对绝对误差=abs(c/actual.Carbon.values-1) if c is not None else np.nan)))
    return pd.concat(out,ignore_index=True)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=6) as pool:
        tests=list(pool.map(check_variants,['中点反事实','文献重叠期','零过程上限测试']))
        write(pd.DataFrame(tests),'上海原值敏感性',S)
        frames=pd.concat(list(pool.map(control,PERIOD)),ignore_index=True)
    write(frames,'固定目标逐项',S)
    frame=[]
    for name,g in frames.groupby('对照'):
        u=r.ev.measure(g,'2018至2022')[1]
        u=u.merge(g.groupby(['能源','方法']).排放相对绝对误差.mean().reset_index(),on=['能源','方法'],validate='1:1')
        frame.append(u.assign(对照=name))
    write(pd.concat(frame,ignore_index=True),'固定目标汇总',S)
    stage()
    print('固定目标、上海情景和评分阶段核验通过')
