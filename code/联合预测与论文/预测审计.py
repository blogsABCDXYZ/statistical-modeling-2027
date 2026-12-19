"""晚期和未来数据扰动。核对同窗旧预测、政策信息发布时间、排序、五项还原、联合情景与聚合指标。"""
from 公共 import *
import 滚动 as model
from scipy.stats import rankdata
def verify_year(t):
    p=mainx()
    where=AN if t<2023 else PO
    a=external()
    if t==2023:p=stress(p)
    v=p.copy()
    rg=np.random.default_rng(40739+t)
    v.loc[years(v)>=t]*=np.exp(rg.normal(0,.05,v.loc[years(v)>=t].shape))
    b=a.copy()
    b.loc[b.index>t]+=rg.normal(0,.1,len(b.loc[b.index>t]))
    compare=model.predict(cut(v,t),t,b.loc[:t])
    mx=[]
    for name,r in zip(model.OUTPUTS,compare):
        src=read(name,where)
        key='预测年' if '预测年'in src else 'year'
        ss=src[src[key]==t].reset_index(drop=True)
        assert list(r.columns)==list(ss.columns) and r.shape==ss.shape,(name,ss.shape,r.shape)
        d=0.
        for col in r:
            if pd.api.types.is_numeric_dtype(ss[col]):
                diff=np.max(abs(ss[col].astype(float).values-r[col].astype(float).values))
                assert np.isfinite(diff)and diff<1e-8,(name,col,diff)
                d=max(d,diff)
            else:assert r[col].tolist()==ss[col].tolist()
        mx.append(d)
    m1=oldalgo.derive(p,t).核算得分
    m2=oldalgo.derive(v,t).核算得分
    assert (abs(m1-m2)>1e-8).all()
    # 正向对照。只干预上一年已经公布的当年预测，纯面板模型不应该发生变化。
    c=a.loc[:t].copy();c.loc[t]+=.01
    j=model.components(cut(p,t),t,c,dual=False)[0]
    prior=compare[0]
    for k in ['R','J','H','QH','G','Q','N']:
        delta=j[k][:,2]-prior[prior.方法==k].增量实际GDP.to_numpy()
        assert np.allclose(delta,.01 if k in ['G','Q','N'] else 0,atol=1e-10)
    return dict(目标年=t,省级信息末年=t-1,外部预测发布年=t-1,省级受扰动行数=sum(years(v)>=t),
                后续预期扰动数=sum(b.index>t),五项差=mx[0],得分差=mx[1],区间差=mx[2],情景差=mx[-1],九项文件最大差=max(mx),
                核算变化省数=sum(abs(m1-m2)>1e-8),原始得分预测数=len(compare[1]),情景评分数=len(compare[-1]),前期可得宏观量干预='通过')
def verify():
    checklock()
    with ProcessPoolExecutor(max_workers=4)as pool:a=list(pool.map(verify_year,range(2018,2024)))
    dump(a,'省级实绩和后续宏观预测扰动',AUD)
    base={'R':'R','D':'直预','M':'M','S':'S','上年重算':'沿分','上轮得分':'旧分','得分等权':'分均'}
    orig=[]
    def close(a,b):np.testing.assert_allclose(a,b,rtol=1e-9,atol=1e-9,equal_nan=False)
    for where,prev in [(AN,OUT),(PO,TEST)]:
        z=read('效率逐项',where);f=read('封存五项',where);s=read('情景全记录',where)
        ii=read('封存区间',where);a=read('效率名次方向逐项',prev)
        assert not z.duplicated(KEY+['方法']).any()
        for k,label in base.items():
            cc=['核算得分','预测得分','上年分','预测得分名次','核算得分名次','实际方向','预测方向']
            j=z[z.方法==k].set_index(KEY).sort_index()[cc]
            r=a[a.方法==label].set_index(KEY).sort_index()[cc]
            assert j.index.equals(r.index);close(j.values,r.values)
            orig.append(dict(分区=where.name,方法=k,样本=len(j),最大差=abs(j.values-r.values).max()))
        t=read('效率总表',where).set_index('方法')
        for (yr,k),g in z.groupby(['year','方法']):
            assert len(g)==30
            for col in ['核算得分','预测得分']:close(g[col+'名次'],rankdata(-g[col]))
            for typ,col in [('实际方向','核算得分'),('预测方向','预测得分')]:
                e=g[col]-g.上年分
                close(np.sign(e.mask(e.abs()<=1e-9,0)),g[typ])
        for k,g in z.groupby('方法'):
            close((g.预测得分-g.核算得分).abs().mean(),t.loc[k,'得分MAE'])
            close((g.预测得分名次-g.核算得分名次).abs().mean(),t.loc[k,'名次MAE'])
            if k not in ['上轮得分','上年重算']:
                close((g.实际方向==g.预测方向).mean(),t.loc[k,'方向准确率'])
                close(((g.实际方向<0)&(g.预测方向<0)).sum(),t.loc[k,'下降判对'])
                close(((g.实际方向>0)&(g.预测方向<0)).sum(),t.loc[k,'误报下降'])
        close(f.预测燃烧排放,f.预测燃烧能耗*f.预测碳能比)
        close(f[f.方法=='Q'].预测实际GDP,f[f.方法=='G'].预测实际GDP)
        t0=read('分项总表',where).set_index(['方法','基础量'])
        for k,g in read('基础量逐项',where).groupby(['方法','基础量']):
            close(t0.loc[k,'平均绝对对数误差'],abs(np.log(g.预测量)-np.log(g.核算量)).mean()*100)
            close(t0.loc[k,'MAPE百分数'],abs(1-g.预测量/g.核算量).mean()*100)
        m=ii.set_index(KEY+['方法'])
        for k,h in s.groupby(KEY+['方法']):
            close(np.quantile(h.情景得分,[.1,.5,.9]),m.loc[k,['下十分位','中位数','上十分位']].values)
            assert len(h)==(k[1]-2016)*30
        u=read('训练时间核对',where)
        assert (u.最后训练年+1==u.误差对应年).all() and (u.误差对应年<u.预测年).all()
        mm=read('滚动误差向量',where)
        for yr,h in mm.groupby('预测年'):
            xx=h[['误差'+j for j in TARGETS+['直接分差']]].to_numpy()
            c0=xx-xx.mean(0)
            w=(c0.T@c0[:,2])/(c0[:,2]@c0[:,2])*.5;w[2]=1
            par=read('参数与梯度',where).set_index('预测年')
            close(w,par.loc[yr,['传递系数'+v for v in TARGETS+['直接分差']]].values.astype(float))
            assert (h.误差对应年<yr).all()
        assert mm.shape[0]==sum((yr-2016)*30 for yr in f.year.unique())
    dump(orig,'七项原检验对照',AUD)
    print('实绩与后续宏观量扰动复算通过。',pd.DataFrame(orig).最大差.max())
if __name__=='__main__':verify()
