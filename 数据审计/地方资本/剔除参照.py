import pandas as pd,numpy as np,sys
from pathlib import Path
b=Path(__file__).resolve().parent;sys.path.insert(0,str(b.parent/'北京核查'))
from 独立复算 import calc
p=b.parents[1]/'同口径2013_2023'
rows=[]
for tag,path in [('原',b/'本轮基准.csv'),('新',p/'面板/省级面板_燃烧估计_2013_2023.csv')]:
 a=pd.read_csv(path)
 for v in '北京 上海 江苏 海南 广东 青海 天津 湖南'.split():
    d=a[(a.province!=v)&(a.year>=2014)].reset_index(drop=True)
    e=calc(d[['year','province','Population','Capital','energy_total','GDP_constant','Carbon']],True)
    assert np.isfinite(e).all()
    diff=e-d.eff
    rank=pd.Series(e).round(8).groupby(d.year).rank(method='min',ascending=False)-d.eff.round(8).groupby(d.year).rank(method='min',ascending=False)
    rows.append([tag,v,len(d),diff.abs().gt(1e-7).sum(),diff.abs().mean(),diff.abs().max(),rank.ne(0).sum(),rank.abs().max()])
out=pd.DataFrame(rows,columns='版本 移出省 其余省年 效率改变 平均绝对影响 最大绝对影响 其余省份名次变化 最大移位'.split())
out.to_csv(b/'逐省剔除参照.csv',index=False,encoding='utf-8-sig')
print(out.round(5).to_string(index=False))
