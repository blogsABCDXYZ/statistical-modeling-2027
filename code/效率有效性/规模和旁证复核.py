"""补查共同前沿的任意放缩、对个别省份的依赖、跨年份结论和外部资料的边界。"""
from 基础 import *
from 网格来源 import CACHE
def returns():
    df=frame();v=arr(df)
    out=[]
    for i,x in enumerate(v):
        a=v/x;n=len(a)
        c,w,*_=score(a,'CRS','F',True)
        r=score(a,'VRS','F',True)[0]
        # 在 CRS 普通阶段的整条最优面上求权重总和范围，避免仅凭某一最优解指称参照规模。
        eq=(a[:,:3].mean(1)-c*(a[:,3]-a[:,4])/2)[None,:]
        lo,hi=[k*lp(k*np.ones(n),(a*core.s).T,core.s,eq,[c]).fun for k in [1,-1]]
        assert lo-TOL<=w.sum()<=hi+TOL
        direction='可取权重和一' if lo<1+TOL and hi>1-TOL else '放大组合' if lo>1 else '缩小组合'
        assert (abs(c-r)<TOL)==(direction=='可取权重和一')
        j=w.argmax()
        bj=np.asarray((df.province=='北京')&(df.year==2021),dtype=float)
        assert sum(bj)==1
        bjlo,bjhi=[k*lp(k*bj,(a*core.s).T,core.s,eq,[c]).fun for k in [1,-1]]
        assert bjlo-TOL<=w@bj<=bjhi+TOL
        out.append(dict(province=df.province.iloc[i],year=df.year.iloc[i],普通VRS=r,普通CRS=c,
                        权重和=w.sum(),最小和=lo,最大和=hi,缩放=direction,北京2021最小权重=bjlo,北京2021最大权重=bjhi,
                        一组解中最大权重省=df.province.iloc[j],最大权重年=df.year.iloc[j],最大权重=w[j]))
    q=pd.DataFrame(out)
    export(q,'最优参照规模范围')
    print('参照缩放',q.groupby('缩放').size().to_dict(),q[q.province=='青海'].权重和.agg(['min','max']).to_dict())
    all_=tbl('主对照逐省年')
    for_r=[]
    for sc,g in all_.groupby('规模'):
        z=g.groupby('province')[['B','E','F','单项最小排放比','普通F']].mean()
        for col in ['B','E','F','单项最小排放比']:z[col+'九年均分名次']=z[col].rank(ascending=False)
        z.insert(0,'规模',sc);for_r.append(z.reset_index())
    export(pd.concat(for_r,ignore_index=True),'各省九年评分与名次')
def rankmat(x):
    a=pd.DataFrame(x).rank(axis=1).to_numpy(copy=True)
    a-=a.mean(axis=1)[:,None]
    return a/np.linalg.norm(a,axis=1)[:,None]
def extra(wd=CACHE):
    df=frame().merge(input_table('发电对照逐省年'),on=KEY,validate='1:1')
    if wd:
        internal=pd.read_csv(Path(wd)/'内部核对.csv',float_precision='round_trip')
        df=df.merge(internal,on=KEY,validate='1:1')
    assert len(df)==270
    df['本清单碳生产率']=df.GDP_constant/df.Carbon
    variants=['五类中心','五类交叠','含转化中心','含转化交叠'] if wd else []
    for k in variants:df[k+'碳生产率']=df.GDP_constant/df[k]
    df['低发电强度']=-df.发电强度gCO2e每kWh
    df['反向碳能比']=df.energy_total/df.Carbon
    df['CEADs燃烧总量']=df.Carbon
    aux=tbl('逐省移出三种评分')
    rows=[]
    for (sc,p),d in aux.groupby(['规模','移出省份']):
        v=d.merge(df,on=KEY,validate='1:1').sort_values(['year','province'])
        rhs=lambda f:rankmat(v[f].to_numpy().reshape(9,29))
        a,b,c=map(rhs,FORMS)
        for name in ['本清单碳生产率','五类中心碳生产率','五类交叠碳生产率','低发电强度','反向碳能比']:
            if name not in v:continue
            y=rhs(name)
            z=[(y*v).sum()/9 for v in [a,b,c]]
            rows.append(dict(规模=sc,移出省份=p,指标=name,一般相关=z[0],等比相关=z[1],实际相关=z[2],
                             实际减一般=z[2]-z[0],实际减等比=z[2]-z[1]))
    export(pd.DataFrame(rows),'逐省移出外部一致性')
    tests=[]
    for yr,q in [*list(df.groupby('year')),('全期',df)]:
        for k in (['五类','含转化'] if wd else []):
            x=q[k+'中心'];y=q[k+'交叠']
            r=abs(y/x-1)
            tests.append(dict(年份=yr,范围=k,省年=len(q),分配差中位百分数=100*r.median(),分配差95百分数=100*r.quantile(.95),
                              最大百分数=100*r.max(),最大差所在省=q.loc[r.idxmax(),'province'],最大差年份=q.loc[r.idxmax(),'year'],
                              两法总量年均秩相关=np.mean([rho(t[k+'中心'],t[k+'交叠']) for _,t in q.groupby('year')]),
                              与本清单总量年均秩相关=np.mean([rho(t[k+'中心'],t.Carbon)for _,t in q.groupby('year')])))
    if wd:export(pd.DataFrame(tests),'网格分配差异')
    p=[]
    for t,u in df.groupby('year'):
        p.append(dict(year=t,燃烧能耗排放秩相关=rho(u.energy_total,u.Carbon),
                      碳能比均值吨每吨标煤=100*(u.Carbon/u.energy_total).mean(),
                      碳能比样本标准差吨每吨标煤=100*(u.Carbon/u.energy_total).std(),
                      碳能比最小吨每吨标煤=100*(u.Carbon/u.energy_total).min(),
                      碳能比最大吨每吨标煤=100*(u.Carbon/u.energy_total).max()))
    export(pd.DataFrame(p),'能耗与碳能比年度分布')
def run():
    returns();extra(CACHE if WITH_GRID else None)
if __name__=='__main__':run()
