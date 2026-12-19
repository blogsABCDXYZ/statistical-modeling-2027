"""逐图计算与交叉核对。计算用原始精度，展示时才舍入。"""
from inputs import get,FILES,check_inputs,fp,rel,SHORT,GROUP,jsonfile
import numpy as np
import pandas as pd

PKEY=['province','year']
QKEY=PKEY+['方法']
MEAS=['人口','资本','实际GDP','能耗','碳能比']
FACT=['人口','资本存量','实际GDP','能耗','碳能比']
MAIN=['M','L','T','R','MR','MRT','W','逐项择优']
TYPES=['增速外推','年鉴原表','年鉴索引','日均推算']
CHANGES={'旧基准新指数':'采用旧 GDP 基准额','改用现价GDP':'采用现价 GDP','燃烧口径':'能耗与排放改用燃烧口径',
          '新基准旧指数':'采用旧 GDP 增长指数','仅省固投增速补缺':'仅用省投资增速补缺','年均人口':'采用年平均人口',
          '跨版衔接':'跨版本衔接能耗','投资价格仅用省CPI':'仅用省 CPI 平减投资','原清单未订正':'恢复清单原过程排放'}
ROUTES={'D':'直接预测','M':'增速中位数','L':'上年增速','T':'三年平均','R':'稳健岭分步','MR':'两法等权',
        'MRT':'三法等权','W':'动态加权','逐项择优':'逐项择优','H':'历史全国项','G':'预期加地方项','N':'全国预期','Q':'联动调整'}
SOURCES={
    1:['原表','历史','能耗资料'],2:['上海边界曲线','上海边界解','历史'],
    3:['资本','资本估计占比','原表'],4:['预处理测度逐项','预处理测度汇总','历史'],
    5:['历史','九年均值与排序'],6:['历史','移出','逐省移出汇总'],7:['历史','变化精确分解'],
    8:['历史','全部相邻年度'],9:['主对照逐省年','燃烧','成对反转路径','历史','能耗与碳能比年度分布'],
    10:['滚动信息隔离检验','基础量预测逐省年','滚动预测逐省年','原表'],
    11:['基础量预测逐省年','基础量预测误差','滚动预测逐省年','替回真值诊断','预测分差贡献'],
    12:['基础量预测逐省年','产出误差分年','产出误差分解','滚动预测逐省年','稳健性得分误差'],
    13:['滚动预测逐省年','评分规则与预测表现','排放下降识别','基础量预测逐省年','预测分差贡献']}
CHECKS=[]
def ok(msg,condition):
    if not bool(condition): raise ValueError(msg)
    CHECKS.append(msg)
def same(msg,a,b,tol=2e-8):
    try:np.testing.assert_allclose(np.array(a,dtype='float64'),np.array(b,dtype='float64'),rtol=1e-10,atol=tol,equal_nan=False)
    except AssertionError as exc:raise ValueError(msg) from exc
    CHECKS.append(msg)
def f(k):return get(k)
def keyed(t,key=PKEY):
    z=t.set_index(key).sort_index()
    if not z.index.is_unique:raise ValueError('出现重复的省年或方法记录')
    return z
def sign(x):return np.where(x>1e-8,1,np.where(x< -1e-8,-1,0))
def paired(history):
    a=history.reset_index()
    d=a.sort_values(PKEY).groupby('province')[['得分','Carbon','碳强度_吨每万元']].diff()
    x=a[PKEY].join(d).dropna()
    x.columns=PKEY+['效率差','排放差','强度差']
    ok('相邻年度三项差均无零值',x.iloc[:,2:].abs().min().min()>1e-10)
    x['得分上升']=x.效率差>0
    x['排放上升']=x.排放差>0
    x['强度上升']=x.强度差>0
    return keyed(x)
def aggregate_orders(frame,name):
    ans=[]
    for (t,yy),rows in frame.groupby(['规模','year'],sort=False):
        rows=rows.sort_values('province')
        ranks=rows[['B名次','E名次','F名次']].to_numpy()
        raw=rows[['B','E','F']]
        assert len(rows)==30 and (raw.nunique()==30).all() and (ranks==raw.rank(ascending=False)).all().all()
        i,j=np.triu_indices(30,1)
        b,e,h=(ranks[i]<ranks[j]).T
        be=b!=e
        bh=b!=h
        ans.append([name,t,int(yy),len(i),sum(~be&~bh),sum(be&bh),sum(~be&bh),sum(be&~bh),sum(be),sum(bh),sum(e!=h)])
    return pd.DataFrame(ans,columns=['范围','规模','年份','比较对','均未反转','等比也会反转','实际新增','实际抵消','一般转等比','一般转实际','等比转实际'])
def build():
    check_inputs()
    CHECKS.clear()
    out={}
    def add(n,name,frame):
        if isinstance(frame,pd.Series):frame=frame.to_frame()
        if frame.index.names!=[None]:frame=frame.reset_index()
        out.setdefault(n,{})[name]=frame.copy()
    # 每个面板按省名和年份对齐，绝不假设两张表行序相同。
    h=keyed(f('历史'))
    a=keyed(f('原表'))
    b=keyed(f('能耗资料').rename(columns={'地区':'province','数据年':'year'}))
    ok('正式面板为 30 省各 10 年，测度面板为每省 9 年',len(a)==300 and len(h)==270 and a.index.equals(b.index) and a.index.get_level_values(0).nunique()==30 and len(a.index.levels[1])==10 and h.index.equals(a.query('year>=2014').index))
    same('正式测度与原面板五项投入产出按省年逐值一致',h.iloc[:,:5],a.loc[h.index].iloc[:,:5])
    same('全社会能源与逐行取数资料一致',b['主口径能耗_万吨标准煤'],a.energy_total)
    same('属地排放等于清单燃烧排放加采用的水泥过程量',a.Carbon,b.清单燃烧排放_Mt+b.采用过程项_Mt)
    ok('295 项能耗直接披露，2 项水泥过程量经研究修订',(b.能耗依据性质=='年鉴或统计局直接披露').sum()==295 and (b.过程项处理!='保留原清单').sum()==2)
    same('碳强度单位为吨二氧化碳每万元实际 GDP',h.Carbon/h.GDP_constant*100,h.碳强度_吨每万元)
    same('九年同年名次逐年由未舍入分值复算',h.groupby('year').得分.rank(ascending=False),h.同年名次)
    gd=h.loc['广东',['GDP_constant','Carbon','energy_total','碳强度_吨每万元','得分','同年名次']].copy()
    for k in list(gd.columns[:4]):gd[k+'同比百分数']=gd[k].pct_change()*100
    gd['分差']=gd.得分.diff()
    same('广东 2021 年排放、实际 GDP、强度增幅与论文相符',gd.loc[2021,['Carbon同比百分数','GDP_constant同比百分数','碳强度_吨每万元同比百分数']].round(2),[11.15,8.30,2.63])
    add(1,'广东年度指标',gd)
    # 构造算例仅取自精简稿式（2-7），与上海实证扰动严格区分。
    z=np.arange(-100,101,dtype=float)/100
    q=1+z/100
    demo=pd.DataFrame({'比参照产出高百分数':z,'两阶段得分':np.where(q<=1,.9/(1+(1/q-.9)/2),1/(1-(1-1/q)/2)),
                       '方向距离得分':np.maximum(1,2-1/q),'阶段':np.where(z<=0,'普通','超效率')})
    same('公式例的等产出与提高 0.1% 两点',demo.loc[demo.比参照产出高百分数.isin([0,.1]),'两阶段得分'].round(6),[.857143,1.000500])
    ed=f('上海边界解').set_index('口径')
    cs=f('上海边界曲线')
    for k,r in ed.iterrows():
        sub=cs[cs.口径==k]
        u=sub[sub.阶段=='普通'].sort_values('增幅百分数').iloc[-1]
        v=sub[sub.阶段=='超效率'].sort_values('增幅百分数').iloc[0]
        same(k+' 临界值两侧各取 0.0001 个百分点，不跨界连线',[u.增幅百分数,v.增幅百分数,u.得分,v.得分,v.得分-u.得分],[r.临界增幅百分数-.0001,r.临界增幅百分数+.0001,r.左侧,r.右侧,r.两侧差])
        same(k+' 上海临界产出由原水平和扰动比例复算',r.临界实际GDP,h.loc[('上海',2022),'GDP_constant']*(1+r.临界增幅百分数/100))
    add(2,'公式构造例',demo)
    add(2,'上海边界解',ed)
    add(2,'上海扰动',cs)
    cap=keyed(f('资本').query('2018<=year<=2022'))
    capsum=f('资本估计占比').set_index('year')
    same('补缺依据 150 项四类无遗漏',cap.证据类别.value_counts().reindex(TYPES),[104,23,22,1])
    same('逐年计数与资本估计汇总一致',cap.groupby('year').证据类别.value_counts().unstack().reindex(columns=TYPES).fillna(0),capsum[TYPES])
    same('折旧留存比例按资本存量逐值复算',cap.折余外推投资/cap.Capital,cap.外推流量留存占比)
    same('资本存量与正式面板一致',cap.Capital,a.loc[cap.index,'Capital'])
    same('逐年留存比例中位数与汇总一致',cap.groupby('year').外推流量留存占比.median(),capsum['median'])
    add(3,'资本形成与折旧留存',cap[['证据类别','折余外推投资','Capital','外推流量留存占比']])
    add(3,'每年来源与占比',capsum)
    # 一次改一个处理条件，按同年其他 29 省排序。
    changes=f('预处理测度逐项')
    same('每个预处理条件的名次均由当年分值给出',changes.groupby(['条件','year']).得分.rank(ascending=False),changes.名次)
    m=changes.pivot(index=PKEY,columns='条件',values='名次')
    diff=m.subtract(m['主口径'],axis=0).abs()
    cmp=f('预处理测度汇总').set_index('条件')
    same('基准名次与历史面板一致',m['主口径'],h.同年名次)
    g=pd.DataFrame(index=pd.Index(CHANGES,name='条件'))
    for lo,hi,name in [(0,0,'不变'),(1,1,'一位'),(2,4,'二至四位'),(5,29,'五位以上')]:
        g[name]=((diff>=lo)&(diff<=hi)).sum()
    same('9 个处理条件各有 270 条年度名次记录',g.sum(axis=1),270)
    for name,series in [('变动数',(diff>0).sum()),('平均位差',diff.mean()),('最大位差',diff.max())]:
        g[name]=series
        same('9 个预处理条件与汇总一致，'+name,g[name],cmp.loc[g.index,name])
    add(4,'九种处理的绝对位差分布',g)
    add(4,'逐省年绝对位差',diff[list(CHANGES)])
    # 取年度得分的平均再排序，不以名次均值替代。
    same('规模效率由普通阶段两得分相除',h.普通CRS/h.普通VRS,h.规模效率)
    rd=h.groupby('province')[['得分','CRS','普通VRS','普通CRS','规模效率']].mean()
    for k in ['得分','CRS']:rd[k+'均值排序']=rd[k].rank(ascending=False).astype(int)
    same('30 省九年均值和排序与正式复算表逐项一致',rd,f('九年均值与排序').set_index('province').loc[rd.index,rd.columns])
    rd['绝对位差']=(rd.得分均值排序-rd.CRS均值排序).abs()
    add(5,'九年均分名次',rd.sort_values('得分均值排序'))
    leaves=f('移出')
    ok('逐省移出 7,830 个观测，无自身比较和重复',len(leaves)==7830 and not leaves.duplicated(PKEY+['移出省份']).any() and not (leaves.province==leaves.移出省份).any())
    same('移出前得分与正式记录一致',leaves.正式得分,h.得分.reindex(pd.MultiIndex.from_frame(leaves[PKEY])))
    same('逐省移出增量核算',leaves.移出后得分-leaves.正式得分,leaves.增量)
    ok('逐省移出没有超过数值容差的负增量',leaves.增量.min()>-1e-8)
    leaves['得分改变']=(leaves.增量>1e-8)
    ls=leaves.groupby('移出省份').agg(计数=('增量','size'),得分变动=('得分改变','sum'),平均变化=('增量','mean'),最大变化=('增量','max'))
    same('移出每省后各有 261 次重评，逐项与汇总相符',ls,f('逐省移出汇总').set_index('移出省份').loc[ls.index,ls.columns])
    same('每省移出均有 261 次重评',ls.计数,261)
    ls=ls.join(leaves.loc[leaves.groupby('移出省份').增量.idxmax()].set_index('移出省份')[PKEY].rename(columns={'province':'最大增量省份','year':'最大增量年份'}))
    ls.loc[ls.得分变动==0,['最大增量省份','最大增量年份']]=[None,None]
    mat=leaves.groupby(['移出省份','province']).得分改变.sum().unstack()
    same('受影响次数矩阵行和等于得分变动次数',mat.sum(axis=1),ls.得分变动)
    add(6,'移出后影响',ls.sort_values('得分变动',ascending=False))
    add(6,'各省受影响年数',mat)
    add(6,'移出后逐次增量',leaves[PKEY+['移出省份','增量','得分改变']])
    # 分解与相邻年度统计均保留全部 30 × 8 对。
    pair=paired(h)
    de=keyed(f('变化精确分解'))
    same('五项贡献加参照变化还原 240 个正式分差',de[MEAS].sum(axis=1)+de.参照净贡献,pair.效率差)
    same('固定参照分差等于五项贡献之和',de[MEAS].sum(axis=1),de.固定参照分差)
    ok('各项贡献在 120 种顺序的极差内，绝对最大项逐对复算',all((de['最小'+k]<=de[k]+1e-10).all() and (de['最大'+k]>=de[k]-1e-10).all() for k in MEAS) and (de[MEAS].abs().idxmax(axis=1)==de.最大绝对项).all())
    add(7,'广东五项分解',de.loc[[('广东',2021)]])
    add(7,'各项绝对贡献居首次数',de.最大绝对项.value_counts().rename('次数'))
    paircheck=keyed(f('全部相邻年度'))
    same('相邻年度省年数量和分差与原表一致',pair.效率差,paircheck.得分分差)
    flags=pair[['得分上升','排放上升','强度上升']]
    same('相邻年度得分、总量与强度的变动方向',flags,paircheck[['得分分差','Carbon增幅','碳强度增幅']]>0)
    ok('三项同升 18 对来自 13 省，未见总量降强度升',flags.all(axis=1).sum()==18 and flags[flags.all(axis=1)].index.get_level_values(0).nunique()==13 and not ((~pair.排放上升)&pair.强度上升).any())
    add(8,'相邻年度联合判别',pair)
    counts=flags.groupby(list(flags.columns)).size().reindex(pd.MultiIndex.from_product([[True,False]]*3,names=flags.columns),fill_value=0)
    add(8,'全部八种组合',counts.rename('次数'))
    tab=f('主对照逐省年')
    same('一般、等比、清单中的主清单得分与正式测度相同',keyed(tab.query("规模=='VRS'")).F,h.得分)
    rev=pd.concat([aggregate_orders(tab,'主口径'),aggregate_orders(f('燃烧'),'燃烧口径')],ignore_index=True)
    keys=['范围','规模']
    tot=rev.drop(columns='年份').groupby(keys).sum()
    same('同年省际比较每年 435 对，每个对照共 3915 对',tot.比较对,3915)
    same('反转集合的对称差等于新增加抵消',rev.实际新增+rev.实际抵消,rev.等比转实际)
    same('清单反转次数等于等比次数加新增减抵消',rev.一般转等比+rev.实际新增-rev.实际抵消,rev.一般转实际)
    cross=f('成对反转路径').query("年份=='全期'").set_index('规模')
    cols=['比较对','等比也会反转','实际新增','实际抵消','一般转等比','一般转实际','等比转实际']
    same('主口径 VRS 和 CRS 的省对计数均与原表一致',tot.loc['主口径'].loc[cross.index,cols],cross[cols])
    same('主口径与燃烧口径恢复实际碳能比分别改变 90 和 13 对',tot.xs('VRS',level='规模').等比转实际,[90,13])
    corr=h.groupby('year')[['energy_total','Carbon']].rank().groupby('year').corr().xs('Carbon',level=1)['energy_total']
    same('年度能耗与碳排放的秩相关由逐年秩复算',corr,f('能耗与碳能比年度分布').set_index('year').iloc[:,0])
    add(9,'反转集合',tot)
    add(9,'逐年反转集合',rev)
    predict(a,add)
    return out


def predict(a,add):
    s=keyed(f('滚动预测逐省年'),QKEY)
    b=keyed(f('基础量预测逐省年'),QKEY)
    w=f('滚动信息隔离检验').set_index('预测年')
    ok('5 个扩展窗口，15 组得分与 12 组基础量预测均为每年 30 省',len(s)==2250 and len(b)==1800 and (s.groupby(['方法','year']).size()==30).all() and (b.groupby(['方法','year']).size()==30).all())
    ok('预测所用训练年严格早于目标年，扰动隔离汇总符合预期',((s.训练截至+1)==s.index.get_level_values('year')).all() and (w.预测变化==0).all() and (w.外部信息正向对照=='通过').all())
    same('历史参照、增长训练和内层误差行数分别核对',w[['历史参照','增长训练','内层误差']],(w.index.to_numpy()[:,None]-np.array([2014,2015,2016]))*30)
    same('预测表的参照和训练条数与五轮隔离表相符',s[['训练行数','参照行数']],w.loc[s.index.get_level_values('year'),['增长训练','历史参照']])
    ok('所有方法使用相同省年实绩分和上年重算分',(s.groupby(PKEY)[['实绩分','上年分']].nunique()==1).all().all())
    same('得分误差逐行复算',(s.预测分-s.实绩分).abs(),s.绝对误差)
    for col in ['预测','实绩']:
        same(col+'得分的年内名次',s.groupby(['方法','year'])[col+'分'].rank(ascending=False),s[col+'分名次'])
    same('名次误差逐行复算',(s.预测分名次-s.实绩分名次).abs(),s.名次误差)
    same('得分下降的分类基于同一滚动前沿的上年重算分',sign(s.实绩分-s.上年分),s.实际方向)
    same('预测方向以同一滚动前沿的上年重算分判定',sign(s.预测分-s.上年分),s.预测方向)
    ok('实绩方向 54 次下降，96 次上升',((s.实际方向<0).groupby('方法').sum()==54).all() and ((s.实际方向>0).groupby('方法').sum()==96).all())
    s['正确报降']=(s.预测方向<0)&(s.实际方向<0)
    s['误报']=(s.预测方向<0)&(s.实际方向>0)
    s['漏报']=(s.预测方向>=0)&(s.实际方向<0)
    s['正确非降']=(s.预测方向>=0)&(s.实际方向>0)
    summary=s.groupby('方法').agg(得分MAE=('绝对误差','mean'),名次MAE=('名次误差','mean'),降命中=('正确报降','sum'),漏报=('漏报','sum'),误报=('误报','sum'),正确非降=('正确非降','sum'))
    baseline=f('评分规则与预测表现').query("能源=='主口径' and 规模=='VRS' and 评分=='清单'").set_index('方法')
    fields=['得分MAE','名次MAE','降命中','误报']
    same('15 组判降与误差汇总复核',summary[fields],baseline.loc[summary.index,fields])
    ann=s.groupby(['方法','year']).绝对误差.mean().unstack()
    same('五年等权平均与 150 个省年的平均一致',ann.mean(axis=1),summary.得分MAE)
    sr=f('稳健性得分误差').set_index('检查').loc['主口径']
    methods=['D','M','R','N','G','Q']
    same('六种方法的主口径得分误差与稳健性复算表一致',sr[methods],summary.loc[methods,'得分MAE'])
    same('预测排放按预测能耗乘预测碳能比还原',b.预测口径内排放,b.预测能耗*b.预测碳能比)
    same('核算排放与正式记录一致',b.核算口径内排放,a.loc[b.index.droplevel('方法'),'Carbon'])
    for k in FACT:
        same(k+'水平由上年水平与对数增量复原',b['上年'+k]*np.exp(b['增量'+k]),b['预测'+k])
        same(k+'误差按 100 倍对数差复算',np.log(b['预测'+k]/b['核算'+k])*100,b['误差'+k])
    b['降命中']=(b.预测口径内排放<b.上年口径内排放)&(b.核算口径内排放<b.上年口径内排放)
    b['排放实降']=b.核算口径内排放<b.上年口径内排放
    emis=b.groupby('方法')[['排放实降','降命中']].sum()
    same('排放下降以实物总量计，和效率下降分别统计',emis,f('排放下降识别').set_index('方法').loc[emis.index,['实降','正确判降']])
    gc=s.xs(('贵州',2018),level=PKEY).loc[['D','R']]
    same('贵州直接法与分步法同一信息，同一名次，两种方向',gc[['预测方向','实际方向','预测分名次','实绩分名次']],[[1,-1,21,21],[-1,-1,21,21]])
    gain=s.绝对误差.unstack('方法')
    spread=gain.D-gain.R
    flag=(s.预测方向==s.实际方向).unstack('方法')
    pool=spread[(spread>0)&flag.R&(~flag.D)]
    ok('贵州实例按原文事后筛选，12 个候选中误差改善最接近全样本均值',len(pool)==12 and (pool-spread.mean()).abs().idxmin()==('贵州',2018))
    add(10,'历史信息窗口',w)
    add(10,'贵州两条路线',gc)
    add(10,'贵州分步法还原',b.loc[[('贵州',2018,'R')]])
    bm=b[['误差'+k for k in FACT]].abs().groupby('方法').mean()
    bm.columns=FACT
    same('五个基础量的平均绝对对数误差逐列核对',bm,f('基础量预测误差').set_index('方法').loc[bm.index,FACT])
    add(11,'五项误差和得分误差',bm.loc[MAIN].join(summary.得分MAE))
    diag=keyed(f('预测分差贡献'))
    dt=f('替回真值诊断').set_index('替回真实量')
    same('事后单项替回诊断不混入可实施的预测',(diag[['替回'+k for k in FACT]].sub(diag.实绩分,axis=0)).abs().mean(),dt.loc[FACT,'事后MAE'])
    add(11,'事后替回诊断',dt)
    add(11,'得分与名次汇总',summary)
    z=b.误差实际GDP.rename('带符号误差').reset_index()
    group=z.groupby(['方法','year'])
    z['共同']=group.带符号误差.transform('mean')
    z['省际']=z.带符号误差-z.共同
    cols=['R','H','N','G']
    num=z[z.方法.isin(cols)].copy()
    clean=num[['方法','year','带符号误差','共同','省际']].copy()
    clean[['带符号误差','共同','省际']]=clean[['带符号误差','共同','省际']].abs()
    byyear=clean.groupby(['方法','year']).mean()
    byyear.columns=['总误差','年度共同偏差','省际差异误差']
    byyear['带符号共同偏差']=num.groupby(['方法','year']).共同.mean()
    same('实际 GDP 逐年共同偏差和省际差异误差分开复算',byyear,keyed(f('产出误差分年'),['方法','year'])[byyear.columns])
    overal=byyear.groupby('方法').mean().iloc[:,:3]
    same('四种 GDP 预测的五年平均与正式统计量一致',overal,f('产出误差分解').set_index('方法').loc[overal.index,overal.columns])
    same('地方项相同，H 和 G 去均值后的误差逐条相等',num.query("方法=='H'").省际,num.query("方法=='G'").省际)
    ok('G 相对 H 的 GDP 总误差每年均较小，五年减少 23.15%',(byyear.loc['G','总误差']<byyear.loc['H','总误差']).all() and round((1-overal.loc['G','总误差']/overal.loc['H','总误差'])*100,2)==23.15)
    ok('N 相对 R 前两年得分误差较大，后三年较小',(ann.loc['N']<ann.loc['R']).tolist()==[False,False,True,True,True])
    add(12,'实际GDP年度误差',byyear)
    add(12,'实际GDP五年均值',overal)
    add(12,'得分年度误差',ann.join(summary.得分MAE))
    ok('下降事件和非下降事件的分母互斥且不遗漏',((summary.降命中+summary.漏报)==54).all() and ((summary.误报+summary.正确非降)==96).all())
    add(13,'预测误差与效率下降',summary)
    add(13,'实物排放下降',emis)
    same('分步法历史边界误判复核',s.xs('R',level='方法').跨界误判,diag.误判)
    crossed=s.xs('R',level='方法')
    ok('分步法四次跨界误判的误差占比',crossed.跨界误判.sum()==4 and round(crossed.loc[crossed.跨界误判,'绝对误差'].sum()/crossed.绝对误差.sum()*100,2)==20.83)
    add(13,'预测分步法跨界误判',crossed[crossed.跨界误判])
    add(13,'逐省年预测方向',s[['上年分','预测分','实绩分','绝对误差','名次误差','预测方向','实际方向','正确报降','误报']])
if __name__=='__main__':
    data=build()
    print('检查数',len(CHECKS),'图数',len(data))
    print(data[13]['预测误差与效率下降'].to_string(index=False))
