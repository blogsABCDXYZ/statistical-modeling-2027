"""按新版口径重跑输入代理、预测项移除及2023留出诊断。无一项用反推排放构造能源。"""
from 全流程 import *
from functools import lru_cache
def alternate(k):
    data=getpanel('111')
    y0=read(ref/'省年核对输入.csv')
    e=read(QA/'经济口径逐省年对照.csv')
    if k=='仅省固投增速补缺':data['Capital']=y0.仅省增速K
    elif k=='投资价格仅用省CPI':data['Capital']=y0.仅CPI价格K
    elif k=='首末人口均值':data['Population']=(data.Population+data.Population.groupby(level=0).shift())/2
    elif k=='改用现价GDP':data['GDP_constant']=e.现价GDP亿元
    elif k in ('旧基准新指数','新基准旧指数'):
        tmp=e.query('year==2015').droplevel(1);ratio=tmp.现价GDP亿元/tmp.旧现价GDP
        a=data.index.get_level_values(0).map(ratio)
        data['GDP_constant']=data.GDP_constant/a if k=='旧基准新指数' else e.旧实际GDP*a
    elif k=='仅分母强度按旧公报':data['rd']=y0.rd
    elif k=='沿用旧经济比率':data[['rd','ind','open']]=y0[['rd','ind','open']]
    elif k=='开放度封顶':data['open']=data.open.clip(upper=1)
    return data
hc=['修订','仅省固投增速补缺','投资价格仅用省CPI','首末人口均值','改用现价GDP','旧基准新指数','新基准旧指数']
pc=['修订','仅省固投增速补缺','投资价格仅用省CPI','仅分母强度按旧公报','沿用旧经济比率','开放度封顶','取消标准化','加滞后均光','加滞后差分']+['去除'+k for k in features]
def assess(k):
    d=alternate(k);a=b=None
    if k in hc:
        V=period(d[fields],2014,2022)
        v=V.values
        a=V.copy()
        a['得分']=[sb(t,np.delete(v,i,axis=0))for i,t in enumerate(v)]
        a['名次']=a.得分.groupby(level=1).rank(ascending=False)
        a['碳强度']=a.Carbon/a.GDP_constant
        diff=a[['得分','Carbon','碳强度']].groupby(level=0).diff()
        a['三项同升']=diff.gt(0).all(axis=1).astype('boolean').mask(diff.得分.isna())
        a=a.reset_index().assign(条件=k)
    if k in pc:
        Z,G=forecast_frame(d);which=[col for col in features if '去除'+col!=k]
        if k in ('加滞后均光','加滞后差分'):
            l='dlntl_1' if '差分' in k else 'lntl_1'
            Z=Z.join(read(ref/'灯光附加项输入.csv')[[l]]);which+=[l]
        rows=[]
        for y in range(2018,2024):
            R1=period(d[fields],2014,y-1).values
            actual=d[fields].xs(y,level=1)
            truth=frozen(actual.values,R1)
            for start in (2014,2015):
                hat=pred(d,Z,G,y,start,which,k!='取消标准化')
                forecast=frozen(hat,R1)
                rows.extend([[k,p,y,start,t,u]for p,t,u in zip(actual.index,truth,forecast)])
        b=pd.DataFrame(rows,columns=['条件']+keys+['训练起年','核算','预测'])
        b['时期']=np.where(b.year==2023,'2023','2018—2022')
        b['绝对误差']=abs(b.核算-b.预测)
        gr=b.groupby(['year','训练起年'])
        b['名次绝对误差']=abs(gr.核算.rank(ascending=False)-gr.预测.rank(ascending=False))
    return a,b
def pressure():
    # 保持训练期、参照集、2023年的预测值全部不变，仅变更待核算的2023年能源量。
    x=getpanel('111')
    e=read(QA/'清单省年核对.csv').xs(2023,level=1)
    v=x[fields].xs(2023,level=1)
    f=v.assign(energy_total=e.取消第16类全扣E)
    R0=period(x[fields],2014,2022).values
    tt=pd.read_csv(out/'各方案滚动预测.csv')
    tt=tt[(tt.方案==names['111'])&(tt.评分=='原SBM')&(tt.year==2023)]
    z=v.copy()
    z['取消全扣E']=f.energy_total
    z['原规则核算']=frozen(v.values,R0);z['取消全扣核算']=frozen(f.values,R0)
    z['原规则名次']=z.原规则核算.rank(ascending=False);z['取消全扣名次']=z.取消全扣核算.rank(ascending=False)
    for old,name in [('分步原八项','扩展'),('分步同窗八项','同窗'),('直接同窗八项','直接')]:
        tab=tt[tt.方法==old].set_index('province').sort_index()
        assert np.max(abs(tab.核算-z.原规则核算))<1e-7
        z[name+'预测']=tab.预测
        z[name+'原规则误差']=abs(z.原规则核算-tab.预测)
        z[name+'取消全扣误差']=abs(z.取消全扣核算-tab.预测)
    put(z.reset_index(),'2023能源处理分歧对评分的影响')
    print('核算量处理变动',z[['扩展原规则误差','扩展取消全扣误差','同窗原规则误差','同窗取消全扣误差']].mean().round(6).to_dict())
def run():
    with ProcessPoolExecutor(max_workers=4) as ex:parts=list(ex.map(assess,dict.fromkeys(hc+pc)))
    a,b=(pd.concat([v for v in x if v is not None],ignore_index=True)for x in zip(*parts))
    A=a.query("条件=='修订'").set_index(keys)
    m=pd.read_csv(out/'各方案历史测度.csv').query("方案=='五经普与配套清单'").set_index(keys)
    assert np.max(abs(A.得分-m.得分))<1e-7
    rows=[]
    for k,z in a.groupby('条件'):
        j=z.set_index(keys);r=abs(j.名次-A.名次);e=abs(j.得分-A.得分)
        rows.append([k,e.mean(),e.max(),(r>0).sum(),r.mean(),r.max(),j.三项同升.sum(),(j.三项同升&A.三项同升).sum()])
    put(a,'预处理历史逐项');put(pd.DataFrame(rows,columns=['条件','平均绝对分差','最大分差','名次变化数','平均名次差','最大名次差','三项同升','与修订重合']),'预处理历史汇总')
    q=pd.read_csv(out/'各方案滚动预测.csv')
    for first,label in [(2014,'分步原八项'),(2015,'分步同窗八项')]:
        j=q[(q.方案==names['111'])&(q.评分=='原SBM')&(q.方法==label)].set_index(keys)
        k=b[(b.条件=='修订')&(b.训练起年==first)].set_index(keys)
        assert np.max(abs(k.预测-j.预测))<1e-7
    put(b,'预处理预测逐项')
    t=b.groupby(['条件','训练起年','时期']).agg(样本数=('核算','size'),MAE=('绝对误差','mean'),名次MAE=('名次绝对误差','mean')).reset_index()
    t=t.merge(t.loc[t.条件=='修订',['训练起年','时期','MAE']].rename(columns={'MAE':'修订MAE'}),on=['训练起年','时期'],validate='m:1')
    t['相对变动百分比']=100*(t.MAE/t.修订MAE-1)
    put(t,'预处理预测汇总')
    pressure()
    print('补充完成',len(a),len(b))
if __name__=='__main__':run()
