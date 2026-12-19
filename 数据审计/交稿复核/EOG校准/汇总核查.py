"""逐省对照、原文件与候选面板一致性及报告内链。"""
from 暗区 import p,root,save
import numpy as np,pandas as pd,re,hashlib
d=pd.read_csv(p/'年度全省候选.csv')
m=pd.read_csv(p/'2022全省模拟.csv')
rows=[]
for prov,x in d.groupby('province'):
    a=x.set_index('year')
    z=m[m.province==prov].set_index('year')
    item=dict(province=prov,月份试验分组=z.loc[2022,'分组'])
    for y in [2017,2022,2023]:
        item[f'{y}原同比']=a.loc[y,'原均值同比']
        item[f'{y}扣背景同比']=a.loc[y,'候选均值同比']
        if y>2017:
            item[f'{y}同8个月同比']=z.loc[y,'同8个月同比']
            item[f'{y}仅调2022同比']=z.loc[y,'若仅改2022同比']
            item[f'{y}两年均调同比']=z.loc[y,'若持续改后同比']
    rows.append(item)
save(rows,'30省校准前后同比')
assert len(rows)==30
path=p/'正式更新前_未校准基准.csv'
src=pd.read_csv(path,dtype=str,keep_default_na=False)
def load(period):return pd.read_csv(p/'候选面板'/f'仅校准2017起灯光_{period}.csv',dtype=str,keep_default_na=False)
dst=load('2013_2023')
assert dst.columns.equals(src.columns) and len(dst)==330
cols=['ntl','lntl','lntl_1','HHI']
assert src.drop(columns=cols).equals(dst.drop(columns=cols))
for name,year in zip(cols,[2017,2017,2018,2017]):
    before=dst.year.astype(int)<year
    assert src[name][before].equals(dst[name][before])
for label,period in [('建模','2014_2021'),('验证','2022_2023')]:
    assert dst[dst.用途==label].reset_index(drop=True).equals(load(period))
assert len(pd.read_csv(p/'月图校验.csv'))+len(pd.read_csv(p/'换版前校验.csv'))==48
for ref in re.findall(r'\]\(([^)]+)\)',(p/'灯光断点复核.md').read_text(encoding='utf-8-sig')):
    if not ref.startswith('https://'):assert (p/ref).exists(),ref
print('30省对比表、330行面板、分表及报告链接已核对')
print(pd.DataFrame(rows).median(numeric_only=True).round(4))

