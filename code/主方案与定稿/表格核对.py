"""直接从两份 Markdown 的表格读回数字，按所示小数位与省年记录、复算表比对。"""
from 基准 import *
import re
from itertools import combinations

def tables(s):
    raw=re.findall(r'(?m)^\*\*表 ([\w]-\d+)　(.*)\*\*\n\n((?:\|.*\n)+)',s)
    out={}
    for n,caption,grid in raw:
        rows=[[s.strip() for s in line.strip('|').split('|')] for line in grid.strip().splitlines()]
        assert len(rows)>=3 and all(len(row)==len(rows[0]) for row in rows),n
        assert all(re.fullmatch(r':?-{3,}:?',x) for x in rows[1]),n
        assert n not in out,n
        out[n]=(caption,rows[0],rows[2:])
    return out

def proof(tab):
    verified={}
    def row(n,r,values,start=1):
        curr=tab[n][2][r]
        assert len(curr)>=len(values)+start,(n,r,curr)
        for j,value in enumerate(values,start):
            display=curr[j]
            raw=display.replace(',','').replace('−','-').replace('约 ','').replace(' ','')
            def number(a,x):
                if a=='—':
                    assert pd.isna(x),(n,r,display,x)
                    return
                if a.endswith('%'):a=a[:-1];x=x*100
                digits=len(a.partition('.')[2])
                t=float(a)
                assert abs(t-float(x))<=0.5000001*10**-digits and (digits!=0 or abs(t-x)<1e-7),(n,r,curr[0],display,x)
                verified[n]=verified.get(n,0)+1
            if isinstance(value,tuple):
                subs=re.split(r'[—/]',raw)
                assert len(subs)==len(value),(n,r,display,value)
                for a,x in zip(subs,value):number(a,x)
            else:number(raw,value)
    facts=keyed(HISTORY,FINAL)
    base=panel()
    alt=keyed(TEST,FINAL)
    assert len(base)==len(alt)==300 and len(facts)==270
    pd.testing.assert_frame_equal(base,keyed(SRC,FINAL),check_exact=True,check_dtype=False)
    pd.testing.assert_frame_equal(base.loc[facts.index],facts[base.columns],check_exact=True,check_dtype=False)
    pd.testing.assert_frame_equal(alt,keyed('实际输入',A_DIR),check_exact=True,check_dtype=False)
    orig=get('能源与排放来源索引',PAPER/'附录').set_index(['地区','数据年']).sort_index()
    assert orig.index.equals(base.index)
    check(orig.主口径能耗_万吨标准煤,base.energy_total)
    check(orig.稳健性燃烧能耗_万吨标准煤,alt.energy_total)
    check(orig.主口径属地排放_Mt,base.Carbon)
    check(orig.清单燃烧排放_Mt,alt.Carbon)
    check(orig.采用过程项_Mt+alt.Carbon,base.Carbon)
    assert set(orig.index[abs(orig.清单过程项_Mt-orig.采用过程项_Mt)>1e-8])=={('内蒙古',2017),('江西',2022)}
    assert orig.能耗依据性质.eq('年鉴或统计局直接披露').sum()==295
    for i,value in enumerate([30,270,240,150]):row('3-1',i,[value],2)
    for i,k in enumerate(MODEL):
        u=facts[k]
        row('3-2',i,[u.mean(),(u.min(),u.max())],3)
    raw=get('17类燃料逐项核验',BASE.parent/'核验')
    for i,(a,b) in enumerate([(2013,2017),(2018,2022),(2023,2023)]):
        sel=raw[raw.year.between(a,b)]
        for j,q in enumerate(['旧燃烧量','文献燃烧量']):
            x=abs(sel[q])>1e-9
            f=abs(sel.原始燃烧Mt)>1e-9
            row('3-3',2*i+j,[len(sel),(~x&~f).sum(),(x&f).sum(),(~x&f).sum(),(x&~f).sum()],2)
    feats=get('滚动上年特征').query("province=='湖南' and year==2022").iloc[0]
    for i,k in enumerate('ind urb rd open es lnKY lnEY lnYP'.split()):row('3-4',i,[feats[k]],2)
    t=get('预处理测度汇总').set_index('条件')
    for n,group in [('3-5','主口径 年均人口 仅省固投增速补缺 投资价格仅用省CPI 原清单未订正 跨版衔接 燃烧口径'),
                     ('3-6','主口径 旧基准新指数 新基准旧指数 改用现价GDP')]:
        for i,k in enumerate(group.split()):
            row(n,i,t.loc[k,'平均分差 最大分差 变动数 平均位差 最大位差 同升 交集'.split()])
    if '3-7' in tab:
        p=get('预处理预测汇总').set_index(['条件','训练起年'])
        for i,k in enumerate('主口径 仅省固投增速补缺 投资价格仅用省CPI 燃烧口径 跨版衔接 沿用旧经济比率 开放度封顶 取消标准化 加滞后均光 加滞后差分'.split()):
            u=p.loc[(k,2015)]
            row('3-7',i,[u.绝对误差,u.名次误差,p.loc[(k,2014),'绝对误差']])
    prov=facts.groupby(level=0)[['得分','CRS','普通VRS','普通CRS','规模效率']].mean()
    prov['V位']=prov.得分.rank(ascending=False)
    prov['C位']=prov.CRS.rank(ascending=False)
    for n in ['4-1','B-1']:
        for i,v in enumerate(tab[n][2]):
            u=prov.loc[v[0]]
            end=[u.普通VRS,u.普通CRS,u.规模效率] if n=='4-1' else [u.规模效率,*[facts.loc[(v[0],y),'同年名次'] for y in (2014,2022)]]
            row(n,i,[u.得分,u.V位,u.CRS,u.C位,*end])
    leave=get('逐省移出汇总').set_index('移出省份')
    for i,v in enumerate(tab['4-2'][2]):row('4-2',i,leave.loc[v[0],['计数','得分变动','平均变化','最大变化']])
    for i,v in get('变化贡献汇总').iterrows():
        row('4-3',i,[v.平均贡献,v.平均绝对贡献,v.中位绝对贡献,v.五项居首,v.六项居首])
    delta=facts[['得分','Carbon','碳强度_吨每万元']].groupby(level=0).diff().dropna()
    assert len(delta)==240
    up=delta.得分>0
    carbon=delta.Carbon>0
    ratio=delta.碳强度_吨每万元>0
    for i,mask in enumerate([up,~up,up|~up]):
        row('4-4',i,[(mask&x&y).sum() for x in [carbon,~carbon] for y in [ratio,~ratio]]+[mask.sum()])
    for i,u in get('各前沿对照').iloc[:6].iterrows():
        row('4-5',i,[u.平均位差,u.年均秩相关,u.得分上升,u.同升,u.与主结果重合])
    for i,(v,w) in enumerate(get('边界同向压力',C_DIR).groupby('比例')):
        row('4-6',i,[v,w.跨界.sum(),(w.最大变动>.1).sum(),w.最大变动.max(),w.截顶最大变动.max(),w.方向最大变动.max()],0)
    # 重建每一年的 435 对省际次序，以未舍入结果检查 3 种评分。
    forms=get('主对照逐省年')
    for i,sc in enumerate(['VRS','CRS']):
        xx=forms[forms.规模==sc].set_index(KEY).sort_index()
        assert xx.index.equals(facts.index)
        check(xx.F,facts['得分' if i==0 else 'CRS'])
        for j,(l,r) in enumerate([('B','F'),('B','E'),('E','F')]):
            ranks=xx[[l,r]].groupby(level=1).rank(ascending=False)
            shifts=abs(ranks[l]-ranks[r])
            corr=[]
            flips=[]
            for _,sub in ranks.groupby(level=1):
                assert len(sub)==30 and sub.nunique().eq(30).all()
                corr.append(sub[l].corr(sub[r]))
                flips.extend((a-c)*(b-d)<0 for (a,b),(c,d) in combinations(sub.values,2))
            assert len(flips)==3915
            row('4-7',i*3+j,[abs(xx[l]-xx[r]).mean(),(shifts>0).sum(),shifts.mean(),sum(flips),np.mean(corr)],2)
    links=get('内部和外部效度').set_index(['规模','参照'])
    for n,ids in [('4-8','每吨CO2实际GDP 反向碳能比 网格五类中心碳生产率 发电低强度 低电力因子 消纳比重'),
                  ('F-3','网格五类中心碳生产率 网格五类交叠碳生产率 网格含转化中心碳生产率 网格含转化交叠碳生产率'),
                  ('F-4','宁等名次正向 Fu等名次正向 绿色发展正向 资源利用正向')]:
        for i,k in enumerate(ids.split()):
            values=[links.loc[(m,k),v+'相关'] for m in ['VRS','CRS'] for v in ('BF' if n=='F-4' else 'BEF')]
            row(n,i,values,{'4-8':2,'F-3':1,'F-4':3}[n])
    edgar=links.loc[('VRS','网格五类中心碳生产率')]
    assert edgar.F相关>edgar.E相关
    years=get('滚动信息隔离检验')
    assert years.预测年.tolist()==list(range(2018,2023))
    assert (years.省级截至==years.预测年-1).all()
    assert years.预测变化.sum()==0 and years.核算分变化.sum()==150
    example=get('基础量预测逐省年').query("province=='贵州' and year==2018 and 方法=='R'").iloc[0]
    for i,name in enumerate('人口 资本存量 实际GDP 能耗 碳能比 口径内排放'.split()):
        delta0=example['增量'+name] if i<5 else example.增量能耗+example.增量碳能比
        row('5-1',i,[example['上年'+name],delta0,example['预测'+name],example['核算'+name]])
    first=get('基础量预测误差').set_index('方法')
    s=get('评分规则与预测表现').query("能源=='主口径'").set_index(['规模','评分','方法']).sort_index()
    main=s.loc[('VRS','清单')]
    steps=get('滚动预测逐省年')
    assert not steps.duplicated([*KEY,'方法']).any()
    for k,sub in steps.groupby('方法'):
        assert len(sub)==150 and (sub.训练截至==sub.year-1).all()
        check([abs(sub.预测分-sub.实绩分).mean(),abs(sub.预测分名次-sub.实绩分名次).mean()],
              main.loc[k,['得分MAE','名次MAE']].to_numpy(float))
    for n in ('5-2','5-3'):
        for i,rec in enumerate(tab[n][2]):
            k=rec[0].split()[-1]
            vals=first.loc[k,'人口 资本存量 实际GDP 能耗 碳能比'.split()] if n=='5-2' else main.loc[k,['得分MAE','得分RMSE']]
            row(n,i,vals)
    ref=main.loc['R','得分MAE']
    row('5-4',0,[ref])
    for i,u in get('替回真值诊断').iterrows():
        row('5-4',i+1,[u.事后MAE,ref-u.事后MAE])
    dec=get('产出误差分解').set_index('方法')
    for i,k in enumerate('RHNG'):row('5-5',i,dec.loc[k,['总误差','年度共同偏差','省际差异误差']])
    for i,k in enumerate('RNGQ'):
        err=main.loc[k,'得分MAE']
        row('5-6',i,[err,1-err/ref] if i else [err])
    for i,k in enumerate(['上年重算','R','N','Q']):
        m=main.loc[k]
        row('5-7',i,[m.得分MAE,m.名次MAE]+([] if i==0 else [(m.降命中,m.实降),m.误报]))
    ordered=list('DMRNGQ')
    cond=get('稳健性得分误差').set_index('检查')
    for i,rec in enumerate(tab['5-8'][2]):
        name={'替代资本':'仅省内增速补缺'}.get(rec[0],rec[0])
        row('5-8',i,cond.loc[name,ordered])
    for i,rec in enumerate(tab['5-9'][2]):
        cmp=s.loc[tuple(rec[:2])]
        d,r=cmp.loc[['D','R'],'得分MAE']
        row('5-9',i,[d,r,1-r/d,cmp.loc['R','名次MAE']],2)
    for i,key in enumerate(['Carbon','GDP_constant','碳强度_吨每万元','energy_total','碳能比_吨每吨标煤','得分','同期','同年名次']):
        a,b=[facts.loc[('广东',y),key] for y in (2020,2021)]
        row('6-1',i,[a,b,b/a-1 if i<5 else b-a])
    for i,rec in enumerate(tab['A-1'][2]):
        fuel=raw[raw.序号==i+1]
        assert fuel.热值PJ每原单位.nunique()==1
        row('A-1',i,[fuel.热值PJ每原单位.iloc[0]],4)
    for i,u in get('历年十月对中国次年实际GDP预测',OLD/'复核资料/IMF').query('目标年<=2022').iterrows():
        row('A-2',i,[u.目标年,u.增速百分数])
    three=keyed('三项同升清单')
    assert set(three.index)==set(delta.index[up&carbon&ratio])
    assert len(three)==len(tab['C-1'][2])==18
    for i,rec in enumerate(tab['C-1'][2]):
        u=three.loc[(rec[0],int(rec[1]))]
        row('C-1',i,[u.得分分差,u.Carbon增幅/100,u.碳强度增幅/100,u.同期分差],2)
        assert (rec[6]=='是')==u.五法均升 and (rec[7]=='是')==u.六法均升
    for i,mask in enumerate([three.得分同升,three.两项碳增幅超百分之一,three.两项碳增幅超百分之一&three.分升超百分之一分]):
        row('C-2',i,[mask.sum(),(mask&three.五法均升).sum(),(mask&three.六法均升).sum()])
    for i,year in enumerate(range(2018,2023)):
        u=steps.loc[steps.year==year].groupby('方法').绝对误差.mean()
        row('D-1',i,u[ordered])
    row('D-1',5,main.loc[ordered,'得分MAE'])
    pairs=get('得分误差配对').set_index(['方案','对照'])
    for i,rec in enumerate(tab['D-2'][2]):
        key=tuple(rec[0].split(' 对 '))
        row('D-2',i,pairs.loc[key,'改善 胜年 胜省 留一年最小改善 留一省最小改善 按年翻号双侧比例'.split()])
    for i,rec in enumerate(tab['E-2'][2]):
        u=orig.loc[(rec[0],int(rec[1]))]
        row('E-2',i,[u.主口径能耗_万吨标准煤] if i<5 else [u.清单过程项_Mt,u.采用过程项_Mt],4 if i<5 else 3)
    for i,u in get('预测边界标记').iterrows():row('E-3',i,[u.标记,u.标记且跨界,u.误报,u.漏报])
    scales=['VRS','CRS']
    pert=get('投入边界与参照敏感性').set_index(['规模','比较条件'])
    for i,k in enumerate('年均人口 年均资本 两项年均 扣住户 三年就业 三年扣住户 三年就业扣住户'.split()):
        row('F-1',i,[pert.loc[('VRS',k),'省年']]+[pert.loc[(sc,k),v] for sc in scales for v in ['名次改变','平均位差','最大位差']])
    comp=get('方向和弱可处置对照').set_index(['规模','方向','处置','起点'])
    for i,rec in enumerate(tab['F-2'][2]):
        m=(rec[0],'同缩' if rec[1]=='同步收缩' else '投入固定','排放上限' if rec[2]=='上限' else '弱等式')
        row('F-2',i,[comp.loc[(*m,'B'),'改变数'],*comp.loc[(*m,'E'),['改变数','顺序相反','至少一端并列']]],3)
    col=['F同升','最低排放比同升','两项均同升']
    triple=get('三种前沿两类指标升降').groupby(['规模','口径'])[col].sum()
    for i,rec in enumerate(tab['F-5'][2]):
        row('F-5',i,triple.loc[(rec[0],rec[1].replace('共同','全期原始'))],2)
    cmp=get('同一反转的口径稳定性').set_index(['规模','条件'])
    for i,k in enumerate('基准 燃烧口径 年均人口 年均资本 扣住户 同期 序贯'.split()):
        row('F-6',i,[cmp.loc[(sc,k),v] for sc in scales for v in ['本次反转','原方向保留']])
    assert set(tab)-set(verified)=={'1-1','2-1','E-1'}
    return verified
