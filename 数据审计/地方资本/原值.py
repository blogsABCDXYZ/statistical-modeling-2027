from 抓取 import *
import fitz,pandas as pd,numpy as np,zipfile
def save(df,n):df.to_csv(p/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.14g')
def num(x):return list(map(float,x.split()))
rows=[]
def enter(v,st,k,table,g,f,i,unit=1):
 assert len(g)==len(f)==len(i)
 for y,(a,b,c) in enumerate(zip(g,f,i),st):
    rows.append([v,y,a/unit,b/unit,c/unit,table,k,info(k)['url'] if k!='江苏2024表2-13.csv' else 'https://tj.jiangsu.gov.cn/2024/nj02/nj0213.htm'])
enter('河北',2000,'冀250310.jpg','河北统计年鉴2025表3-10，合计取表3-9',
 num('2061.5 2134.3 2228.3 2617.8 3289.7 4159.3 4823.6 6019.3 7371.7 8265.0 9786.5 12169.0 13302.5 14119.0 14952.0 15380.0 16375.8 17373.1 18164.5 18826.4 19317.1 20380.6 21327.3 21642.1'),
 num('1694.1 1787.4 1887.3 2299.1 2950.5 3812.0 4466.2 5534.3 7386.8 8375.9 9570.5 11994.1 13167.3 13932.2 14698.6 15326.7 16335.5 17325.4 17878.4 18254.8 18685.3 19082.9 19956.6 20756.6'),
 num('367.4 346.9 341.0 318.7 339.2 347.3 357.4 485.0 -15.1 -110.8 215.9 174.9 135.3 186.8 253.3 53.2 40.3 47.7 286.1 571.7 631.8 1297.7 1370.7 885.5'))
enter('天津',2000,'津18.jpg','天津统计年鉴2018表2-12',
 num('699.20 798.30 899.38 1123.09 1459.01 1711.62 2039.56 2493.71 3503.43 4749.95 6022.02 7295.84 7991.04 8794.19 9424.12 9864.66 10582.50 10467.18'),
 num('583.24 675.74 777.53 990.57 1244.26 1496.22 1795.42 2249.48 3091.53 4367.95 5564.18 6771.42 7457.37 8186.25 8781.12 9361.38 10113.89 10137.46'),
 num('115.96 122.56 121.85 132.52 214.75 215.40 244.14 244.23 411.90 382.00 457.84 524.42 533.67 607.94 643.00 503.28 468.61 329.72'))
enter('山西',2016,'晋19.jpg','山西统计年鉴2019表1-16，万元除以10000',[94643300,71547000],[83693600,67000900],[10949700,4546100],10000)
enter('河南',2000,'豫20.jpg','河南统计年鉴2020表2-12',
 num('2104.00 2257.24 2474.19 2786.46 3771.87 5054.94 6374.34 8420.49 10765.75 13374.37 14023.46 16343.90 18101.20 19991.74 22058.70 22806.72 23787.36 25639.85 27014.87'),
 num('1641.43 1790.76 2018.58 2431.76 3243.47 4541.88 6053.02 8097.47 10353.89 13066.40 13797.90 15971.03 17696.20 19532.00 21459.83 22268.25 23822.81 25576.09 26780.16'),
 num('462.57 466.48 455.61 354.70 528.40 513.06 321.32 323.02 411.86 307.97 225.56 372.87 405.00 459.74 598.87 538.47 -35.45 63.77 234.71'))
enter('湖南',2000,'湘200.jpg','湖南统计年鉴2020表2-8',
 num('974.24 1095.67 1237.98 1443.25 1925.02 2294.70 2835.93 3920.02 5180.28 6154.05 8050.28 9996.64 11273.28 12512.88 12947.77 14526.18 15186.59 16445.14 17279.82 18895.16'),
 num('1010.19 1138.72 1227.41 1457.31 1729.78 2238.91 2744.62 3830.72 5096.53 6047.50 7838.29 9570.47 10775.09 12085.10 12466.60 14056.12 14926.68 16019.22 17013.49 18814.42'),
 num('-35.95 -43.05 10.57 -14.06 195.24 55.79 91.31 89.30 83.75 106.55 211.99 426.17 498.19 427.78 481.17 470.06 259.91 425.92 266.33 80.74'))
f=pd.read_csv(p/'江苏2024表2-13.csv')
assert list(f.year)==list(range(2000,2023))
enter('江苏',2000,'江苏2024表2-13.csv','江苏统计年鉴2024表2-13',*f.values[:,1:].T)
d=fitz.open(src/'渝24.pdf')
a=' '.join(d[72].get_text().split())

t=[num(' '.join(a.split(' '+str(y)+' ')[1].split()[1:4])) for y in range(2000,2023)]
enter('重庆',2000,'渝24.pdf','重庆统计年鉴2024表2-13续，PDF第73页',*np.array(t).T)
z=zipfile.ZipFile(src/'琼18.zip')
d=fitz.open(stream=z.read(next(x for x in z.namelist() if '/3.' in x)),filetype='pdf')
a=' '.join(d[21].get_text().split())
t=[num(' '.join(a.split(' '+' '.join(str(y))+' ')[1].split()[:3])) for y in range(2000,2018)]
enter('海南',2000,'琼18.zip','海南统计年鉴2018表3-18续，第54页',*np.array(t).T)
t=[x.get_text(' ',strip=True).split() for x in soup('闽19表.htm').select('tr') if re.match('20[01][0-9] ',x.get_text(' ',strip=True))]
assert [int(a[0]) for a in t]==list(range(2000,2018))
enter('福建',2000,'闽19表.htm','福建统计年鉴2019表2-17',*np.array([list(map(float,x[-5:-2])) for x in t]).T)
keys=['province','year']
vals=pd.DataFrame(rows,columns='province year 资本形成总额 固定资本形成总额 存货变动 来源 原件 来源网址'.split())
vals['差额']=vals.资本形成总额-vals.固定资本形成总额-vals.存货变动
print(vals[vals.差额.abs()>.101].iloc[:,:5])
assert vals.差额.abs().max()<.101
assert vals[~vals.province.isin(['河北','海南'])].差额.abs().max()<.011
old=pd.read_csv(p/'本轮基准资本.csv')
vals=vals.merge(old[keys+['名义投资']],on=keys,validate='1:1')
vals['差异百分比']=100*(vals.固定资本形成总额/vals.名义投资-1)
print(vals.groupby('province').差异百分比.agg(['min','max','last']).round(3))
save(vals,'年鉴原页及构成复核')
# 从本地知网逐项记录重建同版金额，修订版与旧版各自保留。
g=p.parent/'资本补证'
a=pd.read_csv(g/'逐项采用依据.csv').query("province!='北京'").copy()
raw=pd.concat([pd.read_csv(g/(f+'.txt'),sep='\t',header=None,dtype=str,encoding='utf-8-sig') for f in ['知网摘录','知网简写补查']])
raw.columns=['年','地区','指标','数','单位','表','页']
for v,y,n,s,pg in a.values:
 if (v,y)==('浙江',2017):
    assert pd.read_csv(g/'另录.csv').query("province=='浙江' & year==2017").亿元.item()==n
    continue
 t=raw[(raw.年==str(y)+'年')&raw.地区.str.startswith(v)&raw.单位.eq('亿元')&raw.表.eq(s)&raw.页.eq(pg)]
 assert any(abs(float(x)-n)<1e-6 for x in t.数),(v,y,s,pg)
cross=vals.merge(a,on=keys,suffixes=['','知网'])
save(cross,'同项跨版核对')
assert set(cross.loc[(cross.固定资本形成总额-cross.亿元).abs()>.001,'province'])=={'河北'}
sel=vals[~((vals.province=='海南')&vals.差额.abs().gt(.011))].copy()
sel['级别']='年鉴原表'
a=a[~a.province.isin(sel.province)].copy()
a['级别']='年鉴索引'
a['来源']=a.来源+' 第'+a.页码+'页（知网）'
a=a.rename(columns={'亿元':'固定资本形成总额'})
data=pd.concat([sel,a],ignore_index=True)
# 青海只取全省合计，部门小计互不重复。日均只用作二次校验或推算。
q=raw[raw.地区.eq('青海省')&raw.表.eq('青海统计年鉴 2020')]
qt=q[q.指标.str.endswith('省内合计 运用') & q.单位.eq('亿元') & q.年.eq('2018年')]
assert len(qt)==1 and float(qt.数.iloc[0])==2339.51
for dept,val in [('政府部门运用',851.97),('非金融企业部门 运用小计',1116.37),('金融机构部门 运用小计',4.1),('住户部门 运用小计',367.07)]:
 assert float(q[q.年.eq('2018年')&q.指标.str.endswith(dept)].数.item())==val
assert abs(851.97+1116.37+4.10+367.07-2339.51)<1e-5
for y,val in [(2018,64096),(2019,66583)]:
 assert float(q[q.年.eq(str(y)+'年')&q.指标.eq('平均每天固定资本形成总额')&q.单位.eq('万元')].数.item())==val
assert abs(64096*365/10000-2339.51)<.019
z=pd.DataFrame([['青海',2018,2339.51,'年鉴索引','青海统计年鉴2020第438–441页 实物交易省内合计，日均及四部门复核'],['青海',2019,66583*365/10000,'日均推算','青海统计年鉴2020第60–61页，日均66583万元乘365除10000']],columns=keys+['固定资本形成总额','级别','来源'])
t=pd.concat([data,z],ignore_index=True).sort_values(keys)[keys+['固定资本形成总额','级别','来源']]
assert not t.duplicated(keys).any() and t.固定资本形成总额.gt(0).all()
save(t,'地方投资输入')
print(len(t),t[t.year>=2018].groupby('级别').size().to_dict(),sha((p/'地方投资输入.csv').read_bytes()))
print(t.groupby('province').year.agg(['min','max','size']))
