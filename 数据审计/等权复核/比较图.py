import numpy as np,pandas as pd,seaborn as sns,matplotlib as mpl
from matplotlib import pyplot as plt
from pathlib import Path
b=Path(__file__).resolve().parent
sns.set_context('talk')
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False})
d=pd.read_csv(b/'三十省核心对照.csv')
fig=plt.figure(figsize=(16,15),facecolor='white')
dark='#19364b';cc=['#395a80','#ad5939','#007569']
def txt(x,y,s,size=16,c=dark,**kw):fig.text(x,y,s,fontsize=size,color=c,**kw)
txt(.043,.948,'三种投资补缺方法对资本存量、效率和排名的影响',28)
for x,l,c in zip([.046,.34,.635],['B   采用本省固投增速','C   根据历史数据估计权重','固定等权   本省与全国各占 50%'],cc):txt(x,.91,l,17,c)
txt(.045,.868,'各省按固定等权的十年平均效率排序。资本存量取 2023 年，效率及名次取 2014—2023 年。',16)
ax=fig.add_axes([.038,.115,.93,.715])
ax.set_ylim(29.65,-1.95);ax.set_xlim(0,1);ax.axis('off')
for x,l in zip([.05,.252,.575,.867],['省份','资本存量相对 B 的变化','碳排放效率均值','省际排名']):
 ax.text(x,-1.97,l,ha='center',fontsize=18,color=dark)
for pos,l,c in zip([.105,.205,.305,.405],['0%','4%','8%','12%'],[dark]*4):
 ax.text(pos,-.83,l,ha='center',fontsize=14,color=dark)
 ax.vlines(pos,-.53,29.6,color='#dae4eb' if pos!=.105 else '#9aabb7',lw=.9)
for off,step in [(.475,.098),(.775,.09)]:
 for j,n in enumerate(['B','C','等权']):ax.text(off+j*step,-.83,n,color=cc[j],fontsize=16,ha='center')
for i,v in d.iterrows():
 if i%2==0:ax.axhspan(i-.46,i+.46,facecolor='#f2f6f9',lw=0,zorder=-2)
 ax.text(.05,i,v.province,fontsize=16,ha='center',va='center',color=dark)
 change=v['2023年等权比B存量变化pct']
 diff=(v['2023年C存量']/v['2023年B存量']-1)*100
 ax.barh(i,.025*change,left=.105,height=.41,color='#55ab9f' if change>=0 else '#ce957d',zorder=3)
 ax.scatter(.105+.025*diff,i,color=cc[1],s=24,zorder=4)
 for j,n in enumerate(['B','C','等权']):
    ax.text(.475+j*.098,i,f"{v[n+'效率']:.4f}",ha='center',va='center',fontsize=15,color=cc[j])
    if j==2 and v.B排名!=v.等权排名:ax.add_patch(mpl.patches.Rectangle((.925,i-.4),.062,.80,facecolor='#d8eee8',lw=0))
    ax.text(.775+j*.09,i,int(v[n+'排名']),ha='center',va='center',fontsize=15,color=cc[j])
for x in [.445,.725]:ax.vlines(x,-1.6,29.45,color='#d6e0e6',lw=1)
txt(.048,.078,'条形表示固定等权的资本存量变化，圆点表示 C 的变化。名次底色标出固定等权与 B 不同的省份。',15)
txt(.048,.045,'只调整 131 个需外推的省年。模型采用可变规模报酬，参照期为 2014—2021 年。',15)
fig.savefig(b/'等权与BC对照.png',dpi=160)

