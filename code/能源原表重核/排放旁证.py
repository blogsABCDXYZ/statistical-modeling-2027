"""同一外部排放与同一组控制量下，比较等比、燃烧量代理和清单得分之差。仅做事后效度诊断。"""
from 重跑 import BR,TO,CACHE,combine,DST,read,write,REPORT,KEY
import numpy as np
import pandas as pd
OUT=REPORT/'核对'
GRIDS=['五类中心','五类交叠','含转化中心','含转化交叠']
CONTROLS={'原口径':None,'固定燃烧':[BR],'固定全社会':[TO],'同时控制':[BR,TO]}
def one(q,k,mode,sc,subset):
    results=[]
    fields=['Population','Capital','GDP_constant']+(CONTROLS[mode] or [k])
    for year,g in q.groupby('year'):
        X=np.log(g[fields].to_numpy(dtype=float))
        X=np.column_stack([np.ones(len(X)),(X-X.mean(axis=0))/X.std(axis=0)])
        assert np.linalg.matrix_rank(X)==X.shape[1]
        p=g[['F','E','G','B']].to_numpy()
        y=-np.log(g[GRIDS].to_numpy())
        z=np.column_stack([y,p])
        rv=z-X@np.linalg.lstsq(X,z,rcond=None)[0]
        f,e,a,b=rv[:,4:].T
        np.testing.assert_allclose(f-e,(f-a)+(a-e),atol=1e-12)
        for j,target in enumerate(GRIDS):
            t=rv[:,j]
            def corr(v):
                if np.linalg.norm(v)<1e-12:return np.nan
                return np.dot(t,v)/np.linalg.norm(t)/np.linalg.norm(v)
            def component(v):
                return np.dot(t,v)/np.linalg.norm(t)/np.linalg.norm(f-e)
            total=corr(f-e);gpart=component(a-e);fpart=component(f-a)
            assert abs(gpart+fpart-total)<1e-10
            results.append(dict(能源=k,规模=sc,控制组=mode,省集=subset,year=year,样本=len(g),网格=target,一般=corr(b),等比=corr(e),
                燃烧代理=corr(a),清单=corr(f),清单减等比=total,燃烧减等比=corr(a-e),清单减燃烧=corr(f-a),
                燃烧减等比同分母=gpart,清单减燃烧同分母=fpart))
    return results
def main():
    src=read('共同前沿明细',DST)
    detail=[]
    for sc,z in src.groupby('规模'):
        both=z.pivot(index=KEY,columns='能源',values='energy_total').reset_index()
        for k,d in z.groupby('能源'):
            q=combine(d,CACHE).merge(both,on=KEY,validate='1:1')
            assert len(q)==270 and q[GRIDS].gt(0).all().all()
            np.testing.assert_allclose(q[k],q.energy_total,rtol=1e-12)
            for subset,missing in [('全样本',[]),('不含湘新',['湖南','新疆']),('不含北京',['北京'])]:
                keep=q[~q.province.isin(missing)]
                for mode in CONTROLS:detail.extend(one(keep,k,mode,sc,subset))
    t=pd.DataFrame(detail)
    # 原口径与既有条件排放结果逐个年份逐个网格重合。
    u=read('条件排放',DST).rename(columns={'排放口径':'网格'}).query("网格!='Carbon'")
    v=t.query("省集=='全样本' and 控制组=='原口径'").merge(u,on=['能源','规模','year','网格'],validate='1:1')
    assert len(v)==len(u)==144
    for x,y in zip(('一般','等比','清单','清单减等比'),('B偏相关','E偏相关','F偏相关','实际减等比分差偏相关')):
        np.testing.assert_allclose(v[x],v[y],atol=1e-10)
    write(t,'同控制排放旁证逐年',OUT)
    cols=['一般','等比','燃烧代理','清单','清单减等比','燃烧减等比','清单减燃烧','燃烧减等比同分母','清单减燃烧同分母']
    gr=['能源','规模','控制组','省集','网格']
    agg=t.groupby(gr)[cols].mean().join(t.groupby(gr).agg(年数=('year','size'),
        正向年份=('清单减等比',lambda x:sum(x>0)),清单减燃烧正向年份=('清单减燃烧',lambda x:sum(x>0)),
        删一年最小=('清单减等比',lambda x:(x.sum()-x.max())/(len(x)-1)),
        删一年最大=('清单减等比',lambda x:(x.sum()-x.min())/(len(x)-1)))).reset_index()
    assert agg.年数.eq(9).all()
    write(agg,'同控制排放旁证均值',OUT)
    print(agg.query("网格=='五类中心' and 规模=='VRS' and 省集=='全样本'").round(5).to_string(index=False))
if __name__=='__main__':main()

