from pathlib import Path
import numpy as np
import openpyxl as xl
import pandas as pd
folder=Path(__file__).resolve().parent
base=folder.parents[1]
r=base/'重建2013_2023/核查'
paths=pd.read_csv(r/'清单来源.csv')
pr=dict(pd.read_csv(r/'排放.csv')[['sheet','province']].values)
fuels=pd.read_csv(r/'折标系数对照.csv')
rows=[]; extra=[]; distribution={}; changes=[]
for y in range(2013,2024):
    books=[xl.load_workbook(base/paths.loc[(paths.年份==y)&(paths.类别==k),'相对路径'].iat[0],read_only=True,data_only=True) for k in ['能源','排放']]
    for s in books[0]:
        if s.title=='NOTE':continue
        p=pr[s.title]
        v=list(s.values)
        w=list(books[1][s.title].values)
        extra.append([p,y,w[3][21],w[3][22]])
        for j in range(1,18):
            t=fuels.iloc[j-1]
            assert v[0][j].strip()==t.ceads_field and w[0][j].strip().replace('_','')==t.ceads_field.replace('_','')
            rows.append([p,y,t.chinese_name,t.input_unit,v[2][j],v[53][j],v[54][j],v[64][j],v[66][j],w[3][j],w[3][22]])
            for kind,vs in [('能源',v[3:50]),('排放',w[4:51])]:
                vec=np.array([rr[j] for rr in vs],float)
                k=(p,t.chinese_name,kind)
                if k in distribution and (vec>0).sum()>=3 and min(vec.sum(),distribution[k].sum())>0:
                    last=distribution[k]
                    changes.append([p,y,t.chinese_name,kind,(vec>0).sum(),np.max(abs(vec/vec.sum()-last/last.sum()))])
                distribution[k]=vec
    for book in books:book.close()
def save(a,name):a.to_csv(folder/(name+'.csv'),index=False,encoding='utf-8-sig')
a=pd.DataFrame(rows,columns='省 年 品种 实物量单位 终端 发电 供热 第65行 非能源用途 燃料排放 范围一'.split()).sort_values(['省','品种','年'])
a['用量筛查值']=a.终端+a.发电+a.供热
a['比值']=a.燃料排放/a.用量筛查值.where(a.用量筛查值>0)
for col in ['比值','用量筛查值','燃料排放','范围一']:
    a['上年'+col]=a.groupby(['省','品种'])[col].shift()
a['比值倍数']=a.比值/a.上年比值.where(a.上年比值>0)
a['用量倍数']=a.用量筛查值/a.上年用量筛查值.where(a.上年用量筛查值>0)
a['排放变化']=a.燃料排放-a.上年燃料排放
a['筛查命中']=a.用量倍数.between(.5,2)&((a.比值倍数<.1)|(a.比值倍数>10))&(a.排放变化.abs()>=1)
save(a,'燃料与排放交叉')
b=a[a.筛查命中].sort_values('排放变化')
save(b,'跨表异常候选')
print('命中',len(b),b.groupby(['年','品种']).size().to_dict())
print(b[['省','年','品种','用量倍数','上年燃料排放','燃料排放','比值倍数']].round(5).head(18).to_string(index=False))
print(a.query('品种=="其他煤气"').groupby('年')[['燃料排放','终端','发电','供热']].sum().round(2))
proc=pd.DataFrame(extra,columns=['省','年','过程排放','范围一']).sort_values(['省','年'])
proc['上年过程排放']=proc.groupby('省').过程排放.shift()
proc['与上年相同至百万分之一Mt']=(proc.过程排放-proc.上年过程排放).abs()<1e-6
print(proc.groupby('年').与上年相同至百万分之一Mt.sum().to_dict())
save(proc,'工业过程跨年')
dist=pd.DataFrame(changes,columns=['省','年','品种','类别','正部门数','部门份额最大绝对变化'])
dist['同上年比例']=dist.部门份额最大绝对变化<1e-8
print(dist.groupby(['年','类别']).同上年比例.agg(['sum','count']).tail(8))
save(dist,'分部门份额跨年')

risk=proc[['省','年','与上年相同至百万分之一Mt']].copy()
risk['异常燃料']=risk.set_index(['省','年']).index.map(b.groupby(['省','年']).品种.agg('、'.join).to_dict()).fillna('')
risk['浙江负值']=(risk.省=='浙江')&(risk.年==2015)
risk['资本口径']=np.select([risk.年>=2020,risk.年>=2018],['投资外推、CPI代理','投资外推'],'历史投资底表')
risk['灯光处理']=risk.年.map({2013:'滞后缺自然年',2017:'校准变化',2022:'产品版本切换'}).fillna('')
risk['排放及标签判断']=np.select([risk.年==2023,risk.异常燃料.ne(''),risk.浙江负值],['2023跨年可比性待核','单项排放待核，进入建模参比','终端分项负值待核'],default='未触发本次三类异常，仍依赖估算假设')
save(risk,'逐省年风险标记')
assert len(risk)==330 and len(b)==42

