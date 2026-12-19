"""拓展诊断。基准运行后增加，不能用于反向选权。对含自身的普通前沿另作弱可处置与投影分解。"""
from 基础 import *
from 分项对照 import compare,paths,level

def directional(a,scale,weak=False,shrink=False):
    """输入上限固定或与排放同步收缩。按观测自身同向量扩张好产出、压缩坏产出。
    弱可处置版本将产出活动量 mu 和停止活动量 eta 分开，同时以等式约束排放。
    """
    n,h=a.shape
    xv=np.ones(3) if shrink else np.zeros(3)
    X,Y=a[:,:3].T,a[:,3]
    if weak:
        assert h==5
        A=np.vstack([np.c_[X,X,xv],np.r_[-Y,np.zeros(n),1.]])
        b=np.array([1.,1.,1.,-1.])
        C=[np.r_[a[:,4],np.zeros(n),1.]];d=[1.]
    else:
        s=np.ones(h);s[3]=-1
        A=np.c_[(a*s).T,np.r_[xv,np.ones(h-3)]]
        b=s
        C=[];d=[]
    if scale=='VRS':
        C.append(np.r_[np.ones(A.shape[1]-1),0.]);d.append(1.)
    z=lp(np.r_[np.zeros(A.shape[1]-1),-1.],A,b,np.array(C) if C else None,d if C else None)
    beta=-z.fun
    assert beta>=-TOL and (h==4 or beta<1+TOL)
    return 0. if abs(beta)<EPS else float(beta)

def projected(a,scale):
    """以普通 F 最优解的投入、产出组合分解排放差，并约束在同一最优值上另求组成项上、下界。"""
    v,w,_,D,p=score(a,scale,'F',True)
    n=len(a); e=p[2];c=p[4]
    assert e>0 and c>0
    # 保持目标分式值不变即 N - v( y - c )/2 = v。两个二级规划的目标都为原始 lambda 的线性函数。
    constr=[a[:,:3].mean(1)-v*(a[:,3]-a[:,4])/2]
    rhs=[v]
    if scale=='VRS':constr.append(np.ones(n));rhs.append(1.)
    A=(a*core.s).T
    def bound(vector):
        vals=[lp(k*vector,A,core.s,np.array(constr),rhs).fun*k for k in [1,-1]]
        assert vals[1]>vals[0]-TOL
        return vals
    lo,hi=bound(a[:,2]-a[:,4])
    assert lo-TOL<=e-c<=hi+TOL and max(c,e)<=1+TOL
    g=c/e
    return dict(普通得分=v,组合能耗比=e,组合排放比=c,组合相对碳能比=g,
                归一排放差=1-c,先能耗项=1-e,后碳能比项=e-c,先碳能比项=1-g,后能耗项=g*(1-e),
                对称能耗项=(1-e)*(1+g)/2,对称碳能比项=(1-g)*(1+e)/2,
                后碳能比最小=lo,后碳能比最大=hi,后碳能比区间宽度=hi-lo)
def fit(scale):
    m=frame()
    v=arr(m);items=[];shifts=[]
    for i,x in enumerate(v):
        p=v/x
        a=np.delete(p,i,axis=0)
        result=dict(规模=scale,province=m.province.iloc[i],year=m.year.iloc[i],**projected(p,scale))
        for f in FORMS:
            h=mkr(p,f)
            for shrink in [False,True]:
                k='同缩' if shrink else '投入固定'
                beta=directional(h,scale,False,shrink)
                # 单调变换只为给定同年可比次序，beta 本身保留。含自身保证非负。
                result[k+f+'距离']=beta
                result[k+f]=1/(1+beta)
                if f!='B':
                    r=directional(h,scale,True,shrink)
                    result[k+'弱'+f+'距离']=r
                    result[k+'弱'+f]=1/(1+r)
            if f!='B':
                for w in [.25,.5,.75]:
                    tag=f+str(int(w*100))
                    result[tag]=score(mkr(a,f),scale,f,wb=w)[0]
            else:result[f]=score(mkr(a,f),scale,f)[0]
        items.append(result)
        for param,factor in [('单改排放',[1,1,1,1,.99]),('能耗排放同降',[1,1,.99,1,.99]),
                             ('单改GDP',[1,1,1,1.01,1]),('单改能耗',[1,1,.99,1,1]),
                             ('单改资本',[1,.99,1,1,1]),('单改人口',[.99,1,1,1,1])]:
            sc,_,stage,_,_=score(a/np.asarray(factor),scale,'F')
            assert sc>=result['F50']-TOL
            shifts.append(dict(规模=scale,province=m.province.iloc[i],year=m.year.iloc[i],条件=param,
                               原始分=result['F50'],扰动分=sc,扰动阶段=stage,分差=sc-result['F50'],
                               相对增幅百分数=100*(sc/result['F50']-1)))
        # 更换整列计量单位不应改变比分。所有省年都重复检验。
        convert=np.array([1e4,1e8,1e4,1e8,1e6])
        anew=np.delete(v*convert,i,axis=0)/(x*convert)
        result['单位换算差']=abs(score(anew,scale,'F')[0]-result['F50'])
    return pd.DataFrame(items),pd.DataFrame(shifts)
def run():
    with Pool(2) as pool:all_=list(pool.map(fit,SCALES))
    obj=pd.concat([x for x,_ in all_],ignore_index=True)
    shifts=pd.concat([s for _,s in all_],ignore_index=True)
    ref=tbl('主对照逐省年')[['规模',*KEY,'energy_total','Carbon','GDP_constant','F','E','方向F','普通F','B','F首阶段']]
    z=obj.merge(ref,on=['规模',*KEY,'B'],how='left',validate='1:1')
    assert z.F.notna().all()
    assert (z.单位换算差<TOL).all()
    for c,d in [('普通得分','普通F'),('F50','F'),('E50','E'),('同缩E','同缩B')]:assert abs(z[c]-z[d]).max()<TOL
    assert abs(z.同缩F距离-(1-z.方向F).clip(lower=0)).max()<TOL
    for x,y in [('对称碳能比项','对称能耗项'),('先能耗项','后碳能比项'),('后能耗项','先碳能比项')]:
        assert abs(z[x]+z[y]-z.归一排放差).max()<1e-8
    shifts=shifts.merge(ref[['规模',*KEY,'F首阶段']],on=['规模',*KEY],validate='m:1')
    stat=[];note=[];diag=[];pert=[]
    for (sc,k),t in shifts.groupby(['规模','条件']):
        pert.append(dict(规模=sc,条件=k,上升=(t.分差>EPS).sum(),持平=(abs(t.分差)<=EPS).sum(),下降=(t.分差<-EPS).sum(),
                         中位相对增幅百分数=t.相对增幅百分数.median(),平均相对增幅百分数=t.相对增幅百分数.mean(),
                         最大相对增幅百分数=t.相对增幅百分数.max(),跨阶段=(t.F首阶段!=t.扰动阶段).sum()))
    for sc,t in z.groupby('规模'):
        for k in ['投入固定','同缩']:
            for spec in ['','弱']:
                a=t.copy()
                a['B']=a[k+'B'];a['E']=a[k+spec+'E'];a['F']=a[k+spec+'F']
                for s,r in [('B','F'),('E','F')]:
                    out=compare(a,s,r)
                    # 相等判据用原始距离，避免单调变换对极小差异判断的影响。
                    x=a[k+('' if s=='B' else spec)+s+'距离']
                    y=a[k+spec+'F距离']
                    assert ((x-y)>-TOL).all() if s=='B' else True
                    diag.append(dict(规模=sc,方向=k,处置='弱等式' if spec else '排放上限',起点=s,终点=r,
                                     起点平均距离=x.mean(),终点平均距离=y.mean(),改变数=(abs(y-x)>EPS).sum(),
                                     距离变化超千分之一=(abs(y-x)>.001).sum(),
                                     平均位差=out['平均位差'],顺序相反=out['顺序相反'],
                                     至少一端并列=out['至少一端并列'],年均秩相关=out['年均秩相关']))
        for w in [25,50,75]:
            a=t.copy()
            for f in ['E','F']:a[f]=a[f+str(w)]
            q=level(a)
            r=compare(a,'E','F')
            bw=compare(t,'F50','F'+str(w))
            note.append(dict(规模=sc,排放权重=w/100,实际与等比均绝对差=r['均绝对差'],实际与等比平均位差=r['平均位差'],
                             对主规格平均位差=bw['平均位差'],对主规格最大位差=bw['最大位差'],
                             三项同升=((q.F差>EPS)&(q.Carbon差>0)&(q.强度差>0)).sum(),**paths(a)))
        for typ,sub in [('全部',t),('普通低于一',t[t.普通F<1-EPS])]:
            row={k:sub[k].mean() for k in ['归一排放差','先能耗项','后碳能比项','先碳能比项','后能耗项','对称能耗项','对称碳能比项']}
            stat.append(dict(规模=sc,样本=typ,省年=len(sub),**row,组合碳能比更低=(sub.后碳能比最小>EPS).sum(),
                             组合碳能比更高=(sub.后碳能比最大<-EPS).sum(),最大区间宽=sub.后碳能比区间宽度.max(),
                             各项绝对值平均后能耗占比=sub.对称能耗项.abs().sum()/(sub.对称能耗项.abs().sum()+sub.对称碳能比项.abs().sum())))
    for a,k in [(z,'投影与不同目标逐项'),(shifts,'六种单点扰动明细'),(pd.DataFrame(pert),'六种单点扰动汇总'),
                (pd.DataFrame(stat),'普通投影排放差分解'),(pd.DataFrame(diag),'方向和弱可处置对照'),(pd.DataFrame(note),'计分权重对照')]:
        export(a,k)
    print('投影及扩展复查完成',len(z),len(shifts),'换单位最大差',z.单位换算差.max())
if __name__=='__main__':run()
