"""在主结果之后做的解释性核对。固定省均碳能比只用来分解历史差异。"""
from 基础 import *
from 分项对照 import compare, level
from 效度旁证 import combine, residual, corr
from 网格来源 import CACHE

def fixed(d):
    a=np.log(100*d.Carbon/d.energy_total)
    m=a.mean()
    region=a.groupby(d.province).transform('mean')-m
    year=a.groupby(d.year).transform('mean')-m
    r=a-m-region-year
    cols={'省际长期差异':region,'年度共同变化':year,'省年剩余项':r}
    den=(a-m)@(a-m)
    stats=[]
    for k,v in cols.items():
        assert abs(v.mean())<1e-10
        stats.append(dict(成分=k,离差平方和=v@v,比重=v@v/den,均方根=np.sqrt(v@v/len(a))))
    assert abs(sum(t['比重'] for t in stats)-1)<1e-10
    return pd.DataFrame(stats),np.exp(m+region)/100

def evaluate(sc):
    d=tbl('主对照逐省年')
    q=d.loc[d.规模==sc,[*KEY,*KLE,'规模','B','E','F','单项最小排放比']].reset_index(drop=True)
    stat,r=fixed(q)
    a=arr(q)
    u=a.copy()
    u[:,4]=r.to_numpy()*u[:,2]
    z=[]
    for i,(x,y) in enumerate(zip(a,u)):
        v=np.delete(u,i,axis=0)/y
        exact=a/x
        f=score(v,sc,'F')[0]
        ratio=dependent(exact,sc)
        assert abs(ratio-q.单项最小排放比.iloc[i])<1e-8
        equal=dependent(mkr(exact,'E'),sc)
        own=dependent(u/y,sc)
        # 保留自身时，本省年新排放上限对应的最低排放比恰为 min(原比/0.99,1)。
        # 任意包含自身的凸组合都不能比可行的非自身组合更低。CRS 下自重 < 1 时可将其余权重归一。
        aa=exact.copy();aa[:,4]/=.99;aa[i,4]=1.
        test=dependent(aa,sc)
        assert abs(test-min(1.,ratio/.99))<TOL
        z.append(dict(省均比得分=f,单项等比=equal,单项省均比=own,单项清单=ratio,单项降碳后=test,省均碳能比=r.iloc[i]*100))
    q=pd.concat([q,pd.DataFrame(z)],axis=1)
    for k in ['单项清单','单项等比','单项省均比','单项降碳后']:
        q.loc[abs(q[k]-1)<EPS,k]=1.
    assert np.array_equal(q.单项清单==1,q.单项最小排放比==1)
    assert (abs(q.单项清单-q.单项最小排放比)<EPS).all()
    q=q.drop(columns='单项最小排放比')
    data=[]
    for spec,s,m,f in [('两阶段','E','省均比得分','F'),('单项','单项等比','单项省均比','单项清单')]:
        sft=level(q,[s,m,f])
        for left,right in [(s,m),(m,f),(s,f)]:
            data.append(dict(规模=sc,方法=spec,同省升降反转=(sign(sft[left+'差'])*sign(sft[right+'差'])<0).sum(),
                             仅一端持平=((sign(sft[left+'差'])==0)^(sign(sft[right+'差'])==0)).sum(),
                             **compare(q,left,right)))
    boundary=(q.单项清单>1-EPS)
    dlt=q.单项降碳后/q.单项清单-1
    z=level(q,['单项清单','单项等比','F'])
    rising=(z.强度差>0)&(z.Carbon差>0)
    stats=dict(规模=sc,单项前沿=boundary.sum(),排放降低后得分上升=(dlt>EPS).sum(),单项相对变化百分数中位数=100*dlt.median(),
               单项同升=((z.单项清单差>EPS)&rising).sum(),与主同升交集=((z.单项清单差>EPS)&(z.F差>EPS)&rising).sum(),
               统一比后同升=((z.单项等比差>EPS)&rising).sum(),
               统一比后同升交集=((z.单项等比差>EPS)&(z.单项清单差>EPS)&rising).sum(),
               **compare(q,'F','单项清单'))
    return q,data,stats
def base():
    stat,r=fixed(frame())
    export(stat,'碳能比离差分解')
    with Pool(2) as pool:items=list(pool.map(evaluate,SCALES))
    d=pd.concat([x for x,_,_ in items],ignore_index=True)
    export(d,'单项排放与省均比逐省年')
    export(pd.DataFrame([k for _,v,_ in items for k in v]),'碳能比省际与跨年对照')
    export(pd.DataFrame([x for _,_,x in items]),'最小排放比核对')
    print('比重',stat.比重.round(5).tolist())
def links(wd=CACHE):
    scores=tbl('单项排放与省均比逐省年')
    x=tbl('主对照逐省年')
    s=[]
    for sc in SCALES:
        d=combine(x[x.规模==sc],wd).merge(scores[['规模',*KEY,'单项等比','单项清单','省均比得分']],on=['规模',*KEY],validate='1:1')
        assert len(d)==270
        for kind,f,e in [('两阶段','F','E'),('单项','单项清单','单项等比')]:
            for target in ['Carbon','五类中心','五类交叠','含转化中心','含转化交叠']:
                if target not in d:continue
                yrs=[]
                for y,t in d.groupby('year'):
                    prod=t.GDP_constant/t[target]
                    X=np.log(t[KLE[:4]].to_numpy())
                    res=residual(-np.log(t[target].to_numpy()),X)
                    def adj(value):return corr(residual(value.to_numpy(),X),res)
                    v=dict(规模=sc,方法=kind,对照排放=target,年份=y,
                           等比与碳生产率秩相关=rho(t[e],prod),清单与碳生产率秩相关=rho(t[f],prod),
                           增量秩相关=rho(t[f],prod)-rho(t[e],prod),等比与低排放偏相关=adj(t[e]),
                           清单与低排放偏相关=adj(t[f]),分差与低排放偏相关=adj(t[f]-t[e]))
                    yrs.append(v);s.append(v)
                v=pd.DataFrame(yrs)
                s.append(dict(规模=sc,方法=kind,对照排放=target,年份='年均',**v.iloc[:,4:].mean().to_dict()))
    export(pd.DataFrame(s),'最小排放比与外部核对')
if __name__=='__main__':
    base()
    links(CACHE if WITH_GRID else None)
