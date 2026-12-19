"""读取复核.py的结果，跨省检验固定倍率移至2023的效果。"""
from pathlib import Path
import pandas as pd,numpy as np
p=Path(__file__).resolve().parent
d=pd.read_csv(p/'同点同月逐省.csv')
s=pd.read_csv(p/'持续调整复核.csv')
k=pd.read_csv(p.parent/'2022因子逐省试验.csv').备选因子.iloc[0]
rows=[]
for group,t in d[(d.分组=='空间留出')&(d.偏移>0)&(d.year>=2022)].groupby(['月份','最低次数','权重','year']):
    months,minimum,weight,year=group
    dt=s[(s.月份==months)&(s.最低次数==minimum)&(s.权重==weight)&(s.year==year)&(s.偏移>0)].iloc[0]
    diff=(t.年累计-t.月累计).abs()-((100+t.年累计)*k-100-t.月累计).abs()
    assert len(diff)==15 and abs(diff.mean()-(dt.累计原差-dt.累计持续调整差))<1e-6
    jack=(diff.sum()-diff)/14
    rows.append([*group,diff.mean(),jack.min(),jack.max(),sum(diff>0)])
x=pd.DataFrame(rows,columns='月份 最低次数 权重 year 平均改善 去一省后最小改善 去一省后最大改善 改善省数'.split())
x.to_csv(p/'逐省剔除.csv',index=False,encoding='utf-8-sig')
print(x.round(3).to_string(index=False))
