"""核查测度的解释边界。独立于预测，不调参，不改变定稿。
强度、碳生产率和受约束的最小排放比共用资料，不视为独立的外部验证。
"""
from 时点对照 import *
from scipy.stats import spearmanr
def carbon_ratio(v,allrows):
    # 自身可行。给定投入上限、产出下限，在270个观测的凸组合中最小化排放相对值。
    d=allrows/v
    n=len(d)
    A=d[:,:4].T*np.array([1.,1.,1.,-1.])[:,None]
    b=np.array([1.,1.,1.,-1.])
    out=linprog(d[:,4],A_ub=A,b_ub=b,A_eq=np.ones((1,n)),b_eq=[1.],method='highs',options=core.opts)
    assert out.success and 0<out.fun<=1+1e-8
    assert max(A@out.x-b)<1e-7 and abs(out.x.sum()-1)<1e-8
    close=out.ineqlin.marginals@b+out.eqlin.marginals[0]
    assert abs(out.fun-close)<1e-7
    return min(1.,out.fun)
def compare():
    checklock()
    h=read('省年历史评分',HI).sort_values(KEY).reset_index(drop=True)
    assert len(h)==270 and len(h.drop_duplicates(KEY))==270
    X=h[core.fields].to_numpy()
    assert np.allclose(X,mainx().loc[mainx().index.get_level_values(1)>=2014,core.fields].to_numpy(),atol=1e-8,rtol=1e-13)
    data=[]
    for i,pt in enumerate(X):
        ref=np.delete(X,i,axis=0)
        s=core.sb(pt,ref)
        assert abs(s-h.得分.iloc[i])<1e-9
        tmp=[]
        for col,sgn in [(4,-1),(4,1),(2,-1),(1,-1),(0,-1),(3,1)]:
            v=pt.copy()
            v[col]*=1+.01*sgn
            score=core.sb(v,ref)
            tmp.append(score-s)
        remove_population=core.reweight((ref/pt)[:,1:])
        data.append([*tmp,remove_population,carbon_ratio(pt,X)])
    cols=['排放减1%','排放增1%','能耗减1%','资本减1%','人口减1%','产出增1%']
    h[cols+['不计人口','最低排放比']]=np.asarray(data)
    h['碳生产率']=h.GDP_constant/h.Carbon
    h['能源生产率']=h.GDP_constant/h.energy_total
    h['碳能比倒数']=h.energy_total/h.Carbon
    h['原始名次']=h.groupby('year').得分.rank(ascending=False)
    v=[]
    for j in cols:
        dif=h[j]*(-1 if j=='排放增1%' else 1)
        assert min(dif)>=-1e-7
        v.append(dict(扰动=j,符合方向且可分辨=(dif>1e-8).sum(),数值不变=(abs(dif)<=1e-8).sum(),方向相反=(dif < -1e-8).sum(),
                      分差绝对值中位数=h[j].abs().median(),分差绝对值均值=h[j].abs().mean(),
                      相对变动绝对值中位百分数=100*(h[j]/h.得分).abs().median(),
                      跨过分数一=((h.得分-1)*(h.得分+h[j]-1)<-1e-14).sum()))
    perturb=pd.DataFrame(v)
    save(perturb,'固定参照单项扰动',HERE0)
    print(perturb.to_string(index=False))
    outcomes=['得分','普通VRS','不计人口','统一碳能比','无碳列','无能耗列','最低排放比','碳生产率','能源生产率','碳能比倒数']
    h['主升']=h.groupby('province').得分.diff()>1e-9
    h['总量升']=h.groupby('province').Carbon.diff()>0
    h['强度升']=h.groupby('province').碳强度.diff()>0
    mainpair=h.主升 & h.总量升 &h.强度升
    h['两期都在普通段']=(h.阶段=='普通')&(h.groupby('province').阶段.shift()=='普通')
    other=[];cross=[]
    for o in outcomes:
        rr=h.groupby('year')[o].rank(ascending=False,method='average')
        rhos=[spearmanr(z.得分,z[o]).statistic for y,z in h.groupby('year')]
        inc=h.groupby('province')[o].diff()>1e-9
        h[o+'改善']=inc
        net=inc & h.总量升 &h.强度升
        other.append(dict(指标=o,九年平均秩相关=np.mean(rhos),平均绝对位差=abs(rr-h.原始名次).mean(),同名次=(rr==h.原始名次).sum(),
                          改善次数=inc.sum(),改善且增排=(inc&h.总量升).sum(),改善且强度升=(inc&h.强度升).sum(),三项同升=net.sum(),
                          与原17对重叠=(mainpair&net).sum(),改善方向与主结果同升次数=(inc&h.主升).sum()))
        cross.append(o+'改善')
    dim=pd.DataFrame(other)
    save(dim,'指标与碳维度对照',HERE0)
    print(dim.to_string(index=False))
    save(h[KEY+['阶段','Carbon','碳强度']+outcomes+cols+cross],'逐省年指标复查',HERE0)
    # 直接读取此前逐省移出的独立全解。比较同一省前后两年，均用删除同一外省后的得分。
    free=read('逐省移出全解',HI).sort_values(['移出省份']+KEY).copy()
    assert len(free)==7830 and (free.province!=free.移出省份).all()
    free['移出后分差']=free.groupby(['移出省份','province']).移出后得分.diff()
    rm=free[free.year>2014].groupby(KEY).移出后分差.agg(移省最小分差='min',移省最大分差='max',移省仍升次数=lambda s:(s>1e-9).sum(),移省总次数='size')
    assert (rm.移省总次数==29).all()
    a=read('变化精确分解',HI)
    u=read('增列同期比较',HI)
    columns=KEY+['两期都在普通段','得分','最低排放比','Carbon','碳强度','不计人口改善','普通VRS改善','最低排放比改善','统一碳能比改善','无碳列改善']
    sub=h.loc[mainpair,columns].merge(a[KEY+['固定参照分差','参照净贡献','实际GDP','燃烧量']],on=KEY,validate='one_to_one').merge(u,on=KEY,validate='one_to_one').join(rm,on=KEY)
    assert len(sub)==17
    sub['一直同向']=(sub.移省仍升次数==29)&(sub.固定参照分差>1e-9)&sub.两期都在普通段&sub.六法均升
    save(sub,'三项同升的识别范围',HERE0)
    print(sub[['province','year','两期都在普通段','普通VRS改善','不计人口改善','固定参照分差','移省仍升次数','六法均升','最低排放比改善','一直同向']].to_string(index=False))
    print('两年均普通',sub.两期都在普通段.sum(),'同一268参照',sum(sub.固定参照分差>1e-9),'删任一外省',sum(sub.移省仍升次数==29))
if __name__=='__main__':compare()
