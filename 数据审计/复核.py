"""本地只读审计。先用 PowerShell 7 执行 提取年鉴.ps1，旧版 xls 由 Excel 只读打开。"""
from pathlib import Path
import pandas as pd,numpy as np,openpyxl as xl
import json,tempfile,re,hashlib
out=Path(__file__).resolve().parent
d=out.parent/'data'
def one(p):
    a=list(d.rglob(p))
    assert len(a)==1,a
    return a[0]
def save(x,name): x.to_csv(out/(name+'.csv'),encoding='utf-8-sig')
keys=['province','year']
def panel(p):
    x=pd.read_csv(one(p)).set_index(keys).sort_index()
    assert x.index.is_unique
    return x
a=panel('第一阶段_基础.csv')
b=panel('第二阶段_基础.csv')
idx=a.index
assert idx.equals(b.index) and len(idx)==240
assert idx.equals(pd.MultiIndex.from_product([idx.levels[0],range(2015,2023)],names=keys))
assert np.isfinite(a.join(b).to_numpy()).all()
res=a.join(b)
tests=[]
def ck(tag,x,y,tol=1e-8):
    z=(x-y).abs()
    tests.append([tag,len(z),int(z.isna().sum()),int((z<=tol).sum()),float(z.max()),tol])
    if (z>tol).any(): print(tag,(z>tol).sum(),z.nlargest(2).to_dict())
def wide(mat):
    mat.index.name='province'
    mat.columns=[int(str(c)[:4]) for c in mat.columns]
    mat.columns.name='year'
    return mat.stack().sort_index()
for p in ['第一阶段_未合并energy.csv','第二阶段_未合并eff.csv','第二阶段_未合并eff和es.csv','省级能源energy和es.csv','碳排放效率结果*.csv','第二阶段_ntl对照.csv','第二阶段_滞后一期.csv','第二阶段_滞后一期.csv.backup']:
    t=panel(p)
    assert idx.equals(t.index)
    for c in t.columns.intersection(res.columns):
        if 'ntl' not in c or '未合并' in p:ck(p+' '+c,t[c],res[c],.000006 if c=='energy_total' else 1e-8)
cap=one('各省资本存量数据*年*.xlsx')
k=pd.read_excel(cap,header=None)
def block(i):
    r=k.iloc[i-1:i+29,:25].set_index(0).astype(float)
    r.columns=range(2000,2024)
    return r
I,P=block(3),block(37)
P[2000]=100
defl=(P/100).cumprod(axis=1)
real=I/defl
g=real.T.pct_change().loc[2001:2005].mean()
K=real.copy()
K[2000]=real[2001]/(.1096+g)
for y in range(2001,2024): K[y]=K[y-1]*.8904+real[y]
for name,X,Y in [('平减指数',defl,block(71)),('实际投资',real,block(104)),('存量递推',K,block(204)),('存量结果',K,pd.read_excel(cap,sheet_name=1,index_col=0).dropna(how='all'))]:
    ck(name,wide(X),wide(Y),1e-6)
ck('初值',K[2000],block(171)[2000])
res['资本复算']=wide(K)
ck('资本入表',a.Capital,res['资本复算'],.00006)
print('投资增速偏离千分位',((I.T.pct_change().loc[2018:]*1000).round(7)%1!=0).sum(axis=1))
save(wide(K).rename('资本复算').to_frame().join(wide(real).rename('实际投资')).join(wide(defl).rename('平减指数')),'资本递推底表')
# 原始年鉴三次产业表，2015、2018 的续表位于同一工作表右侧
gd=Path(tempfile.gettempdir())/'stats27gdp'
def read(y,num):
    path=next(gd.glob(str(y)+('年各省GDP分产业' if y==2015 else '年各省GDP')+'*xls'+str(num)+'.txt'))
    return [r.split('\t') for r in path.read_text(encoding='utf-8-sig').splitlines()]
def pair(rows,j):
    dd={}
    for r in rows:
        p=''.join(r[j].split())
        if p in idx.levels[0] or p=='西藏':dd.setdefault(p,r[j:])
    assert len(dd)==31,dd.keys()
    return dd
vals=[]
for y in range(2015,2023):
    main=pair(read(y,1),0)
    rate=pair(read(y,1 if y in (2015,2018) else 2),{2015:21,2018:9}.get(y,0))
    for p,r in main.items():
        vals.append([p,y,float(r[2]),float(r[4]),float(rate[p][3]),float(rate[p][5])])
v=pd.DataFrame(vals,columns=keys+['现价GDP','二产增加值','公布占比','GDP指数']).set_index(keys).sort_index()
save(v,'本地GDP年鉴提取')
v['复算GDP']=v['GDP指数']/100
v.loc[(slice(None),2015),'复算GDP']=v.xs(2015,level=1)['现价GDP'].values
v['复算GDP']=v['复算GDP'].groupby(level=0).cumprod()
v['ind复算']=v['二产增加值']/v['现价GDP']
v['中间GDP']=panel('地区生产总值不变价*.csv').GDP_constant
v['指数整理表']=wide(pd.read_excel(one('GDP不变*.xlsx'),index_col=0))
v['二产整理表']=wide(pd.read_excel(one('GDP不变*.xlsx'),index_col=0,sheet_name=1))
base=v.GDP指数.copy()
base.loc[(slice(None),2015)]=v.xs(2015,level=1)['现价GDP'].values
ck('指数与基年',base,v['指数整理表'])
original=pair([r.split('\t') for r in next(gd.glob('2015年各省GDP原始数据.xls1.txt')).read_text(encoding='utf-8-sig').splitlines()],0)
ck('基年两表交叉核验',pd.Series({p:float(r[6]) for p,r in original.items()}),v.xs(2015,level=1).现价GDP)
ck('公布占比',v['公布占比'],v['二产整理表'])
ck('GDP中间',v['复算GDP'],v['中间GDP'],.00006)
ck('GDP最终',v.loc[idx,'复算GDP'],a.GDP_constant,.00006)
ck('ind入表',v.loc[idx,'ind复算'],b.ind,.00005001)
res=res.join(v)
print('GDP偏差',(res.GDP_constant/res['复算GDP']-1).abs().describe())


print(res.loc[(res.ind-res.ind复算).abs()>.00005001,['ind','ind复算']])
cap_out=pd.read_excel(cap,sheet_name=1,index_col=0).dropna(how='all')
z=pd.DataFrame({'表中2023':cap_out[2023],'实际投资2023':real[2023],'2022存量':K[2022],'公式递推2023':K[2023]})
print(z.head(),(z.iloc[:,0]-z.iloc[:,1]).abs().max(),block(204).isna().sum().sum())
invsrc=pd.read_csv(out/'投资代理年鉴摘录.csv').set_index(keys).sort_index()
invsrc['表内隐含增速']=wide(I.T.pct_change().T*100)
invsrc['表内价格指数']=wide(P)
ck('2018至2023投资增速',invsrc.表内隐含增速,invsrc.固定资产投资增速百分数)
ck('2018至2023价格',invsrc.表内价格指数,invsrc.价格指数)
P2=P.copy()
P2.update(invsrc.价格指数.unstack())
I2=I/(P2/100).cumprod(axis=1)
K2=K.copy()
for yr in range(2018,2024):
    K2[yr]=K2[yr-1]*.8904+I2[yr]
z['按年鉴价格递推2023']=K2[2023]
res['按年鉴价格递推']=wide(K2)
save(z,'资本2023核对')
save(invsrc,'投资代理复核')
rd=json.loads((out/'研发公报摘录.json').read_text(encoding='utf-8-sig'))
res['rd公报']=[rd[str(y)]['pct'][p]/100 for p,y in idx]
ck('公报rd',b.rd,res.rd公报)
print(res.loc[(res.rd-res.rd公报).abs()>.000001,['rd','rd公报']].head(10))
# 折算系数与终端消费
n=one('各省能源结构*.xlsx')
e=pd.read_excel(n,header=None)
coef=e.iloc[2,2:22].to_numpy(float)
coef[-1]=1
e=e.iloc[3:].copy()
e.columns=keys+list(e.iloc[:,2:22].columns)+['W','X','Y']
e=e.set_index(keys).sort_index().astype(float)
qa=e.loc[:,2:21]
print('能源原表空值/负值',(qa.isna().sum().sum()),(qa<0).sum().sum(),qa[qa.min(axis=1)<0].index.tolist()[:10])
q=qa.fillna(0).mul(coef)
c=q.iloc[:,:7].sum(axis=1)
t=q.sum(axis=1)
for name,u,h in [('煤',c,e.W),('终端',t,e.X),('比例',c/t,e.Y),('长面板',c/t,pd.read_excel(n,sheet_name=1).set_index(['地区','年份']).iloc[:,-1].rename_axis(keys))]:
    ck('能源'+name,u,h)
ck('终端入表',t.loc[idx],a.energy_total,.000006)
ck('比例入表',(c/t).loc[idx],b.es)
res['终端复算']=t
res['es复算']=c/t
pr='上海 云南 内蒙古 北京 吉林 四川 天津 宁夏 安徽 山东 山西 广东 广西 新疆 江苏 江西 河北 河南 浙江 海南 湖北 湖南 甘肃 福建 贵州 辽宁 重庆 陕西 青海 黑龙江'.split()
en='Shanghai Yunnan InnerMongolia Beijing Jilin Sichuan Tianjin Ningxia Anhui Shandong Shanxi Guangdong Guangxi Xinjiang Jiangsu Jiangxi Hebei Henan Zhejiang Hainan Hubei Hunan Gansu Fujian Guizhou Liaoning Chongqing Shaanxi Qinghai Heilongjiang'.split()
mapping=dict(zip(en,pr))
fac=pd.read_csv(one('省级能源折*.csv'))
cee=[];car=[]
for pattern,first,start in [('省级能源清单_*.xlsx',2,2014),('*年30个省份排放清单.xlsx',3,2015)]:
    for file in sorted(d.rglob(pattern)):
        y=int(re.search(r'20\d\d',file.name)[0])
        if not start<=y<=2022:continue
        book=xl.load_workbook(file,read_only=True,data_only=True)
        for s in book.worksheets:
            if s.title=='NOTE':continue
            p=mapping[s.title[:-4]]
            assert int(s.title[-4:])==y
            rows=list(s.values)
            h=[str(col).strip() for col in rows[0]]
            vals=np.array([r[1:] for r in rows[first:first+48]],float)
            r=vals[0]
            if first==3:
                assert h[1]=='Raw_Coal' and h[22]=='Scope_1_Total' and rows[3][0].strip()=='TotalEmissions'
                car.append([p,y,s.title,r[0],r[21],r[:17].sum()+r[20],vals[1:,21].sum(),r[:8].sum(),np.isnan(r).sum()])
            else:
                assert h[1:]==fac.ceads_field.tolist() and rows[2][0].strip()=='Total Final Consumption'
                cee.append([p,y,*r,np.nanmax(abs(r-np.nansum(vals[1:],axis=0)))])
        book.close()
carbon=pd.DataFrame(car,columns=keys+['sheet','B4原煤','W4直接排放','分燃料加过程','部门加总','前八项','空值数']).set_index(keys).sort_index()
assert carbon.index.equals(idx)
res=res.join(carbon)
proxy=panel('排放比例*.csv')
for label,s0,s1 in [('Carbon对原煤',a.Carbon,carbon.B4原煤),('Carbon对总排放',a.Carbon,carbon.W4直接排放),('部门合计',carbon.W4直接排放,carbon.部门加总),('分燃料合计',carbon.W4直接排放,carbon.分燃料加过程),('代理表总排放',proxy.total_emissions_mt_co2,carbon.W4直接排放),('代理表煤',proxy.coal_related_emissions_mt_co2,carbon.前八项)]:
    ck(label,s0,s1,.000001)
print('碳',carbon['空值数'].sum(),a.Carbon.sum()/carbon.W4直接排放.sum(),(a.Carbon/carbon.W4直接排放).describe())
ce=pd.DataFrame(cee,columns=keys+list(qa.columns)+['部门差']).set_index(keys).sort_index()
print('能源清单',ce.shape,ce.isna().sum().sum(),(ce<0).sum().sum(),ce.部门差.describe())
alt=panel('省级能源energy与*.csv')
etc=ce.loc[:,2:21]
q2=etc.fillna(0).mul(fac.factor_to_tce.to_numpy())
ck('备用总量',alt.energy_total,q2.loc[idx].sum(axis=1),.000001)
ck('备用比例',alt.es,(q2.iloc[:,:8].sum(axis=1)/q2.sum(axis=1)).loc[idx],.000001)
e0=etc.loc[idx]
q3=e0.mul(coef)
res['清单按原系数']=q3.sum(axis=1,min_count=20)
res['清单按原系数es']=q3.iloc[:,:7].sum(axis=1,min_count=7)/res.清单按原系数
diff=(qa.loc[idx]-e0).abs()
res['能源差异项数']=(diff>.005001).sum(axis=1)
res['能源缺项数']=diff.isna().sum(axis=1)
print('能源差异',res.能源差异项数.value_counts(),(diff>.005001).sum().tolist(),(res.清单按原系数/res.energy_total-1).abs().describe())
delta=pd.concat([qa.loc[ce.index].stack(),etc.stack()],axis=1,keys=['整理值','清单值'])
delta.index.names=keys+['原表列号从0起']
delta['品种']=[fac.chinese_name.iloc[j-2] for _,_,j in delta.index]
delta['差值']=delta.整理值-delta.清单值
save(delta[delta.差值.isna()|(delta.差值.abs()>.005001)],'终端实物量差异')

# 灯光按行政代码对齐。2013 有像元数，后续仅保留均值
mapping.update({'Nei Mongol':'内蒙古','Ningxia Hui':'宁夏','Xinjiang Uygur':'新疆','Xizang':'西藏','Hong Kong':'Hong Kong','Macau':'Macau'})
lights=[]; quality=[]
for y in range(2013,2023):
    x=pd.read_csv(one(f'夜间灯光_{y}.csv')).set_index('GID_2')
    assert x.index.is_unique and x.NAME_1.isin(mapping).all()
    if y==2013:
        counts=x.light_count
        units=x.NAME_1
        print('2013灯光最大差',abs(x.light_sum/counts-x.light_mean).max())
    assert len(x)==len(units)
    x=x.loc[units.index]
    assert units.equals(x.NAME_1)
    x['prov']=x.NAME_1.map(mapping)
    quality.append([y,len(x),x.light_mean.isna().sum(),(x.light_mean<0).sum(),(x.light_mean==0).sum(),x.light_mean.max()])
    for p,u in x.groupby('prov'):
        val=u.light_mean
        last_weights=u.NL_NAME_2.map(x.assign(count=counts).groupby(['prov','NL_NAME_2']).last().loc[p,'count']) if p in ('四川','新疆') else counts.loc[u.index]
        wrong=(last_weights*val)
        lights.append([p,y,(wrong**2).sum()/wrong.sum()**2,val.mean(),np.average(val,weights=counts.loc[u.index]),(val.sum()**-2)*(val**2).sum(),val.max()/val.sum(),((val*counts.loc[u.index])**2).sum()/((val*counts.loc[u.index]).sum()**2)])
l=pd.DataFrame(lights,columns=keys+['同名末行权重HHI','市均值','按2013像元加权','HHI','最大占比','加权HHI']).set_index(keys).sort_index()
print(quality)
save(pd.DataFrame(quality,columns=['年','市级行','均值缺失','负值','零值','最大值']).set_index('年'),'灯光底表质量')
l['加权对数']=np.log1p(l.按2013像元加权)
l['加权对数滞后']=l.加权对数.groupby(level=0).shift()
l['等权对数']=np.log1p(l.市均值)
l['中间均值']=panel('平均灯光*.csv').ntl
l['中间ntl']=panel('夜间灯光ntl.csv').ntl
ll=panel('真省级灯光平均*.csv')
hh=panel('真省级灯光聚合度.csv')
lt=panel('第二阶段_ntl对照.csv')
lag=panel('第二阶段_滞后一期.csv')
mid=panel('第二阶段_未合并eff.csv')
z=l.loc[idx]
for tag,ref,w in [('中间ntl对等权',z.中间ntl,z.市均值),('中间均值对加权',l.中间均值.dropna(),l.按2013像元加权.loc[l.中间均值.dropna().index]),('中间均值对等权',z.中间均值,z.市均值),('省均值对加权',ll.ntl,z.按2013像元加权),('省均值对等权',ll.ntl,z.市均值),('中间对数对等权',mid.lntl,z.等权对数),('聚合度对重名取末行权重',hh.ntl,z.同名末行权重HHI),('聚合度对加权HHI',hh.ntl,z.加权HHI),('聚合度对数',hh.lntl,np.log1p(z.加权HHI)),('本期灯光',b.lntl,np.log1p(ll.ntl)),('滞后灯光',b.lntl_1,z.加权对数滞后),('滞后表lntl',lag.lntl,b.lntl_1),('滞后表lntl_1',lag.lntl_1,b.lntl),('ntl表lntl对市等权',lt.lntl,z.市均值),('ntl表lntl_1对等权当期对数',lt.lntl_1,z.等权对数)]:
    ck(tag,ref,w,1e-7)

res=res.join(z).join(ll.ntl)
for spec in ['VRS','CRS']:
    raw=pd.read_excel(one('结果_*'+spec+'*.xlsx'))
    seq=[]
    for row in raw.to_dict('records'):
        for y,c0 in zip(map(int,row['year'].split('-')),['e-g-t','e-g-t+1']):
            seq.append([row['province'],y,row[c0]])
    sr=pd.DataFrame(seq,columns=keys+['eff']).groupby(keys).eff
    assert (sr.max()-sr.min()).max()<1e-8
    res[spec]=sr.first()
    ck(spec+'对最终',sr.first(),b.eff)
    ck(spec+'对中间',sr.first(),panel('碳排放效率结果*.csv').eff)
res['中间eff']=panel('碳排放效率结果*.csv').eff





# 年鉴表格按中国统计年鉴原列次摘录，出处见审计报告
pp=pd.read_csv(out/'人口城镇化年鉴摘录.csv').set_index(keys).sort_index()
for name in pp: ck('年鉴'+name,pp.loc[idx,name],res[name])
trade=pd.read_csv(out/'进出口年鉴摘录.csv')
trade['进出口亿元']=trade.年鉴值*trade.year.map({2014:6.1428/10000,2015:6.2284/10000,2016:1/10000}).fillna(1)
trade=trade.set_index(keys).sort_index()
assert pp.index.equals(trade.index) and len(pp)==300 and pp.index.is_unique
res=res.join(trade.进出口亿元)
res['open复算']=res.进出口亿元/res.现价GDP
ck('开放度',res.open,res.open复算,.00005001)
ex=pd.read_csv(out/'两端年份GDP年鉴摘录.csv').set_index(keys).sort_index()
ex=ex.join(pp).join(trade)
ex['ind']=ex.二产增加值/ex.现价GDP
ex['open']=ex.进出口亿元/ex.现价GDP
ex['rd']=[rd[str(y)]['pct'][p]/100 for p,y in ex.index]
ex['链式所用指数年']=[2015 if y==2014 else 2023 for p,y in ex.index]
ex['链式所用指数']=[v.loc[(p,2015),'GDP指数'] if y==2014 else ex.loc[(p,y),'2023指数'] for p,y in ex.index]
ex['GDP2015价']=[v.loc[(p,2015),'现价GDP']*100/r if y==2014 else v.loc[(p,2022),'复算GDP']*r/100 for (p,y),r in ex['链式所用指数'].items()]
ex['资本按原假设估算']=wide(K)
ex['资本按年鉴价格估算']=wide(K2)
ex=ex.drop(columns='2023指数')
assert not ex.isna().any().any() and len(ex)==60
save(ex,'扩年可获字段试算_非完整面板')
res['灯光同比']=l.按2013像元加权.groupby(level=0).pct_change()
res['ind超舍入误差']=(res.ind-res.ind复算).abs()>.00005001
res['eff版本不一致']=(res.eff-res.中间eff).abs()>1e-8
res['原煤占直接排放']=res.B4原煤/res.W4直接排放
save(res,'省年逐项复核')
save(carbon[['sheet','B4原煤','W4直接排放','分燃料加过程','部门加总']].join(res.Carbon),'排放列定位_MtCO2')
save(res.loc[res.ind超舍入误差,['二产增加值','现价GDP','ind','ind复算']],'二产占比异常')
ck('中间均值等权全表',l.中间均值.dropna(),l.市均值.loc[l.中间均值.dropna().index],1e-7)
ck('代理比例',proxy.es_proxy,carbon.前八项/carbon.W4直接排放,1e-7)
ck('中间eff对上限1',res.中间eff,res.eff.clip(upper=1))
ck('备份与滞后表lntl',panel('第二阶段_滞后一期.csv.backup').lntl,lag.lntl)
ck('备份与滞后表lntl_1',panel('第二阶段_滞后一期.csv.backup').lntl_1,lag.lntl_1)
# 空间输入只核查表值和边界
from shapely.geometry import shape
from shapely import make_valid,union_all
def features(file):return json.loads(one(file).read_text(encoding='utf-8-sig'))['features']
adj,geo,nest,eco=[pd.read_csv(one('省际'+pat+'*.csv'),index_col=0) for pat in ['01','地理','经济地理','经济距']]
for mat in [adj,geo,nest,eco]:
    assert list(mat.columns)==list(mat.index)==pr and (np.diag(mat)==0).all() and mat.equals(mat.T) and (mat>=0).all().all()
for file in ['中国省级地图.geojson','中国_省.geojson']:
    fs=features(file)
    sh={p:union_all([make_valid(shape(r['geometry'])) for r in fs if r['properties'].get('name','').startswith(p)]) for p in pr}
    assert all(not s.is_empty for s in sh.values())
    print(file,[(p,u,adj.loc[p,u]) for p in pr for u in pr if p<u and adj.loc[p,u]!=sh[p].intersects(sh[u])])
xy=pd.read_csv(one('省会城市坐标表.csv')).set_index('province').loc[pr]
for file in ['中国省级地图.geojson','中国市级地图.geojson']:
    coords={str(fs['properties']['adcode']):fs['properties'] for fs in features(file) if 'adcode' in fs['properties']}
    for _,r in xy.loc[xy.source_level==('city' if '市级' in file else 'province')].iterrows():
        loc=coords[str(r.adcode)]
        assert loc['name']==r.capital and np.allclose(loc['center'],[r.center_lon,r.center_lat],atol=1e-7,rtol=0)
def diffmat(vec):
    x=vec.to_numpy()
    return np.abs(x[:,None]-x)
def inv(x):return pd.DataFrame(np.divide(1.,x,out=np.zeros_like(x),where=x>0),index=pr,columns=pr)
avg=a.GDP_constant.groupby(level=0).mean().loc[pr]
lon,lat=np.radians(xy.center_lon),np.radians(xy.center_lat)
dist=2*6371*np.arcsin(np.sqrt(np.sin(diffmat(lat)/2)**2+np.outer(np.cos(lat),np.cos(lat))*np.sin(diffmat(lon)/2)**2))
for label,obs,calc in [('地理',geo,inv(dist)),('经济',eco,inv(diffmat(avg))),('嵌套',nest,(geo+eco)/2)]:
    ck(label,obs.stack(),calc.stack(),1e-10)
save(pd.DataFrame(tests,columns=['核对','比较数','至少一方缺失','符合数','最大绝对差','容差']).set_index('核对'),'核对汇总')
files=[[str(p.relative_to(d)),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()] for p in sorted(d.rglob('*')) if p.is_file()]
save(pd.DataFrame(files,columns=['data下的路径','字节','SHA256']).set_index('data下的路径'),'输入文件指纹')
print('完成',len(res),len(ex),len(files))


# 备用来源的主键和缺失检查
aux=pd.read_excel(one('【能源统计年鉴版】*.xlsx'))
aux=aux.loc[aux.年份.between(2014,2022)&aux.地区.isin(pr)]
ps=pd.read_excel(one('【省年鉴版】*.xlsx'),nrows=23).set_index('年份')
other=[]
for y in range(2014,2023):
    for p in pr:
        sub=aux.loc[(aux.年份==y)&(aux.地区==p)].iloc[:,3]
        if len(sub)!=1 or sub.isna().any() or pd.isna(ps.loc[y,p]):
            other.append([p,y,len(sub),'/'.join(str(x) for x in sub),ps.loc[y,p]])
save(pd.DataFrame(other,columns=keys+['能源年鉴版行数','能源年鉴版总量','省年鉴版总量']).set_index(keys),'备用来源异常')
risk=qa[qa.iloc[:,13:20].duplicated(keep=False)&(qa.iloc[:,13:20].gt(0).all(axis=1))].copy()
risk.columns=fac.chinese_name.tolist()
save(risk,'连续七项重合')
report=delta.loc[delta.index.get_level_values('year')>=2015].copy()
report['比值']=report.整理值/report.清单值.replace(0,np.nan)
save(report[np.isclose(report.比值,100)|np.isclose(report.比值,.01)|np.isclose(report.比值,10)|np.isclose(report.比值,.1)],'实物量十进位疑点')
print('年均灯光同比中位数',res.灯光同比.groupby(level=1).median())




