"""图 3-1。只读取冻结的资本证据与外推流量存量留存比。"""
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
root=Path(__file__).resolve().parents[2]
base=root/'论文正文/第三章/复核资料'
out=root/'论文正文/第三至六章/图'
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
    plt.close(f)
    print(n,name,flush=True)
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

if __name__=='__main__':sources()
