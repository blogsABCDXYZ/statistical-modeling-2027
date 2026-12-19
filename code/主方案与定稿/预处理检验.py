"""重新核对实际产出与代理变量，统一滚动标签，再计算单项移除。"""
from 基准 import *
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(HERE.parent/'五经普与CEADs复核'))
import 模型 as m
PARENT=ROOT/'论文正文/第三章/复核资料'
GDP=BASE.parent/'核验'
LINK='早期经济资料'
DIRECT='主口径'
BURN='燃烧口径'
ALT=['仅省固投增速补缺','投资价格仅用省CPI']
WINDOW=[2015,2014]
HIST=[DIRECT,BURN,'年均人口',*ALT,'旧基准新指数','新基准旧指数','改用现价GDP',LINK,'向下','向上','早期面板','原清单未订正','跨版衔接']
FORECAST=[DIRECT,BURN,*ALT,'沿用旧经济比率','开放度封顶','取消标准化','加滞后均光','加滞后差分',LINK,
          '燃烧增速移植', '早期面板增速移植','原清单未订正','跨版衔接']+['去除'+s for s in m.features]
def inputs(key):
    x=panel()
    z=keyed('经济口径逐省年对照',GDP).loc[x.index]
    old=keyed('省年核对输入',PARENT).loc[x.index]
    if key in [BURN,'燃烧增速移植']:return keyed(TEST,FINAL)
    if key in ['早期面板','早期面板增速移植']:return old[x.columns]
    if key=='原清单未订正':x['Carbon']=keyed('300省年修复账本',REC).属地Mt
    if key=='跨版衔接':x['energy_total']=keyed('300省年修复账本',REC).条件衔接能耗
    if key in (LINK,'沿用旧经济比率'):
        for k in ['rd','ind','open']:x[k]=old[k]
    if key==LINK:
        x['GDP_constant']=z.旧实际GDP
        # 早期输入按十位有效数字转存，此处保留按旧基准额及指数重建的全精度链值。
        np.testing.assert_allclose(x.GDP_constant,old.GDP_constant,rtol=5e-10,atol=1e-8)
    if key=='开放度封顶':x['open']=x.open.clip(upper=1)
    if key in ALT:x['Capital']=old.仅省增速K if key==ALT[0] else old.仅CPI价格K
    if key=='年均人口':x['Population']=(x.Population+x.groupby(level=0).Population.shift())/2
    if key=='改用现价GDP':x['GDP_constant']=z.现价GDP亿元
    if key in ('旧基准新指数','新基准旧指数'):
        g=z.xs(2015,level=1)
        f=x.index.get_level_values('province').map(g.现价GDP亿元/g.旧现价GDP)
        x['GDP_constant']=x.GDP_constant/f if key=='旧基准新指数' else z.旧实际GDP*f
    if key in ('向下','向上'):
        d=keyed('GDP显示精度_两项各半个末位',BASE)
        check(x.loc[d.index].GDP_constant,d.GDP_constant)
        x['GDP_constant']=d[key]
    return x
def history(key):
    a=m.period(inputs(key)[MODEL],2014,2022).copy()
    v=a.to_numpy()
    assert v.shape==(270,5) and np.isfinite(v).all()
    a['得分']=[m.sb(pt,np.delete(v,j,axis=0)) for j,pt in enumerate(v)]
    a['名次']=a.groupby(level=1).得分.rank(ascending=False)
    a['碳强度']=100*a.Carbon/a.GDP_constant
    diff=a[['得分','Carbon','碳强度']].groupby(level=0).diff()
    a['三项同升']=diff.gt([1e-8,0,0]).all(axis=1)
    return a.reset_index().assign(条件=key)
def forecast(key):
    original=inputs(key)
    fixed=key in ['燃烧增速移植','早期面板增速移植',LINK]
    x=panel() if fixed else original
    rows=[]
    for y in range(2018,2023):
        # 形成外推用解释变量后即隔离待评当年的核算值。所有增长标签至多到 y-1。
        trunc=m.period(original,2013,y).copy()
        trunc.loc[trunc.index.get_level_values(1)==y,:]=np.nan
        features,dy=m.forecast_frame(trunc)
        cols=[s for s in m.features if key!='去除'+s]
        if key in ['加滞后均光','加滞后差分']:
            l='dlntl_1' if key.endswith('差分') else 'lntl_1'
            features=features.join(keyed('灯光附加项输入',PARENT)[[l]])
            cols.append(l)
        ref=m.period(x[MODEL],2014,y-1).values
        prior=x[MODEL].xs(y-1,level=1)
        assert len(ref)==30*(y-2014)
        for start in WINDOW:
            pred=m.pred(trunc,features,dy,y,start,cols,key!='取消标准化')
            if fixed:pred=prior.values*(pred/trunc[MODEL].xs(y-1,level=1).values)
            score=m.frozen(pred,ref)
            fact=m.frozen(x[MODEL].xs(y,level=1).values,ref)
            rows.extend([[key,p,y,start,t,u] for p,t,u in zip(prior.index,fact,score)])
    return pd.DataFrame(rows,columns=['条件',*KEY,'训练起年','核算','预测'])
def change(where):
    name,i=where
    x=m.period(inputs(name)[MODEL],2014,2022)
    y=panel().loc[x.index,MODEL]
    p=x.index.get_level_values(0).to_numpy()
    year=x.index[i][1]
    x=x.to_numpy();y=y.to_numpy()
    use=np.arange(len(p))!=i
    own=p==p[i]
    a=m.sb(y[i],np.where(own[:,None],y,x)[use])
    b=m.sb(x[i],np.where(own[:,None],x,y)[use])
    return [name,p[i],year,a,b]
def run():
    with ProcessPoolExecutor(max_workers=6) as pool:
        h=pd.concat(list(pool.map(history,HIST)),ignore_index=True)
        base=h[h.条件==DIRECT].set_index(KEY)
        check(base.得分,keyed(HISTORY,FINAL).loc[base.index].得分)
        check(h[h.条件==BURN].得分,keyed('省年历史评分',A_DIR).loc[base.index].得分)
        rows=[]
        for k,z in h.groupby('条件',sort=False):
            x=z.set_index(KEY)
            assert x.index.equals(base.index)
            d=(x.得分-base.得分).abs();r=(x.名次-base.名次).abs()
            rho=pd.concat([x.名次.rename('a'),base.名次.rename('b')],axis=1).groupby(level=1).corr().xs('a',level=1).b.mean()
            rows.append([k,d.mean(),d.max(),(r>0).sum(),r.mean(),r.max(),x.三项同升.sum(),(x.三项同升&base.三项同升).sum(),rho,x.得分.mean()])
        put(h,'预处理测度逐项')
        st=pd.DataFrame(rows,columns=['条件','平均分差','最大分差','变动数','平均位差','最大位差','同升','交集','年均秩相关','均分'])
        put(st,'预处理测度汇总')
        print(st.round(6).to_string(index=False),flush=True)
        jobs=[(k,j) for k in [LINK,'早期面板',BURN] for j in range(270)]
        q=pd.DataFrame(pool.map(change,jobs,chunksize=12),columns=['条件',*KEY,'只更新本省','只更新外省'])
        q=q.merge(h[['条件',*KEY,'得分']].rename(columns={'得分':'原分'}),on=['条件',*KEY],validate='1:1')
        q=q.merge(base.得分.rename('新分').reset_index(),on=KEY,validate='m:1')
        q['本省贡献']=(q.只更新本省-q.原分+q.新分-q.只更新外省)/2
        q['外省贡献']=(q.只更新外省-q.原分+q.新分-q.只更新本省)/2
        check(q.本省贡献+q.外省贡献,q.新分-q.原分)
        put(q,'预处理本省与参照')
        print(q.query("province in ['湖南','天津'] and year==2022").to_string(index=False),flush=True)
        z=pd.concat(list(pool.map(forecast,FORECAST)),ignore_index=True)
    z['绝对误差']=(z.预测-z.核算).abs()
    g=z.groupby(['条件','训练起年','year'])
    z['名次误差']=(g.预测.rank(ascending=False)-g.核算.rank(ascending=False)).abs()
    assert len(z)==300*len(FORECAST) and not z.duplicated(['条件','训练起年',*KEY]).any()
    for k,name in [(DIRECT,MAIN),(BURN,CHECK)]:
        val=z[(z.条件==k)&(z.训练起年==2015)].set_index(KEY).sort_index()
        test=get('预测与实绩逐项',RUN).query("规模=='VRS' and 评分=='F' and 方法=='R' and 能源==@name").set_index(KEY).sort_index()
        assert val.index.equals(test.index)
        check(val[['预测','核算']],test[['预测分','实绩分']])
    agg=z.groupby(['条件','训练起年'],sort=False)[['绝对误差','名次误差']].mean()
    agg['相对变化百分比']=100*(agg.绝对误差/agg.index.get_level_values(1).map(agg.loc[DIRECT].绝对误差)-1)
    put(z,'预处理预测逐项')
    put(agg.reset_index(),'预处理预测汇总')
    print(agg.绝对误差.unstack().round(6).to_string())
if __name__=='__main__':run()
