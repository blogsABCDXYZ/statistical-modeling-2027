from pathlib import Path
import pandas as pd,numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
sns.set_context('talk')
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
p=Path(__file__).resolve().parent
b=pd.read_csv(p/'五省中位数.csv')
d=pd.read_csv(p/'像元一致性.csv')
fig,(ax,ay)=plt.subplots(1,2,figsize=(15,6.6))
fig.subplots_adjust(left=.062,right=.977,top=.70,bottom=.19,wspace=.23)
ink='#163547';colors=['#00716C','#4663AE','#BF571D']
fig.text(.028,.904,'五省同位置夜间灯光对照',color=ink,size=25)
fig.text(.028,.827,'按固定样带取样。左图为各省样本均值同比的中位数，右图合并五省中两套产品均为正的像元。',color=ink,size=15)
for a in (ax,ay):
    a.tick_params(length=0,pad=8,colors=ink,labelsize=15)
    a.grid(axis='y',color='#E3E9ED',lw=.8)
    a.set_axisbelow(True)
ax.set_title('三套产品的灯光增幅（%）',color=ink,pad=19,size=18)
for j,label in enumerate(['EOG','Zenodo','NASA']):
    v=b[label+'同比']; x=np.arange(3)+(j-1)*.26
    rect=ax.bar(x,v,width=.23,label=label,color=colors[j])
    ax.bar_label(rect,fmt='%.1f',padding=4,fontsize=14,color=ink)
ax.set_xticks(np.arange(3),b.year.astype(str))
ax.set_ylim(0,b[['EOG同比','Zenodo同比','NASA同比']].max().max()*1.23)
ax.legend(frameon=False,ncol=3,loc='upper right',bbox_to_anchor=(2.27,1.61),fontsize=15,handlelength=1.1,columnspacing=1.2)
ay.set_title('Zenodo 与 EOG 正值完全相同的比例（%）',color=ink,pad=19,size=18)
y=np.arange(5)
v=d['双方正值一致率_pct']
ay.barh(y,100,color='#E9EFF8',height=.44)
ay.barh(y,v,color=colors[1],height=.44)
ay.set_yticks(y,d.year.astype(str));ay.set_xlim(0,102);ay.invert_yaxis();ay.grid(False)
for k,num in enumerate(v):ay.text(98,k,f'{num:.3f}%',va='center',ha='right',fontsize=15,color='white')
fig.text(.028,.049,'数据来源为 Zenodo CNVIIRS、EOG VNL 和 NASA Black Marble VNP46A4.002。图中数值仅代表匹配样本。',size=13,color='#526573')
fig.savefig(p/'三源试查.png',dpi=145)

