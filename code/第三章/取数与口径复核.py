"""从项目内源文件复核并生成第三章的可移植分析输入，不改写正式数据。"""
from pathlib import Path
import tempfile,json,hashlib
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parents[2]
out=root/'论文正文/第三章/复核资料'
out.mkdir(parents=True,exist_ok=True)
au=root/'数据审计'
old=root/'重建2013_2023'
raw=root/'同口径2013_2023'
base=root/'outputs/D/主线2014_2022'
other=root/'论文大纲与配图/附录资料'
keys=['province','year']
cols=['Population','Capital','energy_total','GDP_constant','Carbon']
def read(p):return pd.read_csv(p,encoding='utf-8-sig')
def panel(p):
    t=read(p).set_index(keys).sort_index()
    assert t.index.is_unique
    return t
def save(t,k,index=False):
    t.to_csv(out/(k+'.csv'),encoding='utf-8-sig',index=index,float_format='%.15g')
def diff(x,y,eps=1e-7,name=''):
    if isinstance(x,(pd.DataFrame,pd.Series)) and isinstance(y,(pd.DataFrame,pd.Series)):
        assert x.index.equals(y.index),name
    m=np.max(np.abs(np.asarray(x,dtype=float)-np.asarray(y,dtype=float)))
    assert m<eps,(name,m)
    return m
x=panel(raw/'面板/省级面板_燃烧估计_2013_2023.csv')[cols+['ind','urb','rd','open','es']]
a=panel(old/'核查/控制变量与资本.csv')
assert x.shape==(330,10) and x.index.equals(a.index)
assert x.groupby(level=0).size().eq(11).all() and x.groupby(level=1).size().eq(30).all()
assert (x>0).all().all() and np.isfinite(x).all().all()
prov=x.index.levels[0]
for var in ['Population','GDP_constant','ind','urb','rd','open']:diff(x[var],a[var])
# 2013 起点来自 2014 版国民核算、外贸表及2015版发布的2014指数
early=read(old/'补充源/2013年鉴汇总.csv').set_index('province').sort_index()
def table13(p):
    tab={}
    for line in (old/'补充源'/p).read_text(encoding='utf-8-sig').splitlines():
        row=line.split('\t');pr=''.join(row[0].split())
        if pr in prov:tab.setdefault(pr,row)
    assert len(tab)==30,p
    return tab
g13,t13,i14=map(table13,['Z0316C.xls1.txt','Z1109C.xls1.txt','2015年各省GDP原始数据.xls1.txt'])
for p in prov:
    diff([g13[p][1],g13[p][3],t13[p][1],i14[p][10]],early.loc[p,['GDP_2013','第二产业_2013','贸易万美元_2013','GDP指数_2014']])
for p,size,digest in read(au/'输入文件指纹.csv').values:
    if 'GDP原始数据' in p or 'D128' in p or '各省能源结构2003-2022' in p:
        file=root/'data'/p
        assert file.stat().st_size==size and hashlib.sha256(file.read_bytes()).hexdigest()==digest
# 早期 .xls 的 Office 只读导出件与年鉴摘录交叉校验
g=panel(au/'本地GDP年鉴提取.csv')
g=g.loc[g.index.get_level_values(0).isin(prov)]
tmp=Path(tempfile.gettempdir())/'stats27gdp'
def pair(f,j):
    d={}
    for line in f.read_text(encoding='utf-8-sig').splitlines():
        row=line.split('\t')
        if len(row)<=j:continue
        p=''.join(row[j].split())
        if p in prov:d.setdefault(p,row[j:])
    return d
if tmp.exists() and len(list(tmp.glob('*年各省GDP*xls1.txt')))>=9:
    for y in range(2015,2023):
        src=str(y)+('年各省GDP分产业' if y==2015 else '年各省GDP')
        main=pair(next(tmp.glob(src+'*xls1.txt')),0)
        ind=pair(next(tmp.glob(src+'*xls'+('1' if y in [2015,2018] else '2')+'.txt')),{2015:21,2018:9}.get(y,0))
        for p in prov:diff([main[p][2],main[p][4],ind[p][5]],g.loc[(p,y),['现价GDP','二产增加值','GDP指数']])
    print('GDP 分产业原表导出核对 240 行')
ends=panel(au/'两端年份GDP年鉴摘录.csv')
for var,field in [('现价GDP','GDP_2013'),('二产增加值','第二产业_2013')]:
    test=pd.concat([ends[var],g[var]]).sort_index()
    diff(a.loc[test.index,var],test)
    diff(a.xs(2013,level=1)[var],early[field])
Y=g.GDP指数.unstack()
Y[2014]=early.GDP指数_2014
Y[2023]=ends.xs(2023,level=1)['2023指数']
Y=Y.reindex(columns=range(2013,2024))
q=Y.copy()
q[2015]=a.xs(2015,level=1).现价GDP
for t in [2014,2013]:q[t]=q[t+1]*100/Y[t+1]
for t in range(2016,2024):q[t]=q[t-1]*Y[t]/100
print('实际 GDP 最大绝对差',diff(x.GDP_constant,q.stack(),.000061))
pv=panel(au/'人口城镇化年鉴摘录.csv')
rd=json.loads((au/'研发公报摘录.json').read_text(encoding='utf-8-sig'))
for k in ['Population','urb','rd']:
    diff(x.xs(2013,level=1)[k],early[k])
    if k!='rd':diff(x.loc[pv.index,k],pv[k])
    else:diff(x.loc[pv.index,k],[rd[str(t)]['pct'][p]/100 for p,t in pv.index])
t=panel(au/'进出口年鉴摘录.csv')
def value(t):return {2013:6.1932,2014:6.1428,2015:6.2284}.get(t,1.)
trade=t.年鉴值*np.array([value(yr)/10000 if yr<=2016 else 1 for p,yr in t.index])
diff(a.loc[trade.index,'进出口亿元'],trade)
diff(a.xs(2013,level=1).进出口亿元,early.贸易万美元_2013*6.1932/1e4)
x['ind精确比']=a.二产增加值/a.现价GDP
x['open精确比']=a.进出口亿元/a.现价GDP
x['ind原整理']=x.ind.copy()
wrong=panel(au/'二产占比异常.csv')
x.loc[wrong.index,'ind原整理']=wrong.ind
assert len(wrong)==4
assert ((x.ind原整理-x.ind精确比).abs()>.00005001).sum()==4
print('占比最大舍入差',diff(x.ind,x.ind精确比,.00005001),diff(x.open,x.open精确比,.00005001))
print('贸易大于1',sum(x.open>1),x.open.idxmax(),x.open.max(),'小于0',sum(x.open<0))
changes=wrong[['二产增加值','现价GDP','ind','ind复算']].rename(columns={'ind':'原整理值','ind复算':'精确比值'})
changes['修正采用值']=x.loc[wrong.index,'ind'];save(changes,'二产占比核对',True)
nom=a[['现价GDP','二产增加值','进出口亿元']].copy()
nom['可比价指数上年等于100']=Y.stack().reindex(x.index)
nom['按指数复算实际GDP']=q.stack()
nom['原始贸易单位']=['万美元' if y<=2015 else ('万元人民币' if y==2016 else '亿元人民币') for p,y in nom.index]
save(nom,'经济指标复算依据',True)


# 以 D128 历史名义形成额和历史价格指数为起点，逐项应用地方原始资料。
cap=panel(raw/'核查/资本递推.csv')
book=pd.read_excel(next((root/'data/原始数据').rglob('各省资本存量数据2000*.xlsx')),header=None)
def block(first):
    arr=book.iloc[first-1:first+29,:25].set_index(0).astype(float)
    arr.index.name='province';arr.columns=pd.Index(range(2000,2024),name='year')
    return arr.sort_index()
J=block(3);P=block(37);P[2000]=100
nat=read(raw/'来源/全国价格.csv').set_index('year')
def fit(last):
    hist=nat.loc[2001:last]
    gap=hist.PPI-hist.CPI
    return float(np.clip(gap.dot(hist.投资价格-hist.CPI)/gap.dot(gap),0,1))
fix=panel(au/'投资代理年鉴摘录.csv')
old_price=read(raw/'来源/2013至2017省级投资价格.csv').set_index('province').sort_index()
old_price.columns=old_price.columns.astype(int)
diff(old_price,P.loc[:,2013:2017])
P.update(fix.价格指数.unstack())
pi_cpi=P.copy()
retest=panel(raw/'核查/资本价格代理回测.csv')
diff(retest.组合价格,(1-fit(2015))*retest.单用CPI+fit(2015)*np.array([nat.loc[t,'PPI'] for i,t in retest.index]))
w=fit(2019)
for y in range(2020,2024):P[y]=w*nat.loc[y,'PPI']+(1-w)*P[y]
diff(P.stack(),cap.投资价格)
print('组合价格权重',fit(2015),w)
bj=read(au/'北京核查/北京投资原值.csv').set_index('year').年鉴固定资本亿元
J.loc['北京']=bj
obs=panel(au/'地方资本/地方投资输入.csv')
for (i,y),val in obs.固定资本形成总额.items():J.loc[i,y]=val
# 用固定版本的全国当年价本币序列计算增长倍数。
wb=json.loads((raw/'来源/NE.GDI.FTOT.CN.json').read_text(encoding='utf-8-sig'))
nw={int(z['date']):z['value'] for z in wb[1] if z['value']}
JB=J.copy()
for t in range(2018,2024):
    need=cap.xs(t,level=1).证据类别.eq('增速外推')
    f=fix.xs(t,level=1).固定资产投资增速百分数/100+1
    F=nw[t]/nw[t-1]
    J.loc[need,t]=J.loc[need,t-1]*np.sqrt(f[need]*F)
    JB.loc[need,t]=JB.loc[need,t-1]*f[need]
diff(J.stack(),cap.名义投资)
diff(JB.stack(),cap.B名义投资)
def stock(j,p):
    iq=j/(p/100).cumprod(axis=1)
    gy=iq.T.pct_change(fill_method=None).loc[2001:2005].mean()
    k=iq.copy();k[2000]=iq[2001]/(gy+.1096)
    for year in range(2001,2024):
        k[year]=k[year-1]*.8904+iq[year]
    return k.stack()
K=stock(J,P)
print('K复算最大差',diff(cap.Capital,K))
diff(x.Capital,K.reindex(x.index));x['仅省增速K']=stock(JB,P).reindex(x.index);x['仅CPI价格K']=stock(J,pi_cpi).reindex(x.index)
diff(x.仅省增速K,cap.本轮前存量.reindex(x.index))
capmask=cap.证据类别.eq('增速外推').unstack()
# 递推形成额进入本年存量的份额，按历史折旧追溯。
estimated=(J/(P/100).cumprod(axis=1)).where(capmask,0)
for year in range(2018,2024):
    estimated[year]+=.8904*estimated[year-1]
contrib=estimated.stack()/K
outcap=cap[['证据类别','投资来源','价格来源','跨版接续']].copy()
outcap['外推流量留存占比']=contrib
save(outcap,'资本形成来源与留存占比',True)
save(pd.crosstab(cap.index.get_level_values('year'),cap.证据类别).rename_axis('year').reset_index(),'资本证据年度计数')
print('估算份额',contrib.groupby(level=1).agg(['mean','median','max']).tail(3).round(4).to_string())
print('价格替换 2022',((x.仅CPI价格K/x.Capital-1)*100).xs(2022,level=1).agg(['min','median','max']).round(4).to_dict())
print('K仅省增速 2022',((x.仅省增速K/x.Capital-1)*100).xs(2022,level=1).agg(['min','median','max']).round(4).to_dict())
print('2018-22形成年鉴金额',cap.loc[cap.index.get_level_values(1).isin(range(2018,2023))].证据类别.value_counts().to_dict())


# 燃料原始工作簿的逐表核查见 code/论文大纲与配图/来源格复核.py。
fu=read(raw/'核查/燃料逐项.csv')
assert not fu.duplicated(keys+['序号']).any() and len(fu)==5610
assert not fu[['终端','非能源','发电','供热','原燃料排放Mt']].isna().any().any()
A=fu.终端-fu.非能源
G=fu.发电+fu.供热
q=A.clip(lower=0)+G.clip(lower=0)
zero=q<=1e-9
fourzero=fu[['终端','非能源','发电','供热']].abs().le(1e-9).all(axis=1)
cz=fu.原燃料排放Mt<=1e-9
rows=[]
for title,filter1 in [('四项均为零',fourzero),('运算后归零',zero&~fourzero),('燃烧估计为正',~zero)]:
    for period,within in [('2013—2023',fu.year.between(2013,2023)),('2014—2022',fu.year.between(2014,2022)),('2023',fu.year.eq(2023))]:
        mask=filter1&within
        rows.append([period,title,int((mask&cz).sum()),int((mask&~cz).sum()),int(mask.sum())])
save(pd.DataFrame(rows,columns=['范围','燃烧估计','清单排放零','清单排放正','合计']),'零值交叉核对')
def to_panel(q):
    h=q*fu.每原单位PJ
    z=fu[keys].copy()
    z['E']=h/.292712
    z['C']=h*fu.吨碳每TJ*44/12/1000
    z['coal']=z.E.where(fu.序号.le(8),0.)
    z=z.groupby(keys).sum();z['es']=z.coal/z.E
    return z
for name,qp in [('主',q),('合并',(A+G).clip(lower=0)),('分项',A.clip(lower=0)+fu.发电.clip(lower=0)+fu.供热.clip(lower=0))]:
    alternative=to_panel(qp)
    assert alternative.index.equals(x.index)
    for k,v in [('E','energy_total'),('C','Carbon'),('es','es')]:
        if name=='主':diff(alternative[k],x[v])
        else:x[name+k]=alternative[k]
x['清单C']=fu.groupby(keys).原燃料排放Mt.sum()
annual=x.groupby(level=1)[['Carbon','清单C']].sum()
annual['相对差百分数']=(annual.Carbon/annual.清单C-1)*100
save(annual,'燃烧排放年度对照',True)
# 既有历史结果和每个预测年份的独立参考值
S=panel(base/'九年前沿逐省年效率.csv')
x['历史参照得分核对']=S.eff.where(S.index.get_level_values(1)<=2022)
rows=read(base/'八变量与边界/两路线逐项.csv').query("评分=='原SBM'").set_index(keys)
x['滚动核算核对']=rows[rows.方法=='分步原八项'].核算
for m,k in [('分步原八项','扩展预测核对'),('分步同窗八项','同窗预测核对')]:
    x[k]=rows[rows.方法==m].预测
save(x,'省年核对输入',True)
cp=read(old/'核查/能源逐格.csv').query('2014<=year<=2022')
assert len(cp)==5400
assert sum(cp.公众号实物量.eq(0))==544 and cp.公众号实物量.isna().sum()==1
assert ((cp.公众号实物量==0)&(cp.清单实物量>1e-9)).sum()==98
save(pd.crosstab(cp.year,cp.判定),'公众号终端量分年核对',True)
save(read(raw/'来源/燃料参数.csv'),'燃料参数')
save(read(au/'外部取数索引.csv').query("主题!='灯光'"),'年鉴与公报来源索引')
g=read(au/'等权复核/原窗口检验.csv')
save(g[g.窗口.isin(['留一省训练期','时间留出'])][['窗口','方案','省年数','省数','投资MAPE','存量MAPE']],'已知金额遮盖验证')
save(read(raw/'核查/资本价格代理回测.csv'),'价格代理回测')
save(read(raw/'核查/汽煤油同省证据.csv').dropna(subset=['变化百分比'])[['品种','province','2022','2023','变化百分比']],'年度隐含排放比核对')
save(read(next(other.glob('B1_*.csv'))),'清单为正但本地估计归零的15项')
save(read(next(other.glob('B6_*.csv'))),'公众号零与空白定位')
print('排放增长率',annual.pct_change().iloc[-1,:2].to_dict(),'零值',int(zero.sum()),int(fourzero.sum()),int((zero&~cz).sum()),int((~zero&cz).sum()))
print('历史期五项概况')
print(x.loc[x.index.get_level_values(1).isin(range(2014,2023)),cols].describe().loc[['mean','min','max']].round(2).to_string())


# 仅生成供本章内部复核使用的必要计算中间项，不打包原始工作簿。
gfc=cap[['证据类别','名义投资','投资价格','不变价投资','Capital']].copy()
gfc['固定资产投资增速百分数']=fix.固定资产投资增速百分数
gfc['用于组合的省CPI']=fix.价格指数.where(fix.价格类型.eq('CPI'))
gfc['基期投资增速均值']=np.nan
defl=(P/100).cumprod(axis=1)
annualReal=J/defl
gi=annualReal.T.pct_change(fill_method=None).loc[2001:2005].mean()
for p in prov:gfc.at[(p,2000),'基期投资增速均值']=gi[p]
gfc['折余外推投资']=estimated.stack()
gfc['外推流量留存占比']=contrib
save(gfc,'资本递推底表',True)
natr=nat.copy()
natr['全国当年价固定资本形成总额亿元']=[nw[t]/1e8 for t in natr.index]
natr['全国固定资本形成增长倍数']=natr['全国当年价固定资本形成总额亿元']/natr['全国当年价固定资本形成总额亿元'].shift()
save(natr,'全国价格与资本形成',True)
proof=read(au/'方案C验证/遮盖逐项.csv')
proof=proof[proof.窗口.isin(['留一省训练期','时间留出']) & proof.方案.isin(['B','C','等权'])].copy()
assert len(proof)==(39+8)*3
save(proof,'已知金额遮盖逐项')
sub=fu[keys+['序号','品种','列','原单位']].copy()
sub['终端扣除非能源净额']=A
sub['发电供热净额']=G
sub['发电供热分别截零之和']=fu.发电.clip(lower=0)+fu.供热.clip(lower=0)
sub['原始四项均记零']=fourzero
sub['估计燃烧量']=q
sub['清单燃料排放Mt']=fu.原燃料排放Mt
sub['折标万吨']=fu.折标万吨
sub['估计排放Mt']=fu.排放估计Mt
save(sub,'分燃料核算中间量')
qgd=fu.query("province=='广东' and year==2021 and 品种=='原煤'")
save(qgd[['终端','非能源','发电','供热','燃烧估计','每原单位PJ','吨碳每TJ','PJ','折标万吨','排放估计Mt']],'广东原煤算例')
targets=read(au/'源表追核/21项原值核实与处置.csv')
assert len(targets)==21 and len(targets.drop_duplicates(keys))==14
top=read(out/'清单为正但本地估计归零的15项.csv')
assert pd.concat([targets[keys],top[keys]]).drop_duplicates().shape[0]==22
save(targets[keys+['序号','sheet','列','品种','单位','异常','终端','非能源','发电','供热','农村','正式燃烧量','原排放Mt','核对单元格']],'实物量异常21项')
save(read(next(other.glob('B4_*.csv'))),'燃烧为正而清单为零的160项')
delta=fu.groupby(['year','品种'])[['排放估计Mt','原燃料排放Mt']].sum()
delta['差额Mt']=delta.排放估计Mt-delta.原燃料排放Mt
save(delta,'年度分品种排放对照',True)
save(fu.query("province=='河北' and year>=2022 and 品种=='其他煤气'")[keys+['品种','原单位','终端','发电','供热','非能源','燃烧估计','排放估计Mt','原燃料排放Mt']],'河北其他煤气核对')
save(read(next(other.glob('F1_*.csv'))).replace({'短式无光':'八项特征','短式滞后':'追加滞后灯光变化'}),'滞后灯光增量检验')
files=read(au/'源表追核/180项增速复录.csv')
assert len(files)==180 and files.差额.abs().max()<1e-9
save(files[['province','year','固定资产投资增速百分数','年鉴表10_7增速','差额']].rename(columns={'固定资产投资增速百分数':'表10-5全部投资增速百分数','年鉴表10_7增速':'表10-7全部投资增速百分数'}),'固投增速双表核对')
# 逐年资料索引
web=read(out/'年鉴与公报来源索引.csv')
web=web[web.主题.ne('省级排放和能源')].copy()
web.loc[web.主题=='固定资产投资增速','表或列']='10-5 按领域分，取全部投资列'
web.loc[web.主题.eq('CPI'),'表或列']=['5-6 分地区总指数']*3+['5-5 分地区总指数']
records=[]
def link(year,theme,label,address):
    records.append([str(year),theme,label,address])
cn='https://www.stats.gov.cn/sj/ndsj/'
link(2013,'地区生产总值及二产','2014年鉴 3-16 分产业','https://www.stats.gov.cn/sj/ndsj/2014/zk/html/Z0316C.HTM')
link(2013,'货物进出口','2014年鉴 11-9 经营单位所在地 万美元',cn+'2014/zk/html/Z1109C.HTM')
link(2013,'人口','2023年鉴 2-5 万人',cn+'2023/html/C02-05.jpg')
link(2013,'城镇化','2023年鉴 2-6 百分数',cn+'2023/html/C02-06.jpg')
link(2013,'研发','各地区R&D经费投入强度','https://www.stats.gov.cn/sj/tjgb/rdpcgb/qgkjjftrtjgb/202302/t20230206_1902123.html')
link('2013—2015','美元兑人民币','南京统计年鉴2025表1-15，100美元折人民币元','https://tjj.nanjing.gov.cn/material/njnj_2025/zonghe/1-15.html')
link(2014,'可比价指数','2016年鉴 3-9，取2014年指数',cn+'2016/html/0309CH.jpg')
link(2015,'地区生产总值及二产','2016年鉴 3-11，现价和指数',cn+'2016/html/0311CH.jpg')
for yr in range(2016,2023):
    name='CH0309' if yr<=2017 else ('C0309' if yr<=2019 else 'C03-09')
    link(yr,'地区生产总值及二产',f'{yr+1}年鉴 3-9，现价与指数',cn+str(yr+1)+'/html/'+name+'.jpg')
for y,u in files.groupby('year').来源.first().items():
    link(y,'固定资产投资增速复核','10-7 按构成分，取全部投资列',u)
for yrs,slug in [('2013—2014','2015/html/CH0516.jpg'),('2014—2015','2016/html/0516CH.jpg'),('2016—2017','2018/html/CH0516.jpg')]:
    link(yrs,'投资价格指数复核','5-16 分地区固定资产投资价格指数',cn+slug)
for yrs,slug in [('2016','2017/html/CH0505.jpg'),('2017','2018/html/CH0505.jpg'),('2018','2019/html/C0505.jpg'),('2019','2020/html/C0505.jpg')]:
    link(yrs,'CPI回测','5-5 分地区总指数',cn+slug)
for yrs,slug in [('2001—2019','2020/html/C0501.jpg'),('2020—2023','2024/html/C05-01.jpg')]:
    link(yrs,'全国价格指数','5-1 各种价格指数',cn+slug)
link('2013—2023','省级能源','CEADs 中国省级分部门能源清单','https://www.ceads.net.cn/data/carbon-inventory/provincial-level/energy-inventory/')
link('2013—2023','省级排放','CEADs 中国省级分部门碳排放清单','https://www.ceads.net.cn/data/carbon-inventory/provincial-level/')
link('2017—2023','全国名义固定资本形成','WDI 中国 本币当年价 NE.GDI.FTOT.CN','https://data.worldbank.org/indicator/NE.GDI.FTOT.CN?locations=CN')
link('2000—2023','北京资本形成','北京统计年鉴2026表2-10','https://nj.tjj.beijing.gov.cn/nj/main/2026-tjnj/zk/html/C02-10.jpg')
local=read(au/'地方资本/年鉴原页及构成复核.csv')
for (pr,title,url),sec in local.groupby(['province','来源','来源网址']):
    link(f'{sec.year.min()}—{sec.year.max()}',pr+'资本形成',title,url)
for k,topic in [(1,'现价GDP'),(3,'GDP指数')]:
    link('2013—2023','天津修订'+topic,f'天津统计年鉴2025表3-{k}',f'https://stats.tj.gov.cn/nianjian/2025nj/zk/html/03-0{k}.jpg')
idx=pd.concat([web,pd.DataFrame(records,columns=web.columns)],ignore_index=True)
save(idx.sort_values(['主题','数据年']),'年鉴与公报来源索引')
print('索引行数',len(idx),'价格回测',len(retest),'资本递推',len(gfc),'能源交叉表',len(sub))


# 灯光仅做附加信息检验。2014年的差分涉及并非完整自然年的2012年，保留原有标记。
lx=panel(base/'扩展面板含差分标记.csv')[['lntl_1','dlntl_1','差分涉及2012']].copy()
ll=panel(raw/'面板/省级面板_燃烧估计_2013_2023.csv').lntl
diff(ll.groupby(level=0).shift().reindex(lx.index),lx.lntl_1)
test=ll.groupby(level=0).diff().groupby(level=0).shift().dropna()
diff(test,lx.dlntl_1.reindex(test.index))
assert lx.差分涉及2012.sum()==30 and lx.dlntl_1.notna().all()
lx['上年影像年']=lx.index.get_level_values('year')-1
lx['前年影像年']=lx.index.get_level_values('year')-2
lx['前年对数均光']=lx.lntl_1-lx.dlntl_1
save(lx,'灯光附加项输入',True)
save(read(base/'灯光2012检验/数据/EOG标签.csv'),'灯光影像标签')
mf=read(old/'核查/清单来源.csv')
mf=mf[mf.年份.between(2013,2023)].copy()
assert len(mf)==22
mf['文件名']=mf.相对路径.map(lambda p: Path(p).name)
save(mf[['年份','类别','文件名','省份数','SHA256']].sort_values(['年份','类别']),'清单工作簿索引')
print('灯光附加项',len(lx),'清单工作簿',len(mf))


dark=read(au/'交稿复核/EOG校准/暗区逐点复核.csv').query('year==2017')
save(dark[['id','province','组别','year','可配月数','同月相对基准','扣后相对基准']],'暗区背景核对')

