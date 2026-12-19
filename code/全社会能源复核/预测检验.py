from 数据 import *
from 预测含义 import eval_scores
def predicted(job,last_year=2023):
    k,sc,form=job
    x=inputs(k)
    v=geto('滚动基础量预测')
    v=v[v.能源==k].set_index(['year','方法','province']).sort_index()
    f=geto('冻结预测')
    f=f[f.能源==k].set_index(['year','方法','province']).sort_index()
    deltas=[];o=[]
    for t in range(2015,last_year+1):
        h=cut(x,t);ref0=peer(h,t);ref=arr(ref0)
        last=vyear(h,t-1);ids=np.flatnonzero(ref0.index.get_level_values('year')==t-1)
        assert np.array_equal(ref[ids],arr(last)) and len(ref)==30*(t-2014)
        pre=np.array([score(mkr(np.delete(ref,j,0)/ref[j],form),sc,form)[0] for j in ids])
        if t>=2018:
            fits,X,Y,F=oldalgo.learner(h,t)
            labels=np.concatenate(deltas)[:,None]
            assert len(labels)==len(X)==30*(t-2015)
            forecasts={'上年重算':pre,'D':pre+core.fit_pred(X,labels,F)[:,0]}
            for m in ['M','R','H','N','Q','J','S','QH','G','R9']:
                p=v.loc[t,m]
                assert p.index.equals(last.index)
                w=p[['预测人口','预测资本存量','预测能耗','预测实际GDP','预测燃烧排放']].to_numpy()
                assert np.max(abs(w[:,4]/w[:,2]-p.预测碳能比))<1e-10
                if m in ['M','R']:assert np.max(abs(core.recover(arr(last),fits[0 if m=='M' else -1])/w-1))<1e-10
                forecasts[m]=eval_scores(w,ref,sc,form)
                if form=='F' and m in ['M','R','Q']:
                    w0=w.copy();w0[:,4]=w[:,2]*last.Carbon.to_numpy()/last.energy_total.to_numpy()
                    forecasts[m+'沿用碳能比']=eval_scores(w0,ref,sc,form)
            if sc=='VRS' and form=='F':
                for m0,p in f.loc[t].groupby(level='方法'):
                    assert p.droplevel('方法').index.equals(last.index)
                    if m0 in forecasts:assert np.max(abs(forecasts[m0]-p.预测得分.to_numpy()))<1e-7
                    forecasts[m0]=p.预测得分.to_numpy()
        actual=vyear(x,t)
        assert actual.index.equals(last.index)
        avail=actual.energy_total.notna().to_numpy()
        assert avail.all() or (k==TO and t==2023)
        y=np.full(30,np.nan)
        y[avail]=eval_scores(arr(actual)[avail],ref,sc,form)
        if t>=2018:
            for m,est in forecasts.items():
                o.append(pd.DataFrame(dict(规模=sc,评分=form,能源=k,province=last.index,year=t,方法=m,训练截至=t-1,
                    训练行数=len(labels),参照行数=len(ref),预测分=est,上年分=pre,实绩分=y)))
        if t!=last_year:deltas.append(y-pre)
    print(k,sc,form,flush=True)
    return pd.concat(o,ignore_index=True)
def measure(block,tag):
    q=block.copy();ix=['规模','评分','能源','方法']
    for col in ['实绩分','预测分','上年分']:q[col+'名次']=q.groupby(ix+['year'])[col].rank(ascending=False)
    u=q.实绩分-q.上年分;v=q.预测分-q.上年分
    q['实际方向']=sign(u);q['预测方向']=sign(v)
    q['方向命中']=q.实际方向==q.预测方向
    q['绝对误差']=abs(q.实绩分-q.预测分);q['名次误差']=abs(q.实绩分名次-q.预测分名次)
    q['基准误差']=abs(u);q['基准名次误差']=abs(q.实绩分名次-q.上年分名次)
    q['判降']=q.预测方向<0;q['实降']=q.实际方向<0
    q['正确判降']=q.判降&q.实降
    q['正确判升']=(q.预测方向>0)&(q.实际方向>0)
    q['跨界误判']=(q.预测分>1+EPS)!=(q.实绩分>1+EPS)
    q['平方误差']=q.绝对误差**2
    q['优于上年']=q.绝对误差<q.基准误差-EPS
    q['前五']=(q.实绩分名次<=5)&(q.预测分名次<=5)
    def ag(gr):
        a=q.groupby(gr).agg(省年=('year','size'),得分MAE=('绝对误差','mean'),得分MSE=('平方误差','mean'),基准MAE=('基准误差','mean'),名次MAE=('名次误差','mean'),基准名次MAE=('基准名次误差','mean'),
           命中=('方向命中','sum'),实降=('实降','sum'),判降=('判降','sum'),降命中=('正确判降','sum'),升命中=('正确判升','sum'),跨界误判=('跨界误判','sum'),胜上年=('优于上年','sum'),前五=('前五','sum')).reset_index()
        a['方向正确率']=a.命中/a.省年;a['降召回']=a.降命中/a.实降;a['判降低准确率']=a.降命中/a.判降.replace(0,np.nan)
        a['得分RMSE']=np.sqrt(a.得分MSE);a['相对上年改善']=1-a.得分MAE/a.基准MAE
        a['时期']=tag;a['名称']=a.方法.map(FLAG).fillna(a.方法)
        return a
    return q.assign(时期=tag),ag(ix),ag(ix+['year'])
def evaluate(allrows):
    s=geto('省年来源及候选原值').query('year==2023 and 全社会==全社会')
    common=s.province.tolist();strict=s.loc[(s.类别=='地方原表')&(s.province!='山西'),'province'].tolist()
    blocks=[(allrows[allrows.year<2023],'2018至2022')]
    for sub,label in [(common,'2023共同可用'),(strict,'2023地方原表除山西')]:
        blocks.append((allrows[(allrows.year==2023)&allrows.province.isin(sub)],label))
    details,summary,years=[pd.concat(v,ignore_index=True) for v in zip(*[measure(*p) for p in blocks])]
    assert not details.实绩分.isna().any()
    cols=['规模','评分','方法',*KEY]
    prev=tbl('不同评分预测复查逐项').set_index(cols)
    cur=details.query("能源==@BR and year<2023").set_index(cols)
    commonidx=prev.index.intersection(cur.index)
    assert len(commonidx)>=6300 and abs(prev.loc[commonidx,['预测分','实绩分','上年分']]-cur.loc[commonidx,['预测分','实绩分','上年分']]).max().max()<1e-7
    put(summary,'预测比较');put(years,'分年预测比较');put(details,'同样本预测逐项')
    # 同一物理量的跨方案误差，避免以评分变化代替实际排放预测效果
    v=geto('滚动基础量预测')
    results=[]
    for k,q in v.groupby('能源'):
        r=inputs(k).reset_index()
        a=q.merge(r,on=KEY,validate='m:1')
        for sub,label in [(a[a.year<2023],'2018至2022'),(a[a.year==2023],'2023全部排放可得')]:
            for m,w in sub.groupby('方法'):
                for y,est in zip(['Population','Capital','GDP_constant','energy_total','Carbon'],['预测人口','预测资本存量','预测实际GDP','预测能耗','预测燃烧排放']):
                    if label.startswith('2023') and y=='energy_total':continue
                    results.append(dict(能源=k,时期=label,方法=m,目标=y,省年=len(w),MAE=abs(w[y]-w[est]).mean(),MAPE=abs(w[est]/w[y]-1).mean()))
    put(pd.DataFrame(results),'基础量误差')
if __name__=='__main__':
    with Pool(max_workers=3) as ex:
        data=list(ex.map(predicted,[(k,s,f) for k in [BR,TO] for s in SCALES for f in FORMS]))
    o=pd.concat(data,ignore_index=True)
    put(o,'全体预测未配对')
    evaluate(o)
