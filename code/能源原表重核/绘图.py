"""从复核结果直接生成独立图件，不读取或改写论文插图。"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.ticker import FormatStrFormatter
import seaborn as sns
from 核读 import ROOT

U=ROOT/'论文正文/第一至六章/能源口径复核'
OUT=U/'图'
OUT.mkdir(exist_ok=True)
navy='#18344D'
teal='#11796F'
ocean='#3D709D'
rust='#B0492B'
grey='#52697B'
grid='#DBE5E8'
sns.set_theme(style='white')
sns.set_context('talk')
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False,
    'text.color':navy,'axes.labelcolor':navy,'xtick.color':navy,'ytick.color':navy,
    'axes.edgecolor':'#AAC0CB','axes.linewidth':1,'svg.fonttype':'path','savefig.facecolor':'white'})
def save(fig,title):
    for ext in ('png','svg'):
        fig.savefig(OUT/(title+'.'+ext),dpi=200,bbox_inches='tight',pad_inches=.18,metadata={'Date':None} if ext=='svg' else {})
    plt.close(fig)
def origin():
    df=pd.read_csv(U/'330省年能源底表.csv')
    df['层']=np.select([df.取数层级.eq('A')&df.采用来源.ne('中国能源统计年鉴'),
                       df.取数层级.eq('A'),df.取数层级.eq('B'),df.取数层级.eq('C'),df.取数层级.eq('D')],[0,1,2,3,4],default=-1)
    pv=df.pivot(index='province',columns='year',values='层')
    names='北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 陕西 甘肃 青海 宁夏 新疆'.split()
    assert set(names)==set(pv.index) and len(pv)==30 and pv.min().min()>=0
    colors=['#D2EAE5','#6599BB','#2F4D76','#F3BF6C','#B64B2A']
    texts=['地方原表','全国原表','年鉴指标','其他文献','推算或约数']
    labels=['地','国','指','文','估']
    fig,axes=plt.subplots(1,2,figsize=(16,9.4))
    fig.subplots_adjust(left=.065,right=.989,bottom=.157,top=.824,wspace=.18)
    fig.text(.006,.947,'能源消费总量取自哪些资料？',size=25,fontweight='bold')
    fig.text(.006,.895,'按采用值的直接出处归类。竖线分隔历史保留年、2014—2022 年测算期和 2023 年留出期。',size=16,color=grey)
    for ax,sub in zip(axes,[names[:15],names[15:]]):
        v=pv.loc[sub].values
        ax.pcolormesh(v,cmap=ListedColormap(colors),vmin=-.5,vmax=4.5,edgecolors='white',linewidth=1.6)
        ax.invert_yaxis()
        ax.set_xticks(np.arange(11)+.5,pv.columns,fontsize=13.3)
        ax.set_yticks(np.arange(15)+.5,sub,fontsize=15)
        ax.xaxis.tick_top()
        ax.tick_params(axis='both',length=0,pad=6)
        for j in (1,10):ax.axvline(j,color=navy,lw=1.35)
        for (y,x),k in np.ndenumerate(v):
            ax.text(x+.5,y+.51,labels[k],ha='center',va='center',fontsize=12.8,color='white' if k in [2,4] else '#163D50')
        for spine in ax.spines.values():spine.set_visible(False)
    handles=[Patch(fc=c,label=f'{t}  {(df.层==i).sum()}') for i,(c,t) in enumerate(zip(colors,texts))]
    fig.legend(handles=handles,ncol=5,loc='lower center',bbox_to_anchor=(.5,.062),frameon=False,fontsize=15,handlelength=1.3,columnspacing=2)
    fig.text(.5,.019,'年鉴指标指知网逐行核读、EPS 同值的 12 项。其中国家与地方整表同值 8 项、较粗精度相符 1 项、版本不同 3 项。'.replace('其中国家与地方整表同值','其中与地方整表同值'),ha='center',fontsize=13.7,color=grey)
    save(fig,'01_省年来源')
def difference():
    d=pd.read_csv(U/'核对/电量与能源边界逐省年.csv')
    t=pd.read_csv(U/'复算明细/低碳信息分步拆分.csv').query("规模=='VRS'").set_index('能源')
    x,y=d.火电除以终端用电,d.燃烧除以全社会
    assert len(x)==len(y)==270 and t.总对数.nunique()==1
    fig,(a,b)=plt.subplots(1,2,figsize=(16.5,7.7),gridspec_kw={'width_ratios':[1.06,1]})
    fig.subplots_adjust(left=.073,right=.97,bottom=.224,top=.816,wspace=.4)
    for ax in (a,b):
        ax.spines[['top','right']].set_visible(False)
        ax.tick_params(length=4,labelsize=14,pad=5)
        ax.set_axisbelow(True)
    a.set_title('（a）两种能耗之比与发用电结构',loc='left',pad=22,size=19,fontweight='bold')
    a.grid(True,axis='both',color=grid,lw=.8)
    for mask,c in [(y<=1,teal),(y>1,rust)]:
        a.scatter(x[mask],y[mask],s=41,c=c,alpha=.77,edgecolors='white',linewidths=.55,zorder=3)
    a.axhline(1,color=grey,ls=(0,(6,4)),lw=1.3)
    a.text(.045,1.35,f'相关系数  {x.corr(y):.3f}',size=15)
    a.text(.045,1.255,f'{(y>1).sum()} 个省年的比值大于 1',size=15,color=rust)
    a.set(xlim=(0,1.55),ylim=(.4,1.45),xticks=np.arange(0,1.51,.3),yticks=np.arange(.4,1.41,.2))
    a.set_xlabel('本地火电量 / 终端用电量',labelpad=12,fontsize=16)
    a.set_ylabel('燃烧折标量 / 全社会能耗',labelpad=12,fontsize=16)
    for ax in (a.xaxis,a.yaxis):ax.set_major_formatter(FormatStrFormatter('%.1f'))
    b.set_title('（b）从等比排放换到清单排放',loc='left',pad=22,size=19,fontweight='bold')
    b.spines['left'].set_visible(False)
    b.tick_params(axis='y',length=0,labelsize=15)
    b.grid(axis='x',color=grid,lw=.8)
    b.set(xlim=(0,108),ylim=(-.65,1.79),xticks=np.arange(0,101,20))
    b.set_yticks([1,0],['燃烧能耗','全社会能耗'])
    b.set_xlabel('同年两省得分先后次序反转的次数',labelpad=12,fontsize=16)
    for i,k in zip([1,0],['燃烧能耗','全社会']):
        row=t.loc[k]; total=int(row.等比至清单);a1=int(row.其中燃烧量即可复现);a2=int(row.清单新增)
        assert a1+a2==total
        b.barh(i,a1,height=.39,color=ocean)
        b.barh(i,a2,height=.39,color=rust,left=a1)
        if a1:
            b.text(a1/2,i,str(a1),va='center',ha='center',color='white',size=17,fontweight='bold')
            b.text(total+2,i,'共 '+str(total),va='center',ha='left',size=14)
        b.text(a1+a2/2,i,str(a2),va='center',ha='center',color='white',size=16,fontweight='bold')
        b.text(0,i+.31,f'{total} / {int(row.总对数):,}    ({total/row.总对数:.2%})',fontsize=15)
    b.legend(handles=[Patch(fc=ocean,label='燃烧量可复现'),Patch(fc=rust,label='清单新增')],loc='lower right',bbox_to_anchor=(1,.878),frameon=False,fontsize=14,ncol=2,columnspacing=1.3,handlelength=1.4)
    fig.text(.503,.058,'左图每点为一个省年，横轴只衡量本地火电相对规模。右图按 VRS 全局前沿计分，30 省每年比较 435 对，累计 9 年。',ha='center',fontsize=14,color=grey)
    fig.text(.503,.011,'“可复现”指以实际燃烧量代替清单排放也会出现相同反转。“新增”仅统计这一步不能复现的反转，未计入被清单抵消的反转。',ha='center',fontsize=14,color=grey)
    save(fig,'02_能源边界与排序')
if __name__=='__main__':
    origin()
    difference()

