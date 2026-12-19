"""用修订底表复核历史测度、参照敏感性、两种解法和分解。没有读取 2023 年观测。"""
from 公共 import *
from scipy.optimize import linprog
from scipy.stats import spearmanr
from itertools import chain
S='五经普与配套清单'
FIVE=['人口','资本','实际GDP','燃烧量','碳能比']
def direct_fractional(point,ref):
    # 以原分式的参数规划复核两阶段得分，避免只重复同一线性化。
    a=ref/point;n=len(ref)
    signs=np.array([1,1,1,-1,1]);us=signs[:,None]*a.T
    def lp(c,u,r,e,bounds=(0,None)):
        z=linprog(c,A_ub=u,b_ub=r,A_eq=e[None,:],b_eq=[1.],bounds=bounds,method='highs',options=core.opts)
        if not z.success and z.status!=2:raise ArithmeticError(z.message)
        return z
    num=a[:,:3].mean(1);den=1+.5*(a[:,3]-a[:,4])
    e=np.ones(n)
    r=1.
    for i in range(50):
        sol=lp(num-r*den,us,signs,e)
        if not sol.success:break
        r1=sol.x@num/(sol.x@den)
        if abs(r-r1)<1e-10:
            if r1<1-1e-8:return r1,'普通',i+1
            break
        r=r1
    # 超效率分子 1+前三松弛均值，分母 1-后两松弛均值。显式下界排除非正分母。
    p=np.r_[np.zeros(n),np.ones(3)/3,0.,0.]
    q=np.r_[np.zeros(n+3),.5,.5]
    a2=np.vstack([np.c_[us,-np.eye(5)],q])
    r=1.
    for j in range(50):
        z=lp(p+r*q,a2,np.r_[signs,1-1e-7],np.r_[e,np.zeros(5)])
        assert z.success
        r1=(1+z.x@p)/(1-z.x@q)
        if abs(r1-r)<1e-10:return r1,'超效率',i+j+2
        r=r1
    raise ArithmeticError('参数规划未收敛')
def section(t):
    x=core.period(mainx()[core.fields],2014,2022);v=x.to_numpy()
    pv=x.index.get_level_values('province').to_numpy();ys=years(x).to_numpy()
    out=[];decomp=[];drops=[];pa=[]
    for i in np.flatnonzero(ys==t):
        a=np.arange(len(x))!=i
        p=pv[i];ref=v[a];pt=v[i]
        val,w,stage=core.sb(pt,ref,details=True)
        check,cstage,it=direct_fractional(pt,ref)
        assert stage==cstage and abs(val-check)<1e-7
        crs=core.sb(pt,ref,True);same=core.sb(pt,v[a&(ys==t)]);seq=core.sb(pt,v[a&(ys<=t)])
        ddf=core.ddf(pt,ref);ddfs=core.ddf(pt,v[a&(ys<=t)])
        r=ref/pt;eq=r.copy();eq[:,4]=r[:,2]
        eqr=core.reweight(eq);noc=core.reweight(r[:,:4],False);noe=core.reweight(r[:,[0,1,3,4]])
        # 用包含自身的普通模型与超效率截顶核对，跨零时不以分数直接相除。
        pure=core.sb(pt,v);tech=core.sb(pt,v,True)
        assert max(abs(pure-min(1,val)),abs(tech-min(1,crs)))<1e-7
        out.append([p,t,val,stage,check,abs(check-val),it,crs,same,seq,ddf,ddfs,eqr,noc,noe,pure,tech,tech/pure])
        for drop in np.unique(pv[pv!=p]):
            used=(pv[a]==drop)&(w>1e-10)
            # 全部重算，不根据某个最优解有没有正权重而跳过。
            removed=core.sb(pt,v[a&(pv!=drop)])
            assert removed>=val-1e-7
            drops.append([p,t,drop,used.any(),val,removed,removed-val])
        for amp in [.001,.005,.01]:
            lo=pt*(1+amp*core.s);hi=pt*(1-amp*core.s)
            l=core.sb(lo,ref);h=core.sb(hi,ref)
            ld=core.ddf(lo,ref);hd=core.ddf(hi,ref)
            pa.append([p,t,amp,val,l,h,l<1-1e-7 and h>1+1e-7,max(h-val,val-l),max(min(1,h)-min(1,val),min(1,val)-min(1,l)),max(hd-ddf,ddf-ld)])
        if t>2014:
            prev=i-1
            assert pv[prev]==p and ys[prev]==t-1
            ref2=v[a&(np.arange(len(x))!=prev)]
            start=core.sb(v[prev],np.delete(v,prev,axis=0))
            vals=core.decompose(core.factor(v[prev]),core.factor(v[i]),ref2)
            dr=vals[0]-start+val-vals[1]
            res=val-start-sum(vals[3:8])-dr
            assert abs(res)<1e-8
            decomp.append([p,t,start,val,val-start,dr,res,*vals])
    return out,decomp,drops,pa
def shanghai(x):
    point=x.loc[('上海',2022),core.fields].values.astype(float)
    a=[];b=[]
    for label,reference in [('滚动240',x.loc[years(x)<=2021,core.fields]),('共同269',x[core.fields].drop(('上海',2022)))]:
        subset=reference.to_numpy()
        ids=[0,1,2,4];rel=subset/point
        lp=linprog(-rel[:,3],A_ub=rel[:,ids].T,b_ub=np.ones(4),A_eq=np.ones((1,len(rel))),b_eq=[1.],method='highs',options=core.opts)
        assert lp.success
        bound=-lp.fun-1
        def score(d):
            q=point.copy();q[3]*=1+d
            s,w,st=core.sb(q,subset,details=True)
            return s,st,core.ddf(q,subset)
        left=score(bound-1e-6);right=score(bound+1e-6)
        assert left[1]=='普通' and right[1]=='超效率'
        z=reference.index[lp.x>1e-8]
        b.append(dict(口径=label,得分=score(0)[0],临界增幅百分数=100*bound,临界实际GDP=point[3]*(1+bound),左侧=left[0],右侧=right[0],两侧差=right[0]-left[0],
            左侧方向分=left[2],右侧方向分=right[2],边界参照='、'.join(f'{p}{t}' for p,t in z)))
        top=max(.01,bound+.002)
        for i in sorted(set(np.r_[np.linspace(0,top,161),bound-1e-6,bound+1e-6])):
            a.append([label,100*i,*score(i)])
    dump(pd.DataFrame(a,columns=['口径','增幅百分数','得分','阶段','方向分']),'上海边界曲线',HI)
    dump(b,'上海边界解',HI)
def run():
    x=core.period(mainx(),2014,2022)
    with ProcessPoolExecutor(max_workers=4)as pool:u=list(pool.map(section,range(2014,2023)))
    out,d0,drop,pa=[list(chain.from_iterable(a)) for a in zip(*u)]
    h=pd.DataFrame(out,columns=KEY+['得分','阶段','分式复核','两解绝对差','分式迭代数','CRS','同期','序贯','方向分','序贯方向','统一碳能比','无碳列','无能耗列','普通VRS','普通CRS','规模效率']).set_index(KEY).sort_index()
    h=h.join(x[core.fields],validate='1:1')
    h['碳强度']=100*h.Carbon/h.GDP_constant
    h['碳能比']=h.Carbon/h.energy_total
    rule=['得分','CRS','同期','序贯','方向分','序贯方向','统一碳能比','无碳列','无能耗列']
    for k in rule:
        h[k+'名次']=h.groupby(level='year')[k].rank(ascending=False,method='average')
        h[k+'分差']=h.groupby(level='province')[k].diff()
    for k in ['Carbon','碳强度','GDP_constant','Population','Capital','energy_total','碳能比']:
        h[k+'增幅']=100*h.groupby(level='province')[k].pct_change()
    g0=get('修订后历史效率与名次',BASE).set_index(KEY).sort_index()
    cols=['得分','CRS','同期','序贯','得分名次','普通VRS','普通CRS','规模效率']
    assert len(h)==270 and h.index.equals(g0.index) and np.max(abs(h[cols].values-g0[cols].values))<1e-7
    dump(h.reset_index(),'省年历史评分',HI)
    q=h[h.得分分差.notna()].copy()
    co=(q.Carbon增幅>0)&(q.碳强度增幅>0)
    stats=[]
    for name in rule:
        upt=q[name+'分差']>0
        q[name+'同升']=upt&co
        rr=(h[name+'名次']-h.得分名次).abs()
        rho=np.mean([spearmanr(a.得分名次,a[name+'名次']).statistic for y,a in h.groupby(level=1)])
        stats.append(dict(评分=name,得分上升=upt.sum(),同升排放=(upt&(q.Carbon增幅>0)).sum(),同升强度=(upt&(q.碳强度增幅>0)).sum(),
            三项同升=(upt&co).sum(),原例保留=(upt&co&(q.得分分差>0)).sum(),平均名次差=rr.mean(),最大名次差=rr.max(),年均秩相关=rho,完全相同名次=sum(rr==0)))
    check5=['得分','CRS','方向分','序贯','序贯方向']
    q['五法均升']=q[[k+'同升'for k in check5]].all(axis=1)
    q['两项碳增幅超百分之一']=(q.Carbon增幅>1)&(q.碳强度增幅>1)
    q['分升超百分之一分']=q.得分分差>.01
    dump(stats,'九种参照与评分',HI)
    dump(q.reset_index(),'全部相邻年度',HI)
    dump(q[q.得分同升].reset_index(),'三项同升清单',HI)
    directions=[]
    for nm,gg in [('全部',q),('得分提高',q[q.得分分差>0]),('得分下降',q[q.得分分差<0])]:
        for vc in [True,False]:
            for vi in [True,False]:
                directions.append([nm,'升' if vc else '降','升' if vi else '降',sum(((gg.Carbon增幅>0)==vc)&((gg.碳强度增幅>0)==vi))])
    assert not (q[['得分分差','Carbon增幅','碳强度增幅']]==0).any().any()
    dump(pd.DataFrame(directions,columns=['类别','总量方向','强度方向','数量']),'升降交叉表',HI)
    annual=h.groupby(level='year').agg(均值=('得分','mean'),中位数=('得分','median'),下四分位=('得分',lambda a:a.quantile(.25)),上四分位=('得分',lambda a:a.quantile(.75)),最低分=('得分','min'),最高分=('得分','max'),超效率阶段=('阶段',lambda a:sum(a=='超效率'))).reset_index()
    dump(annual,'年度分布',HI)
    prov=h.groupby(level='province')[['得分','CRS','同期','序贯','普通VRS','普通CRS','规模效率']].mean()
    for k in ['得分','CRS','同期','序贯']:prov[k+'均值排序']=prov[k].rank(ascending=False,method='min').astype(int)
    for t in [2014,2022]:prov[str(t)+'年得分']=h.xs(t,level=1).得分;prov[str(t)+'年名次']=h.xs(t,level=1).得分名次
    dump(prov.sort_values('得分均值排序').reset_index(),'九年均值与排序',HI)
    v=pd.DataFrame(d0,columns=KEY+['上年正式分','本年正式分','正式得分变动','参照净贡献','加总残差','起点分','终点分','固定参照分差']+FIVE+['最小'+k for k in FIVE]+['最大'+k for k in FIVE]).set_index(KEY).sort_index()
    v['最大绝对项']=v[FIVE].abs().idxmax(axis=1)
    v['含参照最大项']=v[FIVE+['参照净贡献']].abs().idxmax(axis=1)
    orig=get('历史变化五项分解',BASE).query("方案==@S").set_index(KEY).sort_index()
    assert v.含参照最大项.eq(orig.最大绝对项).all()
    assert (v.index==orig.index).all() and abs(v[FIVE]-orig[FIVE]).max().max()<1e-7
    assert np.max(abs(v.正式得分变动-q.得分分差))<1e-7
    dump(v.reset_index(),'变化精确分解',HI)
    m=[]
    for k in FIVE+['参照净贡献']:
        a=v[k];m.append([k,a.mean(),abs(a).mean(),np.median(abs(a)),sum(a>1e-10),sum(a< -1e-10),sum(v.最大绝对项==k) if k in FIVE else np.nan,sum(v.含参照最大项==k)])
    dump(pd.DataFrame(m,columns=['因素','平均贡献','平均绝对贡献','中位绝对贡献','正贡献次数','负贡献次数','五项中绝对值最大次数','六项中绝对值最大次数']),'变化贡献汇总',HI)
    b=pd.DataFrame(drop,columns=KEY+['移出省份','正权重','正式得分','移出后得分','增量'])
    dump(b,'逐省移出全解',HI)
    tab=b.groupby('移出省份').agg(计数=('增量','size'),出现参照=('正权重','sum'),得分变动=('增量',lambda x:sum(x>1e-8)),平均变化=('增量','mean'),最大变化=('增量','max')).sort_values('平均变化',ascending=False)
    dump(tab.reset_index(),'逐省移出汇总',HI)
    pr=pd.DataFrame(pa,columns=KEY+['比例','正式分','不利分','有利分','跨界','最大变动','截顶最大变动','方向最大变动'])
    dump(pr,'边界同向压力',HI)
    shanghai(x)
    print('历史测度与逐行分解通过',len(h),len(v),h.两解绝对差.max());print(tab.head(4).round(6))
if __name__=='__main__':run()
