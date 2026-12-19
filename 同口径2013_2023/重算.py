"""从 CEADs 原始表和年鉴原值构造同口径化石燃料燃烧估计。只写本目录。"""
from pathlib import Path
import sys,hashlib,json
import pandas as pd,numpy as np,openpyxl as xl
p=Path(__file__).resolve().parent
root=p.parent;old=root/'重建2013_2023';src=p/'来源';log=p/'核查';out=p/'面板'
sys.path.insert(0,str(old))
from 标签复算 import calc
keys=['province','year']
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def save(a,n,d=log):
    a.to_csv(d/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.15g')
def read(n):return pd.read_csv(n).set_index(keys).sort_index()
if not __debug__:raise ValueError('请启用断言')
for path,h in pd.read_csv(old/'核查/文件指纹.csv').values:
    assert sha(old/path)==h,path
for path,size,h in pd.read_csv(root/'数据审计/输入文件指纹.csv').values:
    assert sha(root/'data'/path)==h,path
panel=read(old/'面板/省级面板_2013_2023.csv')
assert panel.index.is_unique and len(panel)==330
# 固定从校准前的底表出发，年图.py 已在原始像元上截零并重新汇总市级份额。
audit=root/'数据审计/交稿复核/EOG校准'
lightpath=audit/'年度全省候选.csv'
assert sha(lightpath)=='13f300d10662fe5dbfb61974767eeec5eb6533ca56cae9897405f5bb29b2e87b','逐像元汇总版本变更，请复核后再采用'
offset=float((audit/'偏移量.txt').read_text())
assert abs(offset-.1775)<1e-8
z=read(lightpath)
assert z.index.equals(panel.index)
years=panel.index.get_level_values('year')
lights={'ntl':'均值','lntl':'lntl','lntl_1':'lntl_1','HHI':'HHI'}
for key,col in lights.items():
    assert np.allclose(panel[key],z['原'+col],rtol=1e-9,atol=1e-10,equal_nan=True)
assert (z.候选均值[years<2017]==z.原均值[years<2017]).all()
assert (z.候选均值[years>=2017]<z.原均值[years>=2017]).all()
factors=pd.read_csv(src/'燃料参数.csv')
manifest=pd.read_csv(old/'核查/清单来源.csv')
sheets=dict(pd.read_csv(old/'核查/排放.csv')[['sheet','province']].values)
fuel=[];proc=[];dept=[]
for y in range(2013,2024):
    def open_book(t):
        path=manifest[(manifest.类别==t)&(manifest.年份==y)].iloc[0]
        f=root/path.相对路径
        assert sha(f)==path.SHA256
        return xl.load_workbook(f,data_only=True,read_only=True)
    eb,cb=open_book('能源'),open_book('排放')
    assert set(eb.sheetnames)==set(cb.sheetnames)
    for s in eb:
        if s.title=='NOTE':continue
        prov=sheets[s.title];assert s.title.endswith(str(y))
        v=list(s.values);w=list(cb[s.title].values)
        for line,desc in [(3,'Total Final Consumption'),(54,'Thermal Power'),(55,'Heating Supply'),(67,'Non-Energy Use')]:
            assert v[line-1][0].strip()==desc
        assert w[0][21].strip()=='Process' and w[0][22].strip()=='Scope_1_Total'
        assert np.isclose(sum(w[3][1:18])+w[3][21],w[3][22],rtol=1e-12)
        proc.append([prov,y,w[3][21],w[3][22]])
        for j,ff in enumerate(factors.itertuples(),1):
            assert v[0][j].strip()==ff.ceads_field and w[0][j].strip().replace('_','')==ff.ceads_field.replace('_','')
            assert v[1][j].strip()==('10^4 ton' if ff.原单位=='万吨' else '10^8 cu.m')
            assert w[1][j].strip()=='Mt CO2'
            assert np.isclose(sum(z[j] for z in v[3:50]),v[2][j],atol=1e-7)
            assert np.isclose(sum(z[j] for z in w[4:51]),w[3][j],atol=1e-7)
            fuel.append([prov,y,s.title,xl.utils.get_column_letter(j+1),j,ff.ceads_field,v[2][j],v[53][j],v[54][j],v[66][j],w[3][j]])
            for i,row in enumerate(v[3:50],4):
                if row[j]<0:dept.append([prov,y,s.title,xl.utils.get_column_letter(j+1)+str(i),ff.品种,row[0],row[j]])
    eb.close();cb.close()
save(pd.DataFrame(dept,columns=keys+['sheet','位置','品种','部门','原值']),'部门负值保留')
a=pd.DataFrame(fuel,columns=keys+'sheet 列 序号 ceads_field 终端 发电 供热 非能源 原燃料排放Mt'.split()).merge(factors,validate='m:1').sort_values(['序号']+keys)
assert len(a)==5610 and not a.isna().any().any() and not a.duplicated(keys+['序号']).any()
assert (a[['终端','非能源']]>=0).all().all()
a['原始终端燃烧']=a.终端-a.非能源
a['净发电供热']=a.发电+a.供热
# 终端非能源用途最多扣至本品种终端量，发电与供热合计负数不作负燃烧。原分量保留。
a['待核类型']=np.select([a.原始终端燃烧< -1e-8,a.净发电供热< -1e-8,(a.发电<0)|(a.供热<0)],['非能源超终端','发电供热净负','发电供热有负分量'],default='')
a['燃烧估计']=a.原始终端燃烧.clip(lower=0)+a.净发电供热.clip(lower=0)
a['合并后截零']= (a.原始终端燃烧+a.净发电供热).clip(lower=0)
a['分项非负上情景']=a.原始终端燃烧.clip(lower=0)+a.发电.clip(lower=0)+a.供热.clip(lower=0)
a['PJ']=a.燃烧估计*a.每原单位PJ
a['折标万吨']=a.PJ/.292712
a['煤及煤制气万吨']=a.折标万吨.where(a.序号<=8,0)
a['固定因子Mt每原单位']=a.每原单位PJ*a.吨碳每TJ*(44/12)/1000
a['排放估计Mt']=a.燃烧估计*a.固定因子Mt每原单位
a['合并后截零Mt']=a.合并后截零*a.固定因子Mt每原单位
a['分项非负上情景Mt']=a.分项非负上情景*a.固定因子Mt每原单位
a['原表隐含比值']=a.原燃料排放Mt/a.燃烧估计.where(a.燃烧估计>1e-8)
a['正终端被全部扣减']=(a.终端>1e-9)&(a.非能源>=a.终端-1e-9)
a['估计零且原排放正']=(a.燃烧估计<=1e-9)&(a.原燃料排放Mt>1e-9)
a['估计零原因']=np.select([a.燃烧估计>1e-9,a.正终端被全部扣减,a.非能源>1e-9],
    ['有燃烧估计','终端被全扣且无正净热电','无终端但记有非能源量'],default='无终端且无正净热电')
save(a.loc[a.估计零且原排放正],'估计零且原排放正')
save(a,'燃料逐项')
save(a[a.待核类型!=''],'实物量待核')
assert not (a.燃烧估计<0).any()
clean=a[(a.发电==0)&(a.供热==0)&(a.非能源==0)&(a.终端>0)&a.品种.isin(['汽油','煤油'])].copy()
clean['吨CO2每吨']=100*clean.原表隐含比值
pairs=clean.pivot(index=['品种','province'],columns='year',values='吨CO2每吨').dropna(subset=[2022,2023])
pairs['变化百分比']=(pairs[2023]/pairs[2022]-1)*100
save(pairs.reset_index(),'汽煤油同省证据')
print(pairs.groupby(level=0)[[2022,2023,'变化百分比']].agg(['count','min','max']))
annual=a.groupby(['year','品种'])[['终端','发电','供热','非能源','燃烧估计','原燃料排放Mt','排放估计Mt']].sum()
annual['原表合计隐含比值']=annual.原燃料排放Mt/annual.燃烧估计
save(annual.reset_index(),'按年按燃料对照')
agg=a.groupby(keys)[['PJ','折标万吨','煤及煤制气万吨','排放估计Mt','原燃料排放Mt','合并后截零Mt','分项非负上情景Mt']].sum()
pc=pd.DataFrame(proc,columns=keys+['原工业过程Mt','原W4']).set_index(keys).sort_index()
pc['工业过程近似重复']=(pc.原工业过程Mt.groupby(level=0).diff().abs()<1e-6)
agg=agg.join(pc)
assert agg.index.equals(panel.index) and np.allclose(agg.原W4,panel.Carbon) and np.allclose(agg.原燃料排放Mt+agg.原工业过程Mt,agg.原W4)
agg['待核燃料']=a[a.待核类型!=''].groupby(keys).品种.agg('、'.join)
agg['待核燃料']=agg.待核燃料.fillna('')
agg['es']=agg.煤及煤制气万吨/agg.折标万吨
save(agg.reset_index(),'排放边界桥接')
print(agg.groupby(level=1)[['折标万吨','排放估计Mt','原燃料排放Mt','原工业过程Mt']].sum().round(2))
print(a.待核类型.value_counts(),abs(agg.合并后截零Mt-agg.排放估计Mt).max(),abs(agg.分项非负上情景Mt-agg.排放估计Mt).max())


# 资本存量，唯一折旧率10.96%。仅以旧资料拟合投资价格代理，并在完整的投资价格数据期检验。
national=pd.read_csv(src/'全国价格.csv',index_col='year')
def weight(end):
    hist=national.loc[2001:end]
    assert hist.notna().all().all()
    gap=hist.PPI-hist.CPI
    return np.clip(gap.dot(hist.投资价格-hist.CPI)/gap.dot(gap),0,1)
cpi=pd.read_csv(src/'省级CPI回测.csv',index_col=0);cpi.columns=cpi.columns.astype(int)
prices=pd.read_csv(src/'2013至2017省级投资价格.csv',index_col=0);prices.columns=prices.columns.astype(int)
fix=read(root/'数据审计/投资代理年鉴摘录.csv')
prices=prices.join(fix.价格指数.unstack().loc[:,2018:2019])
k0=read(old/'核查/资本重算.csv')
assert np.allclose(prices,k0.价格指数.unstack().loc[prices.index,2013:2019])
test=prices.loc[:,2016:2019]
w=weight(2015)
blend=cpi*(1-w)+w*national.PPI.loc[2016:2019]
bt=pd.concat([s.stack().rename(name) for s,name in [(test,'投资价格'),(cpi,'单用CPI'),(blend,'组合价格')]],axis=1).rename_axis(keys)
bt['CPI绝对误差']=abs(bt.单用CPI-bt.投资价格);bt['组合绝对误差']=abs(bt.组合价格-bt.投资价格)
assert len(bt)==120 and bt.notna().all().all() and bt.组合绝对误差.mean()<bt.CPI绝对误差.mean()
save(bt.reset_index(),'资本价格代理回测')
print('回测权重',w,'误差',bt.iloc[:,3:].mean().values,'逐年',bt.iloc[:,3:].groupby(level=1).mean().round(3))
w=weight(2019)
print('采用的PPI权重',w)
cap=k0[['价格指数','名义投资']].copy().rename(columns={'价格指数':'前版价格'})
cf=cap.名义投资.unstack()
for y in range(2018,2024):
    cf[y]=cf[y-1]*(1+fix.固定资产投资增速百分数.unstack()[y]/100)
assert np.allclose(cf.stack(),cap.名义投资,rtol=1e-10)
# 旧额仍按旧年鉴和增速逐行验证，北京全序列改用同版地方年鉴。
bj=root/'数据审计/北京核查'
assert sha(bj/'北京投资原值.csv')=='eb2f7b5f01ecdcd7c9d45fe7219fe8ef3318f3df3434b7204f6e7cdee0e26741'
assert sha(bj/'年鉴/2026_C02-10.jpg')=='71c5cdceedab35aa720cee7122cfcbd011a3f7db1cb773fd118a81b8457e1422'
assert sha(bj/'年鉴/2025_C0210.jpg')=='2c095311cac704342b03f0897a2bafdb0ae705c45bf0d40ec3a1e33d38a3c742'
correct=pd.read_csv(bj/'北京投资原值.csv',index_col='year').年鉴固定资本亿元
assert correct.index.equals(cf.columns) and correct.gt(0).all()
cap['修订前名义投资']=cap.名义投资
cf.loc['北京']=correct
cap.loc[('北京',slice(None)),'名义投资']=correct.to_numpy()
# 地方原表优先，尾年缺项按D方案接续两项增长倍数的几何平均，不回写未来信息。
reg=root/'数据审计/地方资本'
assert sha(reg/'地方投资输入.csv')=='a6ebf038b206ee27cb7fd6785287018a1564c1dea63b70adb620eb28e661dccf'
obs=read(reg/'地方投资输入.csv')
assert len(obs)==192 and obs.index.is_unique and obs.index.isin(cap.index).all()
cap['证据类别']=np.where(cap.index.get_level_values(1)>=2018,'增速外推','历史底表')
cap.loc[('北京',slice(None)),'证据类别']='年鉴原表'
cap.loc[obs.index,'证据类别']=obs.级别
for (v,y),amt in obs.固定资本形成总额.items():cf.loc[v,y]=amt
# 全国名义固定资本形成总额。锁定数据版本，不按省份合计反推全国增速。
assert sha(src/'NE.GDI.FTOT.CN.json')=='eebce44e2323d1e3063c333f755aa210908e0246b8cde58b79e1213e0e72a4d0'
wb=json.loads((src/'NE.GDI.FTOT.CN.json').read_text(encoding='utf-8-sig'))
target=pd.Series({int(z['date']):z['value']/1e8 for z in wb[1] if z['value']})
assert target.loc[list(range(2017,2024))].gt(0).all()
cf_b=cf.copy()
for y in range(2018,2024):
    m=cap.证据类别.xs(y,level=1).eq('增速外推')
    local_factor=1+fix.固定资产投资增速百分数.unstack().loc[m,y]/100
    country_factor=target.loc[y]/target.loc[y-1]
    assert local_factor.gt(0).all()
    blend_factor=np.sqrt(local_factor*country_factor)
    cf_b.loc[m,y]=cf_b.loc[m,y-1]*local_factor
    cf.loc[m,y]=cf.loc[m,y-1]*blend_factor
    for field,value in [('省固投增长倍数',local_factor),('全国固定资本形成增长倍数',country_factor),('D增长倍数',blend_factor)]:
        cap.loc[pd.MultiIndex.from_product([m.index[m],[y]]),field]=np.asarray(value) if field!='全国固定资本形成增长倍数' else value
cap['B名义投资']=cf_b.stack()
cap['名义投资']=cf.stack()
assert np.allclose(cap.loc[obs.index,'名义投资'],obs.固定资本形成总额)
assert cap.证据类别.eq('增速外推').sum()==131
px=cap.前版价格.unstack()
for y in range(2020,2024):
    px[y]=(1-w)*fix.价格指数.unstack()[y]+w*national.loc[y,'PPI']
real=cf/(px/100).cumprod(axis=1)
stock=real.copy()
delta=.1096
stock[2000]=real[2001]/(delta+real.T.pct_change().loc[2001:2005].mean())
for y in range(2001,2024):stock[y]=(1-delta)*stock[y-1]+real[y]
cap['投资价格']=px.stack();cap['不变价投资']=real.stack();cap['Capital']=stock.stack()
cap['前版存量']=k0.Capital
cap['存量变动_pct']=(cap.Capital/cap.前版存量-1)*100
cap['投资来源']=np.where(cap.index.get_level_values(1)>=2018,'D：本省固投与全国固定资本形成增长倍数各50%几何平均','D128历史名义投资')
cap['价格来源']=np.where(cap.index.get_level_values(1)>=2020,'省CPI与全国PPI组合','历史投资价格指数，2000归一')
cap.loc[('北京',slice(None)),'投资来源']='北京统计年鉴2026表2-10，2025版交叉核对'
cap.loc[obs.index,'投资来源']=obs.来源
cap['北京修订后存量']=read(reg/'本轮基准资本.csv').Capital
b_real=cf_b/(px/100).cumprod(axis=1)
b_stock=stock.copy()
for y in range(2018,2024):b_stock[y]=(1-delta)*b_stock[y-1]+b_real[y]
cap['本轮前存量']=b_stock.stack()
cap['本轮存量变动_pct']=100*(cap.Capital/cap.本轮前存量-1)
cap['跨版接续']=False
for v in ['上海','广东','江西','浙江','安徽','宁夏','四川','青海']:
    cap.loc[(v,obs.loc[v].index.min()),'跨版接续']=True
assert cap.loc[~cap.证据类别.eq('增速外推'),'本轮存量变动_pct'].abs().max()<1e-7
save(cap.reset_index(),'资本递推')
diag=pd.DataFrame({'省合计_亿元':cf.sum(),'全国GFCF_亿元':target.loc[cf.columns]})
diag['比值']=diag.省合计_亿元/diag.全国GFCF_亿元
save(diag.rename_axis('year').reset_index(),'投资与全国序列对照_不强制缩放')
print('2023资本变化',cap.xs(2023,level=1).存量变动_pct.describe().round(4))
# 只采用背景偏移校准，不应用 2022 年倍率。分年、分省取数，不重复扣减。
new=panel.copy()
for key,col in lights.items():
    active=years>=(2018 if key=='lntl_1' else 2017)
    new.loc[active,key]=z.loc[active,'候选'+col]
new['Capital']=cap.Capital
new['energy_total']=agg.折标万吨
new['es']=agg.es
new['Carbon']=agg.排放估计Mt
def score(df):
    return calc(df.reset_index(),df.index.get_level_values(1).isin(range(2014,2022))).set_index(keys).eff
new['eff']=score(new)
assert np.isfinite(new.eff).all() and new.eff.min()>0
tr=new.loc[new.用途=='建模']
assert np.allclose(score(tr),tr.eff,atol=1e-7,rtol=0)
risk=pd.read_csv(root/'数据审计/估算复查/逐省年风险标记.csv').rename(columns={'省':'province','年':'year'}).set_index(keys).sort_index()
assert risk.index.equals(panel.index)
flag=agg[['待核燃料','工业过程近似重复']].join(risk[['浙江负值','异常燃料','灯光处理']])
flag['原清单跨年待核']=flag.index.get_level_values('year')==2023
flag['折旧率']=delta
flag['PPI权重']=np.where(flag.index.get_level_values('year')>=2020,w,0)
flag['投资增速外推']=cap.证据类别.eq('增速外推')
flag['当年D补缺']=flag.投资增速外推
flag['名义投资证据']=cap.证据类别
flag['年鉴跨版接续']=cap.跨版接续
flag['日均推算']=cap.证据类别.eq('日均推算')
flag['名义投资来源']=cap.投资来源
flag['北京年鉴修订']=flag.index.get_level_values(0)=='北京'
flag['燃料分项需核查']=(flag.待核燃料!='')|flag.浙江负值
flag['灯光处理']=np.select([years==2013,years<2017,years<2022,years==2022],
    ['无完整自然年滞后','原年图','逐像元扣背景','逐像元扣背景，换版未额外调整'],default='逐像元扣背景，滞后为换版年')
flag['背景扣减量']=np.where(years>=2017,offset,0.)
flag['滞后已扣背景']=years>=2018
flag['换版额外倍率']=1.
flag['年份说明']=np.select([flag.index.get_level_values(1)==2013,flag.index.get_level_values(1)==2023],['只用作灯光滞后基期','固定参数估计验证，CEADs对照值待核'],default='固定参数估计')
# 新增交叉核对字段只用于审计，不能用作预测输入。缺少外部对照的年份留空。
trace=root/'数据审计/源表追核'
extra=read(trace/'追加风险标记.csv')
assert extra.index.equals(flag.index)
assert (extra.核对品种数.gt(0)==flag.燃料分项需核查).all()
assert a.groupby(keys).估计零且原排放正.sum().eq(extra.估计零原排放正项数).all()
flag=flag.join(extra,validate='1:1')
flag['实物或零值待解释']=flag.燃料分项需核查 | flag.估计零原排放正项数.gt(0)
flag['北京外推相对官方投入产出差_pct']=read(trace/'北京官方投入产出核对.csv').外推相对官方投入产出差_pct
flag=flag.rename(columns={'北京外推相对官方投入产出差_pct':'北京原外推相对官方投入产出差_pct','现外推相对投入产出差_pct':'修订前外推相对投入产出差_pct','情景相对正式存量差_pct':'情景相对修订前存量差_pct'})
flag['北京年鉴相对官方投入产出差_pct']=100*(cap.名义投资/read(trace/'北京官方投入产出核对.csv').官方投入产出固定资本亿元-1)
assert sha(bj/'北京能源对照.csv')=='8b6a67ea27c4dc31d2222707b024948946ed4e6b86d156d9970177054a4c061f'
local=pd.read_csv(bj/'北京能源对照.csv',index_col='year')
assert np.allclose(local[['折标万吨','估计Mt']],new.loc['北京',['energy_total','Carbon']])
flag['北京终端电差亿千瓦时']=pd.Series(local.终端电差.values,index=pd.MultiIndex.from_product([['北京'],local.index],names=keys))
flag['北京单列LNG未单加万吨']=pd.Series((local.LNG终端+local.LNG热电).values,index=pd.MultiIndex.from_product([['北京'],local.index],names=keys))
save(flag.reset_index(),'省年风险与代理标记',out)
light=read(old/'核查/灯光新旧与敏感性.csv')
assert np.allclose(light.ntl,panel.ntl)
lm=light[['ntl','lntl','lntl_1','HHI','逐像元扣背景敏感性']].copy()
for key in lights:
    lm['未校准_'+key]=lm[key]
    lm[key]=new[key]
lm['背景扣减量']=flag.背景扣减量
lm['换版额外倍率']=flag.换版额外倍率
lm['原同比_pct']=lm.未校准_ntl.groupby(level=0).pct_change()*100
lm['正式同比_pct']=lm.ntl.groupby(level=0).pct_change()*100
lm['光源版本']=np.where(lm.index.get_level_values(1)<=2021,'V2.1','V2.2')
lm['敏感性对数']=np.log1p(lm.逐像元扣背景敏感性)
lm['敏感性对数滞后']=lm.敏感性对数.groupby(level=0).shift()
for yr,name in [(2017,'校准后'),(2022,'换版后')]:
    lm[name]=(lm.index.get_level_values(1)>=yr).astype(int)
    lm[name+'滞后']=lm[name].groupby(level=0).shift()
save(lm.reset_index(),'灯光断点与滞后')
changed=['energy_total','es','Carbon','Capital','eff',*lights]
save(pd.concat([panel[changed].add_prefix('前版_'),new[changed].add_prefix('同口径_')],axis=1).reset_index(),'与前版逐行对照')
assert new.isna().sum().sum()==30 and new.xs(2013,level=1).lntl_1.isna().all()
assert new.es.between(0,1).all() and np.allclose(new.lntl_1,new.lntl.groupby(level=0).shift(),equal_nan=True)
assert np.isfinite(new.drop(columns=['用途','lntl_1'])).all().all()
assert new.drop(columns=changed).equals(panel.drop(columns=changed))
save(new.reset_index(),'省级面板_燃烧估计_2013_2023',out)
for role,n in [('建模',240),('验证',60)]:
    sub=new[new.用途==role]
    assert len(sub)==n and sub.notna().all().all()
    save(sub.reset_index(),role+'_燃烧估计',out)
save(new.reset_index()[['year','province','Population','Capital','energy_total','GDP_constant','Carbon']].sort_values(['year','province']),'第一阶段_燃烧估计',out)
save(new[new.用途!='滞后基期'][['ind','urb','rd','open','es','eff','lntl','lntl_1']].reset_index(),'第二阶段_含滞后_燃烧估计',out)
print('合计',len(new),'实物量异常省年',flag.燃料分项需核查.sum(),'含零值对照待解释省年',flag.实物或零值待解释.sum(),new.groupby('用途').size().to_dict())


# 对照仅更换碳排放，便于区分“扣除过程”和“重定参数”两种改动。
official=new.copy()
official['Carbon']=agg.原燃料排放Mt
official['eff']=score(official)
official['原排放口径']=np.where(official.index.get_level_values(1)==2023,'2023待核，不纳入正式验证','CEADs原17项合计，不含过程')
assert np.isfinite(official.eff).all()
save(official.reset_index(),'对照_原清单扣过程_2023待核',log)
diff=pd.DataFrame({'原口径燃烧排放':official.Carbon,'统一估计燃烧排放':new.Carbon,'原口径eff':official.eff,'统一估计eff':new.eff})
diff['eff绝对差']=(diff.原口径eff-diff.统一估计eff).abs()
save(diff.reset_index(),'仅更换排放口径的影响')
sumy=diff.groupby(level=1).agg({'原口径燃烧排放':'sum','统一估计燃烧排放':'sum','eff绝对差':'median'}).rename(columns={'eff绝对差':'eff绝对差中位数'})
sumy['估计相对原口径百分差']=(sumy.统一估计燃烧排放/sumy.原口径燃烧排放-1)*100
save(sumy.reset_index(),'年度排放对照')
# 与正式验证表同步生成两个分年文件，按原字符串拆分。
from runpy import run_path
if p.name=='同口径2013_2023':run_path(str(audit.parent/'验证分年与待核影响.py'),run_name='__main__')

