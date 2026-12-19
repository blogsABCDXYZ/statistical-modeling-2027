"""按正式表读取数值，含印刷矢量 PDF 和 400 dpi PNG。可指定 --preview 路径另存小图。"""
from pathlib import Path
import shutil,argparse
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch,Patch
from matplotlib.lines import Line2D
from matplotlib import font_manager as fm
import seaborn as sns

R=Path(__file__).resolve().parents[2]
D=R/'五经普与CEADs复核'
QA=D/'核验'
O=D/'结果'
thesis=D/'第三章'
img=thesis/'图'
img.mkdir(parents=True,exist_ok=True)
sns.set_context('talk')
for face in ('Times New Roman','SimSun'):fm.findfont(face,fallback_to_default=False)
ink='#172F43';navy='#254C70';teal='#00776E';warm='#B44D27';gray='#8195A1';gold='#DE9C3C';steel='#587182'
line='#D3DEE3';white='#FFFFFF';ice='#F1F5F7';sea='#E1F1EF';sand='#FCEEE6'
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':12,'axes.titlesize':13.5,'axes.titleweight':'normal',
'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'axes.edgecolor':gray,'axes.linewidth':.8,
'xtick.labelsize':11.8,'ytick.labelsize':11.8,'axes.labelsize':12.5,'legend.fontsize':11.7,'legend.frameon':False,
'legend.handlelength':1.6,'legend.handletextpad':.46,'legend.columnspacing':1.35,'xtick.major.size':3.5,'ytick.major.size':3.5,
'axes.spines.right':False,'axes.spines.top':False,'axes.unicode_minus':True,'pdf.fonttype':42,'ps.fonttype':42,
'savefig.facecolor':white,'figure.facecolor':white,'axes.axisbelow':True,'lines.linewidth':1.85})
def save(fig,k):
    for f in ['png','pdf']:fig.savefig(img/(k+'.'+f),dpi=400)
    if pv:fig.savefig(pv/(k+'.png'),dpi=120)
    plt.close(fig)
def clean(n,folder=O):return pd.read_csv(folder/(n+'.csv'))
def blank(w,h):
    f=plt.figure(figsize=(w,h))
    a=f.add_axes([0,0,1,1]);a.set_xlim(0,100);a.set_ylim(0,100);a.axis('off')
    return f,a
def txt(a,x,y,t,c=ink,s=12,align='center',**kwargs):
    a.text(x,y,t,color=c,va='center',ha=align,fontsize=s,**kwargs)
def block(a,x,y,w,h,c,ec=None):
    a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec or c,lw=.75))
def arrow(a,x,y,b,c,k):
    a.add_patch(FancyArrowPatch((x,y),(b,c),arrowstyle='-|>',color=k,lw=1,mutation_scale=11,shrinkA=0,shrinkB=0))
def pair():
    t=clean('17类燃料逐项核验',QA).query("province=='广东' and year==2021 and 序号==1").iloc[0]
    v=clean('清单省年核对',QA).query("province=='广东' and year==2021").iloc[0]
    f,a=blank(8.25,4.91)
    for x,k,tag,col,fc in [(2,teal,'（a）能源表 · 燃烧投入',teal,sea),(52,navy,'（b）排放表 · 燃烧排放',navy,ice)]:
        block(a,x,88,46,10,k);txt(a,x+23,93,tag,white,13.2)
        for n in range(4):
            y=80.5-7.9*n
            if x==2:
                name,num=[('原煤终端用量',t.终端),('扣除非能源用途',-t.非能源),('加火力发电投入',t.火电),('加供热投入',t.供热)][n]
                txt(a,x+2,y,name,ink,11.8,'left')
                txt(a,x+44.2,y,f'{num:+,.2f}'.replace('-','−').lstrip('+' if n==0 else ' ')+'  万吨',col,12.1,'right')
            else:
                name,num=[('范围一合计  W4',v.范围1合计Mt),('扣除工业过程  V4',-v.过程Mt),('其中原煤  B4',t.原始燃烧Mt),('其余 16 种燃料',v.原始燃烧Mt-t.原始燃烧Mt)][n]
                txt(a,x+2,y,name,ink,11.8,'left')
                txt(a,x+44.2,y,f'{num:,.3f}'.replace('-','−')+'  Mt',col,12.1,'right')
                if n==1:a.plot([x+1,x+45],[y-4,y-4],color=line,lw=.9,ls='--')
        a.plot([x+1,x+45],[51.8,51.8],color=col,lw=1)
        if x==2:
            txt(a,x+23,45.6,f'原煤燃烧量  {t.文献燃烧量:,.2f} 万吨',col,12)
            txt(a,x+23,37.5,f'折合  {t.文献量折标万吨:,.2f} 万吨标准煤',col,12)
            note='按热值逐项折标，再汇总 17 种燃料'
            end=f'{v.匹配E:,.2f}  万吨标准煤'
        else:
            txt(a,x+23,45.6,'燃料合计  B4 至 R4',col,12)
            txt(a,x+23,37.5,'核对  W4 − V4  及  47 个部门之和',col,12)
            note='直接采用清单列示的 17 种燃料排放量'
            end=f'{v.原始燃烧Mt:,.3f}  Mt CO₂'
        arrow(a,x+23,32.9,x+23,26,k)
        block(a,x,2.3,46,22,fc)
        txt(a,x+23,18.2,note,col,11.3)
        txt(a,x+23,8.8,end,col,15.6)
    save(f,'3-2')
def fracture():
    z=clean('分品种年度清单核对',QA)
    u=clean('清单年度核验汇总',QA)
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
    save(f,'3-3')
def revisions():
    v=clean('30省九年均分与名次').sort_values('新均分名次').reset_index(drop=True)
    r=clean('修订前后逐年效率排名').pivot(index='province',columns='year',values='名次提升').loc[v.province]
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
        qty=rr.均分名次提升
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
    save(f,'3-4')
def leaveout():
    df=clean('预处理预测汇总')
    a=df[(df.训练起年==2014)&df.条件.str.startswith('去除')].pivot(index='条件',columns='时期',values='相对变动百分比').sort_values('2018—2022',ascending=False)
    labels=dict(ind='第二产业占比',urb='城镇化率',rd='研发强度',open='贸易开放度',es='煤类热量占比',lnKY='对数资本产出比',lnEY='对数能源产出比',lnYP='对数人均产出')
    f,ax=plt.subplots(figsize=(8.14,4.59));f.subplots_adjust(left=.23,bottom=.215,right=.961,top=.845)
    ax.set_xlim(-4.3,4.32);ax.set_ylim(len(a)-.5,-.5)
    ax.set_yticks(range(len(a)),[labels[n[2:]] for n in a.index],fontsize=11.6);ax.tick_params(axis='y',length=0,pad=7.5)
    ax.set_xticks(range(-4,5));ax.set_xlabel('删去单个变量后，平均绝对误差的相对变化（%）',labelpad=6.5)
    ax.grid(axis='x',color=line,lw=.6);ax.axvline(0,lw=.95,color=gray)
    for j,row in enumerate(a.values):
        if j%2==0:ax.axhspan(j-.5,j+.5,color='#F5F8F9',lw=0,zorder=-5)
        for k,(y,col,tag,h) in enumerate(zip(row,[teal,warm],['2018—2022 年滚动检验','2023 年跨版本检验'],['o','s'])):
            pos=j+(k-.5)*.329
            ax.plot([0,y],[pos,pos],color=col,lw=1.4)
            ax.plot(y,pos,marker=h,color=col,ms=5.8,mec=white,mew=.55,ls='none',label=tag if j==0 else None)
            txt(ax,y+(.135 if y>=0 else -.135),pos,f'{y:+.2f}'.replace('-','−'),col,10.15,'left' if y>=0 else 'right')
    ax.legend(ncol=2,loc='lower center',bbox_to_anchor=(.458,1.033))
    ax.spines['left'].set_visible(False)
    save(f,'3-5')
def comparison():
    u=clean('预测分期汇总')
    df=u[(u.时期=='2018—2022')&(u.评分=='原SBM')&u.方案.isin(['原面板','五经普与配套清单'])].set_index(['方案','方法'])
    ms=['沿用上年','三年趋势','直接同窗八项','重评后直接同窗八项','同窗五项中位数','分步同窗八项','分步原八项']
    ss=['沿用上年得分','三年趋势','直接预测','重评后直接预测','五项增长中位数','分步预测 · 同窗','分步预测 · 扩展']
    f=plt.figure(figsize=(8.65,4.62));c=f.add_axes([0,0,1,1]);c.set_xlim(0,100);c.set_ylim(0,100);c.axis('off')
    a=f.add_axes([.238,.16,.306,.70]);b=f.add_axes([.644,.16,.303,.70])
    for i,x in enumerate([a,b]):
        if not i:
            x.set_yticks(range(len(ms)),ss,fontsize=11.5);x.tick_params(axis='y',pad=9,length=0)
            x.set_xlim(.01125,.0228);x.set_xticks([.014,.016,.018,.020,.022]);x.set_title('效率得分误差',pad=10)
        else:
            x.set_yticks([]);x.set_xlim(.45,1.018);x.set_xticks([.5,.6,.7,.8,.9,1.]);x.set_title('名次误差（位）',pad=10)
        x.set_ylim(6.5,-.5);x.grid(axis='x',color=line,lw=.7);x.spines['left'].set_visible(False)
        for j,m in enumerate(ms):
            x.axhspan(j-.5,j+.5,color=(sea if j==5 else ice) if j%2 or j==6 else white,lw=0,zorder=-5)
            aa,bb=[df.loc[(k,m),['MAE','名次MAE'][i]]for k in ('原面板','五经普与配套清单')]
            x.plot([aa,bb],[j,j],color=gray,lw=1.5)
            x.plot(aa,j,'o',mfc=white,mec=navy,ms=7.3,mew=1.2,zorder=2)
            x.plot(bb,j,'D',color=teal,mec=white,ms=6.1,mew=.55,zorder=3)
            left=bb<=aa
            t0=bb+(-1 if left else 1)*[.00036,.016][i]
            txt(x,t0,j,f'{bb:.{[4,3][i]}f}',teal,10.65,'right' if left else 'left')
    txt(c,3.2,93.1,'○',navy,13.6);txt(c,5,93.1,'修订前',navy,11,'left')
    txt(c,3.2,87.4,'◆',teal,12.8);txt(c,5,87.4,'修订后',teal,11,'left')
    txt(c,59.8,3.6,'2018—2022 年平均绝对误差，数值越小越好',ink,11.2)
    save(f,'预测方法比较')
def run():
    for fmt in ['pdf','png']:
        name='3-1.'+fmt
        shutil.copyfile(R/'论文正文/第三章/图'/name,img/name)
    pair();fracture();revisions();leaveout();comparison()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--preview',type=Path);pv=p.parse_args().preview
    if pv:pv.mkdir(parents=True,exist_ok=True)
    run()
