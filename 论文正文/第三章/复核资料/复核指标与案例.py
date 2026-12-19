"""复核本章随附的中间量、面板、表格和案例。无需联网，无需安装 Office。
可传 --对照目录 来检查另行复算的模型输出。表 3-1 至表 3-7 按完整章节文件核对。
"""
from pathlib import Path
import argparse
import re
import numpy as np
import pandas as pd

HOME=Path(__file__).resolve().parent
KEY=['province','year']
def read(n):
    return pd.read_csv(HOME/(n+'.csv'), encoding='utf-8-sig')
def panel(n):
    a=read(n).set_index(KEY).sort_index()
    assert a.index.is_unique, n
    return a
def near(a,b,tol=1e-7):
    if isinstance(a,(pd.DataFrame,pd.Series)) and isinstance(b,(pd.DataFrame,pd.Series)):
        assert a.index.equals(b.index)
    val=np.abs(np.asarray(a,dtype=float)-np.asarray(b,dtype=float))
    assert np.isfinite(val).all() and np.max(val)<tol,(np.max(val),tol)
    return float(np.max(val))
def table(s,k):
    g=s.split(f'**表 3-{k}　',1)[-1].split('\n\n',1)[1].split('\n\n',1)[0]
    return [[t.strip() for t in l.strip('|').split('|')] for l in g.splitlines()[2:]]
def fmt(x,n=6):
    return '0' if abs(x)<1e-12 else f'{x:.{n}f}'
def check():
    p=argparse.ArgumentParser()
    p.add_argument('--对照目录',type=Path,default=HOME/'对照结果')
    result=p.parse_args().对照目录
    def data(file):
        return pd.read_csv(result/(file+'.csv'),encoding='utf-8-sig')
    s=next(HOME.parent.glob('第3章*.md')).read_text(encoding='utf-8-sig')
    assert len(re.findall(r'^## 3\.',s,re.M))==8
    assert re.findall(r'\\tag\{3-(\d+)\}',s)==[str(j) for j in range(1,14)]
    assert s.count('$$')==26 and '$' not in s.replace('$$','')
    assert len(re.findall(r'^!\[',s,re.M))==5
    for rel in re.findall(r'\]\(([^)\n]+)\)',s):
        if rel.startswith('https://'):continue
        if rel.endswith(('同升案例核对.csv','灯光增量双窗口.csv')):continue
        assert (HOME.parent/rel).is_file(),rel
    x=panel('省年核对输入')
    assert x.shape[0]==330 and x.groupby(level=0).size().eq(11).all() and x.groupby(level=1).size().eq(30).all()
    c=['Population','Capital','energy_total','GDP_constant','Carbon']
    assert (x[c]>0).all().all()
    assert [int(a[2]) for a in table(s,1)]==[30,270,240,150,30]
    hist=x[x.index.get_level_values(1).to_series(index=x.index).between(2014,2022)]
    for f,r in zip(c,table(s,2),strict=True):
        a=hist[f]
        assert r[-2:]==[f'{a.mean():,.2f}',f'{a.min():,.2f}—{a.max():,.2f}']
    eco=panel('经济指标复算依据')
    ind=eco.可比价指数上年等于100.unstack()
    yy=ind.copy()
    yy[2015]=eco.现价GDP.xs(2015,level=1)
    for t in [2014,2013]:yy[t]=100*yy[t+1]/ind[t+1]
    for t in range(2016,2024):yy[t]=yy[t-1]*ind[t]/100
    near(eco.按指数复算实际GDP,yy.stack())
    gy=near(x.GDP_constant,yy.stack(),.00005)
    near(eco.二产增加值/eco.现价GDP,x.ind精确比)
    near(eco.进出口亿元/eco.现价GDP,x.open精确比)
    near(x.ind精确比,x.ind,.00005001)
    near(x.open精确比,x.open,.00005001)
    assert ((x.ind原整理-x.ind精确比).abs()>.00005001).sum()==4 and (x.open>1).sum()==9
    print('省年主键、表3-1、表3-2和两项现价比率通过。GDP最大绝对差',gy)
    k=panel('资本递推底表')
    assert len(k)==720 and k.groupby(level=0).size().eq(24).all()
    nat=read('全国价格与资本形成').set_index('year')
    def weight(end):
        y=nat.loc[2001:end]; u=y.PPI-y.CPI
        return np.clip(u.dot(y.投资价格-y.CPI)/u.dot(u),0,1)
    w=weight(2019)
    near(w,.4800665289047926)
    ret=read('价格代理回测')
    rw=weight(2015)
    near(rw,.4004326166754)
    near((1-rw)*ret.单用CPI+rw*ret.year.map(nat.PPI),ret.组合价格)
    assert len(ret)==120 and round(ret.组合绝对误差.mean(),3)==1.609 and round(ret.CPI绝对误差.mean(),3)==2.458
    sub=k.证据类别.eq('增速外推').unstack()
    price=k.投资价格.unstack()
    nominal=k.名义投资.unstack()
    growth=k.固定资产投资增速百分数.unstack()/100+1
    for y in range(2018,2024):
        fold=nat.at[y,'全国当年价固定资本形成总额亿元']/nat.at[y-1,'全国当年价固定资本形成总额亿元']
        m=sub[y]
        near(nominal.loc[m,y],nominal.loc[m,y-1]*np.sqrt(fold*growth.loc[m,y]))
        if y>=2020:
            near(price[y],(1-w)*k.用于组合的省CPI.xs(y,level=1)+w*nat.at[y,'PPI'])
    invest=nominal/(price/100).cumprod(axis=1)
    near(invest.stack(),k.不变价投资)
    g=invest.T.pct_change(fill_method=None).loc[2001:2005].mean()
    stock=invest.copy()
    stock[2000]=invest[2001]/(.1096+g)
    remain=invest.where(sub,0)
    for y in range(2001,2024):
        stock[y]=.8904*stock[y-1]+invest[y]
        remain[y]+=.8904*remain[y-1]
    err=near(stock.stack(),k.Capital)
    near((remain/stock).stack(),k.外推流量留存占比)
    near(k.Capital.reindex(x.index),x.Capital)
    assert [int(sub[y].sum()) for y in range(2018,2024)]==[16,18,22,23,25,27]
    for t in [2022,2023]:
        rate=remain[t]/stock[t]
        assert (rate>.5).sum()=={2022:15,2023:20}[t]
        assert round(100*rate.median(),2)=={2022:50.38,2023:57.42}[t]
    comp=read('已知金额遮盖逐项')
    hit=read('已知金额遮盖验证').set_index(['窗口','方案'])
    for key,u in comp.groupby(['窗口','方案']):
        m=hit.loc[key]
        assert m.省年数==len(u) and m.省数==u.province.nunique()
        near(100*(u.估算投资/u.参照投资-1).abs().mean(),m.投资MAPE)
        near(100*(u.估算存量/u.参照条件存量-1).abs().mean(),m.存量MAPE)
    print('资本形成、价格代理、存量占比和遮盖误差通过。资本存量最大绝对差',err)
    fuel=read('分燃料核算中间量').merge(read('燃料参数'),on=['品种','原单位'],how='left',validate='many_to_one')
    assert len(fuel)==5610 and not fuel.duplicated(KEY+['序号']).any()
    assert len(fuel.品种.unique())==17
    a=fuel.终端扣除非能源净额
    h=fuel.发电供热净额
    for mode,v in [('主',a.clip(lower=0)+h.clip(lower=0)),('合并',(a+h).clip(lower=0)),('分项',a.clip(lower=0)+fuel.发电供热分别截零之和)]:
        heat=v*fuel.每原单位PJ
        z=fuel[KEY].copy()
        z['E']=heat/.292712
        z['C']=heat*fuel.吨碳每TJ*44/12/1000
        z['coal']=z.E.where(fuel.序号<=8,0)
        if mode=='主':
            near(v,fuel.估计燃烧量)
            near(z.E,fuel.折标万吨)
            near(z.C,fuel.估计排放Mt)
        totals=z.groupby(KEY).sum()
        near(totals.E,x['energy_total' if mode=='主' else mode+'E'])
        near(totals.C,x['Carbon' if mode=='主' else mode+'C'])
        near(totals.coal/totals.E,x['es' if mode=='主' else mode+'es'])
    near(fuel.groupby(KEY).清单燃料排放Mt.sum(),x.清单C)
    z=fuel.估计燃烧量<=1e-9
    c0=fuel.清单燃料排放Mt<=1e-9
    zero=fuel.原始四项均记零
    masks=[zero,z&~zero,~z,pd.Series(True,index=z.index)]
    for mask,row in zip(masks,table(s,3),strict=True):
        assert row[1:]==[f'{(mask&c0).sum():,}',f'{(mask&~c0).sum():,}',f'{mask.sum():,}',f'{mask.mean():.2%}']
    m=read('公众号零与空白定位')
    assert len(m)==545 and m.公众号实物量.eq(0).sum()==544 and m.公众号实物量.isna().sum()==1
    assert m.判定.eq('零与正值冲突').sum()==98
    assert (m.判定.eq('零与正值冲突')&m.公众号列.eq('其他煤气')).sum()==78
    obs=x.loc[('湖南',2021)]
    vals=obs[['ind','urb','rd','open','es']].to_list()+np.log([obs.Capital/obs.GDP_constant,obs.energy_total/obs.GDP_constant,obs.GDP_constant/obs.Population]).tolist()
    for j,(t,r) in enumerate(zip(vals,table(s,4),strict=True)):
        assert r[-1].replace('−','-')==f'{t:.{4 if j<5 else 5}f}'
    print('燃料、能耗、排放、两类零值、表3-3和表3-4通过。')

    detail=data('历史口径逐省年')
    cases=detail.pivot(index=KEY,columns='情景',values='背离')
    assert len(cases.dropna())==240
    cases=cases.loc[cases.主口径.eq(True)].astype(int)
    order=['首末人口均值','仅省固投增速补缺','2020年起仅用省CPI','清单燃烧排放','仅换各省2015基准','仅换各省增长指数','同时换各省基准与指数']
    z=cases[order].copy()
    z['七种均成立']=z.all(axis=1).astype(int)
    assert len(z)==17 and z.七种均成立.sum()==10
    out=z.reset_index().sort_values(['同时换各省基准与指数','year','province'],ascending=[False,True,True])
    out.to_csv(HOME/'同升案例核对.csv',encoding='utf-8-sig',index=False)
    baseline=detail.loc[detail.情景.eq('主口径')].set_index(KEY)
    near(baseline.得分,x.历史参照得分核对.reindex(baseline.index))
    histcols=['平均绝对分差','最大绝对分差','名次改变','最大位差','背离数','主口径重合数']
    a=data('历史口径对照').set_index('条件')
    for k,labels in [(5,['主口径']+order[:3]+['合并净量后截零','发电供热分别截零','清单燃烧排放']),(6,['仅换天津2015基准']+order[4:]+['改用现价GDP'])]:
        for label,row in zip(labels,table(s,k),strict=True):
            part=detail.loc[detail.情景.eq(label)].set_index(KEY).sort_index()
            assert len(part)==270
            d=abs(part.得分-baseline.得分)
            rank=abs(part.名次-baseline.名次)
            hits=part[['得分','Carbon','强度']].groupby(level=0).diff().gt(0).all(axis=1)
            assert hits.eq(part.背离.eq(True)).all()
            val=[d.mean(),d.max(),(rank>0).sum(),rank.max(),hits.sum(),(hits&baseline.背离.eq(True)).sum()]
            near(val,a.loc[label,histcols])
            expected=[fmt(x) for x in val[:2]]+[str(int(x)) for x in val[2:]]
            assert row[1:]==expected,(k,label,row[1:],expected)
    metrics=data('滚动口径与特征对照')
    records=data('滚动逐项核验')
    light=metrics[metrics.条件.isin(['主口径','追加滞后灯光变化'])].copy()
    assert len(light)==8
    light['条件']=light.条件.replace({'主口径':'八项特征'})
    light[['首个训练目标年','条件','时期','省年数','MAE','相对主误差变化百分数','RMSE','名次MAE']].sort_values(['首个训练目标年','时期','条件']).to_csv(HOME/'灯光增量双窗口.csv',index=False,encoding='utf-8-sig',float_format='%.15g')
    dark=read('暗区背景核对')
    train=dark[dark.组别=='估计']
    test=dark[dark.组别=='空间留出']
    assert len(train)==len(test)==16
    assert round(train.同月相对基准.median(),4)==.1775
    assert round(test.同月相对基准.abs().mean(),5)==.17861 and round(test.扣后相对基准.abs().mean(),5)==.01638
    assert read('灯光附加项输入').差分涉及2012.sum()==30
    assert not records.duplicated(['条件','首个训练目标年']+KEY).any()
    main=records.query("首个训练目标年==2014 and 条件=='主口径'").set_index(KEY)
    near(main.核算,x.滚动核算核对.reindex(main.index))
    near(main.预测,x.扩展预测核对.reindex(main.index))
    for (name,first),g in records.groupby(['条件','首个训练目标年']):
        for n,term,mask in [(150,'2018—2022',g.year<2023),(30,'2023',g.year==2023)]:
            piece=g.loc[mask]
            target=metrics[(metrics.条件==name)&(metrics.时期==term)&(metrics.首个训练目标年==first)]
            assert len(target)==1 and len(piece)==n
            near(abs(piece.预测-piece.核算).mean(),target.iloc[0].MAE)
    m=metrics[metrics.首个训练目标年.eq(2014)].set_index(['条件','时期'])
    names=['主口径','合并净量后截零','清单燃烧排放','仅省固投增速补缺','2020年起仅用省CPI','同时换各省基准与指数','恢复四处错误二产占比','二产开放度用未舍入比值','开放度在1截顶','只中心化不除标准差']
    for k,row in zip(names,table(s,7),strict=True):
        e=m.loc[(k,'2018—2022')]
        expected=[fmt(t) for t in [e.平均绝对核算分差,e.MAE,m.loc[(k,'2023'),'MAE']]]
        assert expected==row[1:],(k,row[1:],expected)
    print('表3-5至表3-7和图3-4核对通过。',len(detail),'条历史记录，',len(records),'条滚动记录。')
    print('核验范围为随附数据与计算过程的一致性。来源覆盖和估计限制见本章正文。')
if __name__=='__main__':
    check()
