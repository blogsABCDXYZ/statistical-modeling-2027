"""所有新增图由最终版数值表生成。字体与图幅统一，图题置于正文。"""
from 公共 import *
import subprocess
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
def export(f,n):
    for fmt in ('png','pdf'):f.savefig(ART/(n+'.'+fmt),dpi=420)
    if '--预览' in sys.argv:f.savefig(Path(sys.argv[sys.argv.index('--预览')+1])/(n+'.png'),dpi=107)
    plt.close(f)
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
def chapter3():
    for name in ['绘资本图','绘口径图']:
        subprocess.run([sys.executable,'-B','-X','utf8',str(HOME/(name+'.py'))],cwd=ROOT,check=True)
def effect():
    d=read('预处理预测汇总',BASE)
    d=d[(d.训练起年==2015)&(d.条件.str.startswith('去除'))].pivot(index='条件',columns='时期',values='相对变动百分比').sort_values('2018—2022',ascending=False)
    key=dict(zip(XS,['第二产业占比','城镇化率','研发强度','贸易开放度','煤类热量占比','对数资本产出比','对数能源产出比','对数人均产出']))
    f,a=setup(4.88,.197,.963,.876,.148)
    a.set_xlim(-3.35,4.8);a.set_ylim(7.5,-.55)
    for j,(name,vs)in enumerate(d.iterrows()):
        if j%2==0:a.axhspan(j-.5,j+.5,color=pale,lw=0,zorder=-2)
        for dv,v,c,m in zip([-.158,.158],vs,[teal,rust],['o','s']):
            y=j+dv
            a.plot([0,v],[y,y],color=c,lw=1.15);a.scatter(v,y,s=32,marker=m,c=c,zorder=4,edgecolor=white,lw=.6)
            label(a,v+np.sign(v)*.13,y,signed(v),c,11.8,'left' if v>=0 else 'right')
    a.set_yticks(range(8),[key[k[2:]]for k in d.index]);a.tick_params(axis='y',length=0,pad=7)
    a.spines['left'].set_visible(False);a.set_xticks(range(-3,5))
    a.axvline(0,c=slate,lw=.95)
    a.grid(axis='x',color=grid,lw=.62)
    a.set_xlabel('移除单项后的得分 MAE 相对变化（%）')
    f.legend(handles=[handle(teal,'2018—2022 年滚动检验'),handle(rust,'2023 年跨批次检验','s')],loc='upper center',ncol=2,bbox_to_anchor=(.54,.999))
    export(f,'3-5')
def dist():
    t=read('省年历史评分',HI)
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
            offsets=[0]+[s*m for m in range(1,5) for s in [.069,-.069]]
            free=[h for h in offsets if all(abs(h-u)>.065 or abs(vv-v2)>.022 for u,v2 in pos)]
            pos.append((free[0] if free else 0,vv))
        a.scatter(i-.145+np.array([j[0]for j in pos]),v,s=18,c=blue,alpha=.62,lw=.18,edgecolor='white',zorder=3)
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
    u=read('变化精确分解',HI).query("province=='广东' and year==2021").iloc[0]
    f,a=setup(4.43,.108,.985,.964,.145)
    names=['2020 年','人口','资本','实际 GDP','燃烧量','碳能比','参照集','2021 年']
    fact=['人口','资本','实际GDP','燃烧量','碳能比','参照净贡献']
    vals=[u.上年正式分]+u[fact].tolist()+[u.本年正式分]
    y=.89
    for i,q in enumerate(vals):
        if i in [0,7]:start=.89;end=q;c=blue
        else:start=y;end=y+q;c=teal if q>0 else rust
        if i:a.plot([i-.69,i-.31],[y,y],color=slate,ls=(0,(3,2)),lw=.8)
        a.bar(i,end-start,width=.62,bottom=start,color=c,lw=.6,edgecolor=c,zorder=4)
        if abs(q)<.0009:a.hlines(end,i-.31,i+.31,color=c,lw=2,zorder=5)
        if i in [0,7]:label(a,i,end+.012,f'{end:.5f}',blue,12)
        elif q<0:label(a,i,end-.012,signed(q,5),c,11.8)
        else:label(a,i,end+.012,signed(q,5),c,11.8)
        y=end
    a.set_ylim(.895,1.085);a.set_xlim(-.56,7.56)
    a.set_yticks([.90,.94,.98,1.02,1.06])
    axes_grid(a);a.axhline(1,color=slate,lw=.75,ls='--')
    a.set_xticks(range(8),names,fontsize=11.8)
    a.set_ylabel('效率得分与分项贡献')
    export(f,'4-2')
def quadrant():
    v=read('全部相邻年度',HI)
    f,a=setup(4.8,.11,.975,.963,.161)
    a.set_xlim(-20.8,22);a.set_ylim(-.218,.218)
    a.add_patch(Rectangle((0,0),22,.22,fc=rose,ec='none',alpha=.72,zorder=-2))
    a.axvline(0,color=slate,lw=.92);a.axhline(0,color=slate,lw=.92)
    a.grid(c=grid,lw=.52)
    for yes in [False,True]:
        k=v[v.得分同升==yes]
        a.scatter(k.碳强度增幅,k.得分分差,s=42 if yes else 22,c=rust if yes else blue,alpha=.88 if yes else .59,marker='D'if yes else'o',lw=.45,edgecolors=white,zorder=3+int(yes))
    for x,y,n,c in [(-19.3,.188,116,ink),(20.3,.188,17,rust),(-19.3,-.187,77,ink),(20.3,-.187,30,ink)]:
        label(a,x,y,f'{n} 对',c,13,'left'if x<0 else 'right')
    for p,t,xe,ye in [('广东',2021,8.5,.112),('上海',2022,-10.3,-.13),('上海',2021,-8.8,.158)]:
        r=v[(v.province==p)&(v.year==t)].iloc[0]
        a.annotate(p+' '+str(t),xy=(r.碳强度增幅,r.得分分差),xytext=(xe,ye),fontsize=12.3,color=ink,
             arrowprops=dict(arrowstyle='-',linewidth=.8,color=slate,shrinkB=4),ha='center')
    a.set_yticks(np.arange(-.2,.201,.1));a.set_xticks(range(-20,21,5))
    a.set_ylabel('效率得分的年度差值');a.set_xlabel('单位实际 GDP 燃烧排放的年变化率（%）')
    export(f,'4-3')
def frontier():
    curve=read('上海边界曲线',HI);stats=read('上海边界解',HI)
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
    f,a=setup(h=3.72,l=.09,r=.998,t=.732,b=.02);a.set_axis_off()
    a.set_xlim(-.87,12.9);a.set_ylim(-.63,6.02)
    for x,txt in enumerate(range(2014,2024)):label(a,x,5.65,str(txt),slate,11.9)
    for j,t in enumerate(range(2018,2024)):
        y=5-j;label(a,-.76,y,str(t),ink if t<2023 else rust,12.5,'right')
        for x in range(10):
            c=gray if x==0 else (teal if 2014+x<t else (rust if 2014+x==t else pale))
            a.add_patch(Rectangle((x-.473,y-.45),.946,.90,facecolor=c,ec='none'))
        for k,n in enumerate([t-2015,t-2014,t-2016]):
            label(a,10.27+k*1.01,y,str(n*30),ink if t<2023 else rust,12.2)
    for k,n in enumerate(['训练','参照','残差']):label(a,10.27+k*1.01,5.65,n,slate,12)
    label(a,-.76,5.65,'目标年',slate,12,'right')
    a.axhline(.5,lw=.65,c=gray)
    f.legend(handles=[Rectangle((0,0),1,1,fc=c,ec='none',label=t) for t,c in [('起点与参照',gray),('训练与参照',teal),('预测与评价',rust),('未使用',pale)]],
        ncol=4,loc='upper center',bbox_to_anchor=(.5,.998),columnspacing=1.5,handlelength=1.4,handletextpad=.48)
    export(f,'5-1')
def scorelines():
    g=read('效率逐年').pivot(index='年份',columns='方法',values='得分MAE')*1000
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
    df=read('分项逐年').query("基础量=='实际GDP' and 方法 in ['R','N','G','H']")
    common,regional=[df.pivot(index='年份',columns='方法',values=k).sort_index()
                     for k in ('年度平均偏差绝对值','省际中心化绝对误差')]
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
    g=read('效率总表').set_index('方法').loc[['D','M','R','N','Q']]
    f,ax=plt.subplots(1,2,figsize=(8.67,4.12),sharey=False,gridspec_kw={'left':.153,'right':.989,'bottom':.184,'top':.835,'wspace':.174})
    y=np.arange(len(g))[::-1]
    for a,col,c,title in zip(ax,['下降判对','误报下降'],[teal,rust],['实际下降的 55 次中识别出的次数','实际上升的 95 次中误报下降的次数']):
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
    chapter3();effect();dist();waterfall();quadrant();frontier()
    windows();scorelines();gdperr();detection()
    print('13 幅图与矢量版已就绪')

