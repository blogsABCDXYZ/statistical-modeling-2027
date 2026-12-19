from pathlib import Path
import pandas as pd,numpy as np,sys
from scipy.optimize import linprog
b=Path(__file__).resolve().parent
sys.path.insert(0,str(b.parent/'北京核查'))
from 独立复算 import score
rows=[]
for tag,f in [('原',b/'本轮基准.csv'),('新',b.parents[1]/('省级资本暂存' if '--stage' in sys.argv else '同口径2013_2023')/'面板/省级面板_燃烧估计_2013_2023.csv')]:
 d=pd.read_csv(f)
 cols=['Population','Capital','energy_total','GDP_constant','Carbon']
 for y in range(2014,2024):
    mask=d.province.eq('湖南')&d.year.eq(y)
    tgt=d.loc[mask,cols].to_numpy()[0]
    t=d[d.year.between(2014,2021)&~mask]
    a=t[cols].values/tgt
    z=a[:,[0,2,3,4]]*[1,1,-1,1]
    opt=linprog(a[:,1],A_ub=z.T,b_ub=[1,1,-1,1],A_eq=np.ones((1,len(a))),b_eq=[1],method='highs')
    assert opt.success
    ref=','.join('%s%d %.5f'%(t.iloc[i].province,t.iloc[i].year,opt.x[i]) for i in np.flatnonzero(opt.x>1e-8))
    v=score(a,True)
    assert abs(v-d[mask].eff.item())<1e-7 and ((opt.fun>1)==(v>1))
    rows.append([tag,y,tgt[1],opt.fun*tgt[1],100*(opt.fun-1),v,ref])
t=pd.DataFrame(rows,columns='版本 year 湖南存量 满足其余约束所需最低资本 相对实有高出百分数 超效率 最低资本组合'.split())
t.to_csv(b/'湖南前沿约束.csv',index=False,encoding='utf-8-sig')
print(t.query('year==2014').to_string(index=False))
prev=pd.DataFrame({'year':range(2012,2019),'2019版固定资本':[11850.16,13515.50,14156.28,14779.84,15814.56,17159.52,18437.88]})
v=pd.read_csv(b/'年鉴原页及构成复核.csv').query("province=='湖南'")
h=prev.merge(v[['year','固定资本形成总额','名义投资']].rename(columns={'固定资本形成总额':'2020版固定资本','名义投资':'本轮前金额'}))
h['版次变动_pct']=100*(h['2020版固定资本']/h['2019版固定资本']-1)
h.to_csv(b/'湖南年鉴两版核对.csv',index=False,encoding='utf-8-sig')
