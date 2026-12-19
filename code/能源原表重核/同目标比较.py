"""交叉更换历史强度特征与计分口径。固定计分目标后分辨新增预测信息和目标变化。"""
from 重跑 import *
OUT=REPORT/'同目标对照'
K=[BR,TO]
def forecast(t):
    train={k:cut(input_data(k),t) for k in K}
    matrices={k:five.learner(train[k],t)[1:] for k in K}
    for j in (0,2):
        u,v=[matrices[k][j] for k in K]
        assert set(np.where((abs(u-v)>1e-12).any(axis=0))[0])=={6}
    a,b=[matrices[k][1] for k in K]
    np.testing.assert_allclose(a[:,:3],b[:,:3])
    np.testing.assert_allclose(a[:,3:].sum(1),b[:,3:].sum(1),rtol=1e-8,atol=1e-12)
    rows=[]
    for goal in K:
        tr=train[goal];ref=peer(tr,t).to_numpy()
        pre=滚动.prior(tr,t);dy=滚动.direct_history(tr,t)[0]
        prev=vyear(tr,t-1);last=data.arr(prev)
        assert len(ref)==30*(t-2014) and tr.index.get_level_values('year').max()<t
        assert len(dy)==30*(t-2015)
        est=[]
        for feature in K:
            X,_,test=matrices[feature]
            Y=matrices[goal][1]
            direct=pre+core.fit_pred(X,dy,test).ravel()
            v=core.recover(last,core.fit_pred(X,Y,test))
            middle=core.frozen(v,ref)
            est.append((feature,'D',direct,None))
            est.append((feature,'R',middle,v[:,4]))
        # 预测全部封存后才读取目标年实绩。
        truth=vyear(input_data(goal),t)
        assert prev.index.equals(truth.index)
        audit=core.frozen(data.arr(truth),ref)
        d=read('全体预测',one_table(goal)).query("规模=='VRS' and 评分=='F' and year==@t")
        for feature,method,score,c in est:
            orig=d[d.方法==method].set_index('province').loc[truth.index]
            np.testing.assert_allclose(orig.实绩分,audit,rtol=0,atol=1e-7)
            if goal==feature:
                np.testing.assert_allclose(orig.预测分,score,rtol=0,atol=1e-7)
            rows.append(pd.DataFrame(dict(能源=goal,强度特征=feature,规模='VRS',评分='F',province=truth.index,
                    year=t,训练截至=t-1,训练行数=len(dy),参照行数=len(ref),方法=method,预测分=score,上年分=pre,实绩分=audit,
                    清单排放=truth.Carbon.values,预测排放=np.nan if c is None else c)))
    return pd.concat(rows,ignore_index=True)
def aggregate(u):
    scores=[];detail=[]
    u['时期']=np.where(u.year<2023,'2018至2022','2023压力检验')
    for (tag,feature),f in u.groupby(['时期','强度特征']):
        d,s,_=ev.measure(f,tag)
        d['排放百分误差绝对值']=(d.预测排放/d.清单排放-1).abs()
        agg=d.groupby(['能源','方法']).排放百分误差绝对值.mean()
        s['排放MAPE']=[agg.loc[(l.能源,l.方法)] for _,l in s.iterrows()]
        s['相对上年降幅']=1-s.得分MAE/s.基准MAE
        scores.append(s.assign(强度特征=feature));detail.append(d)
    v=pd.concat(detail,ignore_index=True)
    rows=[]
    for (tag,k,method),q in v.groupby(['时期','能源','方法']):
        p,b=[q[q.强度特征==ft].set_index(KEY).sort_index() for ft in K]
        assert p.index.equals(b.index) and p.实绩分.equals(b.实绩分)
        for field in ['绝对误差','名次误差']+(['排放百分误差绝对值'] if method=='R' else []):
            dif=p[field]-b[field]
            leave=[dif[dif.index.get_level_values(1)!=year].mean() for year in range(2018,2023)] if tag=='2018至2022' else [np.nan]
            rows.append(dict(时期=tag,计分投入=k,方法=method,指标=field,燃烧特征=p[field].mean(),全社会特征=b[field].mean(),
                          用全社会特征后误差减少=dif.mean(),改善年数=(dif.groupby('year').mean()>1e-10).sum(),改善省数=(dif.groupby('province').mean()>1e-10).sum(),
                          删一年最小改善=min(leave),删一年最大改善=max(leave)))
    write(v,'固定计分逐省年',OUT)
    write(pd.concat(scores,ignore_index=True),'固定计分交叉汇总',OUT)
    write(pd.DataFrame(rows),'固定计分特征收益',OUT)
def paired():
    r=read('同样本预测逐项',DST).query("规模=='VRS' and 评分=='F'")
    rows=[]
    for (tag,k),a in r.groupby(['时期','能源']):
        for m,b in [('R','D'),('R','M'),('N','R'),('Q','N'),('R','上年重算'),('N','上年重算'),('Q','上年重算')]:
            p,q=[a[a.方法==z].set_index(KEY).sort_index() for z in (m,b)]
            assert p.index.equals(q.index) and p.实绩分.equals(q.实绩分)
            for col in ['绝对误差','名次误差']:
                v=q[col]-p[col];y=v.groupby('year').mean();pn=v.groupby('province').mean()
                yrs=((v.sum()-y*30)/(len(v)-30)) if len(y)>1 else pd.Series([np.nan])
                prov=(v.sum()-len(y)*pn)/(len(v)-len(y))
                rows.append(dict(时期=tag,能源=k,方法=m,参照=b,指标=col,本法=p[col].mean(),参照值=q[col].mean(),降幅=v.mean()/q[col].mean(),
                     胜年=sum(y>1e-10),胜省=sum(pn>1e-10),移出一年最小改善=yrs.min(),移出一年最大改善=yrs.max(),移出一省最小改善=prov.min(),移出一省最大改善=prov.max()))
    write(pd.DataFrame(rows),'同口径预测相对变化',OUT)
def carbon():
    detail=[]
    for k in K:
        d=read('滚动基础量预测',one_table(k))
        inp=input_data(k).reset_index()
        u=d.merge(inp[KEY+['Carbon']],on=KEY,validate='m:1')
        u['排放绝对误差']=abs(u.预测燃烧排放-u.Carbon)
        u['排放百分误差绝对值']=u.排放绝对误差/u.Carbon
        u['能源']=k;detail.append(u)
    z=pd.concat(detail,ignore_index=True)
    z['时期']=np.where(z.year<2023,'2018至2022','2023压力检验')
    com=[]
    for (tag,m),q in z.groupby(['时期','方法']):
        a,b=[q[q.能源==k].set_index(KEY).sort_index() for k in K]
        assert a.index.equals(b.index) and a.Carbon.equals(b.Carbon)
        v=a.排放百分误差绝对值-b.排放百分误差绝对值
        y=v.groupby('year').mean()
        leave=((v.sum()-y*30)/(len(v)-30)) if len(y)>1 else pd.Series([np.nan])
        com.append(dict(时期=tag,方法=m,省年=len(a),燃烧MAPE=a.排放百分误差绝对值.mean(),全社会MAPE=b.排放百分误差绝对值.mean(),
                全社会改善百分点=v.mean()*100,全社会胜年=sum(y>1e-10),全社会胜省=sum(v.groupby('province').mean()>1e-10),
                删一年最小改善百分点=leave.min()*100,删一年最大改善百分点=leave.max()*100))
    write(pd.DataFrame(com),'共同排放目标对照',OUT)
def run():
    with ProcessPoolExecutor(max_workers=3)as pool:aggregate(pd.concat(list(pool.map(forecast,range(2018,2024))),ignore_index=True))
    paired();carbon()
    print('同目标交叉预测与时间配对完成')
if __name__=='__main__':run()
