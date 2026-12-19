"""读取检查结果后输出 400 dpi PNG 和嵌入字形的 PDF。"""
from 共用 import *
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt,font_manager as fm
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib.colors import to_rgb
import seaborn as sns
sns.set_context('talk')
for fam in ['Times New Roman','SimSun']:fm.findfont(fam,fallback_to_default=False)
ink='#142F47';navy='#31587A';teal='#007368';rust='#AE4324';gold='#C18826';slate='#536D7E'
edge='#D8E2E8';white='#FFFFFF';light='#F1F5F7';sea='#E0F1ED';peach='#FAECE5'
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':12,'axes.titleweight':'normal','axes.titlesize':13,
'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.75,'axes.labelsize':12,'axes.labelcolor':ink,
'axes.edgecolor':slate,'text.color':ink,'xtick.color':ink,'ytick.color':ink,'xtick.labelsize':11.6,'ytick.labelsize':11.6,
'xtick.major.width':.8,'ytick.major.width':.8,'xtick.major.size':3,'ytick.major.size':3,'legend.frameon':False,'legend.fontsize':11.7,
'pdf.fonttype':42,'ps.fonttype':42,'axes.unicode_minus':True,'axes.axisbelow':True,'figure.facecolor':white,'savefig.facecolor':white})
def fig(w,h):
    f=plt.figure(figsize=(w,h));a=f.add_axes([0,0,1,1]);a.set_xlim(0,100);a.set_ylim(0,100);a.axis('off')
    return f,a
def txt(a,x,y,s,c=ink,z=12,align='center',**kw):a.text(x,y,s,ha=align,va='center',color=c,fontsize=z,**kw)
def rect(a,x,y,w,h,col,ec=None,sw=.65):a.add_patch(Rectangle((x,y),w,h,fc=col,ec=ec or col,lw=sw))
def export(f,k):
    for fmt in ('png','pdf'):f.savefig(FIG/(k+'.'+fmt),dpi=400)
    if len(sys.argv)>1 and sys.argv[1]=='--preview':
        f.savefig(Path(sys.argv[2])/(k+'.png'),dpi=117)
    plt.close(f)
def mix(m,n,q):return tuple((1-q)*np.array(to_rgb(m))+q*np.array(to_rgb(n)))
abbr=dict(M='总体中位数',Z='保持水平',L='本省上次增速',T='本省三年趋势',R='八变量稳健岭',MR='中位数、岭等权',MRT='三法等权',S='固定分工',W='逐项收缩加权',H='逐项择优',分均='得分等权',沿分='沿用重算分',直预='直接预测',旧分='沿用已报分')
def matrix():
    m=['Z','L','T','M','R','MR','MRT','S','W','H']
    t=get('基础量误差').pivot(index='方法',columns='基础量',values='平均绝对对数误差').loc[m,TARGETS]
    f,a=fig(8.48,5.16)
    txt(a,2,95,'方法',slate,11.8,'left')
    x0=30;dx=13.6;dy=7.8
    for j,label in enumerate(TARGETS):txt(a,x0+(j+.5)*dx,95,label,ink,12.4)
    for i,(k,row) in enumerate(t.iterrows()):
        y=86.4-i*dy-(1.7 if i>=5 else 0)
        txt(a,1.9,y,k,teal if k in ('W','R','L','MRT')else slate,11.5,'left')
        txt(a,8.8,y,abbr[k],ink,11.35,'left')
        for j,num in enumerate(row):
            x=x0+j*dx;mn=t.iloc[:,j].min();mx=t.iloc[:,j].max()
            wt=(num-mn)/(mx-mn)
            col=mix('#C2E4DF',light,wt*2)if wt<.5 else mix(light,'#F1CABA',2*wt-1)
            best=abs(num-mn)<1e-10
            rect(a,x+.21,y-dy*.451,dx-.42,dy*.902,col,teal if best else None,1.45 if best else .45)
            txt(a,x+dx*.5,y,f'{num:.3f}',ink,12.4)
    a.plot([1.8,98],[50.4,50.4],color=edge,lw=.85)
    rect(a,2.15,4.2,2.75,3.1,'#C2E4DF',teal,1.15)
    txt(a,6,5.7,'列内最小值（含并列）',ink,10.8,'left')
    txt(a,52,5.7,'误差小',teal,11.2,'right')
    for i in range(72):
        q=i/71
        rect(a,53.3+i*.224,4.4,.23,2.65,mix('#C2E4DF',light,q*2)if q<.5 else mix(light,'#F1CABA',q*2-1))
    txt(a,70.7,5.7,'误差大',rust,11.2,'left')
    txt(a,98,5.7,'各列单独着色',slate,10.8,'right')
    export(f,'01_五项基础量')
def compare():
    keys=['M','R','MR','分均','MRT','S','W','H','T','直预','沿分']
    t=get('四类表现汇总').set_index('方法').loc[keys]
    f,a=fig(9.04,5.55)
    txt(a,1.8,95,'方法',slate,11.6,'left')
    rows=[('MAE','效率 MAE',23,43,.0135,.0189,lambda v:f'{v:.5f}'),('名次MAE','名次 MAE',44,61,.58,.76,lambda v:f'{v:.3f}'),
          ('方向准确率','方向准确率',62,81,.58,.75,lambda v:f'{100*v:.1f}%'),('下降判对','识别下降',82,99,0,25,lambda v:f'{int(v)} / 55')]
    for i,k in enumerate(keys):
        y=86.9-i*7.4
        if i%2==0 or k in ['R','S']:rect(a,1,y-3.57,98,7.14,sea if k=='R'else peach if k=='S'else light)
        txt(a,1.9,y,abbr[k],ink,11.6,'left')
    for n,lab,lo,hi,vmin,vmax,fmt in rows:
        txt(a,(lo+hi)*.5,95,lab,ink,11.7)
        r=hi-10.3 if n=='MAE' else hi-9.2
        def pos(v):return lo+0.65+(r-lo-.65)*(v-vmin)/(vmax-vmin)
        base=t.loc['R',n]
        a.plot([pos(base)]*2,[9.5,90.5],color='#8EA6B3',lw=.85,ls=(0,(3,3)))
        for i,k in enumerate(keys):
            y=86.9-i*7.4;v=t.loc[k,n]
            if pd.isna(v) or (n=='下降判对'and k=='沿分'):
                txt(a,(lo+hi)*.5,y,'—',slate,11)
                continue
            best=(n in ['MAE','名次MAE'] and v==t[n].min())or(n not in ['MAE','名次MAE'] and v==t[n].max())
            color=teal if best else navy
            a.plot([pos(vmin),pos(vmax)],[y,y],lw=.7,color='#C3D1D8')
            a.plot(pos(v),y,marker='D'if best else 'o',mfc=color,mec=white,mew=.5,ms=6.5 if best else 5.6)
            txt(a,hi-1.0,y,fmt(v),color,11.55,'right')
    txt(a,2,4.2,'虚线为八变量稳健岭，菱形标记列内最优结果。两项误差越低越好，右侧两项越高越好。',slate,10.8,'left')
    export(f,'02_效率排名方向')
def gains():
    t=get('逐年效率排名方向').pivot(index='方法',columns='预测年',values='MAE')
    methods=['MR','分均','S','W','H']
    f,a=fig(8.62,4.27)
    x0=22;dx=12.6
    for j,yr in enumerate([*MAIN,'五年平均']):txt(a,x0+(j+.5)*dx,92.7,str(yr),ink,12)
    for i,k in enumerate(methods):
        y=79.9-i*13.2
        txt(a,1.9,y,abbr[k],ink,11.7,'left')
        val=((t.loc['R']-t.loc[k])*1000).to_list()
        for j,r in enumerate([*val,np.mean(val)]):
            x=x0+dx*j
            rect(a,x+.32,y-5.9,dx-.64,11.8,mix(light,'#7FC9BE' if r>0 else '#E99A74',.16+.84*min(1,abs(r)/3)))
            txt(a,x+.5*dx,y,('%+.3f'%r).replace('-','−'),ink,11.9)
    a.plot([85,85],[20.8,86],color=navy,lw=.8)
    rect(a,2.2,7.6,2.85,4.3,'#9CD7CF');txt(a,6.2,9.8,'正值表示误差低于稳健岭',teal,11.2,'left')
    rect(a,40,7.6,2.85,4.3,'#F0B798');txt(a,44,9.8,'负值表示误差增加',rust,11.2,'left')
    txt(a,97.2,9.8,'单位为千分之一效率分',slate,11.2,'right')
    export(f,'03_逐年比较')
def diagnostic():
    v=get('替回真实量_误差与下降识别')
    v=v[v.方法=='R'].set_index('替回真实量').loc[TARGETS]
    f=plt.figure(figsize=(8.8,3.8))
    left=f.add_axes([.151,.19,.363,.667]);right=f.add_axes([.603,.19,.34,.667])
    for ax in [left,right]:
        ax.set_ylim(4.5,-.5);ax.set_yticks(range(5),TARGETS if ax is left else ['']*5)
        ax.tick_params(axis='y',length=0,pad=8)
        ax.spines['left'].set_visible(False)
        for i in [0,2,4]:ax.axhspan(i-.49,i+.49,fc=light,zorder=-3,lw=0)
        ax.grid(axis='x',color=edge,lw=.72)
    left.set_xlim(-2.35,4.18);left.set_xticks([-2,-1,0,1,2,3,4])
    left.set_title('（a）得分误差减少量',loc='left',pad=11)
    left.set_xlabel('千分之一效率分',labelpad=5)
    left.axvline(0,color=slate,lw=.8)
    right.set_xlim(0,55);right.set_xticks([0,10,20,30,40,50])
    right.set_title('（b）55 次下降中判对的次数',loc='left',pad=11)
    right.set_xlabel('次数',labelpad=5)
    right.axvline(17,color=navy,lw=1.1,ls='--')
    for i,(_,t) in enumerate(v.iterrows()):
        delta=t.MAE减少*1000;n=int(t.事后命中下降)
        col=teal if delta>0 else rust
        left.barh(i,delta,height=.32,color=col)
        txt(left,delta+(.083 if delta>=0 else -.083),i,('%+.2f'%delta).replace('-','−'),col,11.2,'left'if delta>=0 else 'right')
        c=teal if n>17 else rust if n<17 else navy
        right.plot([17,n],[i,i],lw=2.2,color=c)
        right.plot(17,i,'o',ms=6.6,mec=navy,mfc=white,mew=1.05)
        if n!=17:right.plot(n,i,'D',ms=6.5,mfc=c,mec=white,mew=.5)
        txt(right,n+1.9 if n>=17 else n-1.9,i,str(n),c,11.85,'left'if n>=17 else 'right')
    export(f,'04_下降漏报诊断')
def run():
    matrix();compare();gains();diagnostic()
if __name__=='__main__':run()
