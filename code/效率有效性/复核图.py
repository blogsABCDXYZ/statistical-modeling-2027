"""仅发布 PNG 与 SVG。正文及附录图按相同标尺、字体和图例输出。"""
from 基础 import *
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter,MultipleLocator
from matplotlib import font_manager
import seaborn as sns
import warnings

ink='#1A3349';blue='#174F79';copper='#B04C21';teal='#127167'
muted='#526572';grid='#D7E1E7'
def settings():
    for name in ['Times New Roman','SimSun']:font_manager.findfont(name,fallback_to_default=False)
    sns.set_style('white')
    sns.set_context('talk')
    mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':14,'legend.fontsize':14,
        'axes.labelsize':14,'axes.titlesize':16,'xtick.labelsize':13,'ytick.labelsize':13,
        'axes.linewidth':.85,'axes.edgecolor':'#84929F','axes.labelcolor':ink,'text.color':ink,
        'xtick.color':ink,'ytick.color':ink,'axes.unicode_minus':True,'axes.titlepad':10,
        'svg.fonttype':'path','svg.hashsalt':'sbm2014-2022','figure.facecolor':'white','savefig.facecolor':'white'})
    warnings.filterwarnings('error',message='Glyph .*missing.*')
def export_plot(fig,name):
    fig.canvas.draw()
    W,H=fig.bbox.width,fig.bbox.height
    bb=fig.get_tightbbox(fig.canvas.get_renderer()).transformed(fig.dpi_scale_trans)
    assert bb.x0>=-1 and bb.y0>=-1 and bb.x1<=W+1 and bb.y1<=H+1,(name,bb,fig.bbox)
    fig.savefig(FIG/(name+'.png'),dpi=360,metadata={'Software':'Matplotlib'})
    fig.savefig(FIG/(name+'.svg'),metadata={'Date':None})
    svg=FIG/(name+'.svg')
    svg.write_text('\n'.join(l.rstrip() for l in svg.read_text('utf-8').splitlines())+'\n',encoding='utf-8',newline='\n')
    print(name,'边距检查通过')
    plt.close(fig)
def legend(fig,items,y=.993,space=1.94):
    handles=[Line2D([],[],marker=s,markersize=8.5,mfc=c,markeredgecolor=c,linestyle='None') for s,c,t in items]
    fig.legend(handles,[x[2] for x in items],loc='upper center',ncol=len(items),frameon=False,
               bbox_to_anchor=(.5,y),handletextpad=.45,handlelength=1.1,columnspacing=space)
def clean(ax):
    sns.despine(ax=ax,left=True)
    ax.set_axisbelow(True)
    ax.tick_params(axis='both',pad=4,length=0)
def flips():
    p=tbl('成对反转路径');p=p[p.年份!='全期']
    fig,axs=plt.subplots(1,2,figsize=(10.15,5.55))
    fig.subplots_adjust(left=.083,right=.978,top=.795,bottom=.16,wspace=.225)
    legend(fig,[('o',blue,'无排放列与清单排放'),('D',copper,'统一碳能比与清单排放')])
    for ix,(sc,ax) in enumerate(zip(SCALES,axs)):
        a=p[p.规模==sc].sort_values('年份')
        x=np.arange(9)
        ax.set_yticks(x,a.年份)
        for j,k in enumerate(['一般转实际','等比转实际']):
            v=a[k].to_numpy()
            yy=x+j*.30-.15
            c=[blue,copper][j]
            ax.hlines(yy,0,v,color=c,lw=1.5,zorder=3)
            ax.scatter(v,yy,marker=['o','D'][j],s=36,color=c,zorder=5,linewidths=0)
            for u,y in zip(v,yy):ax.text(u+.9,y,str(u),ha='left',va='center',color=c,fontsize=11.7)
        ax.set(xlim=(-.75,36),ylim=(8.55,-.55),xlabel='反转对数（每年共 435 对）')
        ax.set_xticks(range(0,36,5));ax.grid(axis='x',lw=.8,color=grid)
        ax.set_title(['（a）规模报酬可变（VRS）','（b）规模报酬不变（CRS）'][ix])
        ax.axvline(0,color=muted,linewidth=.75)
        clean(ax)
    export_plot(fig,'4-5')
def delta():
    q=tbl('内部和外部效度逐年')
    a=q[q.参照=='网格五类中心碳生产率']
    fig,axs=plt.subplots(1,2,figsize=(10.15,5.15))
    fig.subplots_adjust(left=.10,right=.977,top=.786,bottom=.162,wspace=.15)
    legend(fig,[('o',blue,'清单排放相对无排放列'),('D',copper,'清单排放相对统一碳能比')])
    for i,(sc,ax) in enumerate(zip(SCALES,axs)):
        d=a[a.规模==sc].sort_values('年份')
        for offset,base,c,m in [(-.11,'B相关',blue,'o'),(.11,'E相关',copper,'D')]:
            val=(d.F相关-d[base]).to_numpy()
            xx=d.年份.to_numpy()+offset
            ax.vlines(xx,0,val,color=c,lw=1.55)
            ax.scatter(xx,val,marker=m,color=c,s=44,linewidths=.5,edgecolors='white',zorder=5)
        ax.set(ylim=(-.026,.046),xlim=(2013.5,2022.5),xlabel='年份')
        ax.set_xticks([2014,2016,2018,2020,2022])
        ticks=np.arange(-.02,.041,.01)
        ax.set_yticks(ticks,['0.00' if abs(x)<1e-7 else f'{x:.2f}'.replace('-','−') for x in ticks])
        ax.tick_params(labelleft=i==0)
        if i==0:ax.set_ylabel('年内秩相关系数之差',labelpad=7)
        ax.axhline(0,color=ink,linewidth=1.05)
        ax.grid(axis='y',lw=.75,color=grid)
        ax.set_title(['（a）规模报酬可变（VRS）','（b）规模报酬不变（CRS）'][i])
        clean(ax)
    export_plot(fig,'4-6')
def response():
    q=tbl('六种单点扰动汇总')
    fig,ax=plt.subplots(figsize=(9.8,4.9))
    fig.subplots_adjust(left=.242,right=.966,top=.818,bottom=.172)
    legend(fig,[('o',blue,'VRS'),('D',copper,'CRS')])
    cond=['单改GDP','单改资本','单改人口','能耗排放同降','单改能耗','单改排放']
    y=np.arange(len(cond))
    for offset,sc,c,m in [(-.16,'VRS',blue,'o'),(.16,'CRS',copper,'D')]:
        sub=q[q.规模==sc].set_index('条件').loc[cond]
        v=sub.中位相对增幅百分数.to_numpy()
        ax.hlines(y+offset,0,v,color=c,lw=1.65)
        ax.scatter(v,y+offset,s=50,marker=m,color=c,zorder=3,linewidths=0)
        for u,j in zip(v,y+offset):ax.text(u+.024,j,f'{u:.3f}',color=c,va='center',fontsize=12.5)
    ax.set_yticks(y,['实际 GDP 增 1%','资本存量降 1%','常住人口降 1%','能耗和排放同降 1%','仅能耗降 1%','仅排放降 1%'])
    ax.set(ylim=(5.55,-.56),xlim=(0,1.235),xlabel='得分相对增幅的中位数（%）')
    ax.grid(axis='x',lw=.7,color=grid)
    clean(ax)
    export_plot(fig,'F-1')
def ranks_map():
    p=tbl('各省九年评分与名次').set_index(['规模','province'])
    order=p.loc['VRS'].sort_values('F九年均分名次').index
    values=np.hstack([p.loc[s].loc[order,[f+'九年均分名次' for f in FORMS]].to_numpy() for s in SCALES])
    fig,axs=plt.subplots(1,2,figsize=(10.8,8.4))
    fig.subplots_adjust(left=.096,right=.983,top=.87,bottom=.045,wspace=.26)
    pal=mpl.colors.LinearSegmentedColormap.from_list('count',['#184F73','#5A899F','#ADC6CF','#EAF1F4','#F8F9F8'])
    for i,ax in enumerate(axs):
        v=values[15*i:15*(i+1)]
        ax.imshow(v,cmap=pal,interpolation='nearest',aspect='auto',vmin=1,vmax=30)
        for y,row in enumerate(v):
            for x,num in enumerate(row):ax.text(x,y,f'{num:.0f}',ha='center',va='center',fontsize=13.6,color='white' if num<=7 else ink)
        ax.set_yticks(np.arange(15),order[15*i:15*(i+1)])
        ax.set_xticks(np.arange(6),['无碳','等比','清单']*2)
        ax.tick_params(labelbottom=False,labeltop=True,length=0,pad=5)
        ax.set_yticks(np.arange(-.5,15.),minor=True);ax.set_xticks(np.arange(-.5,6.),minor=True)
        ax.grid(which='minor',lw=1.2,color='white')
        ax.axvline(2.5,color='white',lw=4)
        for x,sc in zip([.25,.75],SCALES):
            ax.text(x,1.068,sc,transform=ax.transAxes,va='bottom',ha='center',fontsize=16,color=blue,fontweight='bold',fontfamily='Times New Roman')
        for name in ['青海','宁夏','海南']:
            if name in list(order[15*i:15*(i+1)]):
                r=list(order[15*i:15*(i+1)]).index(name)
                ax.get_yticklabels()[r].set_color(copper)
        sns.despine(ax=ax,left=True,bottom=True)
    export_plot(fig,'F-2')
def example():
    d=tbl('三种前沿两类指标升降')
    dat=d[(d.province=='浙江')&(d.year==2021)&(d.规模=='VRS')].set_index('口径').loc[['全期原始','序贯','同期']]
    fig,(a,b)=plt.subplots(1,2,figsize=(10.8,4.45))
    fig.subplots_adjust(left=.095,right=.98,top=.739,bottom=.18,wspace=.17)
    y=np.arange(3)
    g=100*dat.GDP_constant增幅.iloc[0]
    e=100*dat.Carbon增幅.iloc[0]
    a.axvline(g,color=muted,linestyle=(0,(2.3,2.3)),lw=1.65)
    a.axvline(e,color=copper,linestyle=(0,(5,2)),lw=1.65)
    v=100*dat.最低排放增幅.to_numpy()
    a.barh(y,v,height=.33,facecolor='#9FC5C4',edgecolor=teal,lw=.75,zorder=1)
    for i,r in enumerate(v):
        if i==2:
            a.text(r-.65,i,f'{r:.2f}',ha='right',va='center',color=ink,fontsize=13)
        else:
            a.text(r+.75,i,f'{r:.2f}',ha='left',va='center',color=ink,fontsize=13)
    a.set(xlim=(0,37.5),xlabel='最低排放增幅（%）')
    a.set_xticks(range(0,36,5))
    a.set_title('（a）最低排放与两条增幅参照线')
    a.set_yticks(y,['共同','序贯','同期'])
    handles=[Line2D([],[],color=muted,linestyle=(0,(2.3,2.3)),lw=1.65),
             Line2D([],[],color=copper,linestyle=(0,(5,2)),lw=1.65),
             Line2D([],[],color=blue,lw=0,marker='o',ms=8),
             Line2D([],[],color=teal,lw=0,marker='D',ms=8)]
    fig.legend(handles,[f'实际 GDP  +{g:.2f}%',f'清单排放  +{e:.2f}%','联合得分','最低排放比'],
               loc='upper center',bbox_to_anchor=(.525,.994),ncol=4,frameon=False,handletextpad=.43,handlelength=1.6,columnspacing=1.3)
    b.set(xlim=(-14,19.5),xlabel='两种得分的相对变化（%）')
    b.set_xticks([-10,-5,0,5,10,15])
    b.set_title('（b）两种得分的变化')
    b.set_yticks(y,[])
    b.axvline(0,color=muted,lw=1.05)
    for offset,k,m,c in [(-.16,'F增幅','o',blue),(.16,'最低排放比增幅','D',teal)]:
        x=100*dat[k].to_numpy()
        b.hlines(y+offset,0,x,color=c,lw=1.7)
        b.scatter(x,y+offset,marker=m,color=c,linewidths=0,s=53,zorder=4)
        for v,u in zip(x,y+offset):
            b.text(v+.77*np.sign(v),u,f'{v:+.2f}'.replace('-','−'),ha='left' if v>0 else 'right',va='center',color=c,fontsize=13)
    for ax in (a,b):
        ax.set_ylim(2.58,-.58)
        ax.grid(axis='x',color=grid,lw=.75)
        clean(ax)
    export_plot(fig,'4-7')
if __name__=='__main__':
    settings()
    for job in [flips,delta,example,response,ranks_map]:
        if job==delta and not WITH_GRID:continue
        job()
