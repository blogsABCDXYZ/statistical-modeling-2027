"""把实际无需外推的三省从目标评分中拿掉。与原回测的训练方法一致，预测路径只用同年前已发布年份的地方金额。"""
from pathlib import Path
import pandas as pd,numpy as np
b=Path(__file__).resolve().parent
q=b.parent/'方案C验证';p=b.parents[1]/'数据审计/D正式切换/B基准'
keys=['province','year']
def save(x,n):x.to_csv(b/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.14g')
def read(f):return pd.read_csv(f).set_index(keys).sort_index()
k=read(p/'核查/资本递推.csv')
g=1+read(b.parent/'源表追核/180项增速复录.csv').年鉴表10_7增速.unstack()/100
ng=pd.read_csv(p/'核查/投资与全国序列对照_不强制缩放.csv').set_index('year').全国GFCF_亿元.pct_change()+1
i=k.名义投资.unstack();price=(k.投资价格.unstack()/100).cumprod(axis=1)
obs=k.证据类别.str.startswith('年鉴').unstack().loc[:,2017:]
complete=obs[obs.all(axis=1)].index.to_list()
partial=obs[obs[2017]&obs[2018]&~obs[2023]].index.to_list()
miss=obs[obs.loc[:,2018:].sum(axis=1)==0].index
assert len(complete)==3 and len(partial)==10 and len(miss)==16
train=pd.read_csv(q/'各折参数.csv')
z=pd.read_csv(q/'遮盖逐项.csv')
z=z[z.方案.isin(['B','C','等权'])]
par=train[train.任务.str.startswith('全推')].copy()
par['year']=par.任务.str[-4:].astype(int)
rows=[]
for v in complete+partial:
 for yr in [2017,2018,2019,2020,2021]:
    if not obs.at[v,yr]:continue
    for name in ['B','C','等权']:
        am=i.at[v,yr];stock=k.at[(v,yr),'Capital']
        for y in range(yr+1,2024):
            if not obs.at[v,y]:break
            line=par[(par.排除省==v)&(par.year==y)].iloc[0]
            assert line.训练截止<y and line.训练截止<=2021
            w={'B':1,'C':line.本省固投权重,'等权':.5}[name]
            am*=g.at[v,y]**w*ng[y]**(1-w)
            stock=stock*.8904+am/price.at[v,y]
            rows.append([v,y,yr,y-yr,v in partial,name,100*(am/i.at[v,y]-1),100*(stock/k.at[(v,y),'Capital']-1)])
roll=pd.DataFrame(rows,columns='province year 起算年 步长 实际有缺 方案 投资偏差pct 存量偏差pct'.split())
save(roll,'按起点省外递推')
groups=[]
def add(tag,t):
 for n,u in t.groupby('方案'):
    ip=u.投资偏差pct.abs();sp=u.存量偏差pct.abs()
    groups.append([tag,n,len(u),u.province.nunique(),ip.mean(),sp.mean(),ip.groupby(u.province).mean().mean(),sp.groupby(u.province).mean().mean(),u.投资偏差pct.mean(),u.存量偏差pct.mean()])
add('13省完整路径',roll[roll.起算年==2017])
add('10省有缺完整路径',roll[(roll.起算年==2017)&roll.实际有缺])
add('3省无缺完整路径',roll[(roll.起算年==2017)&~roll.实际有缺])
add('10省有缺仅末年',roll[(roll.起算年==2017)&roll.实际有缺&(roll.year==roll.groupby('province').year.transform('max'))])
add('10省有缺滚动一年',roll[(roll.步长==1)&roll.实际有缺&(roll.year>2018)])
add('10省有缺滚动两年',roll[(roll.步长==2)&roll.实际有缺])
add('10省原留一省',z[(z.窗口=='留一省训练期') & z.province.isin(partial)])
add('16省早期留省跨年',z[(z.窗口=='早期省外时间') & z.province.isin(miss)])
add('16省早期连续外推',z[(z.窗口=='早期省外长推') & z.province.isin(miss)])
m=pd.DataFrame(groups,columns='场景 方案 项数 省数 投资MAPE 存量MAPE 投资省等权 存量省等权 平均投资偏差 平均存量偏差'.split())
save(m,'缺口组检验')
print(m.iloc[:,:6].round(4).to_string(index=False))
v=read(b.parent/'源表追核/60个省年投资对照.csv').join(read(b/'逐年资本对照.csv')[['B投资','C投资','等权投资']])
v=v[v.index.get_level_values(0).isin(miss)][['投入产出固定资本亿元','B投资','C投资','等权投资']].copy()
for n in ['B','C','等权']:v[n+'偏离pct']=(v[n+'投资']/v.投入产出固定资本亿元-1)*100
save(v.reset_index(),'缺16省投入产出旁证')
print(v.iloc[:,-3:].abs().mean())

