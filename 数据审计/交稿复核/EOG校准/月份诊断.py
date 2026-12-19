from 暗区 import save,p
import numpy as np,pandas as pd
data=pd.concat([pd.read_csv(q) for q in sorted((p/'分月').glob('*.csv'))],ignore_index=True)
data=data[data.month>0]
assert data.shape[0]==36*8*30
rows=[]
for k,mask in {'历史亮区':data.历史常亮==1,'全省':data.month>0,'南部历史亮区':(data.历史常亮==1)&(data.低纬==1),'北部历史亮区':(data.历史常亮==1)&(data.低纬==0)}.items():
    sub=data[mask].groupby(['province','month','year'])[['像元数','正值数','辐亮度和']].sum().reset_index()
    sub=sub[sub.像元数>=1000].copy()
    sub['月均']=sub.辐亮度和/sub.像元数
    sub['正值比例']=sub.正值数/sub.像元数*100
    sub['月均同比']=sub.groupby(['province','month']).月均.pct_change()*100
    sub['正值比例同比差']=sub.groupby(['province','month']).正值比例.diff()
    sub['分区']=k
    rows.append(sub)
m=pd.concat(rows,ignore_index=True)
m['原始机械同比']=m.月均同比.replace([np.inf,-np.inf],np.nan)
m['全零疑缺测']=m.正值数.eq(0)
m.loc[m.全零疑缺测|~np.isfinite(m.月均同比),'月均同比']=np.nan
save(m,'分月亮度与覆盖')
stats=m[m.year>2021].groupby(['分区','year','month']).agg(省数=('province','size'),有可比值省数=('月均同比','count'),同比中位数=('月均同比','median'),正值比例中位变化=('正值比例同比差','median'),下降省数=('月均同比',lambda v:sum(v<0))).reset_index()
save(stats,'分月变化统计')
print(stats.query('year==2022').pivot(index='month',columns='分区',values='同比中位数').round(2))
print(stats.query('分区=="历史亮区"').round(3).to_string(index=False))
# 用历史亮区得到的倍率验证其能否迁移到全省目标和独立处理的 NASA 年图
z=pd.read_csv(p/'2022全省模拟.csv')
df=z.merge(pd.read_csv(p/'NASA五省对照.csv')[['province','year','NASA同比_pct']],on=['province','year'],how='left')
assert len(df)==90
for name,ref in [('同8个月','同8个月同比'),('NASA','NASA同比_pct')]:
    for src in ['年图同比','若持续改后同比','若仅改2022同比']:
        df[name+src+'绝对差']=(df[src]-df[ref]).abs()
save(df,'2022倍率全省外部对照')
print(df[df.分组=='空间留出'].groupby('year').mean(numeric_only=True).iloc[:,-6:-3].round(3).to_string())
print(df.groupby('year').mean(numeric_only=True).iloc[:,-3:].round(3).to_string())
print(df.groupby('year')[['年图同比','若持续改后同比','若仅改2022同比','同8个月同比']].median().round(4).to_string())


