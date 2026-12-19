"""隔离检验及独立复算。只从定稿面板与发布在先的外部信息构造滚动预测。"""
from 基准 import *
from concurrent.futures import ProcessPoolExecutor
import math
sys.path.insert(0,str(HERE.parent/'联合预测与论文'))
import 滚动 as fit
import 公共 as api
import 预测 as group
from itertools import product
YRS=range(2018,2023)
RAW=['滚动基础量预测','冻结预测','预测区间','训练参数','训练窗口','五项组合基础量','五项组合得分','五项组合权重']
FN=['人口','资本存量','实际GDP','能耗','碳能比']
def amount(x):
    return np.r_[x.Population,x.Capital,x.GDP_constant,x.energy_total,x.Carbon/x.energy_total]
def clean(d):
    d=d.rename(columns=lambda n:n.replace('燃烧能耗','能耗').replace('燃烧排放','口径内排放') if isinstance(n,str) else n)
    if '基础量' in d:d['基础量']=d.基础量.replace('燃烧能耗','能耗')
    return d
def year_audit(t):
    p=panel()
    ext=api.external().loc[:2022].copy()
    rng=np.random.default_rng(19384+t)
    v=p.copy().astype(float)
    v.loc[api.years(v)>=t]*=np.exp(rng.normal(0,.06,v.loc[api.years(v)>=t].shape))
    b=ext.copy()
    b.loc[b.index>t]+=rng.normal(0,.1,len(b.loc[b.index>t]))
    x=api.cut(p,t)
    assert len(x)==(t-2013)*30
    ref=api.peer(x,t).values
    assert api.years(x).max()==t-1
    outputs=fit.predict(x,t,ext.loc[:t])
    new=fit.predict(api.cut(v,t),t,b.loc[:t])
    for q,s in zip(outputs,new):
        pd.testing.assert_frame_equal(q,s,check_exact=True)
    comb=group.predict(x,t)[:3]
    for q,s in zip(comb,group.predict(api.cut(v,t),t)[:3]):
        pd.testing.assert_frame_equal(q,s,check_exact=True)
    for nm,q in zip(RAW,outputs[:5]+list(comb)):
        actual=clean(q)
        df=get(nm,C_DIR)
        test=df.loc[df['预测年' if '预测年' in df else 'year']==t].drop(columns=['能源']).reset_index(drop=True)
        pd.testing.assert_frame_equal(test,actual,check_dtype=False,check_exact=False,rtol=1e-11,atol=1e-10)
    assert len(outputs[1])==19*30 and len(outputs[-1])==2*30*30*(t-2016)
    # 反向验证。已发布的当期宏观预测发生变化时，使用它的模型必须变化。
    ext.loc[t]+=.01
    other=fit.components(x,t,ext.loc[:t],dual=False)[0]
    for method in ['R','H','G','Q','N']:
        old=outputs[0].loc[outputs[0].方法==method,'增量实际GDP'].to_numpy()
        check(other[method][:,2]-old,.01 if method in ['G','Q','N'] else 0,1e-10)
    real=api.score5(api.q5(api.vyear(p,t)),ref)
    altered=api.score5(api.q5(api.vyear(v,t)),ref)
    assert (abs(real-altered)>1e-8).all()
    err=clean(outputs[5])
    assert (err.误差对应年<t).all()
    vv=err[['误差'+s for s in FN+['直接分差']]].to_numpy()
    vv=vv-vv.mean(axis=0)
    cf=(vv.T@vv[:,2])/(vv[:,2]@vv[:,2])*.5
    cf[2]=1.
    check(cf,clean(outputs[3])[['传递系数'+s for s in FN+['直接分差']]].to_numpy().ravel())
    # 固定参照还原逐省预测分差。逐一反向替换得到误差诊断，另枚举 32 个子集计算贡献。
    est=clean(outputs[0]).query("方法=='R'").set_index('province')
    measured=api.vyear(p,t)
    projected=est[['预测'+s for s in FN]].to_numpy()
    base0=api.q5(measured)
    assert measured.index.equals(est.index)
    ds=[]
    for i,prov in enumerate(measured.index):
        val=api.score5(np.where(np.array(list(product([0,1],repeat=5))),projected[i],base0[i]),ref)
        check(val[0],real[i])
        check(val[-1],outputs[1].query("方法=='R' and province==@prov").预测得分.iloc[0])
        phi=[]
        for j in range(5):
            idx=1<<(4-j)
            phi.append(sum((val[z+idx]-val[z])/(5*math.comb(4,int(z).bit_count())) for z in range(32) if z&idx==0))
        check(sum(phi),val[-1]-val[0],1.e-11)
        ds.append([prov,t,val[0],val[-1],*phi,*[val[31-(1<<(4-j))] for j in range(5)]])
    rows=pd.DataFrame(ds,columns=KEY+['实绩分','预测分',*FN]+['替回'+s for s in FN])
    h=api.design(api.vyear(x,t-1))
    features=pd.DataFrame(h,index=measured.index,columns=api.XS).reset_index().assign(year=t)
    diag=outputs[-1].query("方法=='U'").groupby('province').情景得分.agg(['min','max']).reindex(measured.index)
    rows['情景最小']=diag['min'].to_numpy()
    rows['情景最大']=diag['max'].to_numpy()
    rows['历史情景跨界']=(rows.情景最小<1-1e-7)&(rows.情景最大>1+1e-7)
    ref_v=api.sbminput(projected)
    rows['不利分']=api.core.frozen(ref_v*(1+.01*api.core.s),ref)
    rows['有利分']=api.core.frozen(ref_v*(1-.01*api.core.s),ref)
    rows['同向扰动跨界']=(rows.不利分<1-1e-7)&(rows.有利分>1+1e-7)
    rows['误判']=((rows.预测分>1+1e-9)&(rows.实绩分<1-1e-9))|((rows.实绩分>1+1e-9)&(rows.预测分<1-1e-9))
    stats=dict(预测年=t,省级截至=t-1,增长训练=30*(t-2015),历史参照=len(ref),内层误差=len(err),扰动实绩=sum(api.years(p)>=t),
               扰动后续预期=sum(b.index>t),核算分变化=sum(abs(real-altered)>1e-8),原始预测得分数=len(new[1]),组合得分数=len(comb[1]),
               情景分数=len(new[-1]),预测变化=0,外部信息正向对照='通过')
    print('年份扰动及误差分解已核对',t,flush=True)
    return stats,rows,features
def units():
    sys.path.insert(0,str(HERE.parent/'效率有效性'))
    import 基础 as sc
    a=get('主对照逐省年')
    ls=[]
    for scale,g in a.groupby('规模'):
        x=sc.arr(g)*np.array([10000.,1e8,10000.,1e8,1e6])
        val=np.array([sc.score(np.delete(x,i,axis=0)/z,scale,'F')[0] for i,z in enumerate(x)])
        err=np.abs(val-g.F)
        assert err.max()<1e-12
        ls.append(dict(规模=scale,样本=len(g),单位换算后最大差=err.max(),分式复核最大差=max(abs(g[k]-g[k+'分式另解']).max() for k in 'BEF')))
    put(pd.DataFrame(ls),'单位不变性')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('需要启用断言')
    if '仅单位' not in sys.argv:
        with ProcessPoolExecutor(max_workers=5) as ex:rows=list(ex.map(year_audit,YRS))
        a,b,c=zip(*rows)
        put(pd.DataFrame(a),'滚动信息隔离检验')
        put(pd.concat(b,ignore_index=True),'预测分差贡献')
        put(pd.concat(c,ignore_index=True),'滚动上年特征')
    units()
