"""将 2022 年月图校正仅当作事后实验。禁止把拟合于验证年份的参数写入正式面板。"""
from 暗区 import save,p
import numpy as np,pandas as pd
src=pd.read_csv(p/'年度全省候选.csv')
provs=src[src.year==2021].sort_values('代码').province.tolist()
train=provs[::2]
data=pd.concat([pd.read_csv(q) for q in sorted((p/'分月').glob('*.csv'))],ignore_index=True)
assert data.shape[0]==39*8*30
assert data.groupby(['province','历史常亮','亮于2021','低纬']).像元数.nunique().max()==1
base=data.groupby(['province','year','month'])[['辐亮度和','像元数','正值数']].sum()
base['全省均值']=base.辐亮度和/base.像元数
tomatch=base.xs(0,level='month').sort_index()
match=src[src.year>=2021].set_index(['province','year']).sort_index()
assert np.allclose(tomatch.全省均值,match.原均值,rtol=1e-8,atol=1e-10)
assert np.array_equal(tomatch.正值数,match.原正值数)
save(base.reset_index(),'逐省月均及年图')
schemes={'全部12月':list(range(1,13)),'剔除8月':[x for x in range(1,13) if x!=8],'剔除7和8月':[x for x in range(1,13) if x not in [7,8]],'同8个月':[1,2,3,4,6,10,11,12]}
regions={'全省':np.ones(len(data),bool),'历史亮区':data.历史常亮==1,'2021亮区':data.亮于2021==1,'北纬33度以南历史亮区':(data.历史常亮==1)&(data.低纬==1),'北纬33度以北历史亮区':(data.历史常亮==1)&(data.低纬==0)}
rows=[]
for name,mask in regions.items():
    tmp=data[mask].groupby(['province','year','month'])[['像元数','辐亮度和']].sum()
    tmp=tmp[tmp.像元数>=1000]
    for (pr,y),u in tmp.groupby(level=[0,1]):
        vals=(u.辐亮度和/u.像元数).droplevel([0,1])
        assert len(vals)==13
        rows.append(dict(province=pr,year=y,分区=name,像元数=int(u.像元数.iloc[0]),分组='拟合' if pr in train else '空间留出',年图=vals[0],**{k:vals.loc[v].mean() for k,v in schemes.items()}))
df=pd.DataFrame(rows).sort_values(['分区','province','year'])
keys=['年图']+list(schemes)
for k in keys:
    df[k+'同比']=df.groupby(['分区','province'])[k].pct_change()*100
    df[k+'相对2021']=100*(df[k]/df.groupby(['分区','province'])[k].transform('first')-1)
save(df,'月图重组对照')
labels=[k+'同比' for k in keys]
print(df[df.year>2021].groupby(['分区','year'])[labels].median().round(3).to_string())
agg=df[df.year>2021].groupby(['分区','year'])[labels].median().reset_index()
agg['省数']=df[df.year>2021].groupby(['分区','year']).size().values
save(agg,'同月合成中位数')
# 各省 2021 基数先归一；中位对数差转回年度乘数。
candidates=[];summ=[]
for reg in ['历史亮区','全省','2021亮区']:
    for sch in schemes:
        z=df[(df.分区==reg)&(df.year>=2022)].copy()
        fit=z[(z.year==2022)&(z.分组=='拟合')]
        shift=np.exp(np.median(np.log((100+fit[sch+'相对2021'])/(100+fit.年图相对2021))))
        z['备选因子']=shift
        z['原年图累计增幅']=z.年图相对2021
        z['目标累计增幅']=z[sch+'相对2021']
        z['候选年图累计增幅']=(100+z.年图相对2021)*shift-100
        z['原差']=z.原年图累计增幅-z.目标累计增幅
        z['候选差']=z.候选年图累计增幅-z.目标累计增幅
        z['原同比差']=z.年图同比-z[sch+'同比']
        z['仅改2022同比差']=(100+z.年图同比)*np.where(z.year==2022,shift,1/shift)-100-z[sch+'同比']
        if reg=='历史亮区' and sch=='同8个月':candidates=z.copy()
        for (yr,split),a in z.groupby(['year','分组']):
            summ.append(dict(分区=reg,月份=sch,year=yr,分组=split,备选因子=shift,
                 原累计MAE=a.原差.abs().mean(),候选累计MAE=a.候选差.abs().mean(),
                 原同比MAE=a.原同比差.abs().mean(),仅改2022同比MAE=a.仅改2022同比差.abs().mean(),
                 累计改善省数=int((a.原差.abs()>a.候选差.abs()).sum()),累计改善中位数=(a.原差.abs()-a.候选差.abs()).median()))
    assert len(z)==60
save(candidates,'2022因子逐省试验')
s=pd.DataFrame(summ)
save(s,'2022因子检验')
print(s.query('分组=="空间留出" or (分区=="历史亮区" and 月份=="同8个月")').round(4).to_string(index=False))
# 全省应用同一倍率时对原始省际亮度同比的机械影响。此文件不并入任何面板。
f=candidates.备选因子.iloc[0]
x=df[(df.分区=='全省')].copy()
x['按历史亮区因子改后']=x.年图*np.where(x.year==2021,1,f)
x['若持续改后同比']=x.groupby('province').按历史亮区因子改后.pct_change()*100
x['若仅改2022同比']=(100+x.年图同比)*np.where(x.year==2022,f,1/f)-100
save(x,'2022全省模拟')

