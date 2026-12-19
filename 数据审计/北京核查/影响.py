from pathlib import Path
import pandas as pd,sys
from 独立复算 import calc,keys,np,linprog
b=Path(__file__).resolve().parent;r=b.parents[1]
p=r/('北京修订暂存' if '--stage' in sys.argv else '同口径2013_2023')
from 上轮快照 import frozen
if p.name=='同口径2013_2023':p=frozen()
def save(t,n):t.to_csv(b/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.14g')
before=pd.read_csv(b/'修复前基准.csv')
after=pd.read_csv(p/'面板/省级面板_燃烧估计_2013_2023.csv')
assert after[keys].equals(before[keys]) and before.drop(columns=['eff','Capital']).equals(after.drop(columns=['eff','Capital']))
mask=after.province.eq('北京')
assert after.Capital.ne(before.Capital).equals(mask)
x=pd.read_csv(b/'修复前资本.csv').query("province=='北京'").reset_index(drop=True)
y=pd.read_csv(p/'核查/资本递推.csv').query("province=='北京'").reset_index(drop=True)
t=y[keys+['投资价格']].copy()
for c in ['名义投资','不变价投资','Capital']:
 t['原'+c]=x[c];t['新'+c]=y[c];t[c+'变动百分数']=100*(y[c]/x[c]-1)
t['从2018年改额存量']=x.Capital.copy()
for i in range(18,24):t.loc[i,'从2018年改额存量']=.8904*t.loc[i-1,'从2018年改额存量']+y.不变价投资[i]
save(t,'北京存量重算')
v=pd.read_csv(b/'北京能源对照.csv').set_index('year')
assert np.allclose(after[mask][['energy_total','Carbon']],v[['折标万吨','估计Mt']])
fields=['Population','Capital','energy_total','GDP_constant','Carbon']
base=after[['year','province']+fields].copy()
base[base.year.between(2014,2021)].sort_values(['year','province']).to_csv(b/'DEARun北京修订八期.csv',index=False,encoding='utf-8-sig')
intensity=base.copy()
for c in ['Population','Capital','energy_total','Carbon']:
 intensity[c]=base[c]/base.GDP_constant
 intensity[c+'强度名次']=intensity.groupby('year')[c].rank()
intensity['单位能源碳排放']=base.Carbon/base.energy_total*100
intensity['单位能耗碳排名']=intensity.groupby('year').单位能源碳排放.rank()
save(intensity,'单位GDP投入和排放')
print(intensity.query('year==2021').sort_values('Carbon').head(4).round(6).to_string(index=False))
def weights(f,eff,rule):
 vals=[]
 for i in np.flatnonzero((eff<1-1e-8)&(f.year.values>=2014)):
    h=f[f.year.between(2014,2021)&(f.index!=i)]
    z=h[fields].values.T/f.loc[i,fields].values.astype(float)[:,None]
    ub=np.c_[z,-np.ones(len(z))]*np.array([1,1,1,-1,1])[:,None]
    eq=np.r_[.5*(z[3]-z[4]),1][None,:]
    if rule=='VRS':eq=np.vstack([eq,np.r_[np.ones(len(h)),-1]])
    sol=linprog(np.r_[z[:3].mean(axis=0),0.],A_ub=ub,b_ub=np.zeros(5),A_eq=eq,b_eq=([1,0] if rule=="VRS" else [1]),method='highs')
    assert sol.success and abs(sol.fun-eff[i])<1e-7
    l=sol.x[:-1]/sol.x[-1]
    for j in np.flatnonzero(l>1e-8):
        vals.append([f.province[i],f.year[i],eff[i],h.iloc[j].province,h.iloc[j].year,l[j],l[j]/sum(l),l[j]*h.iloc[j].GDP_constant/(l@h.GDP_constant)])
 return pd.DataFrame(vals,columns='province year 效率 参照省 参照年 权重 权重占比 参照产出份额'.split())
summary=[];influence=[];pairs=[]
for rule in ['VRS','CRS']:
 scores={}
 for name in ['旧版','北京全期修订','只修2018起','LNG补充压力测试','能源增加10%','碳增加10%','能源与碳同增10%','煤油恢复2019水平','全省原17项排放']:
    f=base.copy()
    if name=='旧版':f.Capital=before.Capital
    if name=='只修2018起':f.loc[mask,'Capital']=t.从2018年改额存量.tail(11).values
    if name=='LNG补充压力测试':
        for c,col in [('energy_total','LNG增量标煤情景'),('Carbon','LNG增量Mt情景')]:
            f.loc[mask&(f.year>=2015),c]+=v.loc[2015:,col].values
    if name in ['能源增加10%','能源与碳同增10%']:f.loc[mask,'energy_total']*=1.1
    if name in ['碳增加10%','能源与碳同增10%']:f.loc[mask,'Carbon']*=1.1
    if name=='煤油恢复2019水平':
        for year,val in [(2020,457.88),(2021,496.28)]:
            delta=(697.79-val)*.44
            f.loc[mask&(f.year==year),'energy_total']+=delta/.292712
            f.loc[mask&(f.year==year),'Carbon']+=delta*19.6*44/12000
    if name=='全省原17项排放':
        z=pd.read_csv(p/'核查/排放边界桥接.csv')
        assert z[keys].equals(after[keys]);f.Carbon=z.原燃料排放Mt
    eff=calc(f,rule=='VRS');assert np.isfinite(eff).all()
    if rule=='VRS' and name in ['旧版','北京全期修订']:assert np.allclose(eff,(before if name=='旧版' else after).eff,atol=1e-7,rtol=0)
    scores[name]=eff
    if name in ['旧版','北京全期修订','只修2018起','LNG补充压力测试','能源与碳同增10%','煤油恢复2019水平']:
        a=weights(f,eff,rule)
        if name in ['旧版','北京全期修订']:save(a,rule+name+'参照')
        group=a.groupby(keys)
        be=a[a.参照省=='北京']
        share=be.groupby(keys).参照产出份额.sum().reindex(group.size().index,fill_value=0)
        influence.append([rule,name,len(share),len(be.drop_duplicates(keys)),be.参照年.eq(2021).sum(),sum(group.参照省.agg(lambda z:set(z)=={'北京'})),share.mean(),share.median()])
 for name,values in scores.items():
    ref='旧版' if name in ['北京全期修订','只修2018起'] else '北京全期修订'
    if name=='旧版':continue
    s=after[keys+['用途']].copy();s['原']=scores[ref];s['新']=values
    for c in ['原','新']:s[c+'排名']=s.groupby('year')[c].rank(ascending=False)
    s['提升']=s.原排名-s.新排名;s['分差']=s.新-s.原
    if name=='北京全期修订':
        s['规模']=rule;pairs.append(s)
        w=s[s.year>=2014].groupby('province')[['原','新']].mean()
        save(w.join(w.rank(ascending=False).add_suffix('排名')).sort_values('新',ascending=False).reset_index(),rule+'十年排名')
    for period,u in [('建模',s[s.用途=='建模']),('验证',s[s.用途=='验证']),('十年',s[s.year>=2014])]:
        if name=='全省原17项排放' and period!='建模':continue
        dif=u.分差.abs();mov=u.提升.abs()
        summary.append([rule,name,ref,period,len(u),u.原.mean(),u.新.mean(),dif.mean(),(dif>1e-6).sum(),mov.mean(),mov.max(),sum(mov>=5),u.原排名.corr(u.新排名),u.loc[mov.idxmax(),'province'],u.loc[mov.idxmax(),'year']])
z=pd.DataFrame(summary,columns='规模 对照 基准 时段 省年数 原均值 新均值 平均绝对差 变动数 平均移动 最大移动 移动至少5位 年内排名相关 最大省份 年份'.split())
h=pd.DataFrame(influence,columns='规模 方案 低于1 涉及北京 涉及北京2021 仅北京 北京参照产出平均份额 北京参照产出中位份额'.split())
save(h,'参照集中度');save(z,'效率影响汇总');save(pd.concat(pairs),'各省效率修订')
print(h.round(4).to_string(index=False));print(z[(z.时段=='十年')|(z.对照=='北京全期修订')].round(5).to_string(index=False))

