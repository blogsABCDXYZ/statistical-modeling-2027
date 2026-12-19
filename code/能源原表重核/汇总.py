"""独立输出汇总。2014—2022共同前沿、2018—2022逐年预测、2023单列留出。"""
from 重跑 import *
from 分项对照 import rise,ranks
from 效度旁证 import NAMES
def cat(n):
    return pd.concat([read(n,one_table(k)) for k in [BR,TO]],ignore_index=True)
def check_input():
    x,y=[read('实际输入',one_table(k)).set_index(KEY).sort_index() for k in [BR,TO]]
    assert x.index.equals(y.index) and len(x)==330
    assert x.drop(columns='energy_total').equals(y.drop(columns='energy_total'))
    for j,k in zip([x,y],[BR,TO]):
        assert np.allclose(j,input_data(k),atol=1e-10,rtol=1e-12)
        p=read('训练窗口',one_table(k))
        assert (p.误差对应年<p.预测年).all() and (p.最后训练年<p.误差对应年).all()
        u=read('训练参数',one_table(k))
        assert (u.外部预测发布日期.str[:4].astype(int)<u.预测年).all()
        a=read('五项组合权重',one_table(k))
        assert (a.内层末年<a.预测年).all()
        v=read('全体预测',one_table(k))
        assert (v.训练截至==v.year-1).all() and (v.训练行数==30*(v.year-2015)).all() and (v.参照行数==30*(v.year-2014)).all()
        assert not v.实绩分.isna().any()
        assert v.groupby(['规模','评分','方法','year']).size().eq(30).all()
    data.OUT=DST
    assert compare.geto.__globals__['OUT']==DST
    print('核对其余列、训练末期及预测窗口通过')
def histories():
    full=cat('共同前沿明细')
    write(full,'共同前沿明细')
    compare.run()
    new=[];slopes=[];parts=[];pairs=[];edgar=[]
    for (sc,k),q in full.groupby(['规模','能源']):
        z=q.sort_values(KEY).reset_index(drop=True)
        # 将全社会等比至清单之间的反转进一步拆分。G 指用原燃烧能耗代替不良产出。
        i,j=tri(z);b,e,g,f=[diff(z,i,j,col) for col in 'BEGF']
        assert all((x!=0).all() for x in (b,e,g,f))
        ef=e!=f;eg=e!=g;gf=g!=f
        seen=(eg&ef);add=(gf&ef);cancel=(eg&gf)
        assert np.array_equal(seen|add,ef)
        new.append(dict(规模=sc,能源=k,总对数=len(e),一般至清单=sum(b!=f),等比至清单=sum(ef),等比至燃烧=sum(eg),燃烧至清单=sum(gf),
                        其中燃烧量即可复现=sum(seen),清单新增=sum(add),清单抵消=sum(cancel),
                        燃烧量可复现比例=seen.sum()/ef.sum(),清单新增占总对数=add.sum()/len(e)))
        if (CACHE/'内部核对.csv').exists():
            zgrid=combine(z,CACHE)
            for nm in NAMES['独立编制的排放网格']+['发电低强度','清洁发电占比','消纳比重']:
                for yr,zz in zgrid.dropna(subset=[nm]).groupby('year'):
                    edgar.append(dict(能源=k,规模=sc,year=yr,参照=nm,省数=len(zz),**{m:data.rho(zz[m],zz[nm]) for m in 'BEGF'}))
    write(pd.DataFrame(new),'低碳信息分步拆分')
    if edgar:
        e=pd.DataFrame(edgar);write(e,'旁证四步分年')
        ag=e.groupby(['能源','规模','参照'])[['B','E','G','F']].mean().reset_index()
        for name in ['F减B','F减E','F减G','G减E']:ag[name]=ag[name[0]]-ag[name[-1]]
        write(ag,'旁证四步均值')
    for k in [BR,TO]:
        z=read('省年历史评分',one_table(k)).sort_values(KEY).reset_index(drop=True)
        x=read('实际输入',one_table(k)).query('2014<=year<=2022')
        z=z.merge(x,on=KEY,validate='1:1').sort_values(KEY)
        z['碳强度']=z.Carbon/z.GDP_constant
        for m in ['Carbon','碳强度','得分','CRS','同期','序贯','方向分','序贯方向','统一碳能比','无碳列','无能耗列']:
            z[m+'变化']=z.groupby('province')[m].diff()
        pairs.append(z[z.得分变化.notna()])
        both=(z.Carbon变化>0)&(z.碳强度变化>0)
        for m in ['得分','CRS','同期','序贯','方向分','序贯方向','统一碳能比','无碳列','无能耗列']:
            up=z[m+'变化']>0;down=z[m+'变化']<0
            slope=dict(能源=k,规则=m,均分=z[m].mean(),上升=sum(up),同升排放=sum(up&(z.Carbon变化>0)),同升强度=sum(up&(z.碳强度变化>0)),
                三项同升=sum(up&both),涉及省数=z[up&both].province.nunique(),三项同降=sum(down&(z.Carbon变化<0)&(z.碳强度变化<0)),
                平均位差=(ranks(z,m)-ranks(z,'得分')).abs().mean(),年均秩相关=np.mean([data.rho(w[m],w.得分) for _,w in z.groupby('year')]))
            slopes.append(slope)
        d=read('变化精确分解',one_table(k))
        fields=['人口','资本','实际GDP','能耗','碳能比','参照净贡献']
        assert len(d)==240 and abs(d[fields].sum(axis=1)-d.正式得分变动).max()<1e-7
        for m in fields:
            parts.append(dict(能源=k,因素=m,均值=d[m].mean(),平均绝对贡献=d[m].abs().mean(),五项中绝对值最大次数=sum(d[fields[:-1]].abs().idxmax(axis=1)==m) if m!=fields[-1] else np.nan,
                             六项中绝对值最大次数=sum(d[fields].abs().idxmax(axis=1)==m),正贡献=sum(d[m]>1e-10)))
    tr=pd.concat(pairs,ignore_index=True)
    write(tr,'各口径相邻变动')
    write(pd.DataFrame(slopes),'历史规则和变化')
    write(pd.DataFrame(parts),'分解贡献汇总')
    a=tr.pivot(index=KEY,columns='能源',values='得分变化')
    assert len(a)==240
    a['同方向']=np.sign(a[BR])==np.sign(a[TO])
    write(a.reset_index(),'变动方向交叉')
    v=cat('逐省移出全解')
    b=v.groupby(['能源','移出省份']).agg(计数=('增量','size'),出现参照=('正权重','sum'),得分变动=('增量',lambda x:sum(x>1e-8)),平均变化=('增量','mean'),最大变化=('增量','max')).reset_index().sort_values(['能源','平均变化'],ascending=[True,False])
    write(b,'逐省移出汇总')
    v=cat('边界同向压力')
    write(v.groupby(['能源','比例']).agg(次数=('跨界','size'),跨界次数=('跨界','sum'),最大变动=('最大变动','max'),平均最大变动=('最大变动','mean'),截顶后最大变动=('截顶最大变动','max'),方向最大变动=('方向最大变动','max')).reset_index(),'边界压力汇总')
    print('历史、口径和效度汇总完成')
def predictions():
    q=cat('全体预测')
    detail,summary,annual=[pd.concat(v,ignore_index=True) for v in zip(*[ev.measure(q[q.year<2023].copy(),'2018至2022'),ev.measure(q[q.year==2023].copy(),'2023压力检验')])]
    assert all(np.isfinite(detail[c]).all() for c in ['实绩分','预测分','上年分'])
    assert summary.query("时期=='2018至2022'").省年.eq(150).all() and summary.query("时期=='2023压力检验'").省年.eq(30).all()
    cols=['规模','评分','方法',*KEY]
    prev=data.tbl('不同评分预测复查逐项').set_index(cols)
    cur=detail.query("能源==@BR and year<2023").set_index(cols)
    comp=prev.index.intersection(cur.index)
    assert len(comp)>=6300 and abs(prev.loc[comp,['预测分','实绩分','上年分']]-cur.loc[comp,['预测分','实绩分','上年分']]).max().max()<1e-7
    for v in (summary,annual):
        v['误报下降']=v.判降-v.降命中
        v['漏报下降']=v.实降-v.降命中
        v['名称']=v.名称.replace({'H':'历史共同项与地方差异'})
    write(summary,'预测比较')
    write(annual,'分年预测比较')
    write(detail,'同样本预测逐项')
    main=summary.query("规模=='VRS' and 评分=='F'").copy()
    write(main,'主要预测方法完整比较')
    results=[]
    for k,z in cat('滚动基础量预测').groupby('能源'):
        ext=read('五项组合基础量',one_table(k))
        ext=ext[~ext.方法.isin(['M','R','S'])].copy()
        ext.方法=ext.方法.replace({'H':'逐项择优','H18':'冻结择优','W18':'冻结权重'})
        z=pd.concat([z,ext],ignore_index=True)
        a=z.merge(input_data(k).reset_index(),on=KEY,validate='m:1')
        a['碳能比']=a.Carbon/a.energy_total
        assert not a.duplicated(KEY+['方法']).any()
        for sub,label in ((a[a.year<2023],'2018至2022'),(a[a.year==2023],'2023压力检验')):
            for m,w in sub.groupby('方法'):
                for y,est in zip(['Population','Capital','GDP_constant','energy_total','碳能比','Carbon'],['预测人口','预测资本存量','预测实际GDP','预测能耗','预测碳能比','预测燃烧排放']):
                    results.append(dict(能源=k,时期=label,方法=m,目标=y,省年=len(w),MAE=abs(w[y]-w[est]).mean(),MAPE=abs(w[est]/w[y]-1).mean(),
                                        均对数绝对误差=abs(np.log(w[est]/w[y])).mean()))
    write(pd.DataFrame(results),'基础量误差')
    # 预测区间只汇总后验覆盖，保留原目标，不据覆盖重新设置参数。
    intervals=cat('预测区间')
    aim=detail.query("规模=='VRS' and 评分=='F' and 方法=='R'")[['能源',*KEY,'时期','实绩分']]
    ix=intervals.merge(aim,on=['能源',*KEY],validate='m:1')
    ix['覆盖']=(ix.实绩分>=ix.下十分位)&(ix.实绩分<=ix.上十分位)
    ix['宽度']=ix.上十分位-ix.下十分位
    write(ix.groupby(['能源','时期','方法']).agg(覆盖率=('覆盖','mean'),平均宽度=('宽度','mean'),样本=('覆盖','size')).reset_index(),'区间比较')
    print('回测与2023逐年留出核对完成',len(comp))
def main():
    check_input()
    histories()
    predictions()
if __name__=='__main__':main()

