"""复读输出，按原表复核。全国价格代理仅在历史窗口验证。"""
import pandas as pd,numpy as np,openpyxl as xl,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent;root=p.parent;r=root/'重建2013_2023';q=p/'核查';m=p/'面板'
keys=['province','year']
checks=[]
def verify(note,n,ok):
    if not ok:raise AssertionError(note)
    checks.append([note,n,'通过'])
def read(path):return pd.read_csv(path).set_index(keys).sort_index()
def save(a,n):a.to_csv(q/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.15g')
a=read(m/'省级面板_燃烧估计_2013_2023.csv')
verify('30省11年',330,a.index.is_unique and len(a)==330 and list(a.groupby(level=1).size())==[30]*11 and a.index.get_level_values(0).nunique()==30)
for name,years in [('建模_燃烧估计',range(2014,2022)),('验证_燃烧估计',[2022,2023]),('第一阶段_燃烧估计',range(2013,2024)),('第二阶段_含滞后_燃烧估计',range(2014,2024))]:
    sub=read(m/(name+'.csv'));expected=a.loc[a.index.get_level_values(1).isin(years),sub.columns]
    verify(name,len(sub),sub.equals(expected) and not sub.isna().any().any())
fu=pd.read_csv(q/'燃料逐项.csv'); table=pd.read_csv(p/'来源/燃料参数.csv').set_index('ceads_field')
verify('燃料唯一、无缺项',len(fu),len(fu)==5610 and not fu.duplicated(keys+['品种']).any() and fu.groupby(keys).size().eq(17).all())
pieces=fu.set_index(keys+['ceads_field'])
quant=(pieces.终端-np.minimum(pieces.非能源,pieces.终端)+np.maximum(pieces.发电+pieces.供热,0)).unstack()
pj=quant*table.每原单位PJ
verify('能源折标由原量重算',330,np.allclose(pj.sum(axis=1),a.energy_total*.292712,rtol=1e-10))
verify('二氧化碳由热值与含碳量重算',330,np.allclose((pj*table.吨碳每TJ).sum(axis=1),a.Carbon*12000/44,rtol=1e-10))
verify('煤类份额复算',330,np.allclose(pj[table.index[:8]].sum(axis=1)/pj.sum(axis=1),a.es))
verify('滞后逐省滚动',330,np.allclose(a.lntl_1,a.lntl.groupby(level=0).shift(),equal_nan=True))
verify('仅滞后起始年为空',330,a.isna().sum().sum()==30 and a.xs(2013,level=1).lntl_1.isna().all())
t=read(r/'核查/控制变量与资本.csv')
controls=['Population','GDP_constant','ind','open','rd','urb']
verify('六项宏观字段与逐年底表一致',330,a[controls].equals(t[controls]))
verify('二产与开放度在原表四位小数精度内',330,all(np.allclose(a[k],t[col]/t.现价GDP,rtol=0,atol=.000050001) for k,col in [('ind','二产增加值'),('open','进出口亿元')]))
k=read(q/'资本递推.csv')
verify('逐省资本递推',690,np.allclose((k.Capital-.8904*k.Capital.groupby(level=0).shift()-k.不变价投资).dropna(),0,atol=1e-7))
verify('资本与交付值一致',330,np.allclose(a.Capital,k.loc[a.index,'Capital']))
bt=read(q/'资本价格代理回测.csv')
verify('价格代理留出期平均绝对误差低于单用CPI',len(bt),len(bt)==120 and bt.组合绝对误差.mean()<bt.CPI绝对误差.mean())
f=read(m/'省年风险与代理标记.csv')
verify('未决实物量逐行标记',330,f.index.equals(a.index) and f.燃料分项需核查.sum()==14)
trace=root/'数据审计/源表追核'
review=pd.read_csv(trace/'全期燃料追核.csv').set_index(keys+['序号']).sort_index()
actual=fu.set_index(keys+['序号']).sort_index()
verify('22份工作簿逐格追核及转换、总计关系',len(review),
    len(review)==5610 and actual.index.equals(review.index) and
    all(np.allclose(review[k],actual[k],atol=1e-7,rtol=1e-10) for k in ['终端','非能源','发电','供热']) and
    review[['总计平衡差','转换分项差']].abs().max().max()<1e-7)
verify('14省年原始冲突及部门证据',21,review.异常.notna().sum()==21 and f.核对品种数.sum()==21 and
    len(pd.read_csv(trace/'21项部门底稿.csv'))==21*47)
zero=fu[(fu.燃烧估计<=1e-9)&(fu.原燃料排放Mt>1e-9)]
verify('估算零和原清单正值单列',len(zero),len(zero)==15 and zero.reset_index(drop=True).compare(pd.read_csv(q/'估计零且原排放正.csv')).empty and
    f.估计零原排放正项数.sum()==15 and f.实物或零值待解释.sum()==22)
verify('部门零正模式对照仅作标记',330,(f.与公开旧法零正不符部门品种数==review.groupby(level=[0,1]).文献零正不符数.sum()).all())
base=read(trace/'分省历史来源可用性.csv')
verify('修订前2013至2017年固定资本形成额历史复核',len(base),len(base)==150 and np.allclose(k.loc[base.index,'修订前名义投资'],base.公开表额,rtol=0,atol=1e-6))
growth=read(trace/'180项增速复录.csv')
verify('修订前2018至2023年投资增速及名义额复核',len(growth),len(growth)==180 and
    np.allclose(k.修订前名义投资.groupby(level=0).pct_change().loc[growth.index]*100,growth.年鉴表10_7增速,atol=1e-7,rtol=0))
io=read(trace/'60个省年投资对照.csv')
verify('省级投入产出对照单独存放',len(io),len(io)==60 and f.北京原外推相对官方投入产出差_pct.count()==2 and
    f.修订前外推相对投入产出差_pct.count()==60 and np.allclose(f.loc[io.index,'修订前外推相对投入产出差_pct'],100*(k.loc[io.index,'修订前名义投资']/io.投入产出固定资本亿元-1),atol=1e-8))
audit=root/'数据审计/交稿复核/EOG校准'
raw=read(audit/'正式更新前_未校准基准.csv')
lit=['ntl','lntl','lntl_1','HHI']
yrs=a.index.get_level_values('year')
bj=root/'数据审计/北京核查'
assert hashlib.sha256((bj/'修复前基准.csv').read_bytes()).hexdigest()=='1ff2e53d63247b57d6cab95d7b30495b49998e6239aa6b499d32ed91fe2630a9'
before=read(bj/'修复前基准.csv')
verify('北京电力差异及单列LNG范围',11,f.北京终端电差亿千瓦时.count()==11 and f.北京单列LNG未单加万吨.count()==9 and f.北京终端电差亿千瓦时.abs().gt(1).sum()==3)
verify('修订前非灯光字段与未校准版完全相同',330,before.drop(columns=lit).equals(raw.drop(columns=lit)))
reg=root/'数据审计/地方资本'
assert hashlib.sha256((reg/'本轮基准.csv').read_bytes()).hexdigest()=='0c9a404d1a9515b6f4b78d3ee57ab0a392ed0e70111c82ee9e8358ee23343bfb'
assert hashlib.sha256((reg/'地方投资输入.csv').read_bytes()).hexdigest()=='a6ebf038b206ee27cb7fd6785287018a1564c1dea63b70adb620eb28e661dccf'
prior=read(reg/'本轮基准.csv')
obs=read(reg/'地方投资输入.csv')
prev=read(reg/'本轮基准资本.csv')
verify('上轮仅北京资本及各省效率可变',330,prior.drop(columns=['eff','Capital']).equals(before.drop(columns=['eff','Capital'])) and (prior.Capital.ne(before.Capital)==(a.index.get_level_values(0)=='北京')).all())
verify('上轮仅北京名义投资有变化',720,(prev.名义投资.ne(prev.修订前名义投资)==(prev.index.get_level_values(0)=='北京')).all())
verify('本轮仅地方资本及各省效率可变',330,a.drop(columns=['eff','Capital']).equals(prior.drop(columns=['eff','Capital'])) and np.allclose(k.投资价格,prev.投资价格,atol=1e-10,rtol=0) and np.allclose(k.北京修订后存量,prev.Capital))
verify('原页与地方表项及日均推算',len(obs),len(obs)==192 and obs.index.is_unique and np.allclose(k.loc[obs.index,'名义投资'],obs.固定资本形成总额,atol=1e-7,rtol=0) and obs.级别.equals(k.loc[obs.index,'证据类别']) and f.日均推算.sum()==1 and abs(k.loc[('青海',2019),'名义投资']-66583*365/10000)<1e-8)
# 对照冻结 B。独立用对数均值复核 D，不使用主脚本的增长倍数输入。
freeze=root/'数据审计/D正式切换/B基准'
assert hashlib.sha256((freeze/'核查/文件指纹.csv').read_bytes()).hexdigest()=='d02e10d928f5619739a1bb4bd8541c264db9e7ccf6c1bf6c06e69802ed4af48b'
for name,h in pd.read_csv(freeze/'核查/文件指纹.csv').values:
    assert hashlib.sha256((freeze/name).read_bytes()).hexdigest()==h,name
kb=read(freeze/'核查/资本递推.csv')
ab=read(freeze/'面板/省级面板_燃烧估计_2013_2023.csv')
cn=pd.read_csv(freeze/'核查/投资与全国序列对照_不强制缩放.csv',index_col='year').全国GFCF_亿元
mask=k.证据类别.eq('增速外推')
verify('B快照与当年D标记',720,mask.sum()==131 and f.当年D补缺.equals(mask.loc[f.index]) and np.allclose(k.B名义投资,kb.名义投资,rtol=0,atol=1e-7) and np.allclose(k.本轮前存量,kb.Capital,rtol=0,atol=1e-6))
verify('D仅补缺且其余投入产出不动',330,ab.drop(columns=['Capital','eff']).equals(a.drop(columns=['Capital','eff'])) and k.loc[~mask,'名义投资'].equals(kb.loc[~mask,'名义投资']) and k.loc[~mask,'Capital'].equals(kb.loc[~mask,'Capital']) and k.投资价格.equals(kb.投资价格))
verify('等权外推逐项因素',131,k.D增长倍数.notna().equals(mask) and np.allclose(k.loc[mask,'D增长倍数']**2,k.loc[mask,'省固投增长倍数']*k.loc[mask,'全国固定资本形成增长倍数'],rtol=0,atol=1e-12))
for v,t0 in k.groupby(level=0):
    t=t0.droplevel(0)
    for y in range(2000,2024):
        if v=='北京' or (v,y) in obs.index:continue
        if y<2018:
            expected=prev.at[(v,y),'名义投资']
            assert t.at[y,'证据类别']=='历史底表'
        else:
            local_rate=growth.at[(v,y),'年鉴表10_7增速']/100
            factor=np.exp((np.log1p(local_rate)+np.log(cn[y]/cn[y-1]))/2)
            assert abs(factor-t.at[y,'D增长倍数'])<1e-12
            expected=t.at[y-1,'名义投资']*factor
            assert t.at[y,'证据类别']=='增速外推'
        assert abs(t.at[y,'名义投资']-expected)<1e-7
    real=t.名义投资/(t.投资价格/100).cumprod()
    assert np.allclose(real,t.不变价投资,atol=1e-7,rtol=0)
    init=real[2001]/(.1096+np.mean([real.loc[y]/real.loc[y-1]-1 for y in range(2001,2006)]))
    assert abs(init-t.at[2000,'Capital'])<1e-7
    for y in range(2001,2024):
        init=init*.8904+real[y]
        assert abs(init-t.at[y,'Capital'])<1e-6
verify('全省初值平减递推及增速逐年续接',720,f.投资增速外推.sum()==131 and f.投资增速外推.equals(k.loc[f.index,'证据类别'].eq('增速外推')) and f.名义投资证据.equals(k.loc[f.index,'证据类别']) and f.年鉴跨版接续.sum()==8)
bk=k.loc['北京']
tab=pd.read_csv(bj/'北京投资原值.csv',index_col='year')
real=tab.年鉴固定资本亿元/(bk.投资价格/100).cumprod()
verify('北京地方两版与同版投资构成、平减和初值',24,np.allclose(bk.名义投资,tab.年鉴固定资本亿元) and (tab.资本形成总额亿元-tab.存货增加亿元-bk.名义投资).abs().max()<.101 and np.allclose(real,bk.不变价投资,rtol=1e-11) and abs(bk.Capital[2000]-real[2001]/(.1096+real.pct_change().loc[2001:2005].mean()))<1e-7)
verify('北京年鉴与原EPS及两份投入产出交叉检查',9,np.allclose(tab.同版地方参照.tail(7),bk.名义投资.tail(7)) and f.北京年鉴相对官方投入产出差_pct.count()==2 and abs(f.loc[('北京',2023),'北京年鉴相对官方投入产出差_pct'])<.001)
import sys
sys.path.insert(0,str(bj))
from 独立复算 import calc as independent
data=a.reset_index()[['year','province','Population','Capital','energy_total','GDP_constant','Carbon']]
verify('独立线性规划复算VRS共同前沿',330,np.allclose(independent(data,True),a.eff,atol=1e-7,rtol=0))
verify('按原年份保留未受影响的光强和滞后',330,all(a.loc[yrs<(2018 if k=='lntl_1' else 2017),k].equals(raw.loc[yrs<(2018 if k=='lntl_1' else 2017),k]) for k in lit))
z=read(audit/'年度全省候选.csv')
lm=read(q/'灯光断点与滞后.csv')
verify('年图逐像元修正及市级份额与面板一致',330,z.index.equals(a.index) and np.allclose(z.候选均值,a.ntl,rtol=1e-9,atol=1e-10) and np.allclose(z.候选HHI,a.HHI,rtol=1e-9,atol=1e-10))
verify('灯光对数及HHI范围',330,np.allclose(np.log1p(a.ntl),a.lntl,rtol=1e-9,atol=1e-10) and a.HHI.between(0,1).all())
verify('原灯光和正式灯光分列核对',330,lm[lit].equals(a[lit]) and all(np.allclose(lm['未校准_'+k],raw[k],equal_nan=True,atol=1e-10,rtol=1e-9) for k in lit))
verify('2017起扣背景且无额外换版倍率',330,np.allclose(f.背景扣减量,np.where(yrs>=2017,.1775,0),rtol=0,atol=1e-8) and f.换版额外倍率.eq(1).all() and (f.滞后已扣背景==(yrs>=2018)).all())
verify('排放对照表同步灯光',330,read(q/'对照_原清单扣过程_2023待核.csv')[lit].equals(a[lit]))
for yr in ((2022,2023) if p.name=='同口径2013_2023' else ()):
    verify(str(yr)+'单年验证表与正式面板一致',30,read(audit.parent/f'验证_{yr}_燃烧估计.csv').equals(a.loc[yrs==yr]))
for name,period,count in [('省级面板_燃烧估计_2013_2023','2013_2023',330),('建模_燃烧估计','2014_2021',240),('验证_燃烧估计','2022_2023',60)]:
    verify(name+'修订前与原批准版本逐字段一致',count,before.loc[read(m/(name+'.csv')).index].equals(read(audit/'候选面板'/f'仅校准2017起灯光_{period}.csv')))
# 用正式平减序列计算不同来源投资的存量贡献，两个期间互相重叠。
stock=k.xs(2023,level=1).Capital
shares=pd.DataFrame({'资本存量':stock,'2000初值留存占比':k.xs(2000,level=1).Capital*.8904**23/stock})
for start,label in [(2018,'2018起外推投资留存占比'),(2020,'2020起组合价格平减投资留存占比')]:
    contribution=sum(k.xs(y,level=1).不变价投资*.8904**(2023-y) for y in range(start,2024))
    if start==2018:
        contribution=sum(k.xs(y,level=1).不变价投资*k.xs(y,level=1).证据类别.eq('增速外推')*.8904**(2023-y) for y in range(2018,2024))
    shares[label]=contribution/stock
for what in ['年鉴原表','年鉴索引','日均推算']:
    shares['2018起'+what+'留存占比']=sum(k.xs(y,level=1).不变价投资*k.xs(y,level=1).证据类别.eq(what)*.8904**(2023-y) for y in range(2018,2024))/stock
verify('各类投资留存及2017年末余额合计',30,np.allclose(shares.filter(regex='2018起').sum(axis=1)+k.xs(2017,level=1).Capital*.8904**6/stock,1,atol=1e-10,rtol=0))
verify('2023资本来源留存比例范围',30,shares.iloc[:,1:].apply(lambda v:v.between(0,1)).all().all())
save(shares.reset_index(),'2023资本来源留存占比')
save(f[f.燃料分项需核查].join(a[['用途','energy_total','Carbon']]).reset_index(),'14个待核省年')
verify('CEADs每行合计和燃料数',330,np.allclose(read(q/'排放边界桥接.csv').原W4,read(r/'面板/省级面板_2013_2023.csv').Carbon))
# 对比部门内实物量比值。剔除电热供应行和化工原料行，限制正用量。部门顺序由两年表内标签复核。
manifest=pd.read_csv(r/'核查/清单来源.csv')
sheets=dict(pd.read_csv(r/'核查/排放.csv')[['sheet','province']].values)
z=[];labels={}
for y in [2021,2022,2023]:
    e,c=[xl.load_workbook(root/manifest.loc[(manifest.类别==t)&(manifest.年份==y),'相对路径'].iat[0],read_only=True,data_only=True) for t in ['能源','排放']]
    for s in e:
        if s.title=='NOTE':continue
        v,w=list(s.values),list(c[s.title].values)
        for ix in range(3,50):
            if ix in [24,41]:continue
            if ix not in labels:labels[ix]=(v[ix][0],w[ix+1][0])
            assert labels[ix]==(v[ix][0],w[ix+1][0])
            for j in range(1,18):
                if v[ix][j]>1e-6:
                    z.append([sheets[s.title],y,ix+1,v[ix][0],w[ix+1][0],v[0][j].strip(),v[ix][j],w[ix+1][j],w[ix+1][j]/v[ix][j]])
    e.close();c.close()
u=pd.DataFrame(z,columns=['province','year','能源行','能源部门','排放部门','ceads_field','实物量','排放Mt','比值'])
save(u,'部门内实物量排放对照')
al=u.pivot(index=['province','ceads_field','能源行'],columns='year',values='比值').dropna().reset_index()
res=[]
for name,g in al.groupby('ceads_field'):
    info=[name,table.loc[name,'品种'],len(g)]
    for y in [2021,2022,2023]:
        counts=g[y].round(8).value_counts()
        info.extend([counts.index[0],counts.iloc[0],(g[y]==0).sum()])
    res.append(info)
modes=pd.DataFrame(res,columns=['ceads_field','品种','连续正用量部门省组合']+[str(y)+k for y in [2021,2022,2023] for k in ['众数','众数个数','零排放数']])
save(modes,'部门内比值变化')
print(modes[modes.品种.isin(['其他煤气','其他石油制品','汽油','煤油','柴油','天然气'])].to_string(index=False))
verify('逐年逐省部门表顺序一致',len(labels),len(labels)==45)
ev=pd.read_csv(q/'汽煤油同省证据.csv')
verify('无热电投入和非能源用途的同省汽煤油比值变化',len(ev),len(ev)==38 and ev.变化百分比.gt(2).all())
save(pd.DataFrame(checks,columns=['检查','数量','结果']),'核验结果')
paths=[x for x in sorted(p.rglob('*')) if x.is_file() and x.name!='文件指纹.csv' and '__pycache__' not in x.parts]
save(pd.DataFrame([[str(x.relative_to(p)),hashlib.sha256(x.read_bytes()).hexdigest()] for x in paths],columns=['相对路径','SHA256']),'文件指纹')
print(len(checks),'项核验通过')

