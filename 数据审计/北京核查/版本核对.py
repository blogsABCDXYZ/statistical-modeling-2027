from pathlib import Path
import pandas as pd,hashlib,zipfile,numpy as np
b=Path(__file__).resolve().parent;r=b.parents[1];p=r/'同口径2013_2023'
from 上轮快照 import frozen
if p.name=='同口径2013_2023':p=frozen()
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
g=b.parent/'资本补证';i=b.parent/'投入敏感性'
assert all(sha(p/a)==h for a,h in pd.read_csv(p/'核查/文件指纹.csv').values)
assert all(sha(g/a)==h for a,h in pd.read_csv(g/'文件指纹.csv').values)
for row in pd.read_csv(b/'年鉴来源.csv').itertuples():assert sha(b/'年鉴'/row.本地文件)==row.指纹
assert len(pd.read_csv(p/'核查/核验结果.csv'))>=46
main=pd.read_csv(p/'面板/省级面板_燃烧估计_2013_2023.csv')
ref=pd.read_csv(b/'各省效率修订.csv').query("规模=='VRS'").reset_index(drop=True)
assert main[['province','year']].equals(ref[['province','year']]) and np.allclose(main.eff,ref.新,atol=1e-8,rtol=0)
f=pd.read_csv(p/'面板/第一阶段_燃烧估计.csv').query("2014<=year<=2021").reset_index(drop=True)
u=pd.read_csv(b/'DEARun北京修订八期.csv')
assert u[['province','year']].equals(f[['province','year']]) and np.allclose(u.iloc[:,2:],f.iloc[:,2:],rtol=1e-11)
print('通过',len(main),len(f))

