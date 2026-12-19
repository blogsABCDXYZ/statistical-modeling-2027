"""逐项复核第五章、表 D 与表 E。研究口径与预测的数字均从逐省年记录汇总。"""
from 基准 import *
sys.path.insert(0,str(HERE.parent/'联合预测与论文'))
import 公共 as api
import 评价 as scoring
FN=['人口','资本存量','实际GDP','能耗','碳能比']
METHODS=['上年重算','D','M','L','T','R','MR','MRT','W','逐项择优','H','N','G','Q','R沿用碳能比']
CMP=['D','M','R','N','G','Q']
ORDER=['R','H','N','G']
from itertools import product
def filtered(df):
    return df.loc[(df.规模=='VRS')&(df.评分=='F')].copy()
def scores():
    z=get('预测与实绩逐项',RUN)
    z=z.loc[z.能源.isin([MAIN,CHECK])&z.方法.isin(METHODS)].copy()
    assert z.year.min()==2018 and z.year.max()==2022
    assert (z.训练截至==z.year-1).all() and (z.参照行数==(z.year-2014)*30).all()
    # 不把沿用上年分当成判别下降的分类器。
    assert (z.训练行数==(z.year-2015)*30).all()
    k=['能源','规模','评分','方法']
    for kk in ['预测分','实绩分','上年分']:
        check(z[kk+'名次'],z.groupby(k+['year'])[kk].rank(ascending=False))
    check(z.绝对误差,abs(z.预测分-z.实绩分))
    check(z.名次误差,abs(z.预测分名次-z.实绩分名次))
    for kk,tp in [('预测分','预测方向'),('实绩分','实际方向')]:
        check(api.sign(z[kk]-z.上年分),z[tp])
    check(z.正确判降.astype(int),((z.实际方向<0)&(z.预测方向<0)).astype(int))
    assert (z.实际方向!=0).all()
    result=get('预测全方法',RUN)
    result=result.loc[result.能源.isin([MAIN,CHECK])&result.方法.isin(METHODS)].set_index(k)
    rows=[]
    for key,p in z.groupby(k):
        assert len(p)==150 and not p.duplicated(KEY).any()
        q=result.loc[key]
        v=[p.绝对误差.mean(),np.sqrt((p.绝对误差**2).mean()),p.名次误差.mean(),(p.预测方向==p.实际方向).sum(),
            (p.实际方向<0).sum(),(p.预测方向<0).sum(),p.正确判降.sum(),((p.预测方向<0)&(p.实际方向>=0)).sum(),((p.预测分名次<=5)&(p.实绩分名次<=5)).sum()]
        check(v,q[['得分MAE','得分RMSE','名次MAE','命中','实降','判降','降命中']].tolist()+[q.判降-q.降命中,q.前五])
        rows.append([*key,*v])
    sumtable=pd.DataFrame(rows,columns=k+['得分MAE','得分RMSE','名次MAE','命中','实降','判降','降命中','误报','前五'])
    sumtable['能源']=sumtable.能源.map({MAIN:'主口径',CHECK:'燃烧口径'})
    sumtable['评分']=sumtable.评分.map({'B':'一般','E':'等比','F':'清单'})
    put(sumtable,'评分规则与预测表现')
    x=filtered(z)
    y=x.query("能源==@MAIN").copy()
    put(y[['province','year','方法','训练截至','训练行数','参照行数','上年分','预测分','实绩分','上年分名次','预测分名次','实绩分名次','预测方向','实际方向','绝对误差','名次误差','跨界误判']],'滚动预测逐省年')
    put(y.groupby(['year','方法'])[['绝对误差','名次误差']].mean().reset_index(),'滚动预测分年')
    pairs=[('R','D'),('R','M'),('H','R'),('G','H'),('N','R'),('Q','R'),('Q','G'),('Q','N'),('MR','R'),('N','Q')]
    v=pd.DataFrame([scoring.paired(y,'绝对误差',m,base,'得分MAE') for m,base in pairs])
    put(v,'得分误差配对')
    # 逐省重训、替代资本与燃烧边界不共用实绩分。
    w=get('重训换资本逐项',RUN/'稳健性')
    w=w.loc[w.能源.eq(MAIN)&w.方法.isin(CMP)].copy()
    assert (w.训练截至==w.year-1).all()
    assert (w.估计训练行数==np.where(w.检查.eq('逐省重训'),29,30)*(w.year-2015)).all()
    w['绝对误差']=abs(w.预测分-w.实绩分)
    comp=pd.concat([x.loc[x.方法.isin(CMP)].assign(检查=x.能源.map({MAIN:'主口径',CHECK:'燃烧口径'})),w],ignore_index=True)
    assert comp.groupby(['检查','方法']).size().eq(150).all()
    check(comp.groupby(['检查',*KEY]).实绩分.std(),0)
    tab=comp.groupby(['检查','方法']).绝对误差.mean().unstack()[CMP]
    tab['R相对D']=1-tab.R/tab.D
    tab['R相对M']=1-tab.R/tab.M
    put(tab.reset_index(),'稳健性得分误差')
    print(tab.round(6).to_string())
    return y
def quantity(z):
    official=panel()
    g=get('滚动基础量预测',C_DIR).query('方法 in @ORDER or 方法 in ["Q","M"]').copy()
    h=get('五项组合基础量',C_DIR).query('方法 in ["L","T","MR","MRT","W","H"]').copy()
    h.columns=[n.replace('预测增量','增量') for n in h.columns]
    h['方法']=h.方法.replace('H','逐项择优')
    assert list(g.columns)==list(h.columns)
    v=pd.concat([g,h]).drop(columns='能源').set_index([*KEY,'方法']).sort_index()
    assert v.index.is_unique
    xi=v.index.droplevel(-1)
    y=official.loc[xi]
    ly=official.groupby(level=0).shift().loc[xi]
    for k,p in [('核算',y),('上年',ly)]:
        v[[k+t for t in FN]]=api.q5(p)
        v[k+'口径内排放']=p.Carbon.to_numpy()
    check(v.预测口径内排放,v.预测能耗*v.预测碳能比)
    for n in FN+['口径内排放']:
        if n in FN:
            check(np.log(v['预测'+n]/v['上年'+n]),v['增量'+n])
        v['误差'+n]=100*np.log(v['预测'+n]/v['核算'+n])
    put(v.reset_index(),'基础量预测逐省年')
    mae=v[['误差'+n for n in FN+['口径内排放']]].abs().groupby(level='方法').mean()
    mae.columns=FN+['排放']
    old=get('基础量预测',RUN).query('能源==@MAIN').pivot(index='方法',columns='目标',values='平均对数绝对误差').rename(columns={'资本':'资本存量'})
    check(mae.values,100*old.loc[mae.index,mae.columns].values)
    put(mae.reset_index(),'基础量预测误差')
    rr=[]
    for m,u in v.groupby(level='方法'):
        p=u.预测口径内排放<u.上年口径内排放
        q=u.核算口径内排放<u.上年口径内排放
        rr.append([m,q.sum(),p.sum(),(p&q).sum(),(p&~q).sum()])
    put(pd.DataFrame(rr,columns=['方法','实降','判降','正确判降','误报']),'排放下降识别')
    e=v.误差实际GDP.unstack('方法')[ORDER]
    mean=e.groupby(level='year').transform('mean')
    local=e-mean
    check(local.G,local.H)
    agg=pd.DataFrame({'总误差':e.abs().mean(),'年度共同偏差':mean.abs().mean(),'省际差异误差':local.abs().mean(),
                      '均方误差':(e**2).mean(),'共同项':(mean**2).mean(),'省际项':(local**2).mean()})
    check(agg.均方误差,agg.共同项+agg.省际项)
    agg['共同占比']=agg.共同项/agg.均方误差
    put(agg.reset_index(),'产出误差分解')
    by=pd.concat([u.groupby(level='year').mean().stack().rename(n) for n,u in [('总误差',e.abs()),('年度共同偏差',mean.abs()),('带符号共同偏差',mean),('省际差异误差',local.abs())]],axis=1)
    put(by.reset_index(),'产出误差分年')
    print(agg.to_string())
    x=z[z.方法=='R'].set_index(KEY)
    d=z[z.方法=='D'].set_index(KEY)
    imp=d.绝对误差-x.绝对误差
    cases=(imp>0)&x.方向命中&~d.方向命中
    sort=(imp-imp.mean()).abs()[cases].sort_values()
    pick=sort.to_frame('距平均改善').join(imp.rename('误差改善'))
    assert pick.index[0]==('贵州',2018)
    put(pick.reset_index(),'示例选择')
    print('示例',len(pick),pick.index[0])
def contribution():
    z=keyed('预测分差贡献')
    t=get('滚动预测逐省年').query('方法=="R"').set_index(KEY).sort_index()
    assert z.index.equals(t.index)
    assert (z.误判==t.跨界误判).all()
    check(z.实绩分,t.实绩分)
    check(z.预测分,t.预测分)
    check(z[FN].sum(axis=1),z.预测分-z.实绩分,1.e-11)
    m=z[FN].abs().sum(axis=1).mean()
    print('平均绝对贡献和、预测MAE及抵消比例',m,t.绝对误差.mean(),1-t.绝对误差.mean()/m)
    tab=get('单项替回汇总',RUN/'稳健性').query("能源==@MAIN and 方法=='R'").set_index('替回真实量').loc[FN]
    for n in FN:
        diff=abs(z['替回'+n]-z.实绩分)
        check(tab.loc[n,'事后MAE'],diff.mean())
    put(tab.reset_index().drop(columns='能源'),'替回真值诊断')
    rows=[]
    for k in ['同向扰动跨界','历史情景跨界']:
        rows.append([k,z[k].sum(),(z[k]&z.误判).sum(),(z[k]&~z.误判).sum(),(~z[k]&z.误判).sum()])
    put(pd.DataFrame(rows,columns=['条件','标记','标记且跨界','误报','漏报']),'预测边界标记')
    cov=get('预测区间',C_DIR).set_index(KEY).join(z.实绩分)
    cov['覆盖']=cov.实绩分.between(cov.下十分位,cov.上十分位)
    put(cov.groupby('方法').覆盖.agg(['sum','size','mean']).reset_index(),'预测区间复核')
    print(rows)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('需要启用断言')
    if '仅诊断' not in sys.argv:
        v=scores()
        quantity(v)
    if '跳过诊断' not in sys.argv:contribution()
