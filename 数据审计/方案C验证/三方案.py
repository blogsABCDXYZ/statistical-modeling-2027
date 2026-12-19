"""分省外推和SBM对照。仅写入本目录。"""
from pathlib import Path
import sys,hashlib,json
import pandas as pd,numpy as np
b=Path(__file__).resolve().parent
r=b.parents[1];p=r/'数据审计/D正式切换/B基准'
sys.path[:0]=[str(b.parent/'北京核查'),str(r/'重建2013_2023')]
from 独立复算 import calc
from 标签复算 import calc as other
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def save(d,n):d.to_csv(b/(n+'.csv'),encoding='utf-8-sig',float_format='%.13g',index=False)
for f,h in pd.read_csv(p/'核查/文件指纹.csv').values:assert sha(p/f)==h
keys=['province','year']
def read(f):return pd.read_csv(f).set_index(keys).sort_index()
k=read(p/'核查/资本递推.csv')
base=read(p/'面板/省级面板_燃烧估计_2013_2023.csv')
i=k.名义投资.unstack();provs=list(i.index);price=(k.投资价格.unstack()/100).cumprod(axis=1)
nat=pd.read_csv(p/'核查/投资与全国序列对照_不强制缩放.csv').set_index('year').全国GFCF_亿元
natraw=json.loads((p/'来源/NE.GDI.FTOT.CN.json').read_text('utf-8-sig'))[1]
for z in natraw:
 if int(z['date']) in nat.index:assert abs(z['value']/1e8-nat.loc[int(z['date'])])<.001
g=1+read(b.parent/'源表追核/180项增速复录.csv').年鉴表10_7增速.unstack()/100
direct=k.证据类别.isin(['年鉴原表','年鉴索引']).unstack()
ok=direct.loc[:,2018:].sum(axis=1)
same=ok[(ok>0)&direct[2017]].index.tolist()
missing=ok[ok==0].index.tolist()
assert ok.sum()==48 and len(same)==13 and sum(ok[same])==47 and len(missing)==16
assert (direct.loc[same,2017:].astype(int).diff(axis=1).fillna(0)<=0).all().all()
# 国家统计局2014至2018年版表10-3。末两项以外按表内省序，含西藏，另列全国和不分地区用于复核。
order='北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 西藏 陕西 甘肃 青海 宁夏 新疆'.split()
raw=[
'446294.1 6847.1 9130.2 23194.2 11031.9 14217.4 25107.7 9979.3 11453.1 5647.8 36373.3 20782.1 18621.9 15327.4 12850.3 36789.1 26087.5 19307.3 17841.4 22308.4 11907.7 2697.9 10435.2 20326.1 7373.6 9968.3 876.0 14884.1 6527.9 2361.1 2651.1 7732.3 5655.4',
'512020.7 6924.2 10518.2 26671.9 12354.5 17591.8 24730.8 11339.6 9829.0 6016.4 41938.6 24262.8 21875.6 18177.9 15079.3 42495.5 30782.2 22915.3 21242.9 26293.9 13843.2 3112.2 12285.4 23318.6 9025.8 11498.5 1069.2 17191.9 7884.1 2861.2 3173.8 9447.7 6268.4',
'561999.8 7496.0 11832.0 29448.3 14074.2 13702.2 17917.9 12705.3 10182.9 6352.7 46246.9 27323.3 24386.0 21301.4 17388.1 48312.4 35660.3 26563.9 25045.1 30343.0 16227.8 3451.2 14353.2 25525.9 10945.5 13500.6 1295.7 18582.2 8754.2 3210.6 3505.4 10813.0 5552.4',
'606465.7 7943.9 12779.4 31750.0 14198.0 15080.0 6692.2 13923.2 10648.3 6755.9 49663.2 30276.1 27033.4 23237.4 19694.2 53322.9 40415.1 30011.7 28353.3 33303.6 18236.8 3890.4 16048.1 28812.0 13204.0 16119.4 1596.0 20825.3 9664.0 3528.1 3794.2 10287.5 5378.0',
'641238.4 8370.4 11288.9 33406.8 6040.5 14013.2 6676.7 13283.9 11292.0 7246.6 53277.0 31696.0 29275.1 26416.3 22085.3 55202.7 44496.9 32282.4 31959.2 37761.7 20499.1 4244.4 17537.0 31902.1 15503.9 18936.0 1975.6 23819.4 5827.8 3883.6 3728.4 12089.1 5220.3']
early=pd.DataFrame({y:np.fromstring(v,sep=' ') for y,v in enumerate(raw,2013)},index=['全国']+order+['不分地区'])
check=early.iloc[1:].sum()-early.iloc[0];print('加总尾差',check.round(3).values)
assert check.abs().max()<=1.61
save(early.rename_axis('province').reset_index(),'补充全社会固投亿元')
src=[]
for f in sorted(b.glob('*.jpg')):
 year,fname=f.name.split('_')
 url='https://www.stats.gov.cn/sj/ndsj/'+year+('/zk/' if year=='2014' else '/')+'html/'+fname
 src.append([year,f.name,url,sha(f)])
save(pd.DataFrame(src,columns=['年版','本地','原表','SHA256']),'补充来源')
eg=early.loc[provs].div(early.loc[provs].shift(axis=1)).iloc[:,1:]
old=read(b.parent/'源表追核/分省历史来源可用性.csv').公开表额.unstack()
assert np.allclose(old,k.修订前名义投资.unstack().loc[:,2013:2017])
# 早期数据仅用于独立的跨地区压力检验。2018年起不含农户，严禁两段合并训练。

# 估计省级固定资本形成额的年度对数增长率。只以同版年鉴或索引数值训练。
gd=read(r/'重建2013_2023/核查/控制变量与资本.csv').现价GDP.unstack()
gdlag=np.log(gd).diff(axis=1).shift(axis=1)
indlag=base.ind.unstack().shift(axis=1)
def features(fg):
 return {(v,y):[float(np.log(fg.loc[v,y])),float(np.log(nat.loc[y]/nat.loc[y-1])),float(gdlag.loc[v,y]),float(indlag.loc[v,y])] for v in provs for y in fg.columns}
feat=features(g)
train={(v,y):np.log(i.loc[v,y]/i.loc[v,y-1]) for v in same for y in range(2018,2022) if direct.loc[v,y]}
assert len(train)==39 and max(y for v,y in train)==2021
tr0={(v,y):np.log(old.loc[v,y]/old.loc[v,y-1]) for v in provs for y in range(2014,2018)}
ef={(v,y):[np.log(eg.loc[v,y]),np.log(nat[y]/nat[y-1]),0.,0.] for v,y in tr0}
weights=[]
class Fit:
 def __init__(self,tag,cut,ex='',early=False):
    self.f=ef if early else feat
    data=tr0 if early else train
    keep=[(v,y) for v,y in data if y<=cut and v not in ex.split('、')]
    assert all(v not in ex.split('、') and y<=cut for v,y in keep)
    x=np.array([self.f[j] for j in keep]).reshape(-1,4)
    t=np.array([data[j] for j in keep])
    gap=x[:,0]-x[:,1]
    self.w=float(np.clip(gap@(t-x[:,1])/(gap@gap),0,1)) if len(keep) else .5
    resid=t-x[:,1]-self.w*gap
    self.local={}
    for v in set(v for v,y in keep):
        rv=[a for (u,_),a in zip(keep,resid) if u==v]
        self.local[v]=sum(rv)/(len(rv)+4)
    # 另一对照：在主模型残差上，加入前一年名义GDP增长、二产比重，岭惩罚固定为训练行数。
    self.mu=x[:,2:].mean(axis=0) if len(t) else np.zeros(2)
    self.sd=x[:,2:].std(axis=0) if len(t) else np.ones(2)
    self.sd[self.sd<1e-9]=1
    z=(x[:,2:]-self.mu)/self.sd
    self.beta=np.linalg.solve(z.T@z+np.eye(2)*max(len(t),1),z.T@resid)
    weights.append([tag,cut,ex,len(keep),len(set(v for v,y in keep)),max([y for v,y in keep],default=None),self.w,1-self.w,','.join([v+str(y) for v,y in keep])])
 def rate(self,v,y,method):
    f,n,d,j=self.f[v,y]
    if method in ['A','B']:return np.exp(f)
    if method=='等权':return np.exp(.5*(f+n))
    if method=='全国':return np.exp(n)
    z=self.w*f+(1-self.w)*n
    if method=='部分汇聚':z+=self.local.get(v,0)
    if method=='滞后控制':z+=((np.array([d,j])-self.mu)/self.sd)@self.beta
    return np.exp(z)
methods=['A','B','C','等权','全国','部分汇聚','滞后控制']
checks=[]
def test(tag,v,anchor,end,model,history=False,onlylast=False):
 ref=old if history else i
 start=2013 if history else 2017
 for method in (['A','B','C','等权','全国'] if history else methods):
    y0=start if method=='A' else anchor
    amount=ref.loc[v,y0]
    # 条件存量由相同起点及实现金额重算。不将估计资本当实测值。
    target=k.loc[(v,start),'Capital'] if not history else read0.loc[(v,start),'Capital']
    stock=target
    for y in range(start+1,end+1):
        if not history:assert direct.loc[v,y] and direct.loc[v,y-1]
        if y>y0:amount*=model.rate(v,y,method)
        val=ref.loc[v,y]
        stock=.8904*stock+(val if y<=y0 else amount)/price.loc[v,y]
        target=.8904*target+val/price.loc[v,y]
        if not history:assert abs(target-k.at[(v,y),'Capital'])<1e-6
        if y<=anchor or (onlylast and y!=end):continue
        checks.append([tag,v,y,anchor,y-anchor,method,val,amount,100*(amount/val-1),target,stock,100*(stock/target-1),model.w])
read0=read(b.parent/'北京核查'/'修复前资本.csv')
f21=Fit('训练至2021',2021)
for v in same:
 last=2017+int(ok[v])
 loo=Fit('省外',2021,v)
 test('留一省训练期',v,2017,min(last,2021),loo)
 if last>2021:
    test('时间留出',v,2021,last,f21)
    test('省外时间留出',v,2021,last,loo)
    test('省外全程续推',v,2017,last,loo)
 # 每次只使用预测年前的数据。冻结2021后用于两年验证，滚动诊断另允许已发布的上年金额作为基准。
 for y in range(2019,min(last,2021)+1):
    test('训练期滚动一年',v,y-1,y,Fit('滚动',y-1))
    test('训练期省外滚动一年',v,y-1,y,Fit('省外滚动',y-1,v))
 for y in range(2020,min(last,2021)+1):
    test('训练期滚动两年',v,y-2,y,Fit('滚动两年',y-2),onlylast=True)
 test('全期留省诊断',v,2017,last,loo)
# 旧期测试包含未见地区。三年训练，2017年城市与时间双留出。
for v in provs:
 mod=Fit('早期省外',2016,v,True)
 test('早期留省',v,2013,2016,mod,True)
 test('早期省外时间',v,2016,2017,mod,True)
 test('早期省外长推',v,2013,2017,mod,True,True)
for v in same:
 if v=='北京':continue
 last=2017+int(ok[v])
 test('去北京留一省',v,2017,min(last,2021),Fit('去北京省外',2021,'北京、'+v))
 if last>2021:test('去北京时间',v,2021,last,Fit('去北京时间',2021,'北京'))
# 所有省在2021训练期末均终止使用其后实际金额，再从2017完整递推，与何时完成补录无关。
for v in same:
 if ok[v]>4:test('统一模型时间诊断',v,2017,2017+int(ok[v]),f21)
d=pd.DataFrame(checks,columns='窗口 province year 遮盖起点之前末年 步长 方案 参照投资 估算投资 投资偏差pct 参照条件存量 估算存量 存量偏差pct 固投权重C'.split())
d=d[~((d.窗口=='统一模型时间诊断')&(d.year<=2021))].copy()
assert not d.duplicated(['窗口','province','year','方案']).any()
assert (d.估算投资>0).all()
for w,n in [('留一省训练期',39),('时间留出',8),('省外时间留出',8),('全期留省诊断',47),('早期省外时间',30)]:
 assert (d[d.窗口.eq(w)].groupby('方案').size()==n).all()
save(d,'遮盖逐项')
def summarize(t):
 rs=[]
 for (w,method),z in t.groupby(['窗口','方案'],sort=False):
    ae=z.投资偏差pct.abs();ak=z.存量偏差pct.abs()
    u=z[z.投资偏差pct.abs().eq(ae.max())].iloc[0]
    rs.append([w,method,len(z),z.province.nunique(),ae.mean(),ae.median(),ae.groupby(z.province).mean().mean(),z.投资偏差pct.mean(),np.sqrt((ae**2).mean()),100*(z.估算投资-z.参照投资).abs().sum()/z.参照投资.sum(),ak.mean(),ak.groupby(z.province).mean().mean(),ae.max(),u.province,int(u.year)])
 return pd.DataFrame(rs,columns='窗口 方案 省年数 省数 投资MAPE 投资绝对百分比中位数 投资省等权MAPE 投资平均偏差pct 投资RMSPE 投资WAPE 存量MAPE 存量省等权MAPE 最大投资绝对百分比 极端省 极端年'.split())
sm=summarize(d)
save(sm,'误差汇总')
save(sm[sm.窗口.str.startswith('去北京')],'剔除北京')
save(summarize(d[d.province!='北京']),'仅评分去北京')
save(summarize(d[d.province.isin(missing)]),'早期缺资料16省')
print('训练权重',f21.w)
print(sm.pivot(index='窗口',columns='方案',values='投资MAPE').round(3).to_string())
print(sm.pivot(index='窗口',columns='方案',values='存量MAPE').round(3).to_string())
print(d.query("窗口=='时间留出'").pivot(index=keys,columns='方案',values='投资偏差pct').round(3).to_string())


# 省等权差值的按省重抽样，仅描述固定折外预测的分散程度，不作总体推断。
rng=np.random.default_rng(20261217);br=[]
for tag,z in d.groupby('窗口'):
 for name in ['C','等权','部分汇聚','滞后控制']:
    if name not in z.方案.values:continue
    for e in ['投资偏差pct','存量偏差pct']:
        u=z.pivot(index=['province','year'],columns='方案',values=e).abs().groupby(level=0).mean()
        a=(u[name]-u.B).to_numpy()
        lo,hi=np.quantile(rng.choice(a,(10000,len(a)),replace=True).mean(axis=1),[.025,.975])
        br.append([tag,name,e,len(a),sum(a<0),a.mean(),lo,hi])
save(pd.DataFrame(br,columns='窗口 对照 目标 省数 优于B省数 省等权误差差值 下分位 上分位'.split()),'按省配对误差')
# 面板情景，B保留现行已核和日均，C仅替换131处外推。每年只训练至前一年且不超过2021。
# C全推为全部从2017起递推，模型参数训练也排除目标省，检验没有锚点时的表现。
def stock(z):
 real=z/price
 s=real.copy()
 s[2000]=real[2001]/(.1096+real.T.pct_change().loc[2001:2005].mean())
 for y in range(2001,2024):s[y]=.8904*s[y-1]+real[y]
 return s
def ranks(t):return t.round(8).rank(method='min',ascending=False)
def solve(cap,verify=False):
 x=base.reset_index()[['year','province','Population','Capital','energy_total','GDP_constant','Carbon']]
 x.Capital=cap.stack().reindex(base.index).to_numpy()
 assert x.year.between(2014,2021).sum()==240 and (x.Capital>0).all()
 a=calc(x,True)
 assert np.isfinite(a).all()
 if verify:
    independent=other(x,x.year.between(2014,2021).values)
    assert np.allclose(a,independent.eff,atol=1e-7,rtol=0)
 return pd.Series(a,index=base.index)
panel={'B':i.copy(),'A':i.copy(),'C':i.copy(),'等权':i.copy(),'部分汇聚':i.copy(),'滞后控制':i.copy(),'C全推':i.copy()}
gap=k.证据类别.eq('增速外推').unstack()
assert gap.sum().sum()==131
for y in range(2018,2024):
 cut=min(y-1,2021)
 f=Fit('面板'+str(y),cut)
 for v in provs:
    for name,z in panel.items():
        if name=='B':continue
        if name in ['A','C全推'] or gap.at[v,y]:
            fit=Fit('全推'+str(y),cut,v) if name=='C全推' else f
            z.at[v,y]=z.at[v,y-1]*fit.rate(v,y,name)
assert np.allclose(panel['C'].values[~gap.values],i.values[~gap.values])
caps={n:stock(z) for n,z in panel.items()}
assert np.allclose(caps['B'].stack(),k.Capital,atol=1e-7,rtol=0)
assert np.allclose(caps['A'].loc[missing],caps['B'].loc[missing],rtol=0,atol=1e-7)
res=pd.DataFrame(index=base.index)
for n,t in caps.items():
 res[n]=solve(t,n in ['A','B','C','C全推'])
 res[n+'名次']=res.groupby(level='year')[n].transform(ranks)
assert np.allclose(res.B,base.eff,atol=1e-7,rtol=0)
res=res.reset_index().query('year>=2014').copy()
prior=read(b.parent/'外推可比性/年度效率排名.csv')
assert np.allclose(res.A,prior.统一外推,atol=1e-7,rtol=0)
assert res.set_index(keys).index.equals(prior.index)
res['C比B效率变化']=res.C-res.B;res['C比B上升名次']=res.B名次-res.C名次
res['A比B上升名次']=res.B名次-res.A名次
save(res,'年度效率与名次')
full=k[['证据类别','投资价格']].copy()
for n in panel:
 full[n+'投资']=panel[n].stack()
 full[n+'存量']=caps[n].stack()
full['C相对B存量变动pct']=100*(full.C存量/full.B存量-1)
save(full.reset_index(),'全部方案投资存量')
summary=[];av=[]
for tag,q in [('十年',res),('建模',res[res.year<=2021]),('验证',res[res.year>=2022]),('未取得后期额',res[res.province.isin(missing)]),*list(res.groupby('year'))]:
 t=q.groupby('province')[list(panel)].mean()
 for n in panel:
    t[n+'名次']=ranks(t[n])
 for n in panel:
    dif=q[n]-q.B;dr=q.B名次-q[n+'名次'];diff=t.B名次-t[n+'名次']
    summary.append([tag,n,len(q),q[n].mean(),dif.mean(),dif.abs().mean(),dif.abs().max(),sum(dif.abs()>1e-7),sum(dr!=0),dr.abs().max(),sum((q[n]>=1-1e-8)!=(q.B>=1-1e-8)),sum(diff!=0),diff.abs().max(),t.B名次.corr(t[n+'名次'],method='spearman')])
 t['C比B效率变化']=t.C-t.B;t['C比B上升名次']=t.B名次-t.C名次;t['A比B上升名次']=t.B名次-t.A名次
 t['期间']=tag
 if tag in ['十年','建模','验证']:av.append(t.sort_values('B名次').reset_index())
ss=pd.DataFrame(summary,columns='范围 方案 样本数 均值 减B 平均绝对差 最大绝对差 得分变动省年 年度名次变化 年度最大移动 跨越1 均值排名变化 均值排名最大移动 均值排名相关'.split())
save(ss,'效率汇总')
save(pd.concat(av),'分期均值排名')
print(ss.head(7).round(5).to_string(index=False))
print(av[0][['province','A名次','B名次','C名次','C比B效率变化']].round(4).to_string(index=False))
# 从完整面板中只遮掉有参照的8项，其他未知项保持相同；2022—23为参照集外的观测。
# 训练期则13折分别替换一个被遮省2018—2021，逐折重建前沿。
def evalmask(tag,method,target,subset,yrs):
 copy=caps['B'].copy()
 for rec in subset.itertuples():
    copy.at[rec.province,rec.year]=rec.估算存量
 ref=base.eff
 if tag=='时间留出':
    # 训练期没有改动，验证期各观测彼此不作参照
    from 独立复算 import score
    f=base[['Population','Capital','energy_total','GDP_constant','Carbon']].copy()
    f.Capital=copy.stack()
    matrix=f.loc[f.index.get_level_values(1).isin(range(2014,2022))].to_numpy(float)
    x=base.eff.copy()
    for idx in subset.set_index(keys).index:x.at[idx]=score(matrix/f.loc[idx].values,True)
 else:x=solve(copy)
 dr=ref.groupby(level=1).transform(ranks)-x.groupby(level=1).transform(ranks)
 for rec in subset.itertuples():
    idx=(rec.province,rec.year)
    mrows.append([tag,target,method,*idx,ref.at[idx],x.at[idx],x.at[idx]-ref.at[idx],dr.at[idx]])
 mask=ref.index.get_level_values(1).isin(yrs)
 return [(x[mask]-ref[mask]).abs().mean(),sum(dr[mask]!=0),dr[mask].abs().max()]
mrows=[];shock=[]
for name in methods:
 tag='时间留出'
 sub=d[(d.窗口==tag)&(d.方案==name)]
 shock.append([tag,'同时遮8项',name,*evalmask(tag,name,'同时遮8项',sub,[2022,2023])])
for v in same:
 sub=d[(d.窗口=='留一省训练期')&(d.province==v)]
 for name in ['B','C','等权']:
    z=sub[sub.方案==name]
    shock.append(['留一省训练期',v,name,*evalmask('留一省训练期',name,v,z,range(2014,2022))])
# 完全遮住一省时，A与B使用完全相同的2017年基数和固投增速，复用计算结果。
mr=pd.DataFrame(mrows,columns='窗口 折 方案 province year 参照分数 遮盖后得分 差值 上升名次'.split())
sh=pd.DataFrame(shock,columns='窗口 折 方案 全体平均绝对差 全体年度变名次 全体最大移位'.split())
for tab in [mr,sh]:
 tab.loc[:,'方案']=tab.方案.astype('str')
mr=pd.concat([mr,mr[(mr.窗口=='留一省训练期')&(mr.方案=='B')].assign(方案='A')],ignore_index=True)
sh=pd.concat([sh,sh[(sh.窗口=='留一省训练期')&(sh.方案=='B')].assign(方案='A')],ignore_index=True)
save(mr,'遮盖后的效率误差');save(sh,'遮盖对全体影响')
ms=mr.assign(绝对差=mr.差值.abs(),移动=mr.上升名次.abs()).groupby(['窗口','方案']).agg(样本=('差值','size'),平均绝对差=('绝对差','mean'),最大绝对差=('绝对差','max'),平均移动=('移动','mean'),最大移动=('移动','max')).reset_index()
save(ms,'遮盖效率汇总')
print(ms.round(6).to_string(index=False))
save(pd.DataFrame(weights,columns='任务 训练截止 排除省 训练数 训练省数 末个训练年 本省固投权重 全国权重 训练清单'.split()).drop_duplicates(),'各折参数')
print('完成')


# 对应实际形成的C全推路径，核对2017后所有已知额的误差，复用各省留一训练且每年只利用过去的金额。
targetmask=direct.stack() & (k.index.get_level_values(1)>2017) & k.index.get_level_values(0).isin(same)
keep=full[targetmask].copy().join(k[['名义投资','Capital']])
for n in ['A','C全推']:
 keep[n+'投资误差']=100*(keep[n+'投资']/keep.名义投资-1)
 keep[n+'存量误差']=100*(keep[n+'存量']/keep.Capital-1)
save(keep.reset_index(),'全推时序省外核验')
print(keep.filter(like='误差').abs().groupby(keep.index.get_level_values(1)>=2022).mean())
# 严格时间压力测试：固定2021信息集，不读2022/23任何解释变量或投资来定预测。
# 两率各用2018—21的几何平均增长因子延续两年，A在此前已连续按固投增长。
pred=[]
for v in same:
 if ok[v]<=4:continue
 fa=np.log(g.loc[v,2018:2021]).mean()
 cn=np.log(nat.loc[2021]/nat.loc[2017])/4
 for name,amt,rate in [('A',i.at[v,2017]*np.exp(4*fa),fa),('B',i.at[v,2021],fa),('C',i.at[v,2021],f21.w*fa+(1-f21.w)*cn),('等权',i.at[v,2021],(fa+cn)/2)]:
    for y in range(2022,2024):
        amount=amt*np.exp((y-2021)*rate)
        if direct.at[v,y]:
            pred.append([v,y,name,amount,i.at[v,y],100*(amount/i.at[v,y]-1)])
fr=pd.DataFrame(pred,columns='province year 方案 仅用截至2021的输入 参照投资 偏差pct'.split())
save(fr,'遮住当年增速的额外检验')
print(fr.偏差pct.abs().groupby(fr.方案).mean())
# 独立复核不涉及年鉴观测的16个地区。研究投入产出估计只作为旁证，不用于拟合。
m=read(b.parent/'源表追核/60个省年投资对照.csv')[['投入产出固定资本亿元']].join(full[['B投资','C投资']])
m=m[m.index.get_level_values(0).isin(missing)].copy()
for name in ['B','C']:m[name+'距研究估计pct']=100*(m[name+'投资']/m.投入产出固定资本亿元-1)
assert len(m)==32
save(m.reset_index(),'缺资料省研究估计旁证')
print('旁证',m.iloc[:,-2:].abs().mean())
for file,h in pd.read_csv(p/'核查/文件指纹.csv').values:assert sha(p/file)==h
print('复核通过')

