from pathlib import Path
import matplotlib as mpl,matplotlib.pyplot as plt,numpy as np,pandas as pd,seaborn as sns
b=Path(__file__).resolve().parent
sns.set_context('talk')
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False})
z=pd.read_csv(b/'十年均值与排名.csv').query("规模=='VRS'").reset_index(drop=True)
h=pd.read_csv(b/'逐年投入变化.csv').pivot(index='province',columns='year',values='证据类别').loc[z.province,2018:]
fig=plt.figure(figsize=(15,14.8),facecolor='white')
fig.text(.045,.957,'地方年鉴修订前后，各省效率与投资来源',size=27,color='#122941')
fig.text(.045,.923,'2014—2023 年十年均值，按修订后效率排序。排名升降按原名次减新名次计算。',fontsize=16,color='#39566a')
ax,bx,cx,dx=[fig.add_axes([x,.112,w,.744]) for x,w in [(.105,.325),(.46,.126),(.627,.129),(.797,.158)]]
for a in [ax,bx,cx,dx]:
 a.set_ylim(29.5,-.5);a.set_yticks([]);a.set_xticks([])
 for spine in a.spines.values():spine.set_visible(False)
 for i in range(1,30,2):a.axhspan(i-.5,i+.5,color='#f3f6f9',zorder=0)
ax.set_xlim(0,1.06);ax.set_xticks([0,.25,.50,.75,1]);ax.tick_params(labelsize=14,length=0)
ax.grid(axis='x',color='#d8e0eb',lw=.7)
ax.set_yticks(range(30),z.province)
bx.set_xlim(0,1);cx.set_xlim(0,1);dx.set_xlim(-.5,5.5)
colors={'年鉴原表':'#00776c','年鉴索引':'#68b6ac','日均推算':'#d48b28','增速外推':'#d5dce6'}
for a,l in zip([ax,bx,cx,dx],['效率均值','效率变化','名次变化','投资来源']):
 a.set_title(l,fontsize=18,color='#193653',pad=18,loc='center')
for i,d in z.iterrows():
 c='#006c64' if d.变动>1e-7 else '#b84b30' if d.变动< -1e-7 else '#647484'
 ax.plot([d.原,d.新],[i,i],lw=2,color=c,zorder=2)
 ax.scatter(d.原,i,facecolors='white',edgecolors='#687c92',s=94,lw=1.5,zorder=3)
 ax.scatter(d.新,i,s=32,color='#122941',zorder=4)
 bx.text(.5,i,f'{d.变动:+.4f}' if abs(d.变动)>=.00005 else '≈ 0',ha='center',va='center',size=15,color=c)
 cx.text(.48,i,f'{d.原名次:2d}  →  {d.新名次:2d}',ha='center',va='center',size=15,color='#122941')
 for j,v in enumerate(h.iloc[i]):dx.add_patch(mpl.patches.Rectangle((j-.46,i-.39),.92,.78,facecolor=colors[v]))
dx.set_xticks(range(6),['18','19','20','21','22','23'],fontsize=13);dx.tick_params(length=0)
fig.text(.045,.058,'○  修订前      ●  修订后',fontsize=15,color='#193653')
for i,(n,c) in enumerate(colors.items()):
 x=.405+.136*i;fig.patches.append(mpl.patches.Rectangle((x,.057),.017,.014,transform=fig.transFigure,facecolor=c))
 fig.text(x+.022,.058,n,fontsize=14,color='#193653')
fig.text(.045,.022,'右侧为 2018—2023 年名义投资取值方式。资本存量均由永续盘存法估算。规模报酬可变，参照期固定为 2014—2021 年。',size=14,color='#39566a')
fig.savefig(b/'各省效率和投资来源.png',dpi=160)

