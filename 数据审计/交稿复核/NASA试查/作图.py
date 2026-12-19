from pathlib import Path
import pandas as pd
import seaborn as sns
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
sns.set_context('talk')
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
p=Path(__file__).resolve().parent
df=pd.read_csv(p/'相邻年变化.csv')
fig,axs=plt.subplots(1,3,figsize=(15,6.2),sharey=True)
fig.subplots_adjust(left=.072,right=.984,top=.73,bottom=.16,wspace=.095)
teal='#006F73';red='#B24D22';ink='#172E40'
fig.text(.026,.915,'五省夜间灯光年均辐亮度同比变化',fontsize=24,color=ink)
fig.text(.026,.845,'各省均值按同一省界计算，横轴单位为 %。连线表示两套产品的增速差。',fontsize=15,color='#435969')
fig.legend(handles=[Line2D([],[],ls='',marker='o',color=teal,label='EOG',markersize=10),Line2D([],[],ls='',marker='D',color=red,label='NASA',markersize=9)],ncol=2,loc='upper right',frameon=False,bbox_to_anchor=(.985,.984),handletextpad=.15,columnspacing=.9)
for ax,y in zip(axs,[2017,2022,2023]):
    sub=df[df.year==y]
    ax.set_title(str(y)+' 年',fontsize=20,color=ink,pad=12)
    ax.set(xlim=(-4,28),ylim=(-.5,4.5),xticks=[0,5,10,15,20,25],yticks=range(5),yticklabels=sub.province.tolist()[::-1])
    ax.tick_params(length=0,labelsize=15,labelcolor=ink,pad=8)
    ax.grid(axis='x',lw=.8,color='#E0E6E9')
    ax.axvline(0,c='#8C9EAA',lw=1)
    for i,(l,r) in enumerate(zip(sub.EOG同比_pct,sub.NASA同比_pct)):
        b=4-i
        ax.plot([l,r],[b,b],c='#AABBC5',lw=2.5,zorder=2)
        for x,side,col,s in [(l,l<r,teal,'o'),(r,r<l,red,'D')]:
            ax.scatter(x,b,color=col,s=80,marker=s,zorder=4)
            ax.annotate(f'{x:.1f}',(x,b),xytext=(-8 if side else 8,0),textcoords='offset points',ha='right' if side else 'left',va='center',fontsize=14,color=col,zorder=5)
fig.text(.026,.028,'数据来源为 EOG VNL 年度掩膜均值和 NASA Black Marble VNP46A4.002 全角度无积雪合成。每组均与上年比较。',color='#435969',fontsize=13)
fig.savefig(p/'五省增速对照.png',dpi=170)

