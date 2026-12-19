"""合并全流程结果，并复核样本、模型、分解、方向及排名。"""
from 三方案 import *
def run():
    hrows=[];links=[];breakdown=[];phys=[];ex=[];histograms=[]
    for k in SCHEMES:
        x=inputs(k).reset_index().query('year>=2014').sort_values(K)
        v=get(k,'省年历史评分').merge(x,on=K,validate='1:1').sort_values(K)
        v['碳强度']=v.Carbon/v.GDP_constant
        v['能耗强度']=v.energy_total/v.GDP_constant
        v['单位能耗排放']=v.Carbon/v.energy_total
        v['同比得分']=v.groupby('province').得分.diff()
        histograms.append(v)
        cols=['energy_total','Carbon']
        u=np.log(v[cols])
        gaps=u-u.groupby(v.province).transform('mean')-u.groupby(v.year).transform('mean')+u.mean()
        for tag,w in [('总量',v[cols]),('强度',v[['能耗强度','碳强度']]),('同比对数差',u.groupby(v.province).diff().dropna()),('双向去均值',gaps)]:
            links.append(dict(能源=k,比较=tag,省年=len(w),Pearson=w.corr().iloc[0,1],Spearman=w.corr(method='spearman').iloc[0,1]))
        c=v.groupby('province').Carbon.diff()
        e=v.groupby('province').碳强度.diff()
        for col in ['得分','CRS','同期','序贯','方向分','序贯方向','统一碳能比','无碳列','无能耗列','普通VRS','普通CRS','规模效率']:
            change=v.groupby('province')[col].diff()
            up=change>1e-8
            ranks=v.groupby('year')[[col,'得分']].rank(ascending=False)
            hrows.append(dict(能源=k,规则=col,均分=v[col].mean(),上升=up.sum(),同升排放=sum(up&(c>0)),
             同升强度=sum(up&(e>0)),三项同升=sum(up&(c>0)&(e>0)),涉及省数=v[up&(c>0)&(e>0)].province.nunique(),
             年均秩相关=np.mean([r.data.rho(g[col],g.得分) for _,g in v.groupby('year')]),平均位差=(ranks.iloc[:,0]-ranks.iloc[:,1]).abs().mean()))
        d=get(k,'变化精确分解')
        q=d.merge(v[K+['同比得分']],on=K,validate='1:1')
        factors=['人口','资本','实际GDP','能耗','碳能比','参照净贡献']
        assert len(q)==240 and np.max(abs(q[factors].sum(axis=1)-q.同比得分))<1e-7
        for col in factors:
            breakdown.append(dict(能源=k,因素=col,平均贡献=d[col].mean(),平均绝对贡献=d[col].abs().mean(),
                        绝对贡献最大=(d[factors].abs().idxmax(axis=1)==col).sum(),正贡献=sum(d[col]>1e-10)))
        z=get(k,'滚动基础量预测');q=get(k,'五项组合基础量')
        q=q[~q.方法.isin(['M','R','S'])].copy()
        q.方法=q.方法.replace({'H':'逐项择优','H18':'冻结择优','W18':'冻结权重'})
        t=pd.concat([z,q],ignore_index=True).merge(v,on=K,validate='m:1')
        assert not t.duplicated(['方法']+K).any()
        for method,h in t.groupby('方法'):
            for name,col,pr in zip(['人口','资本','能耗','实际GDP','碳能比','排放'],['Population','Capital','energy_total','GDP_constant','单位能耗排放','Carbon'],
                 ['预测人口','预测资本存量','预测能耗','预测实际GDP','预测碳能比','预测口径内排放']):
                phys.append(dict(能源=k,方法=method,目标=name,省年=len(h),MAE=abs(h[col]-h[pr]).mean(),
                    MAPE=abs(h[pr]/h[col]-1).mean(),平均对数绝对误差=abs(np.log(h[pr]/h[col])).mean()))
        ex.append(get(k,'全体预测'))
    write(pd.DataFrame(links),'能源排放相关')
    write(pd.DataFrame(hrows),'历史测度')
    write(pd.DataFrame(breakdown),'分解汇总')
    write(pd.DataFrame(phys),'基础量预测')
    v=pd.concat(histograms,ignore_index=True);write(v,'历史与相邻变化')
    x=v.pivot(index=K,columns='能源',values='同比得分').dropna()
    assert len(x)==240
    for a,b in itertools.combinations(SCHEMES,2):x[a+'与'+b+'同向']=np.sign(x[a])==np.sign(x[b])
    write(x.reset_index(),'相邻方向比较')
    d=pd.concat([get(k,'逐省移出全解') for k in SCHEMES])
    assert len(d)==270*29*3
    write(d.groupby(['能源','移出省份']).agg(比较数=('增量','size'),得分变化=('增量',lambda z:sum(z>1e-8)),
          平均变化=('增量','mean'),最大变化=('增量','max')).reset_index(),'前沿敏感性')
    d=pd.concat([get(k,'边界同向压力') for k in SCHEMES])
    write(d.groupby(['能源','比例']).agg(次数=('跨界','size'),跨界次数=('跨界','sum'),最大变动=('最大变动','max'),
          平均最大变动=('最大变动','mean'),截顶后最大变动=('截顶最大变动','max'),方向最大变动=('方向最大变动','max')).reset_index(),'评分边界')
    obs,methods,annual=r.ev.measure(pd.concat(ex,ignore_index=True),'2018至2022')
    assert len(obs)==41850 and methods.省年.eq(150).all() and annual.省年.eq(30).all()
    assert not obs.duplicated(['能源','规模','评分','方法']+K).any() and obs.year.between(2018,2022).all()
    for t in [methods,annual]:
        t['漏报']=t.实降-t.降命中;t['误报']=t.判降-t.降命中
        t['名称']=t.名称.replace({'H':'历史共同项与地方差异'})
    write(methods,'预测全方法')
    write(annual,'预测分年')
    write(obs,'预测与实绩逐项')
    for form in ['B','E','F']:
        m=methods.query("规模=='VRS' and 评分==@form").pivot(index='能源',columns='方法',values='得分MAE')
        assert not m[['D','R','M','N','Q']].isna().any().any()
    w=methods.pivot(index=['能源','规模','评分'],columns='方法',values='得分MAE')[['上年重算','D','M','R','H','N','G','Q']].copy()
    for a,b in [('D','R'),('M','R'),('R','N'),('R','Q')]:
        w[b+'相对'+a+'改善']=1-w[b]/w[a]
    write(w.reset_index(),'分步优势与评分')
    q=methods.query("规模=='VRS' and 评分=='F' and 方法 in ['上年重算','D','M','R','H','N','G','Q']")
    write(q,'主要预测结果')
    win=pd.concat([get(k,'预测区间') for k in SCHEMES])
    goal=obs.query("规模=='VRS' and 评分=='F' and 方法=='R'")[['能源',*K,'实绩分']]
    win=win.merge(goal,on=['能源',*K],validate='m:1')
    win['覆盖']=win.实绩分.between(win.下十分位,win.上十分位)
    win['宽度']=win.上十分位-win.下十分位
    write(win.groupby(['能源','方法']).agg(省年=('覆盖','size'),覆盖率=('覆盖','mean'),平均宽度=('宽度','mean')).reset_index(),'预测区间汇总')
    print('通过 810 次省年测度和 720 次分解，预测记录',len(obs))
if __name__=='__main__':run()
