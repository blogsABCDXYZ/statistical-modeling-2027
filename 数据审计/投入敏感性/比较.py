from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import spearmanr
p=Path(__file__).resolve().parent
def save(df,name):df.to_csv(p/(name+'.csv'),encoding='utf-8-sig',index=False,float_format='%.12g')
allrows=[];yearly=[];stat=[];provs=[]
for path in sorted(p.glob('分数_*.csv')):
    label=path.stem[3:]
    d=pd.read_csv(path)
    assert d.notna().all().all() and (d[list('ABC')]>0).all().all()
    d['口径']=label
    d['资本变动率']=d.B资本/d.Capital-1
    for k in 'ABC':
        d[k+'名次']=d.groupby('year')[k].rank(ascending=False,method='average')
        d[k+'有效']=(d[k]>=1-1e-7).astype(int)
    for k in 'BC':
        d[k+'分差']=d[k]-d.A
        d[k+'名次提升']=d.A名次-d[k+'名次']
        d[k+'前沿变化']=d[k+'有效']-d.A有效
    allrows.append(d)
    def stats(t,k):
        e=abs(t[k+'分差']);r=abs(t[k+'名次提升'])
        changes=t[k+'前沿变化']
        return [len(t),t.A.mean(),t[k].mean(),e.mean(),e.median(),e.max(),(e>1e-6).sum(),(e/t.A).median()*100,r.mean(),r.max(),(r>=1).sum(),(r>=3).sum(),(r>=5).sum(),t.A有效.sum(),t[k+'有效'].sum(),(changes==1).sum(),(changes==-1).sum(),((t.A名次<=5)&(t[k+'名次']<=5)).sum(),t.A名次.corr(t[k+'名次'])]
    for k in 'BC':
        for y,t in d.groupby('year'):yearly.append([label,k,y]+stats(t,k))
        for g,t in [('建模',d.query("用途=='建模'")),('验证',d.query("用途=='验证'")),('全十年',d[d.year>=2014]),('2018至2023',d[d.year>=2018]),('自身资本未动',d[(d.year>=2014)&(d.资本变动率==0)])]:
            stat.append([label,k,g]+stats(t,k))
    t=d[d.year>=2014]
    z=t.groupby('province')[list('ABC')].mean()
    for k in 'ABC':z[k+'均分排名']=z[k].rank(ascending=False)
    for k in 'BC':
        z[k+'提升']=z.A均分排名-z[k+'均分排名']
        z[k+'单年最大移动']=t[k+'名次提升'].abs().groupby(t.province).max()
        z[k+'单年均移动']=t[k+'名次提升'].abs().groupby(t.province).mean()
    z['口径']=label
    provs.append(z.sort_values('A均分排名').reset_index())
cols='行数 A均分 对照均分 平均绝对分差 绝对分差中位 最大绝对分差 分差超百万分一 相对差绝对值中位百分数 平均名次移动 最大名次移动 移动至少1名 移动至少3名 移动至少5名 A有效 对照有效 新增有效 退出有效 前五重叠数 年内名次相关'.split()
s=pd.DataFrame(stat,columns=['口径','方案','时期']+cols)
y=pd.DataFrame(yearly,columns=['口径','方案','year']+cols)
z=pd.concat(provs);x=pd.concat(allrows)
save(s,'分期比较');save(y,'逐年比较');save(x,'各省逐年效率及名次');save(z,'十年均值排名')
for label in ['VRS_固定','CRS_固定','CRS_全期','VRS_全期']:
 print(label)
 print(s[(s.口径==label)&s.时期.isin(['全十年','验证','自身资本未动'])][['方案','时期','行数','A均分','对照均分','平均绝对分差','最大绝对分差','平均名次移动','最大名次移动','移动至少5名','A有效','新增有效','退出有效','年内名次相关']].round(4).to_string(index=False))
 for k in 'BC':
    zz=z[z.口径==label];print(k,zz.A.corr(zz[k],method='spearman'),zz.loc[zz[k+'提升'].abs().nlargest(4).index,['province','A均分排名',k+'均分排名']].values.tolist())
    xx=x[(x.口径==label)&(x.year>=2014)]
    print(xx.iloc[np.argmax(abs(xx[k+'名次提升']))][['province','year','A',k,'A名次',k+'名次']].values.tolist())
print(pd.read_csv(p/'旧软件对照_VRS_同期.csv').dropna(subset=['复算']).shape)

