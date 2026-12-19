"""相同的交集参照和历史冻结参照重算五项贡献，检查评分跳变、剔除省份及碳列信息。"""
from 全流程 import *
from functools import lru_cache
@lru_cache(None)
def hist(idx):return pd.read_csv(out/'各方案历史测度.csv').loc[lambda t:t.方案.eq(names[idx])].set_index(keys).sort_index()
@lru_cache(None)
def components(idx):return pd.read_csv(out/'各方案五项还原.csv').loc[lambda t:t.方案.eq(names[idx])]
cols=['起点分','终点分','固定参照分差']+growth+['最小'+k for k in growth]+['最大'+k for k in growth]
def changes(idx,year):
    h=hist(idx)
    ans=[]
    for prov in h.index.get_level_values(0).unique():
        o=(prov,year-1);n=(prov,year)
        ref=h[fields].drop([o,n]).values
        v0,v1=h.loc[o,'得分'],h.loc[n,'得分']
        w=decompose(factor(h[fields].loc[o].values),factor(h[fields].loc[n].values),ref)
        t0=w[0]-v0;t1=v1-w[1]
        e=v1-v0-sum(w[3:8])-t0-t1
        assert abs(e)<1e-7 and t0>=-1e-7 and t1<=1e-7
        ans.append([names[idx],prov,year,v0,v1,v1-v0,t0,t1,t0+t1,e,*w])
    return ans
def errs(idx,yr):
    a=components(idx)
    ref=period(getpanel(idx)[fields],2014,yr-1).values
    b=read(out/(names[idx]+'_滚动标签.csv')).xs(yr,level=1)
    ans=[]
    for _,r in a[a.year.eq(yr)].iterrows():
        last,fit,act=[factor(r[[m+k for k in fields]].to_numpy(dtype=float)) for m in ['上年','预测','核算']]
        t=b.loc[r.province]
        for kind,u,v,e0,e1,rr in [('上年重评至预测',last,fit,t.原量重评,r.预测分,t.原量重评-t.上年分),
                    ('上年重评至核算',last,act,t.原量重评,t.核算,t.原量重评-t.上年分),
                    ('核算至预测',act,fit,t.核算,r.预测分,0.)]:
            if kind=='上年重评至核算' and r.方法=='分步同窗八项':continue
            w=decompose(u,v,ref)
            err=e1-e0-sum(w[3:8])
            assert abs(e0-w[0])<1e-7 and abs(e1-w[1])<1e-7 and abs(err)<1e-7
            ans.append([names[idx],r.province,yr,r.方法 if kind!='上年重评至核算' else '两种窗口相同',kind,rr,e1-e0+rr,err,*w])
    return ans
def check(idx,yr):
    h=hist(idx);pv=h.index.get_level_values(0).values
    yrs=h.index.get_level_values(1).values
    X=h[fields].values
    ans=[];stress=[];drop=[]
    for i in np.flatnonzero(yrs==yr):
        v=X[i];I=np.delete(np.arange(len(X)),i);R0=X[I]
        base,w,stage=sb(v,R0,details=True)
        assert abs(h.得分.iloc[i]-base)<1e-7
        id0=[names[idx],pv[i],yr]
        ratio=R0/v;fake=ratio.copy();fake[:,4]=fake[:,2]
        noC=reweight(ratio[:,:4],False);equal=reweight(fake)
        assert abs(reweight(ratio)-base)<1e-7
        noE=reweight(ratio[:,[0,1,3,4]])
        a=ddf(v,R0);offset=1-a
        l,r=np.nan,np.nan
        if abs(offset)<=.05:
            l,r=[sb(v*(1-s*(offset+q)),R0) for q in [-1e-4,1e-4]]
            assert l<=1+1e-6 and r>=1-1e-6
        noyear=sb(v,R0[yrs[I]!=yr])
        ans.append([*id0,base,a,offset,l,r,r-l,equal,noC,noE,noyear])
        for cond,V in [('五项同向',s),('GDP单项',np.array([0,0,0,-1,0])),('人口单项',np.array([1,0,0,0,0])),('资本单项',np.array([0,1,0,0,0])),('能源与碳',np.array([0,0,1,0,1]))]:
            for eps in ([.001,.005,.01] if cond=='五项同向' else [.01]):
                lo=v*(1+eps*V);hi=v*(1-eps*V)
                l1=sb(lo,R0);u1=sb(hi,R0);l2=ddf(lo,R0);u2=ddf(hi,R0)
                assert l1<=base+1e-6 and u1>=base-1e-6 and l2<=a+1e-6 and u2>=a-1e-6
                stress.append([*id0,cond,eps,base,l1,u1,max(base-l1,u1-base),a,l2,u2,max(a-l2,u2-a),l1<1-1e-7 and u1>1+1e-7])
        for pk in np.unique(pv):
            if pk==pv[i]:continue
            used=(pv[I]==pk)&(w>1e-10)
            val=sb(v,R0[pv[I]!=pk]) if used.any() or pk=='北京' else base
            assert val>=base-1e-6
            drop.append([*id0,pk,used.any(),base,val,val-base])
    return ans,stress,drop
def job(arg):
    k,idx,t=arg
    return k,{'历史':changes,'预测':errs,'诊断':check}[k](idx,t)
def run():
    tasks=[(a,b,y) for a,l,r in [('预测',2018,2023),('诊断',2014,2022),('历史',2015,2022)] for y in range(l,r+1) for b in ['000','111']]
    z={x:[] for x in ('历史','预测','边界','压力','剔除')}
    with ProcessPoolExecutor(max_workers=5)as ex:
        for i,(tag,g) in enumerate(ex.map(job,tasks)):
            if tag=='诊断':
                for u,v in zip(['边界','压力','剔除'],g):z[u].extend(v)
            else:z[tag].extend(g)
            if (i+1)%6==0:print('完成',i+1,'/',len(tasks),flush=True)
    K=['方案']+keys
    a=pd.DataFrame(z['历史'],columns=K+['上年正式分','本年正式分','正式得分变动','移除本年','加入上年','参照净贡献','加总残差']+cols)
    a['最大绝对项']=a[growth+['参照净贡献']].abs().idxmax(axis=1)
    b=pd.DataFrame(z['预测'],columns=K+['方法','区间','上年自身入参照','总变化或预测偏差','加总残差']+cols)
    b['最大绝对项']=b[growth+['上年自身入参照']].abs().idxmax(axis=1)
    for tbl,fn in [(a,'历史变化五项分解'),(b,'预测及误差五项分解')]:put(tbl,fn)
    c=pd.DataFrame(z['边界'],columns=K+['得分','方向分','到边界比例','界内','界外','两侧差','统一碳能比','无碳列','无能耗列','去当年参照'])
    for name in ['得分','方向分','统一碳能比','无碳列','无能耗列','去当年参照']:c[name+'名次']=c.groupby(['方案','year'])[name].rank(ascending=False)
    put(c,'评分边界与碳列诊断')
    f=pd.DataFrame(z['压力'],columns=K+['扰动','幅度','得分','不利','有利','最大变动','方向分','不利方向','有利方向','方向最大变动','跨界'])
    put(f,'评分扰动明细')
    put(f.groupby(['方案','扰动','幅度']).agg(样本数=('得分','size'),跨界数=('跨界','sum'),最大变动=('最大变动','max'),中位变动=('最大变动','median'),变动超005=('最大变动',lambda x:(x>.05).sum()),方向最大变动=('方向最大变动','max')).reset_index(),'评分扰动汇总')
    g=pd.DataFrame(z['剔除'],columns=K+['移出省份','原参照使用','得分','剔除后得分','变化'])
    put(g,'逐省剔除参照')
    put(g.groupby(['方案','移出省份']).agg(其他省年数=('变化','size'),被用数=('原参照使用','sum'),变动省年数=('变化',lambda t:(t>1e-7).sum()),平均变化=('变化','mean'),最大变化=('变化','max')).reset_index(),'逐省剔除汇总')
    old=read(oldpath/'成果评估/九年正式分变化解释.csv').rename(columns={'排放因子':'碳能比'})
    new=a.query("方案=='原面板'").set_index(keys).sort_index()
    assert np.max(abs(old[growth].values-new[growth].values))<1e-7
    print('分解和诊断通过',len(a),len(b),len(g))
if __name__=='__main__':run()
