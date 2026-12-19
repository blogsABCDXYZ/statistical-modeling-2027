"""未来扰动、内层验证独立还原及旧基准复现，只读已落盘的预测。"""
import 预测 as algo
from 共用 import *
def eqmax(a,b):
    assert list(a.columns)==list(b.columns) and a.shape==b.shape
    mx=0.
    for k in a:
        if pd.api.types.is_numeric_dtype(a[k]):
            u=a[k].astype(float)-b[k].astype(float)
            assert np.isfinite(u).all(),k
            mx=max(mx,abs(u).max())
        else:assert a[k].to_list()==b[k].to_list(),k
    return mx
def testyear(t):
    x=panel()
    if t==2023:x=stress(x)
    dst=OUT if t<2023 else TEST
    y=x.copy();ii=years(y)>=t
    rng=np.random.default_rng(1820+t)
    y.loc[ii]=y.loc[ii]*np.exp(rng.normal(0,.05,size=y.loc[ii].shape))
    # 复用主入口的时间切片，改动目标年全部原始面板列。与未改动的落盘预测直接比较。
    current=algo.do_one((t,cut(y,t)))
    dif=[]
    for f,v,yr in zip(['封存_预测量','封存_得分','逐项选法与权重','内层逐年损失','内层时间清单'],current,['year','year','预测年','预测年','预测年']):
        hist=get(f,dst);orig=hist[hist[yr].eq(t)].reset_index(drop=True)
        dif.append(eqmax(orig,v))
    real=algo.derive(y,t).核算得分
    base=get('核算值与上期值',dst).query('year==@t').reset_index(drop=True).核算得分
    delta=np.abs(real-base)
    assert max(dif)<1e-9 and delta.max()>.001
    return [t,int(ii.sum()),len(current[1]),*dif,delta.max(),(delta>1e-9).sum()]
def inner_independent():
    # 独立整理滞后特征并以 BFGS 优化 Huber 岭，含每个内外层预测年份。
    z=panel()
    fut=z.xs(2022,level=1).reset_index().assign(year=2023).set_index(KEY)
    a=pd.concat([z,fut]).sort_index()
    F,Y=core.forecast_frame(a)
    results=[]
    for yr in range(2016,2024):
        x=cut(z,yr)
        fv=core.period(F,2015,yr-1)
        gy=Y.loc[fv.index]
        test=F.xs(yr,level=1)
        p,info=core.second_fit(fv.values,gy.values,test.values)
        v,xt,yt,tt=algo.learner(x,yr)
        assert np.allclose(xt[0],fv.loc[(test.index[0],2015)]) and np.allclose(tt,test)
        opt=max(a0[-1]for a0 in info)
        trend=gy.loc[gy.index.get_level_values(1)>=yr-3].groupby(level=0).mean().values
        assert np.allclose(v[2],trend,atol=1e-11)
        assert np.allclose(v[0],gy.median().values) and np.allclose(v[3],gy.xs(yr-1,level=1).values)
        gap=np.max(np.abs(p-v[4]))
        assert gap<1e-7
        results.append([yr,len(fv),gap,opt])
    save(pd.DataFrame(results,columns=['预测年','训练省年数','增量解最大绝对差','独立解最大梯度']),'内外层双解核对',QA)
def run():
    locked()
    for dst in [OUT,TEST]:
        for row in get('预测文件指纹',dst).itertuples(index=False):assert digest(ROOT/row.文件)==row.SHA256
    with ProcessPoolExecutor(max_workers=3) as ex:fs=list(ex.map(testyear,range(2018,2024)))
    df=pd.DataFrame(fs,columns=['目标年','改动省年','预测行数','基础量最大变化','得分最大变化','权重损失最大变化','内层逐年差','时间清单差','事后核算最大变化','事后核算分变化省数'])
    save(df,'未来扰动复算',QA)
    inner_independent()
    st=pd.read_csv(BASE/'各方案滚动预测.csv')
    prev=st.query('方案=="五经普与配套清单" and 评分=="原SBM"')
    mapping=dict(M='同窗五项中位数',Z='上年五项不变',T='三年趋势',R='分步同窗八项',直预='直接同窗八项',沿分='沿用上年')
    matched=[]
    for dst in [OUT,TEST]:
        v=get('效率名次方向逐项',dst)
        for k,orig in mapping.items():
            left=v[v.方法==k].set_index(KEY).sort_index()
            right=prev[prev.方法==orig].set_index(KEY).loc[left.index]
            a,b,c=[max(abs(left[i]-right[j])) for i,j in [('核算得分','核算'),('预测得分','预测'),('上年分','上年分')]]
            assert max(a,b,c)<1e-7
            matched.append([dst.name,k,orig,len(left),a,b,c])
        u=get('逐项选法与权重',dst)
        assert np.allclose(u[['权重'+k for k in SEEDS]].sum(axis=1),1) and (u.内层末年==u.预测年-1).all()
        w=get('内层时间清单',dst)
        assert (w.预测年>w.内层验证年).all() and (w.内层验证年>w.内层训练末年).all() and (w.训练行==30*(w.内层验证年-2015)).all()
        p=get('封存_预测量',dst)
        assert np.allclose(p.预测燃烧排放,p.预测燃烧能耗*p.预测碳能比)
        assert not v.duplicated(KEY+['方法']).any() and v.groupby(['year','方法']).size().eq(30).all()
        for col in ['核算得分名次','预测得分名次']:
            assert v.groupby(['year','方法'])[col].sum().eq(465).all()
    save(pd.DataFrame(matched,columns=['分区','方法','旧名称','样本','核算最大差','预测最大差','上年分最大差']),'既有底稿数值复现',QA)
    print(df.to_string(index=False))
    print('基准最大差',np.max(np.array(matched)[:,4:].astype(float)))
if __name__=='__main__':run()
