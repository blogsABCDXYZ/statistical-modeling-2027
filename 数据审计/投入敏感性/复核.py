import json,hashlib
from 计算 import data,calc,d,keys,p,root,pd,np
def save(t,n):
    t.to_csv(p/(n+'.csv'),encoding='utf-8-sig',index=False,float_format='%.12g')
j=json.loads((p/'就业摘录.json').read_text(encoding='utf-8-sig'))
names="北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 西藏 陕西 甘肃 青海 宁夏 新疆".split()
nbs="""1164 647 3671 1738 1242 2231 1261 1473 1374 4893 3857 3243 2206 2264 5510 4884 3261 3280 7039 2558 541 1676 4745 1892 2806 193 2105 1331 279 344 1356
1158 641 3643 1715 1218 2190 1228 1420 1365 4863 3897 3215 2197 2242 5475 4840 3286 3258 7072 2544 544 1668 4727 1886 2774 194 2091 1319 277 345 1360
1132 621 3580 1672 1190 2122 1185 1351 1347 4805 3885 3176 2174 2193 5338 4782 3243 3219 6904 2508 531 1644 4706 1878 2735 192 2066 1307 256 336 1273
1129 635 3623 1704 1211 2091 1170 1319 1345 4840 3921 3191 2192 2231 5370 4828 3254 3238 7057 2529 552 1662 4722 1884 2748 194 2085 1316 271 341 1388"""
yr=list(range(2020,2024))
eps=pd.DataFrame(j['eps'],columns=['province']+yr).set_index('province').loc[names].astype(float)
v=pd.DataFrame(np.array([r.split() for r in nbs.splitlines()],float).T,index=names,columns=yr)
assert np.array_equal(eps,v)
print('EPS minus national rounded',eps.sum().values-[75064,74652,73351,74041])
w=eps.reset_index().melt(id_vars='province',var_name='year',value_name='就业万人')
w.year=w.year.astype(int)
w['国家统计局表']='https://www.stats.gov.cn/sj/ndsj/'+(w.year+1).astype(str)+'/html/C04-03.jpg'
h=d[keys+['Population']].merge(w,on=keys,how='left',validate='1:1')
h['就业占人口比']=h.就业万人/h.Population
h['状态']=np.where(h.就业万人.notna(),'EPS与中国统计年鉴表4-3一致','未核实同口径全国分省序列，留空')
assert h.就业占人口比.between(0.01,1).sum()==120 and h.就业万人.isna().sum()==210
print(h.就业占人口比.describe())
save(h,'就业覆盖_2013_2023')
t=pd.DataFrame(j['cnki'],columns='查询 年份 地区 指标 值 单位 年鉴 页'.split())
ok=t.apply(lambda r:r.地区 in [r.查询+x for x in ('','省','市','自治区','壮族自治区','回族自治区','维吾尔自治区')],axis=1)
t['省级候选不同数值数']=t.查询.map(pd.to_numeric(t[ok].值,errors='coerce').groupby(t[ok].查询).nunique())
t['标注']=np.select([~ok,t.省级候选不同数值数.gt(1)],['排除非全省','多值，待查定义和修订'],'待核时间口径和覆盖范围')
print(len(t),ok.sum(),t[ok].查询.nunique(),t[t.省级候选不同数值数.gt(1)].查询.unique())
save(t,'知网2019检索线索_不入面板')
res=[]
def compare(a,x,y,name):
    a=a[keys+[x,y]].copy()
    i=a.dropna().copy()
    for k in [x,y]: i[k+'名次']=i.groupby('year')[k].rank(ascending=False)
    i['名次提升']=i[x+'名次']-i[y+'名次']
    i['分差']=i[y]-i[x]
    r=i.名次提升.abs()
    z=i.groupby('province')[[x,y]].mean()
    line=[name,len(i),i[x].mean(),i[y].mean(),i.分差.abs().mean(),r.mean(),r.max(),sum(r>=5),i[x+'名次'].corr(i[y+'名次']),z[x].corr(z[y],method='spearman'),((i[x+'名次']<=5)&(i[y+'名次']<=5)).sum()]
    print(line,i.loc[r.idxmax()].values)
    res.append(line)
    return a.merge(i.drop(columns=[x,y]),on=keys,how='left')
f=data('A').query('year>=2020').reset_index(drop=True)
g=f.merge(w[keys+['就业万人']],on=keys,validate='1:1',how='left')
g.Population=g.pop('就业万人')
assert len(g)==120
for rule in ['VRS','CRS']:
    s=f[keys].copy()
    s['常住人口版']=calc(f,rule=='VRS','全期')
    s['就业版']=calc(g,rule=='VRS','全期')
    save(compare(s,'常住人口版','就业版',rule+'换就业2020至2023'),rule+'就业替换_四年')
v,c=[pd.read_csv(p/f'分数_{rule}_固定.csv') for rule in ['VRS','CRS']]
for k in 'ABC':
    s=v[keys+[k]].merge(c[keys+[k]],on=keys,validate='1:1',suffixes=('VRS','CRS'))
    out=compare(s.query('year>=2014'),k+'VRS',k+'CRS',k+'改CRS_固定')
    save(out,k+'规模假设比较')
    if k=='A':print(out.groupby('province')[['AVRS','ACRS']].mean().rank(ascending=False).sort_values('AVRS'))
save(pd.DataFrame(res,columns='比较 配对数 原均分 新均分 平均绝对分差 平均名次移动 最大名次移动 移动至少5名 年内名次相关 省均排名相关 前五重叠'.split()),'规模及就业汇总')
s=v.copy()
for col,mask in [('仅换北京',d.province.eq('北京')),('除北京外均换',d.province.ne('北京'))]:
    z=data('A');z.loc[mask,'Capital']=d.loc[mask,'B资本']
    s[col]=calc(z,True)
    assert s[col].notna().all()
    t=s[s.year>=2014]
    print(col,'MAE to A B',*[abs(t[col]-t[k]).mean() for k in 'AB'])
print(s.query("province=='上海' and year==2019"))
save(s,'北京单独替换_VRS')
print(d[abs(d.Capital-d.B资本)>1e-6].groupby(['province','分层性质']).size())
base=root/'同口径2013_2023'
hashes=pd.read_csv(base/'核查/文件指纹.csv')
bad=[s for s,h in hashes.values if hashlib.sha256((base/s).read_bytes()).hexdigest()!=h]
print(len(hashes),'changed',bad)

