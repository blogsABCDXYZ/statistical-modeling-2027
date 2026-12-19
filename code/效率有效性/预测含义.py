"""重放旧方案。三种评分分别重建历史标签，绝不以 2014—2022 全期得分训练。"""
from 基础 import *
from 公共 import oldalgo,cut,peer,vyear
def eval_scores(points,ref,scale,form):
    return np.array([score(mkr(ref/x,form),scale,form)[0] for x in points])
def one(arg):
    scale,form=arg
    x=mainx()
    pred=read('封存五项',AN).set_index(['方法',*KEY]).sort_index()
    # 历史标签是与本省上年剔除自身重评分之差。所有参照行的年份至多为目标年减一。
    delta=[];out=[];aux=[]
    for t in range(2015,2023):
        h=cut(x,t)
        r=peer(h,t);ref=arr(r)
        assert r.index.get_level_values('year').max()==t-1 and len(ref)==30*(t-2014)
        last=vyear(h,t-1)
        ids=np.flatnonzero(r.index.get_level_values('year')==t-1)
        assert np.array_equal(ref[ids],arr(last))
        prev=np.array([score(mkr(np.delete(ref,j,0)/ref[j],form),scale,form)[0] for j in ids])
        if t>=2018:
            fits,X,Y,F=oldalgo.learner(h,t)
            dtrain=np.concatenate(delta)[:,None]
            assert len(dtrain)==len(X)==30*(t-2015)
            direct=prev+core.fit_pred(X,dtrain,F)[:,0]
            methods={'D':direct,'上年重算':prev}
            for tag in ['M','R','H','N','Q']:
                v=pred.loc[tag].xs(t,level='year')
                assert v.index.equals(last.index)
                hat=v[['预测人口','预测资本存量','预测燃烧能耗','预测实际GDP','预测燃烧排放']].to_numpy()
                assert np.allclose(hat[:,4]/hat[:,2],v.预测碳能比,atol=1e-14)
                if tag in ['R','M']:
                    rec=core.recover(arr(last),fits[-1 if tag=='R' else 0])
                    assert np.max(abs(rec/hat-1))<1e-10
                methods[tag]=eval_scores(hat,ref,scale,form)
                if form=='F':
                    fix=hat.copy()
                    fix[:,4]=hat[:,2]*last.Carbon.to_numpy()/last.energy_total.to_numpy()
                    methods[tag+'沿用碳能比']=eval_scores(fix,ref,scale,form)
        # 目标年实绩到此才用于评价及进入下一轮历史。
        actual=vyear(x,t)
        assert actual.index.equals(last.index)
        real=eval_scores(arr(actual),ref,scale,form)
        if t>=2018:
            for k,p in methods.items():
                out.append(pd.DataFrame(dict(规模=scale,评分=form,province=last.index,year=t,方法=k,
                        参照行数=len(ref),历史末年=t-1,训练行数=len(dtrain),实绩分=real,上年分=prev,预测分=p)))
            if form=='F' and scale=='VRS':
                for tag in ['M','R','H','N','Q']:
                    v=pred.loc[tag].xs(t,level='year')
                    vals=np.array([v.预测碳能比,v.预测燃烧排放,v.预测燃烧排放/v.预测实际GDP]).T
                    def cq(b):return np.array([b.Carbon/b.energy_total,b.Carbon,b.Carbon/b.GDP_constant]).T
                    for q,(a,b,c) in enumerate(zip(cq(actual).T,cq(last).T,vals.T)):
                        for m,est in [(tag,c),('沿用上年',b)]:
                            if m=='沿用上年' and tag!='M':continue
                            aux.append(pd.DataFrame(dict(province=last.index,year=t,指标=['碳能比','燃烧排放','碳强度'][q],
                                  方法=m,实绩=a,上年=b,预测=est)))
        delta.append(real-prev)
    return pd.concat(out),pd.concat(aux) if aux else None
def stats(t):
    y=sign(t.实绩分-t.上年分,1e-9);p=sign(t.预测分-t.上年分,1e-9)
    return dict(省年=len(t),得分MAE=t.绝对误差.mean(),名次MAE=t.名次误差.mean(),方向命中=(y==p).sum(),
                下降=(y<0).sum(),识别下降=((y<0)&(p<0)).sum(),判降=(p<0).sum(),上升=(y>0).sum(),判升=(p>0).sum())
def run():
    with Pool(4) as pool:q=list(pool.map(one,[(s,f) for s in SCALES for f in FORMS]))
    a=pd.concat([r[0] for r in q],ignore_index=True)
    g=['规模','评分','方法']
    assert not a.duplicated(g+KEY).any()
    for k in ['实绩分','预测分']:
        a[k+'名次']=a.groupby(g+['year'])[k].rank(ascending=False)
    a['绝对误差']=abs(a.实绩分-a.预测分)
    a['名次误差']=abs(a.实绩分名次-a.预测分名次)
    b=a[(a.规模=='VRS')&(a.评分=='F')].merge(read('效率逐项',AN),on=['方法',*KEY],validate='1:1',suffixes=['','原'])
    assert len(b)==7*150
    for lhs,rhs in [('实绩分','核算得分'),('预测分','预测得分'),('上年分','上年分原'),('名次误差','名次误差原')]:
        assert abs(b[lhs]-b[rhs]).max()<1e-7,(lhs,rhs)
    export(a,'不同评分预测复查逐项')
    result=[]
    for ks,z in a.groupby(g):
        assert len(z)==150
        for yr,p in [('全期',z),*list(z.groupby('year'))]:result.append(dict(zip(g,ks),年份=yr,**stats(p)))
    export(pd.DataFrame(result),'不同评分预测复查')
    s=pd.concat([x for _,x in q if x is not None],ignore_index=True)
    assert len(s)==3*6*150
    val=[]
    for (k,j),t in s.groupby(['指标','方法']):
        y=sign(t.实绩-t.上年,1e-12);p=sign(t.预测-t.上年,1e-12)
        val.append(dict(指标=k,方法=j,个数=len(t),平均绝对对数误差百分数=100*abs(np.log(t.预测/t.实绩)).mean(),实际下降=(y==-1).sum(),
                        方向命中=(y==p).sum(),识别下降=((p==-1)&(y==-1)).sum(),实际上升=(y==1).sum()))
    export(s,'碳指标预测复查逐项')
    export(pd.DataFrame(val),'碳指标预测复查')
    print('逐年历史预测复核通过',len(b),'逐项',len(a))
if __name__=='__main__':run()
