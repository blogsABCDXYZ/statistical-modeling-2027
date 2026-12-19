from pathlib import Path
import pandas as pd, numpy as np
p=Path(__file__).resolve().parent
r=p.parents[1]/'同口径2013_2023'
a=pd.read_csv(r/'核查/燃料逐项.csv')
a['发电供热燃烧PJ']=a.净发电供热.clip(lower=0)*a.每原单位PJ
a['终端燃烧PJ']=a.原始终端燃烧.clip(lower=0)*a.每原单位PJ
a['剔除非能源PJ']=np.minimum(a.非能源,a.终端)*a.每原单位PJ
keys=['province','year']
z=a.groupby(keys)[['发电供热燃烧PJ','终端燃烧PJ','剔除非能源PJ','PJ']].sum()
assert np.allclose(z.PJ,z.发电供热燃烧PJ+z.终端燃烧PJ)
z['燃烧中发电供热占比_pct']=100*z.发电供热燃烧PJ/z.PJ
z['化石终端中扣非能占比_pct']=100*z.剔除非能源PJ/(z.剔除非能源PJ+z.终端燃烧PJ)
z=z.join(pd.read_csv(r/'核查/排放边界桥接.csv').set_index(keys)[['原W4','原工业过程Mt','原燃料排放Mt','排放估计Mt']])
z['工业过程占W4_pct']=100*z.原工业过程Mt/z.原W4
z.to_csv(p/'能源与排放边界逐省年.csv',encoding='utf-8-sig')
for y in (2022,2023):
 u=z.xs(y,level=1)
 print(y,u.发电供热燃烧PJ.sum()/u.PJ.sum(),u.原工业过程Mt.sum()/u.原W4.sum(),u.剔除非能源PJ.sum()/(u.剔除非能源PJ+u.终端燃烧PJ).sum())
 print(u.loc[['内蒙古','广东','北京'],['燃烧中发电供热占比_pct','化石终端中扣非能占比_pct','工业过程占W4_pct']].round(2))

