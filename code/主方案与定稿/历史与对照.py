"""论文第三、四章及附录的本轮对照数据。不以模型评分回改基础量。"""
from 基准 import *
sys.path.insert(0,str(HERE.parent/'联合预测与论文'))
import 历史复算 as hist
RULES=['得分','CRS','序贯','方向分','序贯方向','同期','统一碳能比','无碳列','无能耗列']
FIVE=['人口','资本','实际GDP','能耗','碳能比']
def historical():
    facts=keyed(HISTORY,FINAL)
    x=panel().loc[facts.index]
    h=keyed('省年历史评分',C_DIR).join(x[MODEL])
    h['碳强度']=100*h.Carbon/h.GDP_constant
    h['碳能比']=100*h.Carbon/h.energy_total
    check(h.碳能比,facts.碳能比_吨每吨标煤)
    check(h.碳强度,facts.碳强度_吨每万元)
    for k in RULES:
        h[k+'名次']=h[k].groupby(level=1).rank(ascending=False)
        h[k+'分差']=h[k].groupby(level=0).diff()
    for k in MODEL+['碳强度','碳能比']:
        h[k+'增幅']=100*h[k].groupby(level=0).pct_change()
    put(h.reset_index(),'省年历史评分')
    q=h[h.得分分差.notna()].copy()
    assert (q[['得分分差','碳强度增幅','Carbon增幅']].abs()>1e-8).all().all()
    info=[]
    for k in RULES:
        q[k+'同升']=(q[k+'分差']>1e-8)&(q.碳强度增幅>0)&(q.Carbon增幅>0)
        dr=abs(h[k+'名次']-h.得分名次)
        rs=np.mean([g.得分名次.corr(g[k+'名次']) for _,g in h.groupby(level=1)])
        info.append([k,dr.mean(),dr.max(),rs,(q[k+'分差']>1e-8).sum(),q[k+'同升'].sum(),(q[k+'同升']&q.得分同升).sum()])
    for n,k in [(5,'五法均升'),(6,'六法均升')]:
        q[k]=q[[i+'同升' for i in RULES[:n]]].all(axis=1)
    q['两项碳增幅超百分之一']=(q.碳强度增幅>1)&(q.Carbon增幅>1)
    q['分升超百分之一分']=q.得分分差>.01
    put(q.reset_index(),'全部相邻年度')
    z=q[q.得分同升]
    put(z.reset_index(),'三项同升清单')
    put(pd.DataFrame(info,columns=['口径','平均位差','最大位差','年均秩相关','得分上升','同升','与主结果重合']),'各前沿对照')
    g=h.groupby(level=1)
    annual=g.agg(均值=('得分','mean'),中位数=('得分','median'),下四分位=('得分',lambda x:x.quantile(.25)),上四分位=('得分',lambda x:x.quantile(.75)),最低分=('得分','min'),最高分=('得分','max'),超效率阶段=('阶段',lambda x:sum(x=='超效率')))
    put(annual.reset_index(),'年度分布')
    prov=h.groupby(level=0)[['得分','CRS','同期','序贯','普通VRS','普通CRS','规模效率']].mean()
    for k in RULES[:3]+['同期']:prov[k+'均值排序']=prov[k].rank(ascending=False).astype(int)
    for t in (2014,2022):
        for k in ('得分','得分名次'):prov[str(t)+'年'+('得分' if k=='得分' else '名次')]=h.xs(t,level=1)[k]
    put(prov.sort_values('得分均值排序').reset_index(),'九年均值与排序')
    v=keyed('变化精确分解',C_DIR)
    check(v.正式得分变动,q.得分分差)
    check(v.正式得分变动,v[FIVE+['参照净贡献']].sum(axis=1))
    v['最大绝对项']=v[FIVE].abs().idxmax(axis=1)
    v['含参照最大项']=v[FIVE+['参照净贡献']].abs().idxmax(axis=1)
    put(v.reset_index(),'变化精确分解')
    vals=[]
    for k in FIVE+['参照净贡献']:
        t=v[k]
        vals.append([k,t.mean(),abs(t).mean(),abs(t).median(),sum(t>1e-10),sum(t< -1e-10),sum(v.最大绝对项==k) if k in FIVE else np.nan,sum(v.含参照最大项==k)])
    put(pd.DataFrame(vals,columns=['因素','平均贡献','平均绝对贡献','中位绝对贡献','正贡献次数','负贡献次数','五项居首','六项居首']),'变化贡献汇总')
    u=get('逐省移出全解',C_DIR)
    t=u.groupby('移出省份').agg(计数=('增量','size'),出现参照=('正权重','sum'),得分变动=('增量',lambda x:sum(x>1e-8)),平均变化=('增量','mean'),最大变化=('增量','max')).sort_values('平均变化',ascending=False)
    assert t.计数.eq(261).all()
    put(t.reset_index(),'逐省移出汇总')
    hist.HI=VAL
    hist.shanghai(x)
    print(get('各前沿对照').round(5).to_string(index=False))
    print(get('上海边界解').to_string(index=False))
    print('绝对门槛',[(n,int(z[n].sum()),int((z[n]&z.两项碳增幅超百分之一).sum()),int((z[n]&z.两项碳增幅超百分之一&z.分升超百分之一分).sum())) for n in ('五法均升','六法均升')])
def earlier():
    src=ROOT/'论文正文/第三章/复核资料'
    a=get('已知金额遮盖逐项',src).query('year<=2022').copy()
    a[['投资偏差pct','存量偏差pct']]=a[['投资偏差pct','存量偏差pct']].abs()
    kk=a.groupby(['窗口','方案']).agg(地区数=('province','nunique'),记录=('year','size'),金额MAPE=('投资偏差pct','mean'),存量MAPE=('存量偏差pct','mean')).reset_index()
    put(kk,'资本补缺至期末')
    cap=keyed('资本递推底表',src)
    check(cap.loc[panel().index].Capital,panel().Capital,1e-6)
    summary=cap.query('2018<=year<=2022').groupby(level=1).外推流量留存占比.agg(['median','max','min'])
    cnt=get('资本证据年度计数',src).set_index('year').loc[2018:2022]
    put(cnt.join(summary).reset_index(),'资本估计占比')
    g=get('地方统计年鉴与国家数据逐年核对',PAPER/'附录').query('year<=2022')
    assert len(g)==150 and (g.现价差亿元.abs()>.050001).sum()==1 and (g.指数差点.abs()<=.050001).all()
    gdp=keyed('经济口径逐省年对照',BASE.parent/'核验').loc[panel().index]
    check(panel().GDP_constant,gdp.GDP_constant,1e-6)
    diff=100*(1+panel().GDP_constant.groupby(level=0).pct_change()).dropna()-gdp.GDP指数上年100
    assert len(diff.dropna())==270 and diff.abs().max()<1e-8
    tags=get('实物量异常21项',src).query('year<=2022')
    assert len(tags)==8 and len(tags[KEY].drop_duplicates())==7
    put(tags,'燃料实物量回查')
    raw=get('17类燃料逐项核验',BASE.parent/'核验').query('year<=2022')
    check(raw.groupby(KEY).原始燃烧Mt.sum(),keyed(TEST,FINAL).Carbon)
    econ=keyed('300省年修复账本',REC)
    assert len(econ)==300 and (econ.本次原表依据=='中国能源统计年鉴').sum()==36
    assert (abs(econ.修复过程Mt/econ.按产量估算Mt-1)>.10).sum()==38
    cr=get('各情景重估',REC).query("版本=='原表优先' and 方案 in ['A','C']")
    sel=['完整','剔除湘新','只换38个过程争议值','统一水泥系数','最初未修','剔除能耗波动至少10%省份']
    put(cr[cr.试验.isin(sel)][['方案','试验','省数','同年省对','一般至清单','等比至清单','D','R','N','Q','R比D降低']],'口径与缺表稳健性')
if __name__=='__main__':earlier();historical()
