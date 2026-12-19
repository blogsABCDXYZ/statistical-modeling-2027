from 暗区 import p,save
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd,seaborn as sns
sns.set_context('talk')
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'axes.unicode_minus':False,'pdf.fonttype':42})
ink='#183044';green='#007964';blue='#3268AE';gray='#8194A3';gold='#C4642C'
fig,(l,r)=plt.subplots(1,2,figsize=(14.6,6.4),gridspec_kw={'width_ratios':[1.04,1]})
fig.subplots_adjust(left=.066,right=.965,top=.71,bottom=.23,wspace=.23)
fig.text(.04,.902,'夜间灯光校准前后对比',color=ink,size=26)
fig.text(.04,.824,'2017 年按像元扣除背景偏移，2022 年分别模拟单年上调和连续两年上调。',size=16,color='#4C6473')
for ax in [l,r]:
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#DFE7EC',lw=1)
    ax.spines[['right','top','left']].set_visible(False)
    ax.spines['bottom'].set_color('#BBCBD6')
    ax.tick_params(length=0,pad=7,colors=ink,labelsize=14)
    ax.set_ylim(0,27 if ax==l else 8)
    ax.set_yticks(np.arange(0,26,5) if ax==l else np.arange(0,9,2))
l.set_title('2017 年  |  五省市亮度同比（%）',loc='left',size=17,color=ink,pad=14)
v=pd.read_csv(p/'NASA五省对照.csv').query('year==2017').sort_values('原均值同比')
for i,(k,lab,col) in enumerate([('原均值同比','EOG 原值',gray),('候选均值同比','扣除 0.1775',green),('NASA同比_pct','NASA 对照',blue)]):
    x=np.arange(5)+(i-1)*.258
    l.bar(x,v[k],color=col,label=lab,width=.233)
l.set_xticks(np.arange(5),v.province)
l.legend(loc='upper left',bbox_to_anchor=(-.05,-.165),ncol=3,handlelength=1,handletextpad=.4,frameon=False,fontsize=13,columnspacing=1.4)
r.set_title('2022–2023 年  |  30 省同比中位数（%）',loc='left',size=17,color=ink,pad=14)
w=pd.read_csv(p/'2022全省模拟.csv').query('year>2021').groupby('year').median(numeric_only=True)
for i,(k,lab,col) in enumerate([('年图同比','EOG 原值',gray),('若仅改2022同比','仅调 2022 年',gold),('若持续改后同比','两年均调',green)]):
    x=np.arange(2)+(i-1)*.258
    rects=r.bar(x,w[k],color=col,label=lab,width=.233)
    r.bar_label(rects,fmt='%.2f',padding=3,fontsize=13,color=ink)
r.set_xticks(np.arange(2),['2022','2023'])
r.legend(loc='upper left',bbox_to_anchor=(-.05,-.165),ncol=3,handlelength=1,handletextpad=.4,frameon=False,fontsize=13,columnspacing=1.15)
fig.text(.04,.035,'两项试验分别以原年图为基准。右图上调约 3.47%，仅用于事后对照。NASA 与 EOG 处理流程不同。',color='#4C6473',fontsize=13)
fig.savefig(p/'断点对比.png',dpi=150)
fig.savefig(p/'断点对比.pdf')
