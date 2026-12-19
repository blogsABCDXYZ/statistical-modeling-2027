from 能源追核 import *
import re
series=[
[-5.5,-5.6,6,5.7,-28.3,3.7,1.6,-4.7,5.2,5.5,7.1,11.8,11.5,11.1,4.1,8.1,11,10,10.7,10.8,-12.5,7,10.2,15.8,11.6,10.4,-3.9,7.3,-18.2,-25.2],
[-2.5,13.1,6.5,9.3,6.7,.3,-16.2,6.3,5.1,5.1,10,9.2,5.9,9.2,-8.2,8,10.7,10.1,11.1,9.6,-9.2,5.6,8.6,.9,8.5,2.5,6.6,5,-10.3,2.5],
[2.2,3,3.2,10.6,-1.5,2.6,8.3,3.6,10.3,.3,5.4,5.1,-.4,8.2,3.6,4.3,-18.8,7.6,7.2,4.2,8,3.9,2.8,3.2,7.7,4.1,7.8,-12.2,4,16.2],
[4.9,4.8,3,8.7,9.8,2.6,11,6.4,8,5.8,10.8,9.4,6,10.8,6,4.5,20.4,8,6.3,7.6,10.2,6.1,5.9,-3.1,4,-3,11.1,-2.9,2.2,15],
[3.6,-9.9,7.9,5.9,17.6,3.6,-2.4,.6,-1,3.8,9.1,9,7.5,8.6,6.1,6.7,15,6.6,-2.6,.1,-4.2,.7,6,-5.1,7.5,8.1,10.1,-7.6,10.2,7.6],
[4.9,-16.4,6.3,-6.6,19.8,4,.3,-14.8,13.8,5.2,6.1,4,2.5,-5.9,5.2,2.1,5,-3.1,2.5,-15.5,1.1,4.3,2.4,-5.7,-10.6,.2,5.9,-7.5,5.5,12.4]]
names='北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 陕西 甘肃 青海 宁夏 新疆'.split()
idx=keys[:2]
ls=[]
for yr,seq in enumerate(series,2018):
    assert len(seq)==30
    url=f'https://www.stats.gov.cn/sj/ndsj/{yr+1}/html/'+('C1007.jpg' if yr<2020 else 'C10-07.jpg')
    ls.extend([[nm,yr,v,url] for nm,v in zip(names,seq)])
x=pd.DataFrame(ls,columns=idx+['年鉴表10_7增速','来源']).merge(pd.read_csv(root/'数据审计/投资代理年鉴摘录.csv'),on=idx,validate='1:1')
x['差额']=x.年鉴表10_7增速-x.固定资产投资增速百分数
save(x,'180项增速复录')
print(x[x.差额.abs()>1e-6].to_string(index=False))
assert len(x)==180 and x.差额.abs().max()<1e-6
k=pd.read_csv(log/'资本递推.csv').set_index(idx).sort_index()
v=pd.read_csv(p/'60个省年投资对照.csv').set_index(idx)
hist=pd.read_csv(p/'分省历史来源可用性.csv').set_index(idx)
assert len(hist)==150 and hist.差额.abs().max()<1e-6
r=x.set_index(idx).年鉴表10_7增速.unstack()/100+1
base=hist.公开表额.unstack()[2017]
nom=r.cumprod(axis=1).mul(base,axis=0)
assert np.allclose(nom,k.名义投资.unstack().loc[:,2018:2023])
io=v.投入产出固定资本亿元.unstack()
# 只测口径切换对存量的影响。替换两个投入产出年份，余年从最近替换年顺推。无未来插值。
other=nom.copy()
for y in range(2018,2024):other[y]=io[y] if y in [2018,2020] else other[y-1]*r[y]
def stock(df):
    val=k.Capital.unstack()[2017]
    defl=(k.投资价格.unstack()/100).cumprod(axis=1)
    out={}
    for y in df.columns:
        val=.8904*val+df[y]/defl[y]
        out[y]=val
    return pd.DataFrame(out)
orig,scenario=stock(nom),stock(other)
assert np.allclose(orig,k.Capital.unstack().loc[:,2018:2023],rtol=1e-10)
s=pd.DataFrame({'正式名义投资':nom.stack(),'投入产出重置情景名义投资':other.stack(),'正式资本':orig.stack(),'情景资本':scenario.stack()}).rename_axis(idx).reset_index()
s['情景相对正式存量差_pct']=100*(s.情景资本/s.正式资本-1)
save(s,'资本存量替换情景_不入面板')
print(s.groupby('year').情景相对正式存量差_pct.agg(['min','median','max',lambda t:t.abs().median()]))
print(s.query('year==2023').nsmallest(4,'情景相对正式存量差_pct'))
print(v.groupby('year')[['名义投资','投入产出固定资本亿元']].sum().pct_change(axis=1).round(3))
index=[]
for f in sorted((p/'年鉴').glob('*htm')):
    yr=int(f.name[:4])
    t=max([f.read_bytes().decode(c,errors='ignore') for c in ['utf-8','gb18030']],key=lambda s:s.count('支出法'))
    assert '支出法国内生产总值' in t
    table=[s for s in t.splitlines() if '支出法地区生产总值' in s]
    index.append([yr,yr-1,'https://www.stats.gov.cn/sj/ndsj/'+str(yr)+'/left.htm','；'.join(re.sub('<[^>]*>','',s).strip() for s in table) or '未列该地区表',sha(f)])
save(pd.DataFrame(index,columns=['年鉴版','主要数据年','目录链接','支出法地区生产总值','SHA256']),'年鉴逐版对照')


