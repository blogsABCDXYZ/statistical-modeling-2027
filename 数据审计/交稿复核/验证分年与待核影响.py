"""按年份原样拆分留出表。只检查数据，比较现有三种负项处理次序。"""
from pathlib import Path
import pandas as pd,numpy as np
p=Path(__file__).resolve().parent
r=p.parents[1]/'同口径2013_2023'
def read(path):return pd.read_csv(path,dtype=str,keep_default_na=False)
a=read(r/'面板/验证_燃烧估计.csv')
keys=['province','year']
assert len(a)==60 and not a.duplicated(keys).any() and not a.eq('').any().any()
outputs=[]
for y in ('2022','2023'):
    out=p/f'验证_{y}_燃烧估计.csv'
    rows=a[a.year==y]
    assert len(rows)==30
    rows.to_csv(out,index=False,encoding='utf-8-sig')
    outputs.append(read(out))
pd.testing.assert_frame_equal(pd.concat(outputs).sort_values(keys).reset_index(drop=True),a.sort_values(keys).reset_index(drop=True))
z=pd.read_csv(r/'核查/排放边界桥接.csv')
z=z[z.year.isin([2022,2023])].copy()
for c in ['合并后截零Mt','分项非负上情景Mt']:
    z[c+'相对主表_pct']=(z[c]/z.排放估计Mt-1)*100
assert np.allclose(z.sort_values(keys).排放估计Mt,pd.read_csv(r/'面板/验证_燃烧估计.csv').sort_values(keys).Carbon)
cols=keys+['待核燃料','排放估计Mt','合并后截零Mt','分项非负上情景Mt']+list(z.columns[-2:])
z=z[cols]
z.to_csv(p/'留出期负项处理差异.csv',encoding='utf-8-sig',index=False)
print(z[z.待核燃料.notna()].round(5).to_string(index=False))
print(z.groupby('year')[cols[3:6]].sum())
