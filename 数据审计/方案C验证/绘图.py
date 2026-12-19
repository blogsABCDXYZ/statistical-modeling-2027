from pathlib import Path
import matplotlib as mpl,matplotlib.pyplot as plt,numpy as np,pandas as pd,seaborn as sns
b=Path(__file__).resolve().parent
sns.set_context('talk')
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False})
d=pd.read_csv(b/'分期均值排名.csv').query("期间=='十年'").sort_values('B名次').reset_index(drop=True)
t=pd.read_csv(b/'误差汇总.csv').set_index(['窗口','方案'])
color=['#ad5b32','#39577e','#007867']
dark='#172f49';muted='#495e72'
fig=plt.figure(figsize=(14.6,13.8),facecolor='white')
def text(x,y,s,size=15,c=dark,**kw):fig.text(x,y,s,fontsize=size,color=c,**kw)
text(.046,.949,'投资估算误差与碳排放效率排名',28)
for j,l in enumerate(['A   全部从 2017 年外推','B   年鉴优先，缺口用本省固投增速','C   年鉴优先，缺口用两种增速加权']):
 text([.05,.316,.644][j],.907,l,16,color[j])
text(.048,.858,'01   留出样本的平均绝对百分比误差',18)
for i,(tag,cap) in enumerate([('留一省训练期','留一省   13 省 39 项'),('时间留出','跨年留出   5 省 8 项')]):
 for j,(field,label,limit) in enumerate([('投资MAPE','投资',24),('存量MAPE','条件存量',11.8)]):
    ax=fig.add_axes([.064+.238*(i*2+j),.705,.208,.096])
    ax.set_ylim(2.5,-.6);ax.set_xlim(-.12*limit,limit);ax.axis('off')
    ax.set_title(cap+'  /  '+label,fontsize=14.1,color=muted,pad=7)
    for idx,n in enumerate('ABC'):
        z=t.loc[(tag,n),field]
        ax.barh(idx,z,height=.51,color=color[idx])
        ax.text(-limit*.05,idx,n,color=color[idx],va='center',ha='center',size=14)
        ax.text(z+limit*.025,idx,f'{z:.2f}%',va='center',size=14,color=dark)
text(.048,.669,'02   2014—2023 年各省平均效率与名次',18)
for side in range(2):
 ax=fig.add_axes([.039+.48*side,.103,.448,.512])
 ax.set_xlim(0,1);ax.set_ylim(14.8,-.95);ax.axis('off')
 for pos,s in zip([.089,.28,.44,.60,.77,.94],['省份','A 均值','B 均值','C 均值','B 名次','C 名次']):ax.text(pos,-.75,s,size=14,va='center',ha='center',color=muted)
 for j,(_,v) in enumerate(d.iloc[side*15:side*15+15].iterrows()):
    moved=v.B名次!=v.C名次
    ax.axhspan(j-.43,j+.43,color='#e2f3ef' if moved else ('#f3f6fa' if j%2==0 else 'white'),lw=0)
    for col,(pos,s) in enumerate(zip([.089,.28,.44,.60,.77,.94],[v.province,*[f'{v[n]:.4f}' for n in 'ABC'],int(v.B名次),int(v.C名次)])):
        ax.text(pos,j,s,ha='center',va='center',size=15,color=([dark,*color,dark,color[2] if moved else dark])[col])
    if moved:ax.text(.856,j,'→',ha='center',va='center',size=14,color=color[2])
text(.048,.073,'浅绿色标示 B 和 C 的十年均值排名不同。留一省时被遮省份缺少后期金额，A 与 B 的递推相同。',14,muted)
text(.048,.043,'跨年留出不使用 2022—2023 年省级目标值训练，允许使用当年已公布的增速。存量以已知投资递推值为参照。',14,muted)
fig.savefig(b/'三方案比较.png',dpi=155)

