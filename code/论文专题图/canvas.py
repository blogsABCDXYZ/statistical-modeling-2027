"""统一成品比例与文字网格。横向 480 单位，内部纵向 200 单位，坐标原点在左上。"""
from inputs import SKILL
from contextlib import contextmanager
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.patches as patches
from matplotlib.path import Path as DrawPath
from matplotlib import colors
import seaborn as sns
from stylekit import use
import quality

INK='#14283F'
BLUE='#155683'
TEAL='#0C827B'
ORA='#D97530'
PALETTE=[INK,BLUE,TEAL,ORA]
BROWN='#9A400D'
PETROL='#00605D'
MUTE='#425B70'
GRID='#CCDAE2'
SEAM='#A0B6C3'
MIST='#F0F5F7'
W='#FFFFFF'
FONTS=['Times New Roman','SimSun']
SPECS={'论文':dict(width=160,dpi=600,min_pt=8), '讲解':dict(width=254,dpi=320,min_pt=12.6)}
def tint(c,t=.2,bg=W):
    return colors.to_hex(np.asarray(colors.to_rgb(c))*t+np.asarray(colors.to_rgb(bg))*(1-t))
def signed(z,n=2):return ('{:+.'+str(n)+'f}').format(z).replace('-','−')
def fmt(z,n=2):return ('{:.'+str(n)+'f}').format(z).replace('-','−')
def linear(a,b,x0,x1):return lambda x:x0+(x-a)/(b-a)*(x1-x0)
def columns(a,b,n):return np.linspace(a,b,n)
@contextmanager
def style():
    for family in FONTS:fm.findfont(family,fallback_to_default=False)
    sns.set_context('talk')
    rc={'figure.dpi':306,'pdf.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'CE30-plate',
        'figure.facecolor':'white','axes.facecolor':'white','text.color':INK,'text.parse_math':False,
        'savefig.facecolor':'white','savefig.transparent':False,'path.simplify':False,'lines.dash_capstyle':'butt',
        'lines.solid_capstyle':'butt','axes.unicode_minus':True}
    with use('zh',fonts=FONTS,palette=PALETTE,rc=rc):
        yield

class Plate:
    def __init__(self,num,version,meta,tables):
        self.mode=version
        self.talk=version=='讲解'
        self.num=num
        self.meta=meta
        self.data=tables
        self.spec=SPECS[version]
        h=270 if self.talk else meta.get('height',292)
        self.h=h
        self.width=self.spec['width']/25.4
        self.pt=self.width*72/480
        self.top=49 if self.talk else 32
        self.vert=(h-self.top-29)/200
        self.fig=plt.figure(figsize=(self.width,self.width*h/480),layout=None)
        self.ax=self.fig.add_axes([0,0,1,1])
        self.ax.set(xlim=(0,480),ylim=(h,0))
        self.ax.set_axis_off()
        self.labels=[]
        self.frame()
    def tab(self,key,index=None):
        z=self.data[key].copy()
        return z.set_index(index) if index else z
    def yy(self,y):return self.top+y*self.vert
    def at(self,x,y,s,sz=10,c=INK,align='left',bold=False,*,real=False,**kw):
        if s is None or str(s)=='':return
        if sz<8.55:raise ValueError('本图字号过小')
        t=self.ax.text(x,y if real else self.yy(y),str(s),
            fontsize=sz*self.pt,fontweight='bold' if bold else 'normal',
            fontfamily=FONTS,ha={'l':'left','r':'right','c':'center'}.get(align,align),
            va='center',color=c,clip_on=False,zorder=kw.pop('z',15),**kw)
        self.labels.append(t)
        return t
    def ct(self,x,y,s,sz=10,c=INK,bold=False,**kw):return self.at(x,y,s,sz,c,'c',bold,**kw)
    def rt(self,x,y,s,sz=10,c=INK,bold=False,**kw):return self.at(x,y,s,sz,c,'r',bold,**kw)
    def line(self,x0,y0,x1,y1,c=GRID,w=.65,dash=None,*,z=3,real=False):
        return self.path([x0,x1],[y0,y1],c,w,dash,z=z,real=real)
    def path(self,x,y,c=INK,w=1,dash=None,*,z=3,real=False):
        y=np.asarray(y)
        if not real:y=self.yy(y)
        l,=self.ax.plot(x,y,color=c,lw=w*self.pt,zorder=z,solid_capstyle='butt',
                       solid_joinstyle='round',clip_on=False)
        if dash:l.set_dashes([v/max(w,.001) for v in dash])
        return l
    def band(self,x0,y0,x1,y1,c=MIST,ec='none',w=.65,*,z=1,real=False):
        if not real:y0,y1=self.yy(y0),self.yy(y1)
        self.ax.add_patch(patches.Rectangle((min(x0,x1),min(y0,y1)),abs(x1-x0),abs(y1-y0),
                fc=c,ec=ec,lw=w*self.pt,zorder=z,clip_on=False))
    def poly(self,xy,c=BLUE,ec='none',w=.6,z=2):
        self.ax.add_patch(patches.Polygon([(x,self.yy(y)) for x,y in xy],closed=True,facecolor=c,edgecolor=ec,lw=w*self.pt,zorder=z,clip_on=False))
    def dot(self,x,y,r=3,c=TEAL,shape='o',edge=None,ew=.7,z=7,real=False):
        y=y if real else self.yy(y)
        if shape=='o':p=patches.Circle((x,y),r)
        elif shape=='s':p=patches.Rectangle((x-r,y-r),2*r,2*r)
        else:
            xy={'d':[(0,-1.14),(1.14,0),(0,1.14),(-1.14,0)],
                '^':[(0,-1.25),(1.18,.91),(-1.18,.91)],
                '>':[(1.22,0),(-.9,-1.12),(-.9,1.12)],
                '<':[(-1.22,0),(.9,-1.12),(.9,1.12)],
                'v':[(0,1.25),(1.18,-.91),(-1.18,-.91)]}[shape]
            p=patches.Polygon([(x+r*i,y+r*j) for i,j in xy],closed=True)
        p.set(facecolor=c,edgecolor=edge or 'none',linewidth=ew*self.pt,zorder=z,clip_on=False)
        self.ax.add_patch(p)
    def ribbon(self,x0,x1,y0,y1,thick,fc,z=2):
        # 输入、输出和每段的厚度严格按同一比例。
        m=(x1-x0)*.42
        pts=[(x0,y0),(x0+m,y0),(x1-m,y1),(x1,y1),(x1,y1+thick),
             (x1-m,y1+thick),(x0+m,y0+thick),(x0,y0+thick),(x0,y0)]
        pp=DrawPath([(x,self.yy(y)) for x,y in pts],[1,4,4,4,2,4,4,4,79])
        self.ax.add_patch(patches.PathPatch(pp,facecolor=fc,edgecolor=W,linewidth=.5*self.pt,zorder=z))
    def arrow(self,x0,y,x1,c=INK,w=1,size=2.5):
        sign=np.sign(x1-x0)
        self.line(x0,y,x1-sign*size,y,c,w,z=5)
        self.dot(x1-sign*size,y,size,c,'>' if x1>x0 else '<')
    def vertical_label(self,x,y,s,sz=9.5,gap=10.4,c=INK):
        for j,k in enumerate(s):self.ct(x,y+j*gap,k,sz,c)
    def frame(self):
        m=self.meta
        if self.talk:
            self.band(0,0,480,2.1,INK,real=True)
            self.band(0,0,480*self.num/13,2.1,TEAL,real=True)
            self.at(14,14,f'{self.num:02d}',11.4,PETROL,'l',True,real=True)
            self.line(32,9,32,18,SEAM,.75,real=True)
            self.at(40,14,m['topic'],9.4,MUTE,real=True)
            self.rt(466,14,m['scope'],9.4,MUTE,real=True)
            self.at(14,33,m['headline'],16.4,INK,bold=True,real=True)
        else:
            self.band(14,8.5,16.5,20.5,TEAL,real=True)
            self.at(22,14.6,m['topic'],11.8,INK,'l',True,real=True)
            self.rt(466,14.6,m['scope'],9.4,MUTE,real=True)
            self.line(14,25,466,25,INK,.8,real=True)
        self.line(14,self.h-23.4,466,self.h-23.4,SEAM,.65,real=True)
        self.at(14,self.h-12.7,m['foot_talk' if self.talk and 'foot_talk' in m else 'foot'],9.15,MUTE,real=True)
    def proof(self):
        qa=quality.inspect_figure(self.fig,repair=False,min_pt=self.spec['min_pt'])
        renderer=self.fig.canvas.get_renderer()
        inv=self.ax.transData.inverted()
        bb=[]
        for t in self.labels:
            x0,y1,x1,y0=t.get_window_extent(renderer=renderer).transformed(inv).extents
            bb.append([t.get_text(),*[round(float(v),3) for v in [x0,y0,x1,y1]]])
        # 包围盒纵向方向依 Matplotlib 的版本而异。
        for row in bb:row[2],row[4]=sorted([row[2],row[4]])
        return qa,bb
    def close(self):plt.close(self.fig)
