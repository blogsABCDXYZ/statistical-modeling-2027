"""Fu et al. (2026) Table 3, DOI 10.3389/fenvs.2025.1638765, CC BY 4.0.
提取原表数值、将省名改为中文、转长表、核对省与年度均值、与项目做同期排序对照。
"""
from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup
import numpy as np
base=Path(__file__).resolve().parent
src=base/'文献材料/fenvs.2025.1638765.xml'
doc=BeautifulSoup(src.read_bytes(),'xml')
rows=[[c.get_text(strip=True) for c in tr.find_all(['th','td'])] for tr in doc.find(id='T3').find_all('tr')]
assert rows[0][1:]==[str(y) for y in range(2010,2023)]+['Mean']
table=pd.DataFrame(rows[1:],columns=rows[0]).set_index('Province').astype(float)
en='Beijing Tianjin Hebei Shanxi Inner_Mongolia Liaoning Jilin Heilongjiang Shanghai Jiangsu Zhejiang Anhui Fujian Jiangxi Shandong Henan Hubei Hunan Guangdong Guangxi Hainan Chongqing Sichuan Guizhou Yunnan Shaanxi Gansu Qinghai Ningxia Xinjiang'.split()
cn='北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 陕西 甘肃 青海 宁夏 新疆'.split()
names={n.replace('_',' '):c for n,c in zip(en,cn)}
assert list(table.index[:30])==list(names) and table.index[-1]=='Mean'
data=table.iloc[:30,:-1].rename(index=names)
assert data.size==390 and np.isfinite(data.to_numpy()).all()
def save(d,name):
    d.to_csv(base/(name+'.csv'),encoding='utf-8-sig',index=False,float_format='%.10g')
def check(typ,raw,calc):
    return pd.DataFrame({'维度':typ,'对象':list(calc.index),'发表均值':raw.values,'按表重算':calc.values})
audit=pd.concat([check('省',table.iloc[:30,-1],data.mean(axis=1)),check('年份',table.iloc[-1,:-1],data.mean()),check('全国',table.iloc[-1,-1:],pd.Series([data.values.mean()],index=['全期']))],ignore_index=True)
audit['绝对差']=(audit.发表均值-audit.按表重算).abs()
audit['超双重舍入限']=audit.绝对差>0.00100001
save(audit,'Fu表3均值核验')
print('总体与最大均值偏差',data.values.mean(),audit.绝对差.max(),'超过1的记录', (data>1).sum().sum())
print(audit[audit.超双重舍入限].to_string(index=False))
long=data.rename_axis('province').reset_index().melt('province',var_name='year',value_name='文献效率')
long.year=long.year.astype(int)
long['文献排名']=long.groupby('year').文献效率.rank(ascending=False,method='average')
save(long,'Fu表3省年效率2010_2022')
proj=pd.read_csv(base/'逐省年效率与排名.csv')
methods=['B','C','等权']
scores=[m+'效率' for m in ['文献']+methods]
d=long.merge(proj[['province','year']+scores[1:]],on=['province','year'],validate='1:1')
assert sorted(d.year.unique())==list(range(2014,2023)) and d.shape[0]==270 and not d.isna().any().any()
for m in methods:
    d[m+'排名']=d.groupby('year')[m+'效率'].rank(ascending=False,method='average')
save(d,'Fu与项目同期逐年对照')
res=[]
def compare(label,q):
    r=q[scores].rank(ascending=False,method='average')
    res.append({'窗口':label,**{m:r['文献效率'].corr(r[m+'效率']) for m in methods}})
    if label=='2014—2022均值':
        r.columns=[s.replace('效率','排名') for s in scores]
        agg=q.join(r).sort_values('文献排名')
        save(agg.reset_index(),'Fu与项目九年均值对照')
        print(agg.iloc[:,4:].T.to_string())
for year,q in d.groupby('year'):compare(year,q.set_index('province'))
for a,b in [(2014,2022),(2014,2021),(2018,2022)]:
    compare(f'{a}—{b}均值',d[d.year.between(a,b)].groupby('province')[scores].mean())
out=pd.DataFrame(res)
print(out.to_string(index=False))
save(out,'Fu与项目排名相关')


# 只改规模约束的探索性对照。保持项目 B 的数据、训练窗口和剔除自身规则。
import sys
sys.path.insert(0,str(base.parent/'北京核查'))
from 独立复算 import calc
panel=pd.read_csv(base.parents[1]/'数据审计/D正式切换/B基准/面板/省级面板_燃烧估计_2013_2023.csv')
f=panel.loc[panel.year.between(2014,2022),['province','year','Population','Capital','energy_total','GDP_constant','Carbon']].copy()
z=f[['province','year']].copy()
for tag in ['VRS','CRS']:
    z[tag]=calc(f,tag=='VRS')
z=d[['province','year','文献效率','B效率']].merge(z,on=['province','year'],validate='1:1')
assert len(z)==270 and np.allclose(z.B效率,z.VRS,atol=1e-7,rtol=0) and not z.isna().any().any()
save(z,'B规模假设逐年核验')
av=z.groupby('province')[['文献效率','VRS','CRS']].mean()
rk=av.rank(method='average',ascending=False)
print(rk.corr(),rk.loc[['青海','北京','上海','广东','宁夏','海南','陕西']])
save(av.join(rk.add_suffix('排名')).sort_values('文献效率排名').reset_index(),'B规模假设九年排名')

