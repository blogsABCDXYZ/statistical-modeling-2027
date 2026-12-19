"""只读验算。独立核查预测的时间、组合、排序、误差、分解加总及输出完整性。"""
from 共用 import *
from scipy.stats import rankdata
def close(a,b,tol=1e-9):np.testing.assert_allclose(a,b,atol=tol,rtol=tol,equal_nan=False)
def verify():
    if not __debug__:raise RuntimeError('验收需启用 assert，请去掉 -O 或 -OO 参数。')
    logs=[]
    def passed(where,what,desc):
        logs.append(dict(范围=where,检验=what,结果='通过',核对内容=desc))
    locked();passed('全局','事前约定','底表、基线函数与检验约定的 SHA-256 与留存值一致')
    p=panel()
    x=stress(p)
    first=get('逐项选法与权重').query('预测年==2018').set_index('基础量').loc[TARGETS]
    for folder,ts in [(OUT,list(MAIN)),(TEST,[2023])]:
        nr=30*len(ts)
        for item in get('预测文件指纹',folder).itertuples(index=False):
            f=folder/str(item.文件).replace('\\','/').split('/')[-1]
            assert digest(f)==item.SHA256 and f.stat().st_size==item.字节
        passed(folder.name,'预测封存','5 份预测和内层配置的文件指纹一致')
        a=get('封存_预测量',folder)
        b=get('效率名次方向逐项',folder)
        u=get('内层逐年损失',folder)
        r=get('逐项选法与权重',folder)
        agg=get('四类表现汇总',folder).set_index('方法')
        for f,labels in [(a,METHODS),(b,SCORES)]:
            assert set(f.year)==set(ts) and set(f.方法)==set(labels)
            assert not f.duplicated(KEY+['方法']).any()
            assert f.groupby(['year','方法']).size().eq(30).all()
        for yr in ts:
            l=u[u.预测年==yr]
            assert set(l.内层验证年)==set(range(2016,yr)) and len(l)==25*(yr-2016)
            z=l.groupby(['基础量','候选']).平均绝对对数误差百分数.mean().unstack().loc[TARGETS,SEEDS].values/100
            conf=r[r.预测年==yr].set_index('基础量').loc[TARGETS]
            close(conf[['内层误差'+k for k in SEEDS]].values/100,z)
            ww=(1/np.maximum(z,1e-8))
            ww=.1+.5*ww/ww.sum(axis=1,keepdims=True)
            close(ww.sum(axis=1),1)
            close(ww,conf[['权重'+k for k in SEEDS]].values)
            pick=[SEEDS[next(j for j,d in enumerate(row) if d<=min(row)+1e-12)] for row in z]
            assert conf.择优.tolist()==pick and conf.冻结择优.tolist()==first.择优.tolist()
            tx=a[a.year==yr].set_index(['方法','province']).sort_index()
            inc={k:tx.loc[k,['预测增量'+t for t in TARGETS]].values for k in METHODS}
            lag=x.loc[x.index.get_level_values('year')<yr].reset_index()
            lag=lag[lag.year>=2014].sort_values(KEY)
            lag['碳能比']=lag.Carbon/lag.energy_total
            cols=['Population','Capital','GDP_constant','energy_total','碳能比']
            g=np.log(lag[cols]).groupby(lag.province).diff()
            close(inc['M'],np.tile(g.median().values,(30,1)));close(inc['Z'],0)
            close(inc['L'],g.groupby(lag.province).last().values)
            close(inc['T'],g.groupby(lag.province).tail(3).groupby(lag.province).mean().values)
            close(inc['MR'],(inc['M']+inc['R'])/2)
            close(inc['MRT'],(inc['M']+inc['R']+inc['T'])/3)
            close(inc['S'],np.c_[inc['T'][:,:2],inc['MR'][:,2:4],inc['M'][:,4]])
            for key,me in [('',conf),('18',first)]:
                close(inc['W'+key],sum(inc[k]*me['权重'+k].to_numpy()for k in SEEDS))
                close(inc['H'+key],np.stack([inc[k][:,j] for j,k in enumerate(me.择优)],axis=1))
            lv=lag.groupby('province')[cols].last()
            for k in METHODS:
                expected=lv.values*np.exp(inc[k])
                assert lv.index.equals(tx.loc[k].index)
                close(expected,tx.loc[k,['预测'+t for t in TARGETS]].values)
                close(expected[:,3]*expected[:,4],tx.loc[k,'预测燃烧排放'].values)
            s=b[b.year==yr].set_index(['方法','province']).sort_index()
            close(s.loc['分均','预测得分'].values,(s.loc['M','预测得分'].values+s.loc['R','预测得分'].values)/2)
            close(s.loc['沿分','预测得分'].values,s.loc['R','上年分'].values)
            close(s.loc['旧分','预测得分'].values,s.loc['R','上轮当年核算分'].values)
            close(s.loc['Z','预测得分'].values,s.loc['R','同前沿上年分'].values,1e-7)
            for k in SCORES:
                d=s.loc[k]
                for c in ['预测得分','核算得分']:
                    close(rankdata(-d[c]),d[c+'名次'].values)
                for d0,d1 in [('实际方向','核算得分'),('预测方向','预测得分')]:
                    delta=d[d1]-d.上年分
                    close(np.sign(delta.mask(delta.abs()<=1e-9,0)),d[d0])
        passed(folder.name,'内层与滚动组合',f'{len(ts)*5} 组选择与权重，核对固定和动态组合、增长率与排放乘积')
        for k,v in b.groupby('方法'):
            m=agg.loc[k]
            close(abs(v.核算得分-v.预测得分).mean(),m.MAE)
            close(abs(v.核算得分名次-v.预测得分名次).mean(),m.名次MAE)
            assert (v.实际方向==v.预测方向).sum()==m.判对数
            assert ((v.实际方向<0)&(v.预测方向<0)).sum()==m.下降判对
            assert ((v.实际方向>=0)&(v.预测方向<0)).sum()==m.误报下降
        assert int(agg.loc['全升','判对数'])==int(agg.loc['R','上升数'])
        c=get('分项预测逐项',folder);tab=get('基础量误差',folder).set_index(['方法','基础量'])
        assert len(c)==nr*len(METHODS)*6 and set(c.基础量)==set(ALL)
        for key,j in c.groupby(['方法','基础量']):
            close(abs(np.log(j.预测量)-np.log(j.核算量)).mean()*100,tab.loc[key,'平均绝对对数误差'])
            close((abs(j.预测量-j.核算量)/j.核算量).mean()*100,tab.loc[key,'MAPE百分数'])
        passed(folder.name,'独立汇总',f'{nr*len(SCORES)} 行得分排名及方向、{len(c)} 行分项误差')
    for n,diff in [('得分误差五项精确分解','有符号分差'),('从稳健岭到组合_绝对误差差值分解','误差增量')]:
        h=get(n,QA);close(h[TARGETS].sum(axis=1),h[diff],1e-7)
        passed('诊断',n,f'五项逐行加总等于相应差值，检查 {len(h)} 条')
    h=get('单项更换预测方法_仅诊断')
    assert len(h)==60
    z=get('四类表现汇总').set_index('方法')
    close(h.loc[h.替代方法=='R','得分MAE'],z.loc['R','MAE'])
    t=get('逐省重训_选择与权重',QA)
    assert len(t)==750 and (t.回归训练行数==29*(t.year-2015)).all() and (t.校准年数==t.year-2016).all()
    close(t[['权重'+k for k in SEEDS]].sum(axis=1),1)
    passed('诊断','单项更换与逐省重训','60 组单换诊断，750 个逐省重训配置')
    c=get('资本按截至年回放',QA);assert len(c)==150 and c.资本复算差.abs().max()<1e-6
    c=get('替代资本_逐项得分',QA);assert len(c)==2400 and c.year.max()==2022
    passed('诊断','资本递推与替代回测','150 个资本存量按当时年份截断重建，2,400 个替代口径得分')
    a=get('未来扰动复算',QA)
    close(a.iloc[:,3:8].values,0);assert a.预测行数.sum()==2880 and a.事后核算分变化省数.eq(30).all()
    q=get('内外层双解核对',QA);assert q.增量解最大绝对差.max()<1e-7
    f=get('既有底稿数值复现',QA);assert f.样本.sum()==1080 and f.iloc[:,-3:].max().max()<1e-7
    passed('全局','未来扰动与双解','扰动后 2,880 项得分不变，两种优化算法的增量差低于 10 的负七次方')
    passed('全局','复现原流程','六种旧方法合计 1,080 项得分与原结果在容差内一致')
    save(logs,'验收清单',QA)
    print('数值验收全部通过，共',len(logs),'组。')
if __name__=='__main__':verify()
