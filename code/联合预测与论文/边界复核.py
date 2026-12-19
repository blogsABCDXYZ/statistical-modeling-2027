"""固定已封存预测，不选择模型，不调阈值。分析同期前沿、边界与另一种评分函数。"""
from 公共 import *
from scipy.stats import spearmanr
METHODS=['R','M','N','G','Q']
ALPHAS=(.001,.005,.01) # 与历史测度扰动幅度相同
def flag(t,g,x):
    # 只读取预测量与截至 t−1 年的参照观测。同向压力仅用于标记，不以之代替预测值。
    assert years(x).max()==t-1 and set(g.year)=={t}
    ref=core.period(x[core.fields],2014,t-1).to_numpy()
    a=[]
    for _,r in g.iterrows():
        v=r[['预测人口','预测资本存量','预测燃烧能耗','预测实际GDP','预测燃烧排放']].values.astype(float)
        s=core.sb(v,ref);d=core.ddf(v,ref)
        for rate in ALPHAS:
            l=core.sb(v*(1+rate*core.s),ref);h=core.sb(v*(1-rate*core.s),ref)
            a.append([r.province,t,r.方法,s,d,rate,l,h,l<1-1e-7 and h>1+1e-7])
    return a
def run(folder):
    inc=folder==PO
    x=panel()
    g=read('封存五项',folder);g=g[g.方法.isin(METHODS)]
    results=[]
    for t,sub in g.groupby('year'):
        results+=flag(t,sub,cut(x,t))
    out=pd.DataFrame(results,columns=KEY+['方法','原预测分','方向距离预测','比例','不利分','有利分','预测附近跨界'])
    dump(out,'预测端边界标记',folder)
    # 预测端标记先落盘，之后才对照核算分并使用预先设定的方向距离评分。
    ev=read('效率逐项',folder)
    p=out.merge(ev,on=KEY+['方法'],validate='m:1')
    assert (p.预测得分-p.原预测分).abs().max()<1e-8
    sm=[]
    for (k,a),v in p.groupby(['方法','比例']):
        z=v[v.预测附近跨界];h=v[~v.预测附近跨界]
        sm.append([k,a,len(v),len(z),v.跨界误判.sum(),z.跨界误判.sum(),z.绝对误差.mean(),h.绝对误差.mean(),
            z.绝对误差.sum()/v.绝对误差.sum(),(z.绝对误差>.05).sum(),(v.绝对误差>.05).sum(),v.绝对误差.mean()])
    dump(pd.DataFrame(sm,columns=['方法','比例','总数','标记数','实际异侧','标记中异侧','有标记MAE','无标记MAE','绝对误差份额','标记中误差超0.05','误差超0.05总数','MAE']),'预测端边界验证',folder)
    if inc:x=stress(x)
    truth=[]
    for t in g.year.unique():
        q=core.period(x[core.fields],2014,t-1);ref=q.to_numpy()
        for pr,v in vyear(x,t)[core.fields].iterrows():
            loc=q.index.get_loc((pr,t-1))
            truth.append([pr,t,core.ddf(v.to_numpy(),ref),core.ddf(ref[loc],np.delete(ref,loc,axis=0))])
    ddf=pd.DataFrame(truth,columns=KEY+['核算得分','上年分'])
    b=out[out.比例==.01][KEY+['方法','方向距离预测']].rename(columns={'方向距离预测':'预测得分'}).merge(ddf,on=KEY,validate='m:1')
    baseline=ddf.copy();baseline['方法']='上年重算';baseline['预测得分']=baseline.上年分
    for j,h in [('方向距离',pd.concat([b,baseline],ignore_index=True)),('SBM',ev[ev.方法.isin(METHODS+['上年重算'])].copy())]:
        h['绝对误差']=(h.预测得分-h.核算得分).abs()
        for name in ('预测得分','核算得分'):h[name+'名次']=h.groupby(['方法','year'])[name].rank(ascending=False)
        h['名次误差']=(h.核算得分名次-h.预测得分名次).abs()
        h['实际方向']=sign(h.核算得分-h.上年分);h['预测方向']=sign(h.预测得分-h.上年分)
        h['方向正确']=h.实际方向==h.预测方向
        if j=='方向距离':dump(h,'方向距离重评明细',folder)
        metrics=[]
        bb=h[h.方法=='上年重算'].绝对误差.mean()
        for m,v in h.groupby('方法'):
            metrics.append([j,m,v.绝对误差.mean(),100*(1-v.绝对误差.mean()/bb),v.名次误差.mean(),v.方向正确.mean() if m!='上年重算' else np.nan,
            (v.实际方向<0).sum(),((v.实际方向<0)&(v.预测方向<0)).sum(),((v.实际方向>=0)&(v.预测方向<0)).sum(),
            np.mean([spearmanr(z.预测得分名次,z.核算得分名次).statistic for _,z in v.groupby('year')])])
        if j=='方向距离':m1=metrics
        else:dump(pd.DataFrame(m1+metrics,columns=['评分','方法','得分MAE','相对本评分上年重算改善百分数','名次MAE','方向准确率','实际下降','识别下降','误报下降','年均秩相关']),'两种目标各自基准',folder)
    if not inc:
        m2=[]
        for l,r in [('Q','N'),('N','G'),('R','M'),('R','D'),('Q','R'),('N','R')]:
            for metric,title,up in [('绝对误差','得分MAE',False),('名次误差','名次MAE',False),('命中','方向命中',True)]:
                m2.append(oldeval.paired(ev,metric,l,r,title,'补充',up))
        dump(m2,'补充配对',AN)
def synchro():
    a=read('三项同升清单',HI)
    a['六法均升']=a.五法均升&a.同期同升
    a['六法且三阈值']=a.六法均升&a.两项碳增幅超百分之一&a.分升超百分之一分
    dump(a[KEY+['得分分差','同期分差','序贯分差','CRS分差','方向分分差','序贯方向分差','Carbon增幅','碳强度增幅','五法均升','六法均升','六法且三阈值']],'增列同期比较',HI)
if __name__=='__main__':
    checklock();synchro();run(AN);run(PO);print('边界诊断完成')

