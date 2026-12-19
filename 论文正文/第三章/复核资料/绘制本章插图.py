"""在复核资料中运行。使用 --预览 参数可另外输出屏幕校样。依赖 numpy、pandas、matplotlib、seaborn 及 Times New Roman、SimSun。"""
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, FancyArrowPatch,Patch
from matplotlib import font_manager as fm
from pathlib import Path
import numpy as np
import pandas as pd
import seaborn as sns
import sys
base=Path(__file__).resolve().parent
out=base.parent/'图'
out.mkdir(exist_ok=True)
sns.set_context('talk')
for font in ['Times New Roman','SimSun']:fm.findfont(font,fallback_to_default=False)
ink='#192F42'; navy='#234967'; blue='#386B8D'; teal='#00766F'; warm='#B64C22';gold='#DB9A40';slate='#576F81'
grid='#D8E1E4';gray='#849AA8';light='#ECF1F4';aqua='#E1F2EF';peach='#FAECE3';white='#FFFFFF'
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':12.6,'axes.titlesize':13,'axes.titleweight':'normal',
'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'axes.edgecolor':gray,'axes.linewidth':.85,
'xtick.labelsize':12,'ytick.labelsize':12,'axes.labelsize':12.7,'legend.fontsize':11.7,'legend.frameon':False,'legend.handlelength':1.65,
'legend.handletextpad':.42,'legend.columnspacing':1.4,'xtick.major.size':3.8,'ytick.major.size':3.8,'xtick.major.width':.8,'ytick.major.width':.8,
'axes.spines.right':False,'axes.spines.top':False,'axes.unicode_minus':True,'pdf.fonttype':42,'ps.fonttype':42,
'savefig.facecolor':white,'figure.facecolor':white,'hatch.linewidth':.75,'axes.axisbelow':True,'lines.linewidth':1.8})
width=7.5
def read(name):return pd.read_csv(base/(name+'.csv'),encoding='utf-8-sig')
def figure(height):
    return plt.figure(figsize=(width,height),dpi=110)
def art(h):
    f=figure(h);a=f.add_axes([0,0,1,1]);a.set_xlim(0,100);a.set_ylim(0,100);a.axis('off');return f,a
def rect(a,x,y,w,h,fc,ec=None,lw=.9,**kw):a.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec or 'none',lw=lw,**kw))
def T(a,x,y,t,size=12.3,c=ink,ha='center',**kw):
    return a.text(x,y,t,ha=ha,va='center',fontsize=size,color=c,**kw)
def arrow(a,x1,y1,x2,y2,c=slate):
    a.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle='-|>',mutation_scale=10,shrinkA=0,shrinkB=0,lw=1.05,color=c))
def svgline(a,x1,y1,x2,y2,c=slate,lw=1,**kw):a.plot([x1,x2],[y1,y2],color=c,lw=lw,**kw)
def strip(a,axis="y"):
    a.grid(axis=axis,color=grid,lw=.68)
    a.spines['left' if axis=='y' else 'bottom'].set_visible(False)
    a.tick_params(axis=axis,length=0)
    a.tick_params(axis='both',pad=6)
def finish(f,n,name):
    f.canvas.draw()
    f.savefig(out/(n+'.pdf'),metadata={'Title':name,'Creator':'Matplotlib','CreationDate':None})
    f.savefig(out/(n+'.png'),dpi=600)
    if '--预览' in sys.argv:
        (base/'预览').mkdir(exist_ok=True)
        f.savefig(base/'预览'/(n+'.png'),dpi=126)
    plt.close(f)
    print(n,name,flush=True)
def combustion():
    f,a=art(3.56);w=read('广东原煤算例').iloc[0]
    for x,n,label in [(1,'扣除非能源用途','终端用量 − 非能源用途'),(53,'计入本地电热投入','火力发电投入 ＋ 供热投入')]:
        rect(a,x,78,46,20,light)
        T(a,x+23,91,label,12.4,navy)
        txt=(f'{w.终端:,.2f} − {w.非能源:,.2f} = {w.终端-w.非能源:,.2f}' if x==1 else f'{w.发电:,.2f} + {w.供热:,.2f} = {w.发电+w.供热:,.2f}')
        T(a,x+23,82.9,txt+'  万吨',12.2)
        svgline(a,x+23,78,x+23,72)
    svgline(a,24,72,76,72);arrow(a,50,72,50,65.8)
    rect(a,20,52,60,13.5,navy)
    T(a,50,58.8,'估计原煤燃烧量     '+f'{w.燃烧估计:,.2f}'+'  万吨',13.5,white)
    arrow(a,50,52,50,41.8);T(a,52,46.7,'×  0.21 PJ / 万吨',11.8,navy,ha='left')
    rect(a,20,28.8,60,12.6,aqua,teal)
    T(a,50,35.1,'燃烧热量     '+f'{w.PJ:,.4f}'+'  PJ',13.4,teal)
    for x,name,val,txt,col in [(1,'折标量',f'{w.折标万吨:,.2f} 万吨标准煤','按 0.292712 PJ / 万吨标准煤折算',teal),(53,'排放量',f'{w.排放估计Mt:,.2f} 百万吨','含碳量 26.32 吨碳 / TJ，氧化率取 1',navy)]:
        arrow(a,x+23,28.8,x+23,17.5)
        rect(a,x,1.5,46,15.7,white,col)
        T(a,x+23,12.1,name+'   '+val,12.5,col)
        T(a,x+23,5.2,txt,10.65,slate)
    finish(f,'3-2','广东省2021年原煤核算实例')
def annual():
    z=read("燃烧排放年度对照");x=z.year.to_numpy()
    f=figure(3.79);a=f.add_axes([.118,.409,.84,.44]);b=f.add_axes([.118,.115,.84,.223])
    for ax in (a,b):
        strip(ax);ax.set_xlim(2012.7,2023.35);ax.axvspan(2022.51,2023.35,color=light,zorder=-10)
        ax.set_xticks(x)
    for field,col,m,ls,label in [('Carbon',teal,'o','-','本文燃烧排放估计'),('清单C',navy,'s','--','清单燃料排放合计')]:
        a.plot(x,z[field]/1000,ls=ls,c=col,marker=m,markersize=5.2,markerfacecolor=col if m=='o' else white,markeredgewidth=1.15,label=label)
    a.set_ylabel('排放量（十亿吨）',labelpad=7);a.set_ylim(8.72,12.65);a.set_yticks([9,10,11,12]);a.tick_params(bottom=False,labelbottom=False)
    a.legend(ncol=2,loc='lower left',bbox_to_anchor=(-.02,1.01),borderaxespad=0)
    T(a,2023,13.18,'留出',11.6,slate,clip_on=False)
    b.set_ylabel('相对差（%）',labelpad=6);b.set_yticks([0,10,20]);b.set_ylim(0,21.4)
    bars=b.bar(x,z.相对差百分数,width=.55,color=blue)
    for p,y in zip(x,z.相对差百分数):T(b,p,y+2.3,f'{y:.1f}',10.8,navy)
    b.tick_params(axis='x',labelsize=11.2,pad=4)
    finish(f,'3-3','两种燃烧排放口径的年度对照')



def sources():
    z=read('资本证据年度计数').set_index('year').loc[2018:2023]
    vals=read('资本形成来源与留存占比')
    vals=vals[vals.year>=2018].groupby('year').外推流量留存占比
    med=vals.median()*100
    assert (z.sum(axis=1)==30).all() and len(med)==6
    cats=['年鉴原表','年鉴索引','日均推算','增速外推']
    colors=[navy,'#80B5B0','#E8B35B','#E4EAF0']
    f,a=art(3.85)
    T(a,32.8,95,'（a）当年资本形成额的来源（省份数）',12.1)
    T(a,80.6,95,'（b）外推投资的存量占比',12.1)
    for x,label,c in zip([2,17.3,32.4,47.6],cats,colors):
        rect(a,x,83.5,2.5,4.6,c)
        T(a,x+3.4,85.85,label,10.9,ha='left')
    a.scatter([68],[85.8],marker='o',s=46,fc=warm,ec='none')
    T(a,70,85.85,'各省占比的中位数',11.0,ha='left')
    svgline(a,62,4,62,79,grid,.9)
    for j,t in enumerate(z.index):
        y=73.1-11.9*j-(3 if t==2023 else 0)
        start=9.1
        T(a,4,y,str(t),12.3,ink)
        for k,c in zip(cats,colors):
            n=z.loc[t,k]
            if n==0:continue
            w=1.695*n
            rect(a,start,y-3.87,w,7.74,c,white,.8)
            T(a,start+w/2,y,str(n),11.7 if n!=1 else 10.8,white if k==cats[0] else ink)
            start+=w
        m=med.loc[t]
        x0,x1=65,88
        svgline(a,x0,y,x1,y,grid,1.15)
        xm=x0+(x1-x0)*m/60
        svgline(a,x0,y,xm,y,warm,1.65)
        a.scatter([xm],[y],s=57,c=warm,ec=white,lw=.82,zorder=5)
        T(a,98.8,y,f'{m:.2f}%',11.7,warm,ha='right')
    svgline(a,1.15,18.05,99,18.05,gray,.98,ls=(0,(3,3)))
    for j in [0,30,60]:
        T(a,65+23*j/60,2.5,str(j)+'%',10.5,slate)
    finish(f,'3-1','资本形成额的来源与存量中外推投资的占比')
def leave_one_out():
    df=read('对照结果/滚动口径与特征对照')
    df=df[(df.首个训练目标年==2014)&df.条件.str.startswith('去掉')]
    z=df.pivot(index='条件',columns='时期',values='相对主误差变化百分数').sort_values('2018—2022',ascending=False)
    assert z.shape==(8,2)
    names=dict(ind='第二产业占比',urb='城镇化率',rd='研发强度',open='贸易开放度',es='煤类热量占比',lnKY='对数资本产出比',lnEY='对数能耗强度',lnYP='对数人均产出')
    f=figure(4.34)
    a=f.add_axes([.204,.152,.522,.71])
    a.set_xlim(-9.0,4.35);a.set_ylim(7.63,-.63)
    a.set_xticks([-8,-6,-4,-2,0,2,4])
    a.set_xlabel('相对完整模型的 MAE 变化（%）',labelpad=6)
    a.set_yticks(np.arange(8),[names[v[2:]] for v in z.index],fontsize=11.6)
    a.spines['left'].set_visible(False)
    a.tick_params(axis='y',length=0,pad=8)
    a.grid(axis='x',lw=.62,color=grid)
    a.axvline(0,color=slate,lw=1.07,ls=(0,(3,2)))
    for j,(name,rec) in enumerate(z.iterrows()):
        if j%2==0:
            a.add_patch(Rectangle((-14,j-.47),25,.94,facecolor='#F3F6F8',edgecolor='none',zorder=-5,clip_on=False))
        l,r=rec['2018—2022'],rec['2023']
        a.plot([l,r],[j-.098,j+.098],c=gray,lw=1.15,zorder=2)
        a.scatter([l],[j-.098],s=53,marker='o',facecolors=teal,edgecolors=white,linewidths=.7,zorder=4)
        a.scatter([r],[j+.098],s=41,marker='D',facecolors=white,edgecolors=warm,linewidths=1.42,zorder=3)
        for x,v,c in [(6.48,l,teal),(9.86,r,warm)]:
            T(a,x,j,f'{v:+.2f}'.replace('-','−')+'%',12,c,clip_on=False)
    T(a,-11.8,-1.35,'剔除的变量',11.9,ink,clip_on=False)
    T(a,-4.58,-1.35,'误差降低',11.9,ink,clip_on=False)
    T(a,0,-1.35,'0',11.9,slate,clip_on=False)
    T(a,2.34,-1.35,'误差升高',11.9,ink,clip_on=False)
    for x,txt,c,m in [(6.48,'2018—2022',teal,'o'),(9.86,'2023',warm,'D')]:
        T(a,x,-1.35,txt,11.2,c,clip_on=False)
        a.scatter([x],[-.87],s=43,marker=m,fc=c if m=='o' else white,ec=c,lw=1.25,clip_on=False)
    finish(f,'3-5','逐一剔除预测变量后的误差变化')
def cases():
    d=read('对照结果/历史口径逐省年')
    z=d.pivot(index=['year','province'],columns='情景',values='背离')
    cols=['首末人口均值','仅省固投增速补缺','2020年起仅用省CPI','清单燃烧排放','仅换各省2015基准','仅换各省增长指数','同时换各省基准与指数']
    z=z.loc[z.主口径.eq(True),cols].astype(int).sort_index().sort_values(cols[-1],ascending=False,kind='stable')
    assert len(z)==17 and list(z.sum())==[17,17,16,16,14,14,11]
    assert z.all(axis=1).sum()==10
    f,a=art(5.98)
    xs=[26.9,37.9,48.9,59.9,71.1,82.2,93.3]
    heights=[83.1-4.55*j-(1.3 if j>=11 else 0) for j in range(len(z))]
    def sym(x,y,s):
        if s:
            a.scatter([x],[y],s=44,marker='o',ec=teal,fc=teal,lw=.7,zorder=5)
        else:
            a.scatter([x],[y],s=51,marker='x',color=warm,lw=1.86,zorder=5)
    for j,(x,lab) in enumerate([(1,'省年'),(25,'人口、资本及排放口径'),(66,'实际 GDP 的版本')]):
        l,r=[(1,20.2),(21.4,65.2),(66,99.1)][j]
        rect(a,l,94,r-l,5.35,navy if j<2 else teal)
        T(a,(l+r)/2,96.8,lab,11.85,white)
    T(a,5.2,90,'年份',11.1,navy);T(a,14.7,90,'省份',11.1,navy)
    labels=['人口\\n时点','投资\\n增速','投资\\n价格','清单\\n排放','仅换\\n基准额','仅换\\n指数','两项\\n同换']
    for x,s in zip(xs,labels):T(a,x,89.9,s.replace('\\n','\n'),10.75,navy,linespacing=1.08)
    svgline(a,1,85.65,99,85.65,gray,.8)
    for j,((yr,pr),row) in enumerate(z.iterrows()):
        y=heights[j]
        if j%2==0:rect(a,1,y-2.26,98.1,4.52,'#F1F5F7')
        T(a,5.2,y,str(yr),11.3,slate);T(a,14.7,y,pr,11.4)
        for x,s in zip(xs,row):sym(x,y,s)
    for x in [20.75,65.6]:svgline(a,x,6.5,x,93.9,grid,.9)
    svgline(a,1,(heights[10]+heights[11])/2,99,(heights[10]+heights[11])/2,slate,.95,ls=(0,(3,3)))
    svgline(a,1,6.4,99,6.4,gray,.78)
    sym(3.5,3.0,1);T(a,5.6,3,'仍满足',10.8,ha='left')
    sym(17.8,3.0,0);T(a,20,3,'不再满足',10.8,ha='left')
    T(a,58.6,3,'七种替换均满足的省年数',11.25,slate,ha='left')
    T(a,96.3,3,str(z.all(axis=1).sum()),13.2,teal)
    finish(f,'3-4','三项指标同升的17个省年在七种口径下的保留情况')
if __name__=='__main__':
    sources()
    combustion()
    annual()
    cases()
    leave_one_out()
