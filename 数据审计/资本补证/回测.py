from pathlib import Path
import pandas as pd,numpy as np
p=Path(__file__).resolve().parent
root=p.parents[1]
q=root/'同口径2013_2023/核查'
idx=['province','year']
def save(d,name):
    d.to_csv(p/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.12g')
raw=pd.concat([pd.read_csv(p/f,sep='\t',header=None,names=['年度','地区','指标','亿元','单位','来源','页码']) for f in ['知网摘录.txt','知网简写补查.txt']],ignore_index=True)
assert len(raw)==424 and len(pd.read_csv(p/'EPS跨库.txt',sep='\t',header=None))==63
raw['year']=raw.年度.str[:4].astype(int)
raw['province']=raw.地区.str[:2]
ed={'上海':(2022,'90-91'),'河北':(2024,'66-67'),'江苏':(2024,'50'),'浙江':(2023,'22'),'湖南':(2020,'101-104'),'宁夏':(2021,'84'),'河南':(2020,'54'),'广东':(2025,'60'),'重庆':(2024,'49-50'),'江西':(2022,'26'),'安徽':(2021,'53'),'四川':(2019,'45')}
sel=raw.apply(lambda r:r.province in ed and r.来源==r.province+'统计年鉴 '+str(ed[r.province][0]) and r.页码==ed[r.province][1] and r.单位=='亿元' and not any(x in r.指标 for x in ['资金流量','存货','平均每天','部门','指数']),axis=1)
ref=pd.concat([raw.loc[sel,idx+['亿元','来源','页码']],pd.read_csv(p/'另录.csv')],ignore_index=True)
assert (ref.groupby(idx).亿元.nunique()==1).all()
ref=ref.drop_duplicates(idx).sort_values(idx)
print(ref.groupby('province').year.agg(['min','max','size']))
for nm,t in ref.groupby('province'):assert list(t.year)==list(range(2017,t.year.max()+1)),nm
save(ref,'逐项采用依据')
k=pd.read_csv(p.parent/'北京核查/修复前资本.csv').set_index(idx).sort_index()
g=pd.read_csv(root/'重建2013_2023/核查/控制变量与资本.csv').set_index(idx).现价GDP.unstack()
f=k.名义投资.unstack().loc[:,2017:2023]
yr=f.columns
obs=ref.pivot(index='province',columns='year',values='亿元').reindex_like(f)
u=pd.read_csv(q/'投资与全国序列对照_不强制缩放.csv').set_index('year').全国GFCF_亿元.reindex(yr)
io=pd.read_csv(p.parent/'源表追核/60个省年投资对照.csv').pivot(index='province',columns='year',values='投入产出固定资本亿元')
price=(k.投资价格.unstack()/100).cumprod(axis=1)
def stock(x):
    out={2017:k.Capital.unstack()[2017]}
    for y in yr[1:]:out[y]=.8904*out[y-1]+x[y]/price[y]
    return pd.DataFrame(out).rename_axis(columns='year')
def long(z):return z.rename_axis(index='province',columns='year').stack()
def ratio(x):return x.div(x[2017],axis=0)
scale=obs[2017].fillna(f[2017])
rev=ratio(f).mul(scale,axis=0)
nat=pd.DataFrame(np.outer(scale,u/u[2017]),index=f.index,columns=yr)
blend=(rev*nat)**.5
gdp=ratio(g[yr]).mul(scale,axis=0)
mr=f.copy()
for y in yr[1:]:mr[y]=io[y] if y in io else mr[y-1]*f[y]/f[y-1]
pred={'原外推':f,'同版基数乘固投':rev,'同版基数乘全国增速':nat,'同版基数两增速几何平均':blend,'同版基数乘本省GDP增速':gdp,'投入产出重置':mr}
truth=obs.copy();truth[2017]=f[2017]
assert np.allclose(stock(f),k.Capital.unstack()[yr])
out=[]
pred.update({"原基数两增速几何平均":ratio(blend).mul(f[2017],axis=0),"原基数乘全国增速":ratio(nat).mul(f[2017],axis=0)})
for typ,x in pred.items():
    for key,data,target in [('名义投资',x,obs),('条件存量',stock(x),stock(truth))]:
        a=pd.concat([long(data).rename('估计'),long(target).rename('参照')],axis=1).dropna().reset_index().query('year>2017').copy()
        a['方法']=typ;a['对象']=key;a['差_pct']=100*(a.估计/a.参照-1)
        out.append(a)
res=pd.concat(out)
save(res,'遮盖2018起金额检验')
def scores(x):
    rows=[]
    for sp,d in [('全期',x),('到2021',x[x.year<=2021]),('2022与2023',x[x.year>=2022])]:
        for (k1,k2),t in d.groupby(['对象','方法']):
            e=t.差_pct.abs()
            rows.append([sp,k1,k2,len(e),t.province.nunique(),e.mean(),e.median(),e.groupby(t.province).mean().mean(),e.max()])
    return pd.DataFrame(rows,columns='时段 对象 方法 省年 省数 平均绝对百分差 中位绝对百分差 等省权平均绝对百分差 最大绝对百分差'.split())
s=scores(res);save(s,'回测汇总');print(s.query("时段=='全期' or (时段=='2022与2023' and 对象=='名义投资')").round(2).to_string(index=False))
# 每年仅使用上期已知投资，模拟最新金额后缺一年。
roll=[]
for typ,x in list(pred.items())[1:5]:
    z=obs.shift(1,axis=1)*x/x.shift(1,axis=1)
    t=long(100*(z/obs-1)).dropna().rename('差_pct').reset_index()
    t['方法']=typ;t['对象']='一年外推';roll.append(t)
r=pd.concat(roll)
assert len(r)==4*46 and len(res)==46*2*len(pred)
save(r,'逐年向前一步')
print(scores(r).round(2).to_string(index=False));save(scores(r),'向前一步汇总')
main=f.copy()
for y in yr[1:]:main[y]=obs[y].fillna(main[y-1]*f[y]/f[y-1])
est=pd.concat({nm:long(t) for nm,t in {'原投资':f,'同版地方参照':obs,'候选投资':main,'正式存量':stock(f),'候选存量':stock(main)}.items()},axis=1).reset_index()
est['候选存量相对正式_pct']=100*(est.候选存量/est.正式存量-1)
est['原投资相对参照_pct']=100*(est.原投资/est.同版地方参照-1)
est['候选性质']=np.select([est.year==2017,est.同版地方参照.notna(),est.province.isin(ref.province)],['保留正式期初','地方统计金额','地方末年后固投递推'],'原外推')
assert len(est)==210 and est.候选存量.notna().all()
save(est,'资本候选_保留2017年末存量_不入面板')
print(est.query("year==2023 and province in @ed.keys() or (year==2023 and province=='北京')")[['province','候选存量相对正式_pct']].round(2))
print(est.groupby('year').同版地方参照.count())
mix=f.copy()
for y in yr[1:]:mix[y]=obs[y].fillna(mix[y-1]*blend[y]/blend[y-1])
est['组合投资']=long(mix).reindex(pd.MultiIndex.from_frame(est[idx])).to_numpy()
est['组合存量']=long(stock(mix)).reindex(pd.MultiIndex.from_frame(est[idx])).to_numpy()
est['组合存量相对正式_pct']=100*(est.组合存量/est.正式存量-1)
est['组合性质']=np.select([est.year==2017,est.同版地方参照.notna(),est.province.isin(ref.province)],['保留正式期初','地方统计金额','地方末年后组合递推'],'原2017年后组合递推')
assert est.组合存量.notna().all() and len(est)==210 and (est.组合存量>0).all()
save(est,'两种补齐方案_不入面板')
print(est.query('year==2023').sort_values('组合存量相对正式_pct')[['province','组合存量相对正式_pct']].round(2).T.to_string())
# 同一地区所有可能的最后已知年份，在每个预测跨度分别计分
rows=[]
for horizon in range(1,7):
    for typ,x in list(pred.items())[1:5]:
        z=obs.shift(horizon,axis=1)*x/x.shift(horizon,axis=1)
        err=long(abs(100*(z/obs-1))).dropna()
        rows.append([horizon,typ,len(err),err.index.get_level_values(0).nunique(),err.mean(),err.median()])
save(pd.DataFrame(rows,columns='跨度 方法 省年 省数 平均绝对百分差 中位绝对百分差'.split()),'不同缺口长度回测')
print(pd.DataFrame(rows).pivot(index=0,columns=1,values=4).round(2))
print(s.query("时段=='全期' and 对象=='名义投资'").round(2).to_string(index=False))
assert (res.groupby(['方法','对象']).size()==46).all()
print(est.组合性质.value_counts())

# 推荐分层候选，老基数无更新的省不套用混合增速
est['分层投资']=est.组合投资.where(est.province.isin(ref.province),est.原投资)
est['分层存量']=est.组合存量.where(est.province.isin(ref.province),est.正式存量)
est['分层性质']=est.组合性质.replace({'原2017年后组合递推':'旧基数外推待补证'})
est['分层存量相对正式_pct']=100*(est.分层存量/est.正式存量-1)
assert np.allclose(stock(est.pivot(index='province',columns='year',values='分层投资')),est.pivot(index='province',columns='year',values='分层存量'))
assert est.groupby('分层性质').size().sort_values().tolist()==[30,32,46,102]
save(est[idx+['原投资','同版地方参照','分层投资','正式存量','分层存量','分层性质','分层存量相对正式_pct']].merge(ref.drop(columns='亿元'),on=idx,how='left',validate='1:1'),'分层候选_不入面板')
audit=est[est.year>2017].groupby(['province','分层性质']).size().unstack(fill_value=0)
assert (audit.sum(axis=1)==6).all()
audit['末次地方金额年']=ref.groupby('province').year.max().astype('Int64')
save(audit.reset_index(),'覆盖与缺口')
print(audit.sum(numeric_only=True))

