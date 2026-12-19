"""所有新增图由最终版数值表生成。字体与图幅统一，图题置于正文。"""
from 基准 import *
from 图件输出 import export
from matplotlib.patches import FancyArrowPatch
import seaborn as sns
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter,PercentFormatter
sns.set_context('talk')
for family in ['Times New Roman','SimSun']:fm.findfont(family,fallback_to_default=False)
ink='#17364D';teal='#02746B';rust='#B84922';blue='#2A557D';slate='#496679';gray='#AFC1CC';grid='#DCE5E9';aqua='#DFEFEB';pale='#F1F5F6';rose='#F9EBE3';white='#FFFFFF'
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':13,'axes.titleweight':'normal','axes.titlesize':14,
'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.75,'axes.labelsize':13,'axes.labelcolor':ink,
'axes.edgecolor':slate,'text.color':ink,'xtick.color':ink,'ytick.color':ink,'xtick.labelsize':12,'ytick.labelsize':12,
'xtick.major.width':.7,'ytick.major.width':.7,'xtick.major.size':3,'ytick.major.size':3,'legend.frameon':False,'legend.fontsize':12,
'pdf.fonttype':42,'ps.fonttype':42,'axes.unicode_minus':True,'axes.axisbelow':True,'figure.facecolor':white,'savefig.facecolor':white})
navy=blue
warm=rust
line=grid
sand=rose
steel=slate
ice=pale
width=8.8
QA=BASE.parent/'核验'
XS=['ind','urb','rd','open','es','lnKY','lnEY','lnYP']
def setup(h=4.4,l=.095,r=.974,t=.86,b=.16):
    f=plt.figure(figsize=(8.6,h));a=f.add_axes([l,b,r-l,t-b])
    return f,a
def axes_grid(a,d='y'):
    a.grid(axis=d,c=grid,lw=.68)
    for k in ['bottom','left']:a.spines[k].set_color('#78909E')
def signed(v,n=2):return ('+' if v>=0 else '−')+f'{abs(v):.{n}f}'
def label(ax,x,y,t,c=ink,size=12,ha='center',va='center',**kw):
    ax.text(x,y,t,ha=ha,va=va,fontsize=size,color=c,**kw)
def handle(c,txt,m='o',ls='-',filled=True):
    return Line2D([],[],color=c,marker=m,lw=1.45,markersize=5.7,ls=ls,label=txt,mfc=c if filled else white)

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
def blank(w,h):
    f=plt.figure(figsize=(w,h))
    a=f.add_axes([0,0,1,1]);a.set_xlim(0,100);a.set_ylim(0,100);a.axis('off')
    return f,a
def txt(a,x,y,t,c=ink,s=12,align='center',**kwargs):
    a.text(x,y,t,color=c,va='center',ha=align,fontsize=s,**kwargs)
def block(a,x,y,w,h,c,ec=None):
    a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec or c,lw=.75))
def sources():
    d=get('资本估计占比').set_index('year')
    z=d[['年鉴原表','年鉴索引','日均推算','增速外推']]
    med=d['median']*100
    assert (z.sum(axis=1)==30).all() and len(med)==5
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
        y=72.7-15.25*j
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
    for j in [0,30,60]:
        T(a,65+23*j/60,2.5,str(j)+'%',10.5,slate)
    export(f,'3-1')
def scope():
    """两种口径直接对应同一省年。能源量与排放分别标尺，不按高度相比。"""
    s=keyed('正式面板逐格来源',OUT).loc['广东',2021]
    ee,ef=s.原表优先能耗,s.燃烧估计万吨标煤
    cf,cp,c=s.燃烧Mt,s.修复过程Mt,s.修复属地Mt
    check(c,cf+cp)
    f,a=art(4.16)
    for x0,c0,tt,units in [(17,teal,'能源投入','万吨标准煤'),(58,ink,'非期望产出','百万吨 CO₂')]:
        T(a,x0+19,92.1,tt,14.5,c0)
        T(a,x0+19,83.6,units,11.75,slate)
        rect(a,x0,76.8,38,.75,c0)
    for yc,c0,n,txt1,pal in [(60,teal,'主口径','省级统计与清单',aqua),(23,blue,'燃烧口径','稳健性检验',pale)]:
        rect(a,1.8,yc-14.8,13.7,30,pal)
        T(a,8.65,yc+3.7,n,12.7,c0)
        T(a,8.65,yc-5.8,txt1,9.9,slate)
        for x0 in (17,58):
            rect(a,x0,yc-14.8,38,30,'#F6F9FB' if x0==58 else '#F2F8F7')
    for x,y,title,value,desc in [(36,60,'全社会能源消费总量',f'{ee:,.2f}','广东统计年鉴，综合能源平衡表'),
                (77,60,'属地二氧化碳排放',f'{c:,.3f}',f'燃烧 {cf:.3f} + 水泥过程 {cp:.3f}'),
                (36,23,'本地化石燃料燃烧能耗',f'{ef:,.2f}','17 类燃料按热值折算'),
                (77,23,'本地化石燃料燃烧排放',f'{cf:.3f}','17 类燃料的清单排放合计')]:
        col=teal if x==36 else ink
        T(a,x,y+9.1,title,12.6,col)
        T(a,x,y,value,18.5,col,fontweight='bold',fontfamily='Times New Roman')
        T(a,x,y-9.1,desc,11.0,slate)
    export(f,'3-2')
def fracture():
    z=get('分品种年度清单核对',QA)
    u=get('清单年度核验汇总',QA)
    f=plt.figure(figsize=(8.22,5.76))
    a=f.add_axes([.105,.57,.86,.337]);b=f.add_axes([.105,.092,.86,.306])
    for ax in (a,b):
        ax.set_xlim(2012.55,2023.57);ax.set_xticks(np.arange(2013,2024));ax.tick_params(axis='x',labelsize=10.8)
        ax.grid(axis='y',color=line,lw=.65)
        ax.axvspan(2022.5,2023.55,facecolor=sand,lw=0,zorder=-3)
    for num,cc,mark,label in [(7,navy,'o','其他煤气'),(16,warm,'s','其他石油制品')]:
        w=z[z.序号.eq(num)]
        a.plot(w.year,w.原始燃烧Mt,color=cc,marker=mark,ms=5.2,label=label,mec=white,mew=.65)
        for yr,dy in [(2022,102),(2023,102)]:
            v=w.loc[w.year==yr,'原始燃烧Mt'].item()
            offset=.24 if yr==2023 and num==7 else -.15 if yr==2023 else -.09
            txt(a,yr+offset,v+dy,f'{v:.1f}',cc,11.6)
    a.set_ylim(0,1090);a.set_yticks(np.arange(0,1001,250))
    a.set_title('（a）30 省清单燃烧排放量（百万吨）',loc='left',pad=9)
    a.legend(loc='lower right',bbox_to_anchor=(1.03,1.03),ncol=2,fontsize=11.2)
    y=u.省级超差数.to_numpy();z0=u['省级差超5%数'].to_numpy()
    b.set_title('（b）按早期单位排放关系核验时超出容差的省份数',loc='left',pad=10)
    b.set_ylim(0,35.4);b.set_yticks([0,10,20,30])
    b.bar(u.year,y-z0,width=.55,color=teal)
    b.bar(u.year,z0,width=.55,bottom=y-z0,color=warm)
    for yr,n in zip(u.year,y):
        if yr>=2018:txt(b,yr,n+2.1,str(n),ink,11.3)
    txt(b,2015,12,'2013—2017 年用于估计核验系数',steel,11.1)
    b.axvline(2017.5,color=gray,linestyle='--',lw=.92)
    b.annotate('2023 年有 15 省相对差超过 5%',xy=(2022.74,22),xytext=(2018.0,22),va='center',ha='left',fontsize=11.4,color=warm,arrowprops=dict(arrowstyle='->',color=warm,lw=1))
    export(f,'3-3')
def revisions():
    df=get('预处理测度逐项')
    p=df[df.条件.isin(['主口径','早期经济资料'])].copy()
    v=p.groupby(['province','条件']).得分.mean().unstack().rename(columns={'主口径':'新均分','早期经济资料':'旧均分'}).sort_values('新均分',ascending=False).reset_index()
    v['新均分名次']=np.arange(1,31)
    rk=p.pivot(index=KEY,columns='条件',values='名次')
    r=(rk.早期经济资料-rk.主口径).unstack().loc[v.province].astype(int)
    assert (r!=0).sum().sum()==219
    f=plt.figure(figsize=(8.6,9.52));c=f.add_axes([0,0,1,1]);c.set_xlim(0,100);c.set_ylim(0,100);c.axis('off')
    t=f.add_axes([.11,.09,.334,.805]);u=f.add_axes([.536,.09,.442,.805])
    t.set_xlim(.18,1.05);t.set_xticks([.2,.4,.6,.8,1]);t.set_xticklabels(['0.2','0.4','0.6','0.8','1.0'])
    t.set_yticks(range(30),v.province,fontsize=11);t.tick_params(axis='y',length=0,pad=5)
    t.spines['left'].set_visible(False);t.set_ylim(29.5,-.5)
    t.grid(axis='x',color=line,lw=.55)
    u.set_xlim(-.5,8.5);u.set_ylim(29.5,-.5);u.axis('off')
    txt(c,2,97,'（a）九年平均效率',ink,13.5,'left')
    txt(c,53,97,'（b）各年名次变化',ink,13.5,'left')
    for i,rr in v.iterrows():
        if i%2==0:t.axhspan(i-.5,i+.5,color='#F5F8F9',lw=0,zorder=-5)
        t.plot([rr.旧均分,rr.新均分],[i,i],color=gray,lw=1.25,zorder=1)
        t.plot(rr.旧均分,i,'o',mfc=white,mec=navy,ms=6.6,mew=1.15,zorder=2)
        t.plot(rr.新均分,i,'D',color=teal,mec=white,ms=5.5,mew=.48,zorder=3)
        txt(c,48.9,89.5-(i+.5)*80.5/30,str(rr.新均分名次),ink,11.2)
        for j,n in enumerate(r.iloc[i].values):
            value=abs(n)
            color=[ice,'#D4E9E5','#98D0C7','#529F99','#006E66'] if n>=0 else [ice,'#F7E0D2','#EDB99C','#D3835E','#AE4720']
            col=0 if value==0 else 1 if value==1 else 2 if value<=3 else 3 if value<=5 else 4
            block(u,j-.492,i-.484,.984,.968,color[col],white)
            if n:txt(u,j,i,f'{n:+d}'.replace('-','−'),white if col==4 else ink,10.6)
    for j,y in enumerate(r.columns):txt(c,53.6+(j+.5)*44.2/9,91.7,str(y),ink,10.0)
    txt(c,48.9,91.7,'新排名',ink,10.3)
    t.legend([Line2D([],[],color=navy,mfc=white,marker='o',ls='none',ms=6.8),
        Line2D([],[],color=teal,marker='D',ls='none',ms=5.3)],['修订前','修订后'],ncol=2,
        loc='lower center',bbox_to_anchor=(.39,1.003),borderaxespad=0,fontsize=11.3)
    txt(c,27.6,3.27,'效率均值',ink,11.6)
    for x,color,k in [(54,'#529F99','名次上升'),(70,'#D3835E','名次下降'),(86,ice,'不变')]:
        block(c,x,2.45,2.2,1.72,color,line)
        txt(c,x+2.98,3.28,k,ink,10.9,'left')
    export(f,'3-4')
def effect():
    d=get('预处理预测汇总')
    d=d[d.条件.str.startswith('去除')].pivot(index='条件',columns='训练起年',values='相对变化百分比')[[2015,2014]].sort_values(2015,ascending=False)
    assert d.shape==(8,2) and d.min().min()>-2 and d.max().max()<2.5
    key=dict(zip(XS,['第二产业占比','城镇化率','研发强度','贸易开放度','煤类热量占比','对数资本产出比','对数能源产出比','对数人均产出']))
    f,a=setup(4.88,.197,.963,.876,.148)
    a.set_xlim(-2.50,2.93);a.set_ylim(7.5,-.55)
    for j,(name,vs)in enumerate(d.iterrows()):
        if j%2==0:a.axhspan(j-.5,j+.5,color=pale,lw=0,zorder=-2)
        for dv,v,c,m in zip([-.158,.158],vs,[teal,rust],['o','s']):
            y=j+dv
            a.plot([0,v],[y,y],color=c,lw=1.15);a.scatter(v,y,s=32,marker=m,c=c,zorder=4,edgecolor=white,lw=.6)
            label(a,v+np.sign(v)*.085,y,signed(v),c,11.8,'left' if v>=0 else 'right')
    a.set_yticks(range(8),[key[k[2:]]for k in d.index]);a.tick_params(axis='y',length=0,pad=7)
    a.spines['left'].set_visible(False);a.set_xticks(range(-2,3))
    a.axvline(0,c=slate,lw=.95)
    a.grid(axis='x',color=grid,lw=.62)
    a.set_xlabel('移除单项后的得分 MAE 相对变化（%）')
    f.legend(handles=[handle(teal,'2015 年起训练'),handle(rust,'2014 年起训练','s')],loc='upper center',ncol=2,bbox_to_anchor=(.54,.999))
    export(f,'3-5')

def dist():
    t=get('省年历史评分')
    f,a=setup(4.65,.10,.982,.855,.125)
    axes_grid(a)
    ys=np.arange(2014,2023)
    for i,y in enumerate(ys):
        v=np.sort(t.query('year==@y').得分.values)
        lo,mi,hi=np.quantile(v,[.25,.5,.75])
        if i%2==0:a.axvspan(i-.48,i+.48,color='#F5F8F9',lw=0,zorder=-2)
        # 近邻错位仅用于把相同高度的点分开。
        pos=[]
        for k,vv in enumerate(v):
            offsets=[0]+[s*m for m in range(1,4) for s in [.069,-.069]]
            free=[h for h in offsets if all(abs(h-u)>.065 or abs(vv-v2)>.022 for u,v2 in pos)]
            pos.append((free[0] if free else 0,vv))
        a.scatter(i-.215+np.array([j[0]for j in pos]),v,s=18,c=blue,alpha=.62,lw=.18,edgecolor='white',zorder=3)
        a.vlines(i+.186,v.min(),v.max(),color=gray,lw=.95)
        a.add_patch(Rectangle((i+.08,lo),.212,hi-lo,fc=aqua,ec=teal,lw=.95,zorder=4))
        a.hlines(mi,i+.08,i+.292,color=teal,lw=2.2,zorder=5)
        a.scatter(i+.186,v.mean(),s=45,c=rust,marker='D',edgecolors='white',lw=.7,zorder=6)
    a.axhline(1,color=slate,lw=.85,ls=(0,(4,3)))
    a.set_xlim(-.59,8.56);a.set_ylim(.18,1.155)
    a.set_xticks(range(9),ys);a.set_ylabel('碳排放效率得分')
    f.legend(handles=[handle(blue,'省级得分','o',''),Rectangle((0,0),1,1,fc=aqua,ec=teal,label='四分位区间'),handle(teal,'中位数',None),handle(rust,'均值','D','')],loc='upper center',ncol=4,bbox_to_anchor=(.525,.994),columnspacing=1.45,handletextpad=.56)
    export(f,'4-1')
def waterfall():
    u=get('变化精确分解').query("province=='广东' and year==2021").iloc[0]
    f,a=setup(4.43,.108,.985,.964,.145)
    names=['2020 年','人口','资本','实际 GDP','能耗','碳能比','参照集','2021 年']
    fact=['人口','资本','实际GDP','能耗','碳能比','参照净贡献']
    vals=[u.上年正式分]+u[fact].tolist()+[u.本年正式分]
    y=.88
    for i,q in enumerate(vals):
        if i in [0,7]:start=.88;end=q;c=blue
        else:start=y;end=y+q;c=teal if q>0 else rust
        if i:a.plot([i-.69,i-.31],[y,y],color=slate,ls=(0,(3,2)),lw=.8)
        a.bar(i,end-start,width=.62,bottom=start,color=c,lw=.6,edgecolor=c,zorder=4)
        if abs(q)<.0009:a.hlines(end,i-.31,i+.31,color=c,lw=2,zorder=5)
        if i in [0,7]:label(a,i,end+.012,f'{end:.6f}',blue,11.6)
        elif q<0:label(a,i,end-(.021 if i==4 else .012),signed(q,6),c,11.2,zorder=9,bbox=dict(facecolor="white",edgecolor="none",pad=.4))
        else:label(a,i,end+.012,signed(q,6),c,11.2,zorder=9,bbox=dict(facecolor="white",edgecolor="none",pad=.4))
        y=end
    a.set_ylim(.883,1.085);a.set_xlim(-.56,7.56)
    a.set_yticks([.90,.94,.98,1.02,1.06])
    axes_grid(a);a.axhline(1,color=slate,lw=.75,ls='--')
    a.set_xticks(range(8),names,fontsize=11.8)
    a.set_ylabel('效率得分与分项贡献')
    export(f,'4-2')
def quadrant():
    v=get('全部相邻年度')
    f,a=setup(4.8,.11,.975,.963,.161)
    a.set_xlim(-20.8,22);a.set_ylim(-.218,.218)
    a.add_patch(Rectangle((0,0),22,.22,fc=rose,ec='none',alpha=.72,zorder=-2))
    a.axvline(0,color=slate,lw=.92);a.axhline(0,color=slate,lw=.92)
    a.grid(c=grid,lw=.52)
    for yes in [False,True]:
        k=v[v.得分同升==yes]
        a.scatter(k.碳强度增幅,k.得分分差,s=42 if yes else 22,c=rust if yes else blue,alpha=.88 if yes else .59,marker='D'if yes else'o',lw=.45,edgecolors=white,zorder=3+int(yes))
    assert v.碳强度增幅.between(-20.8,22).all() and v.得分分差.between(-.218,.218).all()
    for x,y,c in [(-19.3,.188,ink),(20.3,.188,rust),(-19.3,-.187,ink),(20.3,-.187,ink)]:
        n=sum((x*v.碳强度增幅>0)&(y*v.得分分差>0))
        label(a,x,y,f'{n} 对',c,13,'left'if x<0 else 'right')
    for p,t,xe,ye in [('广东',2021,8.5,.112),('上海',2022,-10.3,-.13),('上海',2021,-8.8,.158)]:
        r=v[(v.province==p)&(v.year==t)].iloc[0]
        a.annotate(p+' '+str(t),xy=(r.碳强度增幅,r.得分分差),xytext=(xe,ye),fontsize=12.3,color=ink,
             arrowprops=dict(arrowstyle='-',linewidth=.8,color=slate,shrinkB=4),ha='center')
    a.set_yticks(np.arange(-.2,.201,.1));a.set_xticks(range(-20,21,5))
    a.set_ylabel('效率得分的年度差值');a.set_xlabel('单位实际 GDP 属地排放的年变化率（%）')
    export(f,'4-3')
def frontier():
    curve=get('上海边界曲线');stats=get('上海边界解')
    f,ax=plt.subplots(1,2,figsize=(8.75,4.46),sharey=True,gridspec_kw={'left':.098,'right':.975,'bottom':.198,'top':.795,'wspace':.123})
    for j,(a,(_,v))in enumerate(zip(ax,stats.iterrows())):
        b=curve[curve.口径==v.口径];x=v.临界增幅百分数
        for k in ['普通','超效率']:
            w=b[b.阶段==k]
            a.plot(w.增幅百分数,w.得分,color=teal,lw=2.35)
        a.plot(b.增幅百分数,b.方向分,color=blue,lw=1.15,ls=(0,(3,2)))
        a.plot([x,x],[v.左侧,v.右侧],c=rust,lw=1,ls=(0,(3,3)))
        a.scatter([x,x],[v.左侧,v.右侧],s=40,fc=[teal,'white'],ec=teal,lw=1.35,zorder=5)
        label(a,x+.038,.94,f'{x:.3f}%',rust,12,'left')
        label(a,x+.038,v.左侧+.003,f'{v.左侧:.4f}',teal,12,'left')
        a.set_title(['（a）2014—2021 年滚动参照','（b）2014—2022 年共同参照'][j],fontsize=12.8,pad=9)
        a.set_xlim(-.012,1.02);a.set_ylim(.80,1.026)
        a.set_xticks(np.arange(0,1.01,.2));a.set_yticks([.8,.85,.9,.95,1.0])
        axes_grid(a)
    ax[0].set_ylabel('效率得分')
    f.text(.54,.048,'相对上海 2022 年核算实际 GDP 的增幅（%）',ha='center',fontsize=13)
    f.legend(handles=[handle(teal,'两阶段 SBM',None),handle(blue,'方向距离得分',None,'--')],loc='upper center',ncol=2,bbox_to_anchor=(.53,1.015))
    export(f,'4-4')

def windows():
    f,a=setup(h=3.46,l=.09,r=.998,t=.81,b=.02);a.set_axis_off()
    a.set_xlim(-.87,11.98);a.set_ylim(.28,6.03)
    for x,txt in enumerate(range(2014,2023)):label(a,x,5.79,str(txt),slate,11.9)
    for j,t in enumerate(range(2018,2023)):
        y=5-j;label(a,-.76,y,str(t),ink,12.5,'right')
        for x in range(9):
            c=gray if x==0 else (teal if 2014+x<t else (rust if 2014+x==t else pale))
            a.add_patch(Rectangle((x-.473,y-.45),.946,.90,facecolor=c,ec='none'))
        for k,n in enumerate([t-2015,t-2014,t-2016]):
            label(a,9.27+k*1.01,y,str(n*30),ink,12.2)
    for k,n in enumerate(['训练','参照','残差']):label(a,9.27+k*1.01,5.79,n,slate,12)
    label(a,-.76,5.79,'目标年',slate,12,'right')
    f.legend(handles=[Rectangle((0,0),1,1,fc=c,ec='none',label=t) for t,c in [('起点与参照',gray),('训练与参照',teal),('预测与评价',rust),('未使用',pale)]],
        ncol=4,loc='upper center',bbox_to_anchor=(.5,.998),columnspacing=1.5,handlelength=1.4,handletextpad=.48)
    export(f,'5-1')
def scorelines():
    g=get('滚动预测分年').pivot(index='year',columns='方法',values='绝对误差')*1000
    f,ax=plt.subplots(1,2,figsize=(8.78,4.12),sharey=True,gridspec_kw={'left':.085,'right':.97,'bottom':.125,'top':.756,'wspace':.10})
    for a,cols,caption in zip(ax,[['R','D','M'],['R','N','Q']],['仅用省级面板','增加上年发布的全国预期']):
        axes_grid(a)
        for m in cols:
            c,s,l,z={'R':(ink,'o','-',5),'N':(teal,'D','--',4),'Q':(rust,'s','-',6),'D':(rust,'s','-',6),'M':(teal,'D','--',4)}[m]
            a.plot(g.index,g[m],label=m,color=c,ls=l,lw=1.75,marker=s,ms=5.8 if m!='R' else 6.6,mfc=white if m!='R' else ink,mew=1.4,zorder=z)
        a.set_xticks(g.index);a.set_xlim(2017.72,2022.28);a.set_ylim(5,25);a.set_yticks(range(5,26,5))
        a.set_title(caption,fontsize=13,y=1.185)
        a.legend(ncol=3,loc='lower center',borderaxespad=.03,bbox_to_anchor=(.5,1.01),columnspacing=1.15,handlelength=2.05,handletextpad=.45)
    ax[0].set_ylabel('得分平均绝对误差（× 1 000）',labelpad=4)
    export(f,'5-3')
def gdperr():
    df=get('产出误差分年')
    common,regional=[df.pivot(index='year',columns='方法',values=k).sort_index()
                     for k in ('年度共同偏差','省际差异误差')]
    assert common.max().max()<4.1 and regional.max().max()<1.52
    assert common.index.tolist()==list(range(2018,2023))
    # H 和 G 仅改变共同增速。各年中心化后完全重合，右图只画 G。
    assert np.allclose(regional.H,regional.G,rtol=0,atol=1e-10)
    f,ax=plt.subplots(1,2,figsize=(8.8,4.62),sharey=True,
        gridspec_kw={'left':.109,'right':.971,'bottom':.149,'top':.819,'wspace':.155})
    y=np.array([5.,4.,3.,2.,1.,-.25])
    marks={'H':(rust,'s','H  历史与地方'),'G':(teal,'o','G  全国与地方'),
           'N':('#4D67B0','D','N  仅全国'),'R':(ink,'v','R  分步法')}
    for j,(a,d,title,ref,lim,tick) in enumerate([
        (ax[0],common,'（a）年度共同偏差的绝对值','H',4.1,[0,1,2,3,4]),
        (ax[1],regional,'（b）省际差异的平均绝对误差','N',1.52,[0,.3,.6,.9,1.2,1.5])]):
        g=d.copy()
        g.loc['均值']=d.mean()
        a.set(yticks=y,yticklabels=[*map(str,d.index),'五年均值'],ylim=(-.79,5.60),xlim=(0,lim),xticks=tick)
        a.tick_params(axis='y',length=0,pad=7)
        a.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:g}'))
        a.axhspan(-.79,.33,color='#E8F3F2',zorder=0)
        axes_grid(a,'x')
        a.grid(axis='y',linewidth=.5,color='#E2E9EB')
        a.hlines(y,g.G,g[ref],color='#8DA7AF',lw=1.9,zorder=2)
        # 每个年度以横线突出左图的 H–G、右图的 N–G；其余点在该年内纵向错开。
        offsets={'H':0.,'G':0.,'N':-.265,'R':.265} if j==0 else {'G':0.,'N':0.,'R':.265}
        for name,dy in offsets.items():
            color,sym,_=marks[name]
            a.scatter(g[name],y+dy,s=50 if name in ('R','N') else 55,marker=sym,
                      color=color,edgecolors=white,lw=.66,zorder=4)
        a.set_title(title,fontsize=13.45,pad=9)
    f.legend(handles=[handle(color,desc,sym,'none') for color,sym,desc in marks.values()],
             loc='upper center',bbox_to_anchor=(.535,.99),ncol=4,fontsize=12.2,
             borderaxespad=0,columnspacing=1.8,handlelength=.9,handletextpad=.38)
    f.text(.54,.015,'绝对对数误差（× 100）',ha='center',fontsize=12.5)
    export(f,'5-2')
def detection():
    g=get('评分规则与预测表现').query("规模=='VRS' and 评分=='清单' and 能源=='主口径'").set_index('方法').loc[['D','M','R','N','Q']]
    f,ax=plt.subplots(1,2,figsize=(8.67,4.12),sharey=False,gridspec_kw={'left':.153,'right':.989,'bottom':.184,'top':.835,'wspace':.174})
    y=np.arange(len(g))[::-1]
    for a,col,c,title in zip(ax,['降命中','误报'],[teal,rust],[f'实际下降的 {int(g.实降.iloc[0])} 次中识别出的次数',f'实际上升的 {150-int(g.实降.iloc[0])} 次中误报下降的次数']):
        a.barh(y,g[col],color=c,height=.49)
        a.set_yticks(y,['直接法 D','中位数法 M','分步法 R','全国预期法 N','联动法 Q'] if a is ax[0] else g.index);a.set_ylim(-.63,len(y)-.39);a.set_xlim(0,37)
        a.tick_params(labelleft=True,axis='y',length=0)
        a.set_xticks(range(0,36,5));axes_grid(a,'x')
        a.set_title(title,fontsize=12.55,pad=8)
        for i,v in zip(y,g[col]):label(a,v+.63,i,str(int(v)),c,12,'left')
        a.axhline(1.5,lw=.7,c=gray,ls='--')
    f.text(.53,.026,'省年数',ha='center',fontsize=12.6)
    export(f,'5-4')

if __name__=='__main__':
    sections={'数据':[sources,scope,fracture,revisions,effect],
              '测度':[dist,waterfall,quadrant,frontier],
              '预测':[windows,gdperr,scorelines,detection]}
    for section in sections:
        if not set(sys.argv[1:])&sections.keys() or section in sys.argv:
            for f in sections[section]:f()
