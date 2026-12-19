"""绘制前两章的研究路线与单一参照算例，检查解析结果和现行评分程序是否相符。"""
from pathlib import Path
import sys
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter
import seaborn as sns

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/五项预测检验'))
from 评分基线 import sb, ddf
OUT=ROOT/'论文正文/第一至六章/图'
sns.set_context('talk')
FONTS=['Times New Roman','SimSun']
for family in FONTS:
    fm.findfont(family,fallback_to_default=False)
ink='#17364D';teal='#02746B';rust='#B84922';slate='#496679'
grid='#D8E4E7';line='#92A9B4'
mpl.rcParams.update({'font.family':FONTS,'font.size':13,'axes.spines.top':False,
    'axes.spines.right':False,'axes.linewidth':.85,'axes.edgecolor':slate,'text.color':ink,
    'xtick.color':ink,'ytick.color':ink,'axes.labelcolor':ink,'xtick.labelsize':12.2,
    'ytick.labelsize':12.2,'xtick.major.size':3.7,'ytick.major.size':3.7,
    'xtick.major.width':.8,'ytick.major.width':.8,'axes.axisbelow':True,
    'axes.unicode_minus':True,'figure.facecolor':'white','savefig.facecolor':'white',
    'svg.fonttype':'path','svg.hashsalt':'efficiency12'})

def export(fig,number):
    OUT.mkdir(parents=True,exist_ok=True)
    fig.savefig(OUT/(number+'.png'),dpi=420)
    svg=OUT/(number+'.svg')
    fig.savefig(svg,metadata={'Date':None})
    svg.write_text('\n'.join(l.rstrip() for l in svg.read_text('utf8').splitlines())+'\n',encoding='utf8',newline='\n')
    if '--预览' in sys.argv:
        fig.savefig(Path(sys.argv[sys.argv.index('--预览')+1])/(number+'.png'),dpi=117)
    plt.close(fig)

def flow():
    fig=plt.figure(figsize=(9.46,6.09))
    a=fig.add_axes([0,0,1,1],xlim=(0,10),ylim=(0,6.44))
    a.axis('off')
    def rect(x,y,w,h,fc,ec='none'):
        a.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=1))
    def text(x,y,words,col=ink,size=14.1):
        return a.text(x,y,words,fontsize=size,color=col,ha='center',va='center')
    def segment(x,y,x2,y2,c=line):
        a.plot([x,x2],[y,y2],lw=1.14,c=c,solid_capstyle='butt')
    def down(x,y1,y2):
        a.add_patch(FancyArrowPatch((x,y1),(x,y2),arrowstyle='-|>',
            mutation_scale=12,shrinkA=0,shrinkB=0,lw=1.18,color=slate))
    centers=[2.54,7.46]
    rect(.17,5.21,9.66,1.12,'#EFF4F7')
    rect(.17,6.29,9.66,.045,ink)
    text(5,5.97,'2013—2022 年省级面板     30 省 × 10 年',ink,15.1)
    text(5,5.53,'统一实际 GDP 版本、估算资本存量、核对能源消费总量与属地排放',slate,13.65)
    segment(5,5.21,5,4.97,slate)
    segment(centers[0],4.97,centers[1],4.97,slate)
    for i,(x,col,pal,lab,first,second,output) in enumerate([
        (centers[0],ink,'#EFF4F7','历史评价',
         ('2014—2022 年共 270 个省年','九年共同前沿，评分时剔除自身'),
         ('同省相邻年度共 240 对','固定两期共同参照，分解得分变化'),
         ('比较排放总量、强度与效率','检验排放列新增的信息')),
        (centers[1],teal,'#E8F5F2','滚动预测',
         ('2018—2022 年共 5 轮预测','只用目标年以前的记录构造前沿'),
         ('每轮留出 30 省，共 150 个省年','比较直接预测与先预测基础量再评分'),
         ('评价得分、名次和下降识别','复核方法变化对结论的影响'))]):
        x0=x-2.37
        down(x,4.97,4.68)
        rect(x0,4.09,4.74,.57,col)
        text(x,4.375,lab,'white',15.0)
        for height,rows in [(3.09,first),(1.64,second),(.134,output)]:
            fill=pal if rows==output else 'white'
            rect(x0,height,4.74,1.0,fill,grid if rows!=output else 'none')
            text(x,height+.693,rows[0],col,14.1)
            text(x,height+.303,rows[1],ink,13.18)
        down(x,3.09,2.68)
        down(x,1.64,1.17)
        rect(x0,.122,4.74,.036,col)
    export(fig,'1-1')

def theoretical(q):
    return np.where(q<=1,.9/(1+(1/q-.9)/2),1/(1-(1-1/q)/2))

def jump():
    ref=np.array([[.8,1.,.9,1.,.9]])
    check_q=np.unique(np.r_[np.linspace(.98,1.02,41),1.,1.001])
    solved=[sb(np.array([1.,1.,1.,v,1.]),ref,details=True) for v in check_q]
    residual=np.max(np.abs(np.array([q[0] for q in solved])-theoretical(check_q)))
    assert residual<1e-10
    assert all(p[2]==('普通' if q<=1. else '超效率') for p,q in zip(solved,check_q))
    direct=np.array([ddf(np.array([1.,1.,1.,v,1.]),ref) for v in check_q])
    assert np.max(np.abs(direct-(1-np.minimum(0.,1/check_q-1))))<1e-10
    print('两种计分各复算',len(solved),'个点，SBM 最大分差',residual)
    print('方向距离对照', [f'{v:.6f}' for v in direct[(check_q==1.)|(check_q==1.001)]])
    fig,ax=plt.subplots(figsize=(8.67,4.48),gridspec_kw={'left':.114,'right':.967,'bottom':.21,'top':.935})
    ax.set_xlim(-2.03,2.03);ax.set_ylim(.820,1.054)
    ax.set_xticks([-2,-1,0,1,2])
    ax.set_yticks([.85,.90,.95,1.,1.05])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:.2f}'))
    ax.grid(axis='y',lw=.8,color=grid)
    ax.axvline(0,lw=1.05,color=line,ls=(0,(3,3)),zorder=1)
    ax.set_xlabel('被评价单元相对参照单元的实际产出差异（%）',fontsize=13.0,labelpad=8)
    ax.set_ylabel('效率得分',fontsize=13.1,labelpad=9)
    l=np.linspace(-2,0,301);r=np.linspace(0,2,301)
    ax.plot(l,theoretical(1+l/100),color=teal,lw=2.5,zorder=3)
    ax.plot(r,1/(1-(1-1/(1+r/100))/2),color=rust,lw=2.5,zorder=3)
    s0=theoretical(1.);s1=theoretical(1.001)
    ax.scatter([0],[s0],s=69,c=teal,ec='white',lw=1,zorder=5)
    ax.scatter([0],[1],s=61,c='white',ec=rust,lw=1.7,zorder=5)
    ax.scatter([.1],[s1],s=69,c=rust,ec='white',lw=1,zorder=6)
    ax.text(-1.57,.870,'普通阶段',fontsize=13.3,ha='center',color=teal)
    ax.text(1.54,1.021,'超效率阶段',fontsize=13.3,ha='center',color=rust)
    def callout(x,y,tx,ty,title,ha,color):
        ax.annotate(title,(x,y),xytext=(tx,ty),fontsize=12.6,color=color,
           ha=ha,va='center',arrowprops=dict(arrowstyle='-',color=color,lw=.9,
           shrinkA=4,shrinkB=5,connectionstyle=f'angle,angleA=0,angleB={63 if ty>y else -63},rad=0'))
    callout(0,s0,.67,.893,'产出相等时为 %.6f'%s0,'left',teal)
    callout(.1,s1,.67,.964,'产出高 0.1%% 时为 %.6f'%s1,'left',rust)
    ax.annotate('右极限为 1',(0,1),xytext=(-.60,1.023),fontsize=12.6,ha='right',va='center',
        arrowprops=dict(arrowstyle='-',lw=.9,color=slate,shrinkA=4,shrinkB=5))
    export(fig,'2-1')

if __name__=='__main__':
    flow()
    jump()
