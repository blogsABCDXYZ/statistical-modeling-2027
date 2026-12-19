"""三方案的省际改序与外部核对。"""
from pathlib import Path
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.textpath import TextToPath
import re
import seaborn as sns
sns.set_context('talk')
plt.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False,'svg.fonttype':'path','savefig.facecolor':'white'})
for n in ['Times New Roman','SimSun']:fm.findfont(n,fallback_to_default=False)
ROOT=Path(__file__).resolve().parents[2]/'数据审计/属地排放复核'
def data(n):
    return pd.read_csv(ROOT/'低碳信息'/(n+'.csv')).query("规模=='VRS'").set_index('能源')
def draw():
    q=data('改序汇总')
    p=data('外部排序汇总').query("参照=='网格五类中心加矿物碳生产率'")
    seq=['燃烧能耗','全社会','全社会与属地']
    q,p=q.loc[seq],p.loc[seq]
    d=q.iloc[2]
    common=d.等比至清单-d.过程新增
    assert common==q.iloc[1].等比至清单-d.过程抵消
    col=['#4A5A78','#13817B','#B55329']
    ink='#142D45';blue='#DDE6EE';ink2='#425B71'
    fig=plt.figure(figsize=(14.6,7.5))
    renderer=TextToPath()
    def txt(x,y,s,size=16,c=ink,right=False,**kw):
        chunks=[]
        for part in re.findall(r'[\x00-\x7F]+|[^\x00-\x7F]+',s):
            prop=fm.FontProperties(family='Times New Roman' if part.isascii() else 'SimSun',size=size)
            w=renderer.get_text_width_height_descent(part,prop,False)[0]/(72*fig.get_figwidth())
            chunks.append((part,prop,w))
        if right:x-=sum(v[2] for v in chunks)
        for part,prop,w in chunks:
            fig.text(x,y,part,fontproperties=prop,color=c,**kw)
            x+=w
    txt(.045,.915,'排放口径与省际效率排序',24)
    txt(.045,.856,'2014—2022 年，30 省，VRS 全局前沿。每年比较 435 对省份，九年合计 3,915 对。',15,ink2)
    txt(.045,.767,'（a） 等比排放换成清单排放',18)
    txt(.535,.767,'（b） 改序后与外部碳生产率的关系',18)
    def axes(x,w,lim,xt):
        ax=fig.add_axes([x,.425,w,.29])
        for spine in ax.spines.values():spine.set_visible(False)
        ax.tick_params(axis='both',length=0,labelsize=14,labelcolor=ink,pad=8)
        ax.set_axisbelow(True);ax.grid(axis='x',color=blue,linewidth=.8)
        ax.set_xlim(*lim);ax.set_xticks(xt);ax.set_ylim(-.52,2.52)
        ax.set_yticks([2,1,0])
        return ax
    l=axes(.208,.267,(0,117),[0,25,50,75,100])
    l.set_yticklabels([])
    for i,label in enumerate(['燃烧能耗、燃烧排放','全社会能耗、燃烧排放','全社会能耗、属地总量']):
        y=.425+.29*(2.52-i)/3.04-.009
        txt(.043,y,'ABC'[i],13,ink)
        txt(.061,y,label,13,ink)
    r=axes(.591,.346,(-57,66),[-40,-20,0,20,40,60])
    r.set_yticklabels(list('ABC'))
    r.set_xticklabels(['40','20','0','20','40','60'])
    r.axvline(0,color=ink,linewidth=1)
    for i in range(3):
        n=q.iloc[i].等比至清单
        u,v=p.iloc[i].等比转一致,p.iloc[i].等比转背离
        assert u+v==n
        l.barh(2-i,n,height=.50,color=col[0])
        l.text(n+2,2-i,str(int(n)),ha='left',va='center',color=ink,fontsize=16)
        for value,color,align in [(-v,col[2],'right'),(u,col[1],'left')]:
            r.barh(2-i,value,height=.50,color=color)
            r.text(value+np.sign(value)*1.5,2-i,str(int(abs(value))),ha=align,va='center',color=ink,fontsize=16)
    txt(.204,.33,'同年省际次序反转数（对）',15,ink2)
    txt(.593,.33,'转为背离（对）',15,col[2]);txt(.812,.33,'转为一致（对）',15,col[1])
    fig.add_artist(plt.Line2D([.046,.955],[.285,.285],color=blue,lw=1.5))
    txt(.045,.208,f'固定全社会能耗后，B 与 C 共有 {int(common)} 对反转。加入水泥过程排放新增 {int(d.过程新增)} 对，抵消 {int(d.过程抵消)} 对。',17)
    txt(.045,.125,'等比规则把非期望产出设为与能源成正比。外部碳生产率按实际 GDP 除以 EDGAR 五类燃烧及非金属矿物过程排放计算。',13,ink2)
    txt(.045,.073,'每次改序只比较该省对与外部排序是否一致。外部指标仍包含 GDP，且行业覆盖不同，不能据此判定效率排名的真伪。',13,ink2)
    for ext in ['svg','png']:
        fig.savefig(ROOT/('三种口径与排序.'+ext),dpi=210)
    plt.close(fig)
if __name__=='__main__':draw()
