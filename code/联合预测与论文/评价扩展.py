"""独立读取封存结果，再核算省级目标。比较单位为相同省年，保留误报、漏报和经验区间。"""
from 公共 import *
from scipy.stats import spearmanr
JOINS=[('H','R'),('G','H'),('G','N'),('J','R'),('Q','G'),('U','R'),('U','I'),('N','R'),('QH','H'),('QH','R'),('G','R'),('Q','R'),('Q','DG'),('R9','D9'),('R9','R'),('D9','D'),('G','R9'),('U均','U'),('S','R'),('M','R'),('D','R'),('I','R'),('R','上年重算'),('R','上轮得分'),('DG','D')]
def stats(df,relative=False):
    data=[];target='同前沿'if relative else ''
    for k,g in df.groupby('方法',sort=False):
        annual=g.groupby('year').绝对误差.mean()
        rho=[spearmanr(q.预测得分名次,q.核算得分名次).statistic for _,q in g.groupby('year')]
        result=oldeval.perf(g,relative)
        if k in ('上年重算','上轮得分'):
            for var in list(result):
                if var not in ('样本','上升数','下降数','实际持平'):result[var]=np.nan
        data.append(dict(方法=k,名称=FLAG[k],信息=info(k),得分MAE=g.绝对误差.mean(),RMSE=np.sqrt((g.误差**2).mean()),名次MAE=g.名次误差.mean(),
                         得分偏差=g.误差.mean(),最差年=annual.idxmax(),最差年MAE=annual.max(),名次全对=sum(g.名次误差==0),年均秩相关=np.mean(rho),
                         前五命中=sum(g.前五命中),跨界误判=sum(g.跨界误判),**result))
    z=df[df.方法=='R'].copy()
    z[target+'预测方向']=1
    data.append(dict(方法='全升',名称='全部判断为上升',信息='方向基准',**oldeval.perf(z,relative)))
    return pd.DataFrame(data)
def basecompare(z):
    rows=[]
    for (k,t),df in z.groupby(['方法','基础量']):
        v=df.带符号对数误差
        mean=v.groupby(df.year).transform('mean')
        med=v.groupby(df.year).transform('median')
        sq=(v**2).mean();cy=(mean**2).mean();loc=((v-mean)**2).mean()
        assert np.isclose(sq,cy+loc)
        rows.append(dict(方法=k,名称=FLAG[k],基础量=t,样本=len(v),平均绝对对数误差=v.abs().mean(),MAPE百分数=df.绝对百分误差.mean(),
            平均偏差=v.mean(),年度平均偏差绝对值=mean.abs().mean(),省际中心化绝对误差=(v-mean).abs().mean(),
            年内中位数偏离绝对误差=(v-med).abs().mean(),总均方误差=sq,年均偏差平方=cy,省际均方离差=loc,年度共同偏差占比=cy/sq if sq else np.nan))
    return pd.DataFrame(rows)
def pair(j,w):
    out=[]
    for m,b in JOINS:
        out.extend([oldeval.paired(j,'绝对误差',m,b,'得分MAE'),oldeval.paired(j,'名次误差',m,b,'名次MAE')])
        if b not in ('上轮得分','上年重算'):
            out.append(oldeval.paired(j,'命中',m,b,'方向准确率',wider=True))
        if m in LEV and b in LEV:
            for t,h in w.groupby('基础量'):out.append(oldeval.paired(h,'绝对对数误差',m,b,'分项误差',t))
    return pd.DataFrame(out)
def evaluate(panel_x,yrs,where):
    for v in read('预测存档校验',where).itertuples(index=False):
        f=where/(v.表+'.csv');assert v.SHA256==digest(f)and len(read(v.表,where))==v.记录数
    z=read('封存得分',where);fv=read('封存五项',where);uv=read('封存区间',where)
    tr=pd.concat([oldalgo.derive(panel_x,t)for t in yrs],ignore_index=True)
    assert set(z.year)==set(yrs)
    j=oldalgo.classify(z.merge(tr[KEY+['核算得分']],on=KEY,validate='m:1'))
    j['命中']=j.方向命中.astype(float);j['名称']=j.方法.map(FLAG);j['信息']=j.方法.map(info)
    assert len(j)==30*len(yrs)*len(ALLS)
    assert j.名称.notna().all() and j.groupby(['year','方法']).size().eq(30).all()
    dump(j,'效率逐项',where)
    k=fv.merge(tr,on=KEY,validate='m:1')
    outer=[]
    for tg in ALL:
        t=k[KEY+['方法']].copy()
        t['基础量']=tg
        t['核算量']=k['核算'+tg];t['上期量']=k['上期'+tg];t['预测量']=k['预测'+tg]
        t['核算对数增长']=np.log(t.核算量/t.上期量);t['预测对数增长']=np.log(t.预测量/t.上期量)
        t['带符号对数误差']=100*np.log(t.预测量/t.核算量)
        t['绝对对数误差']=abs(t.带符号对数误差);t['绝对百分误差']=100*abs(t.预测量/t.核算量-1)
        outer.append(t)
    w=pd.concat(outer,ignore_index=True)
    dump(w,'基础量逐项',where);dump(basecompare(w),'分项总表',where)
    dump(pd.concat([basecompare(sub).assign(年份=y)for y,sub in w.groupby('year')]),'分项逐年',where)
    summary=stats(j);dump(summary,'效率总表',where)
    dump(stats(j,True),'重评前期方向',where)
    dump(pd.concat([stats(sub).assign(年份=y)for y,sub in j.groupby('year')]),'效率逐年',where)
    b=uv.merge(j[KEY+['方法','上年分','核算得分','实际方向','预测得分']],on=KEY+['方法'],validate='1:1')
    b['覆盖']=b.核算得分.between(b.下十分位,b.上十分位)
    b['宽度']=b.上十分位-b.下十分位
    b['区间分']=b.宽度+10*((b.下十分位-b.核算得分).clip(lower=0)+(b.核算得分-b.上十分位).clip(lower=0))
    b['下降概率平方误差']=(b.低于上年分比例-(b.实际方向<0).astype(float))**2
    dump(b,'情景覆盖明细',where)
    def intervals(x):
        return x.groupby('方法').agg(记录=('覆盖','size'),覆盖数=('覆盖','sum'),覆盖率=('覆盖','mean'),平均宽度=('宽度','mean'),区间分=('区间分','mean'),下降概率平方误差=('下降概率平方误差','mean')).reset_index()
    dump(pd.concat([intervals(b).assign(年份=0)]+[intervals(sub).assign(年份=y)for y,sub in b.groupby('year')]),'情景覆盖',where)
    cross=[]
    for kg in [('R','D'),('G','R'),('Q','G'),('U','R'),('J','R')]:
        a,c=[j[j.方法==k].set_index(KEY).sort_index()for k in kg]
        for (yr,f0),ww in a.groupby([a.index.get_level_values('year'),a.实际方向]):
            ff=c.loc[ww.index]
            cross.append(dict(方法=kg[0],对照=kg[1],年份=yr,实际方向=f0,样本=len(ff),原命中=ff.命中.sum(),现命中=ww.命中.sum(),
                   纠正=(ww.方向命中&~ff.方向命中).sum(),新增误判=(~ww.方向命中&ff.方向命中).sum()))
    dump(cross,'方向变化',where)
    if where==AN:
        compare=pair(j,w);dump(compare,'逐对检验')
        criteria=[]
        for m in IND:
            v=compare[(compare.方案==m)&(compare.对照=='R')&(compare.指标=='得分MAE')]
            t=v.iloc[0]if len(v)else pd.Series(oldeval.paired(j,'绝对误差',m,'R','得分MAE'))
            st=summary.set_index('方法')
            checks=dict(得分降低至少百分之五=t.相对改善百分数>=5,获胜至少四年=t.胜年>=4,删除任一年仍改善=t.留一年最小改善>0,
                        名次不变差=st.at[m,'名次MAE']<=st.at['R','名次MAE']+1e-12,方向不变差=st.at[m,'方向准确率']>=st.at['R','方向准确率']-1e-12)
            criteria.append(dict(方法=m,**checks,达到替换标准=all(checks.values())))
        dump(criteria,'事前替换条件')
    print(where.name)
    print(summary[['方法','得分MAE','名次MAE','方向准确率','下降判对','误报下降']].round(6).to_string(index=False))
def run():
    p=mainx();evaluate(p,MAIN,AN);evaluate(stress(p),[2023],PO)
if __name__=='__main__':run()
