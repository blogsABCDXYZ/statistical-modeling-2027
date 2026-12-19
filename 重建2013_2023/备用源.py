"""隔离备用总消费工作簿的重复键、空白和疑似错标。总消费不能代替终端消费。"""
from pathlib import Path
import numpy as np,pandas as pd
root=Path(__file__).resolve().parent; q=root/'核查'
one=lambda p:next((root.parent/'data').rglob(p))
provs=pd.read_csv(root/'补充源/2013年鉴汇总.csv').province
e=pd.read_excel(one('【能源统计年鉴版】*.xlsx'))
g=pd.read_excel(one('【省年鉴版】*.xlsx'),index_col=0)
e=e.loc[e.年份.between(2013,2022)&e.地区.isin(provs)].copy()
e['原行']=e.index+2
e['处理']='保留'
for y in [2020,2021,2022]:
    duplicate=e[(e.年份==y)&(e.地区=='山西')]
    assert len(duplicate)==2 and not ((e.年份==y)&(e.地区=='江西')).any()
    cand=duplicate.index[abs(duplicate.iloc[:,3]-g.loc[y,'江西'])<.01]
    assert len(cand)==1
    e.loc[cand,['code','地区','处理']]=[360000,'江西','推定改标，省年鉴总量吻合至0.01，分项未独立确认']
allidx=pd.MultiIndex.from_product([provs,range(2013,2023)],names=['地区','年份'])
z=e.set_index(['地区','年份']).reindex(allidx)
z['省年鉴总量']=g.loc[2013:2022,provs].T.to_numpy().ravel()
z['处理']=z.处理.fillna('全行缺，隔离')
z['总量状态']=np.select([z.能源消费总量_万吨标准煤.isna(),z.省年鉴总量.isna(),abs(z.能源消费总量_万吨标准煤-z.省年鉴总量)>.05],['能源年鉴缺','省年鉴缺','两版差超0.05'],default='两版接近')
z.to_csv(q/'备用总量隔离核对.csv',encoding='utf-8-sig')
print(z.总量状态.value_counts())
sample=pd.read_excel(one('*（样本数据）.xlsx'))
a=sample[(sample.地区=='安徽')&(sample.年份==2020)&(sample['项 目']=='四.终端消费量')].iloc[0]
b=pd.read_csv(q/'能源逐格.csv')
r=b[(b.province=='安徽')&(b.year==2020)&(b.j==6)].iloc[0]
assert pd.isna(a.iloc[15]) and r.公众号实物量==0 and np.isclose(r.清单实物量,a.iloc[13]+a.iloc[14])
print('安徽2020其他煤气',a.iloc[13],a.iloc[14],r.清单实物量)
s=b[b.公众号格.notna()&b.清单格.notna()]
s.groupby(['year','判定']).size().unstack(fill_value=0).to_csv(q/'公众号差异年表.csv',encoding='utf-8-sig')
print(s.判定.value_counts())
