"""8个诊断组合。编号的百位为经济指标、十位为能源、个位为排放。仅000、111为完整修订前后两端。"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import os,sys
from 模型 import *
from 经济指标 import D,R,SRC,QA,ref,dump
out=D/'结果';out.mkdir(exist_ok=True)
oldpath=R/'outputs/D/主线2014_2022'
names={'000':'原面板','100':'只修订经济指标','001':'只换排放','010':'只换能源','011':'只换配套能源与排放','101':'经济与原排放','110':'经济与匹配能源','111':'五经普与配套清单'}
def read(p):
    z=pd.read_csv(p,encoding='utf-8-sig').set_index(keys).sort_index()
    assert z.index.is_unique
    return z
def put(z,k):dump(z,out/(k+'.csv'))
def getpanel(idx):
    x=read(ref/'省年核对输入.csv')[fields+features[:5]].copy()
    econ=read(QA/'经济口径逐省年对照.csv')
    fuel=read(QA/'清单省年核对.csv')
    assert x.index.equals(econ.index) and x.index.equals(fuel.index)
    assert len(x)==330 and x.groupby(level=0).size().eq(11).all()
    if idx[0]=='1':
        for k in ['GDP_constant','ind','rd','open']:x[k]=econ[k]
    if idx[1]=='1':
        x['energy_total']=fuel.匹配E
        x['es']=fuel.匹配es
    if idx[2]=='1':x['Carbon']=fuel.原始燃烧Mt
    assert np.isfinite(x.values).all() and (x>0).all().all()
    return x
def panel_out():
    x=getpanel('111')
    e=read(QA/'经济口径逐省年对照.csv')
    f=read(QA/'清单省年核对.csv')
    lamp=read(ref/'灯光附加项输入.csv')
    z=x.join(e[['现价GDP亿元','二产增加值亿元','GDP指数上年100','研发经费亿元','进出口亿元']]).join(
      f[['范围1合计Mt','过程Mt','核对标志']]).join(lamp[['lntl_1','dlntl_1']])
    z['lnKY']=np.log(z.Capital/z.GDP_constant)
    z['lnEY']=np.log(z.energy_total/z.GDP_constant)
    z['lnYP']=np.log(z.GDP_constant/z.Population)
    z['碳能比']=z.Carbon/z.energy_total
    z['碳强度']=z.Carbon/z.GDP_constant
    z['用途']=np.select([z.index.get_level_values(1)==2013,z.index.get_level_values(1)==2023],['滞后和增长起点','跨版本压力测试'],'主样本')
    put(z.reset_index(),'修订面板_2013至2023_含用途')
    put(period(z,2013,2022).reset_index(),'主分析底表_含2013起点')
    return z
def hist_calc(idx,x):
    tab=period(x[fields],2014,2022).copy()
    val=tab.values
    assert len(tab)==270
    y=tab.index.get_level_values(1).values
    p=tab.index.get_level_values(0).values
    results=[]; peers=[]
    for i,t in enumerate(val):
        J=np.delete(np.arange(len(val)),i)
        z,w,stage=sb(t,val[J],details=True)
        results.append([z,stage,sb(t,val[J],True),sb(t,val[J[y[J]==y[i]]]),sb(t,val[J[y[J]<=y[i]]])])
        if idx in ('000','111'):
            ow=w*val[J,3]
            ow=ow/ow.sum()
            for j,wi,si in zip(J,w,ow):
                if wi>1e-10:peers.append([p[i],y[i],p[j],y[j],wi,si,stage])
    for c,vv in zip(['得分','阶段','CRS','同期','序贯'],zip(*results)):tab[c]=vv
    tab['碳强度']=tab.Carbon/tab.GDP_constant
    for k in ['得分','CRS','同期','序贯']:
        tab[k+'名次']=tab[k].groupby(level=1).rank(ascending=False,method='min').astype(int)
    tab['普通VRS']=tab.得分.clip(upper=1);tab['普通CRS']=tab.CRS.clip(upper=1)
    tab['规模效率']=tab.普通CRS/tab.普通VRS
    assert tab.规模效率.max()<1+1e-6
    diff=tab[['得分','Carbon','碳强度','CRS','同期','序贯']].groupby(level=0).diff()
    tab=tab.join(diff.add_prefix('变化'))
    tab['三项同升']=diff[['得分','Carbon','碳强度']].gt(0).all(axis=1).astype('boolean').mask(diff.得分.isna())
    if peers:put(pd.DataFrame(peers,columns=keys+['参照省','参照年','权重','产出份额','阶段']),names[idx]+'_参照权重')
    if idx=='000':
        base=read(oldpath/'灯光2012检验/数据/各前沿.csv').loc[tab.index]
        for k,l in [('得分','eff'),('CRS','CRS'),('同期','同期'),('序贯','序贯')]:
            assert np.max(abs(tab[k]-base[l]))<1e-7,(k,np.max(abs(tab[k]-base[l])))
        assert tab.三项同升.sum()==17
    return tab.reset_index().assign(方案=names[idx])
def labels_calc(x,extra):
    records=[]
    for t in range(2015,2024):
        base=period(x[fields],2014,t-1)
        cur=x[fields].xs(t,level=1)
        assert len(base)==30*(t-2014)
        for p,row in cur.iterrows():
            last=base.loc[(p,t-1)].values
            small=base.drop((p,t-1)).values
            pre=sb(last,small)
            fixed=sb(last,base.values)
            truth=sb(row.values,base.values)
            assert abs(fixed-min(1,pre))<1e-7
            rec=[p,t,pre,fixed,truth,len(base)]
            if extra:rec.extend([ddf(last,small),ddf(row.values,base.values)])
            records.append(rec)
    return pd.DataFrame(records,columns=keys+['上年分','原量重评','核算','前沿行数']+(['上年方向分','核算方向分'] if extra else [])).set_index(keys).sort_index()


def replay(idx,x):
    extra=idx in ('000','111')
    label=labels_calc(x,extra)
    Z,Y=forecast_frame(x)
    Z=Z.join(read(ref/'灯光附加项输入.csv')[['lntl_1','dlntl_1']])
    Z=Z.join(np.log(x.Population).rename('lnP')).join(np.log(x.Carbon/x.energy_total).rename('lnF'))
    Z[['lnP','lnF']]=Z[['lnP','lnF']].groupby(level=0).shift()
    Z=Z.join(label[['上年分']+(['上年方向分'] if extra else [])])
    rows=[];levels=[];params=[];weights=[];features0=[]
    for year in range(2018,2024):
        refx=period(x[fields],2014,year-1)
        R0=refx.values
        last=refx.xs(year-1,level=1)
        truth=x[fields].xs(year,level=1)
        t=label.xs(year,level=1)
        assert t.index.equals(last.index) and last.index.equals(truth.index)
        pr=t.上年分.values
        def record(n,h,direction=False):
            a,b=(t.核算方向分.values,t.上年方向分.values) if direction else (t.核算.values,pr)
            assert np.isfinite(h).all()
            rows.extend([[p,year,'方向分' if direction else '原SBM',n,v,u,pp] for p,v,u,pp in zip(last.index,a,b,h)])
        def feed(n,values,dr=False,store=False):
            s0=frozen(values,R0);record(n,s0)
            if dr and extra:record(n,frozen(values,R0,ddf),True)
            if store:
                levels.extend([[p,year,n,*l,*h,*t0,sc] for p,l,h,t0,sc in zip(last.index,last.values,values,truth.values,s0)])
        record('沿用上年',pr)
        record('上年五项不变',t.原量重评.values)
        if extra:
            record('沿用上年',t.上年方向分.values,True)
            feed('三年趋势',last.values*(last.values/refx.xs(year-4,level=1).values)**(1/3),True)
        for start,tag in [(2014,'原八项'),(2015,'同窗八项')]:
            data=period(Z[features],start,year-1)
            test=Z[features].xs(year,level=1)
            assert len(data)==(year-start)*30 and data.index.get_level_values(1).max()<year
            gy=Y.loc[data.index]
            assert data.notna().all().all() and gy.notna().all().all() and test.notna().all().all() and test.index.equals(t.index)
            X0,Y0,T=data.values,gy.values,test.values
            est=fit_pred(X0,Y0,T)
            feed('分步'+tag,recover(last.values,est),True,True)
            if start==2015:
                train=label.loc[data.index]
                def direct(name,delta,base,direction=False,args=None):
                    mat,tst=args if args is not None else (X0,T)
                    h=fit_pred(mat,np.array(delta).reshape(-1,1),tst)[:,0]
                    record(name,base+h,direction)
                direct('直接同窗八项',train.核算-train.上年分,pr)
                direct('重评后直接同窗八项',train.核算-train.原量重评,t.原量重评.values)
                feed('同窗五项中位数',recover(last.values,np.tile(np.median(Y0,axis=0),(len(T),1))),True)
                if extra:
                    direct('直接同窗八项',train.核算方向分-train.上年方向分,t.上年方向分.values,True)
                    direct('直接八项拟合水平',train.核算,np.zeros(30))
                    record('直接八项对数变化',pr*np.exp(fit_pred(X0,np.log(train.核算/train.上年分).values[:,None],T)[:,0]))
                    record('得分变化中位数',pr+(train.核算-train.上年分).median())
                    for desc,more in [('增至十项',['lnP','lnF']),('增至十二项',['lnP','lnF','上年分','上年方向分'])]:
                        cols=features+more
                        X2=Z.loc[data.index,cols].values;T2=Z[cols].xs(year,level=1).values
                        assert np.isfinite(X2).all() and np.isfinite(T2).all()
                        feed('分步'+desc,recover(last.values,fit_pred(X2,Y0,T2)))
                        direct('直接'+desc,train.核算-train.上年分,pr,args=(X2,T2))
                        direct('重评后直接'+desc,train.核算-train.原量重评,t.原量重评.values,args=(X2,T2))
                continue
            if extra:
                dual,info=second_fit(X0,Y0,T)
                assert abs(dual-est).max()<1e-7
                for j,(mu,sd,b,w,c,grad) in enumerate(info):
                    params.append([year,growth[j],len(data),c,int((w<1-1e-9).sum()),min(w),grad,abs(dual[:,j]-est[:,j]).max(),*b])
                    weights.extend([[year,growth[j],p,t0,wt] for (p,t0),wt in zip(data.index,w)])
                features0.extend([[p,year,*vec,*((vec-mu)/sd),*e0,*g0] for p,vec,e0,g0 in zip(test.index,T,est,Y.xs(year,level=1).values)])
                for pen,rob,lab in [(0,False,'最小二乘'),(.1,False,'仅岭'),(0,True,'仅Huber')]:
                    yhat,_=second_fit(X0,Y0,T,pen,rob)
                    feed('分步原八项'+lab,recover(last.values,yhat))
                for more in ['lntl_1','dlntl_1']:
                    cols=features+[more]
                    xt=Z.loc[data.index,cols].values
                    tt=Z[cols].xs(year,level=1).values
                    assert np.isfinite(xt).all() and np.isfinite(tt).all()
                    feed('分步加'+more,recover(last.values,fit_pred(xt,Y0,tt)))
                # 同折历史重新标注，只用于直接预测的另一种定义。所有重标行均在预测年之前。
                scores=[sb(a,np.delete(R0,i,axis=0)) for i,a in enumerate(R0)]
                relabel=pd.Series(scores,index=refx.index).groupby(level=0).diff()
                assert np.allclose(pd.Series(scores,index=refx.index).xs(year-1,level=1),pr)
                xt=period(Z[features],2015,year-1)
                record('直接八项当折重标',pr+fit_pred(xt.values,relabel.loc[xt.index].values[:,None],T)[:,0])
    put(label.reset_index(),names[idx]+'_滚动标签')
    if extra:
        put(pd.DataFrame(params,columns=['预测年','方程','训练量','阈值','降权行数','最小权重','独立解最大梯度','两解最大增速偏差','截距']+features),names[idx]+'_稳健岭系数')
        put(pd.DataFrame(weights,columns=['预测年','方程']+keys+['权重']),names[idx]+'_训练权重')
        put(pd.DataFrame(features0,columns=keys+features+['标准'+c for c in features]+[a+c for a in ['预测增长','核算增长'] for c in growth]),names[idx]+'_预测特征及增长')
    cols=keys+['方法']+[a+k for a in ['上年','预测','核算'] for k in fields]+['预测分']
    vals=pd.DataFrame(levels,columns=cols).assign(方案=names[idx])
    a=pd.DataFrame(rows,columns=keys+['评分','方法','核算','上年分','预测']).assign(方案=names[idx])
    a['时期']=np.where(a.year.eq(2023),'2023','2018—2022')
    ag=a.groupby(['评分','方法','year'])
    assert ag.size().eq(30).all()
    a['核算名次']=ag.核算.rank(ascending=False);a['预测名次']=ag.预测.rank(ascending=False)
    a['名次误差']=abs(a.核算名次-a.预测名次)
    a['误差']=a.预测-a.核算;a['绝对误差']=abs(a.误差);a['平方误差']=a.误差**2
    a['异侧']=((a.核算-1)*(a.预测-1)<0)
    a['方向命中']=((a.预测-a.上年分)*(a.核算-a.上年分)>0).astype(float)
    a.loc[a.方法.eq('沿用上年'),'方向命中']=np.nan
    if idx=='000':
        baseline=pd.read_csv(oldpath/'八变量与边界/两路线逐项.csv')
        j=keys+['评分','方法']
        aa=a.set_index(j);bb=baseline.set_index(j)
        assert bb.index.isin(aa.index).all()
        diff=(aa.loc[bb.index,['上年分','核算','预测']]-bb[['上年分','核算','预测']]).abs()
        put(diff.groupby(['评分','方法']).max().reset_index(),'原版所有路线复现偏差')
        assert diff.values.max()<1e-7,(diff.groupby(['评分','方法']).max().nlargest(3,'预测'))
    return a,vals
def worker(idx):
    x=getpanel(idx)
    hist=hist_calc(idx,x)
    a,b=replay(idx,x)
    print(idx,'历史均分',round(hist.得分.mean(),6),'回测MAE',round(a.query("评分=='原SBM' and 方法=='分步原八项' and year<2023").绝对误差.mean(),7),flush=True)
    return hist,a,b
def run():
    panel_out()
    with ProcessPoolExecutor(max_workers=4) as ex:
        arr=list(ex.map(worker,names))
    for v,name in zip(zip(*arr),['各方案历史测度','各方案滚动预测','各方案五项还原']):
        put(pd.concat(v,ignore_index=True),name)
if __name__=='__main__':run()
