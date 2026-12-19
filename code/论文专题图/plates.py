"""十三个独立构图。每个函数只读取 evidence.build 生成的该图数据。"""
from canvas import *
from evidence import CHANGES,MEAS,TYPES,FACT,MAIN,ROUTES
import pandas as pd

def guangdong(p):
    t=p.tab('广东年度指标','year')
    a,b=t.loc[2020],t.loc[2021]
    x=linear(0,10,36,228)
    y=linear(-2,12,161,24)
    p.at(14,7,'属地排放同比（%）',10.4,INK,bold=True)
    p.poly([(x(0),y(0)),(x(0),y(12)),(x(10),y(12)),(x(10),y(10))],tint(ORA,.104))
    for i in range(-2,13,2):
        p.line(x(0),y(i),x(10),y(i),SEAM if i==0 else GRID,.72 if i==0 else .45)
        p.rt(29,y(i),str(i).replace('-','−'),9.3,MUTE)
    for i in range(0,11,2):
        p.line(x(i),y(-2),x(i),y(12),GRID,.47)
        p.ct(x(i),173,i,9.3,MUTE)
    p.line(x(0),y(0),x(10),y(10),BROWN,1,(4,2))
    p.at(46,41,'碳强度上升',10.5,BROWN,bold=True)
    p.at(46,56,'排放增速更高',9,MUTE)
    p.rt(134,123,'碳强度下降',9.3,PETROL,bbox=dict(facecolor=W,edgecolor='none',pad=.25))
    p.ct(131,192,'实际 GDP 同比（%）',10,INK)
    # 标签均给出结束年份；两种年度增速不以双纵轴绘制。
    offsets={2015:(7,7,'l'),2016:(7,-2,'l'),2017:(7,-2,'l'),2018:(-10,-7,'r'),
             2019:(-8,-4,'r'),2020:(-14,1.3,'r'),2021:(-9,-1,'r'),2022:(8,0,'l')}
    for k,(dx,dy,al) in offsets.items():
        r=t.loc[k]
        xx,yy=x(r.GDP_constant同比百分数),y(r.Carbon同比百分数)
        if k in (2018,2020):p.line(xx,yy,xx+dx+1.5,yy+dy,MUTE,.6)
        hit=k==2021
        p.dot(xx,yy,4.4 if hit else 3.25,ORA if hit else TEAL,'d' if hit else 'o',W,.8)
        p.at(xx+dx,yy+dy,k,10.8 if hit else 9.6,BROWN if hit else INK,al,hit,bbox=dict(facecolor=tint(ORA,.104) if hit else W,edgecolor='none',pad=.2))
    p.line(242,2,242,198,GRID,.7)
    p.at(255,7,'广东',10.5,INK,bold=True)
    for xx,label in zip((355,412,465),('2020 年','2021 年','变化')):
        p.rt(xx,7,label,10,MUTE)
    p.line(255,19,466,19,INK,.7)
    for j,(k,n,dec) in enumerate([('GDP_constant','实际 GDP',2),('energy_total','能源消费',2),('Carbon','属地排放',3),('碳强度_吨每万元','碳强度',6),('得分','效率得分',6),('同年名次','省际名次',0)]):
        yy=[32,54,76,98,126,148][j]
        if j==4:
            p.band(252,115,468,137,tint(TEAL,.105))
            p.line(255,111,466,111,SEAM,.7)
        col=PETROL if j==4 else (BROWN if j in [2,3] else INK)
        p.at(255,yy,n,9.6,col,bold=j in [2,3,4])
        for xx,r in [(355,a),(412,b)]:
            p.rt(xx,yy,f'{r[k]:,.{dec}f}',10,INK)
        text=signed(b[k+'同比百分数'])+'%' if j<=3 else signed(b[k]-a[k],6) if j==4 else '不变'
        p.rt(465,yy,text,10.2 if j!=4 else 9.75,col,True)
    p.line(255,160,466,160,SEAM,.64)
    p.at(255,174,'实际 GDP 以亿元计，能源以万吨标准煤计。',9.05,MUTE)
    p.at(255,191,'排放以百万吨计，强度以吨／万元计。',9.05,MUTE)

def threshold(p):
    theory=p.tab('公式构造例')
    sh=p.tab('上海扰动').query("口径=='滚动240'")
    e=p.tab('上海边界解','口径').loc['滚动240']
    y=linear(.82,1.02,149,31)
    p.at(14,8,'（a）单一参照算例',10.8,INK,bold=True)
    p.at(247,8,'（b）上海的历史参照',10.8,INK,bold=True)
    p.line(241,3,241,198,GRID,.7)
    for j,(lx,rx,x0,x1,bnd) in enumerate([(43,228,-.2,.6,0),(277,463,0,.8,e.临界增幅百分数)]):
        x=linear(x0,x1,lx,rx)
        xx=x(bnd)
        p.band(lx,31,xx,149,tint(TEAL,.072))
        p.band(xx,31,rx,149,tint(ORA,.076))
        for tick in [.85,.90,.95,1]:
            p.line(lx,y(tick),rx,y(tick),GRID,.55)
            p.rt(lx-6,y(tick),fmt(tick),9.25,MUTE)
        for tick in np.linspace(x0,x1,5):
            p.line(x(tick),149,x(tick),153,SEAM,.7)
            p.ct(x(tick),161,'0' if abs(tick)<1e-6 else fmt(tick,1),9.5,MUTE)
        p.line(lx,149,rx,149,SEAM,.72)
        p.line(xx,31,xx,149,MUTE,.8,(3,2.25))
        p.ct((lx+xx)/2,22,'普通',9.4,PETROL)
        p.ct((xx+rx)/2,22,'超效率',9.4,BROWN)
        if not j:
            # q=1 仅属于普通段。超效率段在 q=1 画空心点。
            for k,c in [('普通',TEAL),('超效率',ORA)]:
                d=theory[theory.阶段==k].query('-.2<=比参照产出高百分数<=.6')
                if k=='超效率':p.path(x(np.r_[0,d.比参照产出高百分数]),y(np.r_[1,d.两阶段得分]),c,1.98)
                else:p.path(x(d.比参照产出高百分数),y(d.两阶段得分),c,1.98)
            eq=theory[theory.比参照产出高百分数==0].两阶段得分.iloc[0]
            nx=theory[theory.比参照产出高百分数==.1].两阶段得分.iloc[0]
            p.dot(xx,y(eq),3.6,TEAL,'o',W,.7)
            p.dot(xx,y(1),3.3,W,'o',ORA,1.4)
            p.dot(x(.1),y(nx),3.4,ORA,'d',W,.6)
            p.path([x(.1),x(.1),x(.1)+6],[y(nx)+5,60,60],BROWN,.75)
            p.at(x(.1)+9,60,f'+0.1% 时 {nx:.6f}',9.8,BROWN,bold=True)
            p.at(xx+10,84,'右极限为 1',9.4,INK)
            p.at(xx+10,y(eq),f'等产出时 {eq:.6f}',10,PETROL,bold=True)
            p.ct((lx+rx)/2,178,'相对参照产出的差异（%）',9.75)
            p.ct((lx+rx)/2,194,'圆点实心为取值，空心为极限',9.1,MUTE)
        else:
            for k,c in [('普通',TEAL),('超效率',ORA)]:
                d=sh[sh.阶段==k].query('增幅百分数<=.800001')
                p.path(x(d.增幅百分数),y(d.得分),c,1.95)
            p.dot(x(bnd-.0001),y(e.左侧),3.6,TEAL,'o',W,.6)
            p.dot(x(bnd+.0001),y(e.右侧),3.5,ORA,'d',W,.65)
            p.rt(xx-7,y(e.右侧),f'{e.右侧:.6f}',9.7,BROWN,True,bbox=dict(facecolor=tint(TEAL,.072),edgecolor='none',pad=.4))
            p.at(xx+7,y(e.左侧),f'{e.左侧:.6f}',9.7,PETROL,bold=True)
            p.rt(xx-8,76,'临界增幅',9.5,MUTE)
            p.rt(xx-8,92,f'{bnd:.4f}%',12,INK,True)
            p.at(xx+8,76,'两侧分差',9.5,MUTE)
            p.at(xx+8,92,f'{e.两侧差:.6f}',12,INK,bold=True)
            p.ct((lx+rx)/2,178,'相对核算 GDP 的增幅（%）',9.75)
            p.ct((lx+rx)/2,194,'实心点为临界值两侧的数值解',9.1,MUTE)
    p.rt(228,8,'纵轴为得分',9,MUTE)
    p.rt(465,8,'纵轴为得分',9,MUTE)

def capital(p):
    t=p.tab('资本形成与折旧留存')
    amounts=t.证据类别.value_counts()
    share=t[t.year==2022].set_index('province').外推流量留存占比.sort_values(ascending=False,kind='stable')*100
    m=t.pivot(index='year',columns='province',values='证据类别')[share.index]
    marker={'年鉴原表':(TEAL,'o'),'年鉴索引':(W,'o'),'日均推算':(INK,'^'),'增速外推':(ORA,'s')}
    for col,k in zip([19,138,252,361],['年鉴原表','年鉴索引','日均推算','增速外推']):
        c,s=marker[k]
        p.dot(col,7,3.8,c,s,BLUE if c==W else None,1.33)
        p.at(col+10,7,f'{k}  {amounts[k]} 项',10,INK,bold=True)
    p.line(14,20,466,20,SEAM,.6)
    xs=columns(50,459,30)
    for idx,pr in enumerate(share.index):
        if (idx//5)%2==0:p.band(xs[idx]-7,24,xs[idx]+7,94,MIST)
    for yy,(year,row) in zip(columns(31,86,5),m.iterrows()):
        p.rt(37,yy,year,9.75,MUTE)
        for xx,kind in zip(xs,row):
            c,s=marker[kind]
            p.dot(xx,yy,3.65,c,s,BLUE if c==W else None,1.25)
    p.at(14,104,'2022 年外推留存占比（%）',9.6,INK,bold=True)
    p.rt(466,104,f'最高值　{share.index[0]} {share.max():.2f}%        中位数  {share.median():.2f}%',9.7,PETROL,True)
    y=linear(0,70,159,113)
    for tick in [0,30,60]:
        p.rt(37,y(tick),tick,9.35,MUTE)
        p.line(43,y(tick),466,y(tick),SEAM if not tick else GRID,.6)
    for j,(xx,(pr,z)) in enumerate(zip(xs,share.items())):
        if z:p.band(xx-4.8,y(z),xx+4.8,y(0),TEAL if j==0 else BLUE,z=4)
        else:p.dot(xx,159,1.8,W,'o',MUTE,.9)
        p.vertical_label(xx,171,pr,9.35,11.5,INK)
    ym=y(share.median())
    p.line(43,ym,466,ym,W,2,z=5)
    p.line(43,ym,466,ym,INK,.83,(3.8,2.2),z=6)
    p.at(419,ym+9,'中位线',9.1,MUTE)
    p.ct(431,147,'5 省为零',9.0,MUTE)

def sensitivity(p):
    tab=p.tab('九种处理的绝对位差分布','条件')
    groups=['一位','二至四位','五位以上','不变']
    colors4=[TEAL,BLUE,ORA,tint(BLUE,.105)]
    for xx,k,col in zip([17,92,172,255],['1 位','2—4 位','至少 5 位','名次不变'],colors4):
        p.dot(xx,7,3.85,col,'s',SEAM if k=='名次不变' else None,.65)
        p.at(xx+8,7,k,9.55)
    p.rt(466,7,'浅色段内标出名次不变数',9.15,MUTE)
    x=linear(0,270,129,246)
    p.at(14,28,'每次改变的条件',9.7,MUTE)
    for z in [0,90,180,270]:
        p.ct(x(z),28,z,9.1,MUTE)
        p.line(x(z),35,x(z),198,GRID,.6,z=0)
    for xx,s in [(274,'1 位'),(310,'2—4 位'),(344,'≥5 位'),(381,'变动数'),(423,'均值／位'),(466,'最大／位')]:
        p.rt(xx,28,s,9.05,MUTE)
    for j,(key,row) in enumerate(tab.iterrows()):
        yy=45+j*18.1
        p.at(14,yy,CHANGES[key],9.35,INK if j>0 else BLUE,bold=j==0)
        left=0
        for k,col in zip(groups,colors4):
            n=int(row[k])
            if n==0:continue
            p.band(x(left),yy-6.38,x(left+n),yy+6.38,col,z=2)
            if k=='不变':p.ct(x(left+n/2),yy,n,9.4,INK,True)
            if left>0 and min(n,left)>6:p.line(x(left),yy-6.38,x(left),yy+6.38,W,.48)
            left+=n
        for v,lab in zip([274,310,344],groups[:3]):p.rt(v,yy,int(row[lab]),9.8,INK if row[lab] else MUTE)
        p.rt(381,yy,int(row.变动数),10.55,BLUE if row.变动数 else MUTE,True)
        p.rt(423,yy,fmt(row.平均位差,3),9.75)
        p.rt(466,yy,int(row.最大位差),9.95)
    p.line(14,35,466,35,SEAM,.65)
    p.line(353,20,353,199,GRID,.56)

def ranks(p):
    d=p.tab('九年均分名次','province')
    x=linear(1,30,40,215)
    y=linear(1,30,26,160)
    p.at(14,7,'CRS 名次（第 1 位在上）',10.05,INK,bold=True)
    p.poly([(x(1),y(1)),(x(30),y(30)),(x(1),y(30))],tint(ORA,.09))
    for z in [1,5,10,15,20,25,30]:
        p.line(x(z),y(1),x(z),y(30),GRID,.54)
        p.line(x(1),y(z),x(30),y(z),GRID,.54)
        p.rt(30,y(z),z,9.25,MUTE)
        p.ct(x(z),173,z,9.25,MUTE)
    p.line(x(1),y(1),x(30),y(30),MUTE,.84,(4,2.5))
    p.ct(125,192,'VRS 名次（第 1 位在左）',9.9)
    for key,row in d.iterrows():
        xx,yy=x(row.得分均值排序),y(row.CRS均值排序)
        if key in ['青海','宁夏','海南']:
            p.dot(xx,yy,4,ORA,'d',W,.82,z=9)
        elif key=='河北':p.dot(xx,yy,3.95,BLUE,'s',W,.88,z=9)
        else:p.dot(xx,yy,3.35,TEAL,'o',W,.72)
    for key,dx,dy,al,c in [('青海',8,-6,'l',BROWN),('宁夏',8,-4,'l',BROWN),('海南',8,-3,'l',BROWN),('河北',-5,-13,'c',BLUE)]:
        z=d.loc[key]
        p.at(x(z.得分均值排序)+dx,y(z.CRS均值排序)+dy,key,9.9,c,al,True,bbox=dict(facecolor=W if key=='河北' else tint(ORA,.09),edgecolor='none',pad=.24))
    p.ct(164,38,'CRS 名次靠前',9.7,BLUE,bbox=dict(facecolor=W,edgecolor='none',pad=.4))
    p.ct(94,117,'CRS 名次靠后',9.7,BROWN,bbox=dict(facecolor=tint(ORA,.09),edgecolor='none',pad=.4))
    p.line(234,2,234,199,GRID,.7)
    p.at(246,7,'选列省份',10.1,INK,bold=True)
    p.rt(466,7,'两阶段排名与普通阶段规模效率',9.05,MUTE)
    for xx,s in [(309,'VRS'),(350,'CRS'),(402,'相差／位'),(465,'规模效率')]:
        p.rt(xx,28,s,9.5,MUTE)
    p.line(246,37,466,37,SEAM,.7)
    for i,k in enumerate(['青海','宁夏','海南','河北','广东','北京']):
        r=d.loc[k]
        yy=49+i*19.7
        if i<2:p.band(244,yy-9.2,468,yy+9.2,tint(ORA,.095))
        if i<4:p.dot(250,yy,3.3,BLUE if i==3 else ORA,'s' if i==3 else 'd')
        else:p.dot(250,yy,3.05,TEAL)
        p.at(260,yy,k,10.4,INK,bold=True)
        for xx,val in zip([309,350,402],[r.得分均值排序,r.CRS均值排序,r.绝对位差]):
            p.rt(xx,yy,int(val),10.75,BROWN if xx==402 and i<2 else INK,xx==402)
        p.rt(465,yy,fmt(r.规模效率,4),10.45)
    p.line(246,158,466,158,SEAM,.58)
    p.at(246,172,'VRS 限制参照权重之和为 1。',9.6,MUTE)
    p.at(246,191,'CRS 允许参照组合按比例缩放。',9.6,MUTE)

def leaveout(p):
    rows=p.tab('移出后影响','移出省份').query('得分变动>0')
    delta=p.tab('移出后逐次增量').query('得分改变')
    x=linear(0,261,51,155)
    u=linear(0,.5,209,324)
    p.at(14,8,'移出',9.6,MUTE)
    p.ct(105,8,'增分的省年数',10.3,PETROL,True)
    p.ct(265,8,'单次得分增量',10.3,BLUE,True)
    p.rt(387,8,'最大增量',9.7,MUTE)
    p.rt(466,8,'最大增量出现于',9.4,MUTE)
    for z in [0,100,200,261]:
        p.ct(x(z),26,z,9.4,MUTE)
        p.line(x(z),34,x(z),178,GRID,.55)
    for z in [0,.1,.2,.3,.4,.5]:
        p.ct(u(z),26,'0' if not z else fmt(z,1),9.3,MUTE)
        p.line(u(z),34,u(z),178,GRID,.55)
    p.line(14,34,466,34,SEAM,.65)
    for j,(drop,r) in enumerate(rows.iterrows()):
        yy=46+j*20
        if j>0:p.line(14,yy-10,466,yy-10,GRID,.42,z=0)
        p.at(14,yy,drop,10.15,INK,bold=True)
        p.band(x(0),yy-4.7,x(261),yy+4.7,tint(TEAL,.12))
        p.band(x(0),yy-4.7,x(r.得分变动),yy+4.7,TEAL,z=4)
        p.rt(186,yy,int(r.得分变动),11.25,PETROL,True)
        for v in delta[delta.移出省份==drop].增量.sort_values():
            p.line(u(v),yy-5.2,u(v),yy+5.2,BLUE,.52,z=4)
        p.dot(u(r.最大变化),yy,3.6,ORA,'d',W,.75,z=6)
        p.rt(387,yy,fmt(r.最大变化,6),10.4,BROWN if drop=='青海' else INK,True)
        p.rt(466,yy,f'{r.最大增量省份}  {r.最大增量年份:.0f}',9.95)
    p.line(14,178,466,178,SEAM,.6)
    p.line(19,187,19,196,BLUE,.85)
    p.at(27,192,'每条短线为一次正增量，相近值可能重叠',9.1,MUTE)
    p.dot(259,192,3.5,ORA,'d')
    p.at(269,192,'每行最大增量，包含在左侧次数内',9.1,MUTE)

def drivers(p):
    d=p.tab('广东五项分解').iloc[0]
    m=p.tab('各项绝对贡献居首次数','最大绝对项').次数
    x=linear(-.06,.16,78,319)
    p.at(14,7,'基础量',9.7,MUTE)
    p.ct(195,7,'固定参照下的得分贡献',10.25,INK,True)
    p.rt(392,7,'顺序均值',9.7,MUTE)
    p.rt(466,7,'居首次数',9.7,MUTE)
    for tick in [-.05,0,.05,.1,.15]:
        p.line(x(tick),35,x(tick),141,INK if tick==0 else GRID,.92 if tick==0 else .64)
        p.ct(x(tick),25,fmt(tick,2) if tick else '0',9.42,INK if not tick else MUTE)
    for j,key in enumerate(['实际GDP','能耗','资本','碳能比','人口']):
        yy=46+j*20.9
        pos=d[key]>0
        c,word=(TEAL,PETROL) if pos else (ORA,BROWN)
        p.at(14,yy,{'实际GDP':'实际 GDP','能耗':'能源消费','资本':'资本存量'}.get(key,key),9.9,INK)
        low,high=d['最小'+key],d['最大'+key]
        p.band(min(x(0),x(d[key])),yy-4.95,max(x(0),x(d[key])),yy+4.95,tint(c,.15),z=1)
        p.line(x(low),yy,x(high),yy,c,2.05,z=5)
        for v in [low,high]:p.line(x(v),yy-3.4,x(v),yy+3.4,c,1.2,z=6)
        p.dot(x(d[key]),yy,4,c,'o' if pos else 'd',W,.8,z=7)
        p.rt(392,yy,signed(d[key],6),10.75,word,True)
        p.rt(466,yy,f'{m[key]} / 240',10,INK)
    p.line(14,148,466,148,SEAM,.62)
    for j,(xx,tag,k) in enumerate([(83,'五项贡献之和','固定参照分差'),(242,'参照净贡献','参照净贡献'),(401,'正式分差','正式得分变动')]):
        p.ct(xx,163,tag,9.6,MUTE)
        p.ct(xx,185,fmt(d[k],6),14.3,PETROL if j==2 else INK,True)
    for xx,s in [(163,'+'),(322,'=')]:p.ct(xx,183,s,15,INK,True)

def flows(p):
    t=p.tab('全部八种组合',['得分上升','排放上升','强度上升']).次数
    dest=[(True,True),(True,False),(False,False)]
    count=np.array([[int(t.loc[(u,*v)]) for v in dest] for u in [True,False]])
    widths=count*.63
    left=np.array([27,27+widths[0].sum()+14])
    right=np.r_[27,27+np.cumsum(widths.sum(axis=0)+7)[:2]]
    bars=[ORA,BLUE,TEAL]
    start=111
    end=332
    p.at(14,7,'效率得分',10.4,INK,bold=True)
    p.ct(219,7,'带宽表示相邻年度对数',9.7,MUTE)
    p.rt(466,7,'属地排放总量与碳强度',10.4,INK,True)
    for j in range(3):
        for i in [1,0]:
            v=count[i,j]
            h=widths[i,j]
            y0=left[i]+sum(widths[i,:j])
            y1=right[j]+sum(widths[:i,j])
            c=bars[j]
            p.ribbon(start,end,y0,y1,h,tint(c,.54 if i==0 else .29),z=2 if i==0 else 1)
            p.band(start-6,y0+.3,start,y0+h-.3,c,z=5)
            p.band(end,y1+.3,end+6,y1+h-.3,c,z=5)
            p.rt(start-10,y0+h/2,v,10.25,INK,True)
            p.at(end+10,y1+h/2,v,10.25,INK,bold=True)
    for i,k in enumerate(['得分上升','得分下降']):
        h=widths[i].sum()
        yy=left[i]+h/2
        p.at(14,yy-10,k,10.45,INK,bold=True)
        p.at(14,yy+10,count[i].sum(),16.2,INK,bold=True)
        p.line(74,left[i]+.3,74,left[i]+h-.3,INK,1.4)
    for j,k in enumerate(['总量升、强度升','总量升、强度降','总量降、强度降']):
        h=widths[:,j].sum()
        yy=right[j]+h/2
        p.line(366,right[j]+.3,366,right[j]+h-.3,bars[j],1.95)
        p.at(377,yy-7,k,10.15,INK,bold=True)
        p.at(377,yy+8,f'{count[:,j].sum()} 对',10.5,[BROWN,BLUE,PETROL][j],bold=True)

def reversals(p):
    d=p.tab('反转集合',['范围','规模'])
    y=linear(0,270,145,31)
    p.line(240,4,240,198,GRID,.7)
    for j,(k,s) in enumerate([('主口径','全社会能耗与属地排放'),('燃烧口径','燃烧能耗与燃烧排放')]):
        r=d.loc[(k,'VRS')]
        offset=j*232
        l=offset+35
        right=offset+231
        p.at(offset+14,8,s,10.6,INK,bold=True)
        p.rt(offset+232,8,'单位为对',9.4,MUTE)
        xs=columns(l+19,right-19,5)
        steps={1:(r.一般转等比,r.等比也会反转),3:(r.等比也会反转,r.一般转实际)}
        values=[r.一般转等比,r.实际抵消,r.等比也会反转,r.实际新增,r.一般转实际]
        for z in [0,100,200]:
            p.line(l,y(z),right,y(z),GRID if z else SEAM,.58,z=0)
            p.rt(l-5,y(z),z,9.2,MUTE)
        for ii,z in enumerate([r.一般转等比,r.等比也会反转,r.等比也会反转,r.一般转实际]):
            p.line(xs[ii]+12,y(z),xs[ii+1]-12,y(z),MUTE,.8,(2,1.5),z=4)
        for ii,(xx,zz,co,name) in enumerate(zip(xs,values,[INK,ORA,BLUE,TEAL,INK],['等比','抵消','共有','新增','清单'])):
            if ii in [0,2,4]:
                y0,y1=y(zz),y(0)
                label=str(zz)
                p.band(xx-12.9,y0,xx+12.9,y1,co)
                p.ct(xx,y0+12,label,11.8,W,True)
            else:
                a,b=steps[ii]
                if abs(b-a)!=zz:raise ValueError('增减柱高度和反转对数不一致')
                y0,y1=y(max(a,b)),y(min(a,b))
                p.band(xx-12.9,y0,xx+12.9,y1,co)
                p.ct(xx,y0-9,('−' if ii==1 else '+')+str(zz),11.45,BROWN if ii==1 else PETROL,True)
            p.ct(xx,157,name,9.5,INK)
        p.line(offset+14,169,offset+232,169,SEAM,.62)
        p.at(offset+14,185,'互换次序',9.6,MUTE)
        p.ct(offset+130,184,f'{r.实际抵消} + {r.实际新增} = {r.等比转实际}',13.2,INK,True)
        p.rt(offset+232,184,f'{100*r.等比转实际/r.比较对:.2f}%',11.45,PETROL,True)

def routes(p):
    w=p.tab('历史信息窗口','预测年')
    rr=p.tab('贵州两条路线','方法')
    p.line(244,3,244,198,GRID,.7)
    p.at(14,7,'各轮记录所属年份',10.5,INK,bold=True)
    p.rt(232,7,'每年 30 省',9.35,MUTE)
    x=linear(2014,2022,53,224)
    p.rt(36,26,'目标',9.25,MUTE)
    for k in range(2014,2023):p.ct(x(k),26,k,8.7,MUTE)
    for j,(t,r) in enumerate(w.iterrows()):
        yy=46+25.7*j
        p.rt(37,yy,t,10.25,INK,True)
        for a,key,c,dy in [(2014,'历史参照',BLUE,-6.8),(2015,'增长训练',TEAL,0),(2016,'内层误差',INK,6.8)]:
            p.band(x(a)-9.3,yy+dy-2.7,x(t-1)+9.3,yy+dy+2.7,c)
        p.dot(x(t),yy,4,ORA,'d')
        if t<2022:p.line(x(t)+9,yy,x(2022)+8,yy,GRID,.68,(2,2))
    for xx,yy,co,lab in [(14,175,BLUE,'历史参照（上）'),(125,175,TEAL,'增长训练（中）'),(14,193,INK,'内层误差（下）'),(125,193,ORA,'预测目标年')]:
        if co==ORA:p.dot(xx+7,yy,3.5,co,'d')
        else:p.band(xx,yy-2.75,xx+14,yy+2.75,co)
        p.at(xx+19,yy,lab,9.4,MUTE)
    p.at(256,7,'贵州 2018 年',10.5,INK,bold=True)
    p.rt(466,7,'同用八项上年特征',9.3,MUTE)
    p.at(256,26,'首轮参照 120 条，训练 90 条，内层误差 60 条。',9.05,MUTE)
    p.line(256,39,466,39,SEAM,.61)
    p.at(256,52,'相对上年重算分的变化',9.6,INK)
    p.rt(466,52,f'上年 {rr.loc["R","上年分"]:.6f}',9.6,INK,True)
    p.rt(466,67,'2018 年得分',9.0,MUTE)
    xx=linear(-.0016,.0016,318,399)
    p.line(xx(0),72,xx(0),153,SEAM,.72,(3,2))
    for q in [-.001,0,.001]:
        p.ct(xx(q),67,'0' if q==0 else signed(q,3),8.87,MUTE)
    bb=rr.loc['R','上年分']
    for j,(tag,z,col,shape) in enumerate([('直接预测 D',rr.loc['D','预测分'],ORA,'d'),('分步评分 R',rr.loc['R','预测分'],TEAL,'o'),('事后核算',rr.loc['R','实绩分'],INK,'s')]):
        yy=86+27.3*j
        p.at(256,yy,tag,9.6,INK)
        p.line(xx(0),yy,xx(z-bb),yy,col,2.05)
        p.dot(xx(z-bb),yy,3.7,col,shape)
        p.rt(466,yy,fmt(z,6),11,BROWN if not j else PETROL if j==1 else INK,True)
    p.line(256,155,466,155,SEAM,.61)
    p.at(256,173,'D 直接预测分差。R 预测五项后重算得分。',9.35,INK)
    p.at(256,192,f'绝对误差    D  {rr.loc["D","绝对误差"]:.6f}      R  {rr.loc["R","绝对误差"]:.6f}',9.6,MUTE)

def matrix(p):
    d=p.tab('五项误差和得分误差','方法')
    base=p.tab('得分与名次汇总','方法').loc['D','得分MAE']
    ranks=d.loc[MAIN[:7],FACT].rank()
    p.at(14,7,'方法',9.8,MUTE)
    p.ct(189,7,'平均绝对对数误差 × 100',10.2,INK,True)
    p.ct(393,7,'得分 MAE',10.3,INK,True)
    xs=columns(103,285,5)
    for xx,key in zip(xs,FACT):p.ct(xx,26,key.replace('实际GDP','实际 GDP'),9.5,MUTE)
    x=linear(.013,.020,323,413)
    for z in [.013,.016,.02]:
        p.ct(x(z),26,fmt(z,3),8.95,MUTE)
        p.line(x(z),36,x(z),173,GRID,.6)
    p.line(14,35,466,35,SEAM,.65)
    p.line(x(base),36,x(base),173,BROWN,.92,(3,1.8),z=3)
    for j,m in enumerate(MAIN):
        yy=45+j*16.6+(3.5 if j==7 else 0)
        label=ROUTES[m]+(' '+m if m!='逐项择优' else '')
        p.at(14,yy,label,9.22,INK,bold=m=='MR')
        for xx,key in zip(xs,FACT):
            z=d.loc[m,key]
            rank=ranks.loc[m,key] if j<7 else None
            bg=[None,BLUE,tint(TEAL,.36),tint(TEAL,.275),tint(TEAL,.20),tint(TEAL,.14),tint(TEAL,.085),tint(TEAL,.038)][int(rank)] if rank else W
            p.band(xx-22.1,yy-7.75,xx+22.1,yy+7.75,bg)
            p.ct(xx,yy,fmt(z,4),10.0,W if rank==1 else INK,rank==1)
        err=d.loc[m,'得分MAE']
        p.line(x(.013),yy,x(.020),yy,GRID,.52,z=0)
        best=err==d.得分MAE.min()
        p.dot(x(err),yy,3.75 if best else 3.1,TEAL if best else BLUE if m!='逐项择优' else ORA,
              'd' if best else 's' if m=='逐项择优' else 'o',W,.54)
        p.rt(466,yy,fmt(err,6),10.05,PETROL if best else BROWN if m=='逐项择优' else INK,best or m=='逐项择优')
    p.line(14,153,466,153,SEAM,.65)
    p.line(14,177,466,177,SEAM,.65)
    p.dot(18,191,3.7,BLUE,'s')
    p.at(27,191,'深蓝为前七种方法的列内最小值，颜色越深排名越前',9.15,MUTE)
    p.line(303,185,303,197,BROWN,1,(3,1.6))
    p.at(312,191,f'直接法 D 的 MAE 为 {base:.6f}',9.2,MUTE)

def macro(p):
    d=p.tab('实际GDP年度误差',['方法','year'])
    g=p.tab('实际GDP五年均值','方法')
    s=p.tab('得分年度误差','方法')
    p.line(292,2,292,197,SEAM,.7)
    p.at(14,7,'实际 GDP 对数误差 × 100',10.45,INK,bold=True)
    p.at(305,7,'效率得分 MAE × 1,000',10.45,INK,bold=True)
    for xx,sym,label,col in [(58,'o','H 历史共同项',BLUE),(140,'d','G 全国预期加地方项',TEAL),
                    (310,'o','R 分步法',BLUE),(389,'d','N 全国预期',TEAL)]:
        p.dot(xx,24,3.4,W if sym=='o' else col,sym,col if sym=='o' else None,1.15)
        p.at(xx+7.5,24,label,9.25,MUTE)
    p.at(14,45,'年份',9.25,MUTE)
    p.ct(127,45,'年度共同偏差绝对值',9.45,INK)
    p.ct(250,45,'省际差异误差',9.45,INK)
    p.ct(384,45,'各年误差越靠左越小',9.45,INK)
    p.ct(250,60,'H 与 G 相同',9.05,MUTE)
    x=linear(0,4,58,202)
    u=linear(0,25,311,458)
    for fun,seq in [(x,range(5)),(u,range(0,26,5))]:
        for v in seq:
            p.ct(fun(v),60,v,9.15,MUTE)
            p.line(fun(v),68,fun(v),153,GRID,.6)
    def pair(a,b,yy):
        p.line(a,yy-3.3,b,yy+3.3,SEAM,1.67)
        p.dot(a,yy-3.3,3.15,W,'o',BLUE,1.12)
        p.dot(b,yy+3.3,3.17,TEAL,'d',W,.62)
    for i,k in enumerate(range(2018,2023)):
        yy=76+i*17.2
        p.rt(37,yy,k,9.9,INK,True)
        pair(x(d.loc[('H',k),'年度共同偏差']),x(d.loc[('G',k),'年度共同偏差']),yy)
        p.ct(250,yy,fmt(d.loc[('G',k),'省际差异误差'],3),10.2)
        pair(u(s.loc['R',k]*1000),u(s.loc['N',k]*1000),yy)
    p.line(14,156,466,156,SEAM,.65)
    p.at(14,172,'五年均值',9.4,MUTE)
    p.ct(132,172,f'H  {g.loc["H","年度共同偏差"]:.3f}      G  {g.loc["G","年度共同偏差"]:.3f}',10.4,INK,True)
    p.ct(250,172,fmt(g.loc['G','省际差异误差'],3),10.35,INK,True)
    p.ct(385,172,f'R  {s.loc["R","得分MAE"]*1000:.3f}      N  {s.loc["N","得分MAE"]*1000:.3f}',10.4,INK,True)
    p.at(14,191,f'GDP 总误差由 H 的 {g.loc["H","总误差"]:.4f} 降至 G 的 {g.loc["G","总误差"]:.4f}，降低 23.15%。',9.3,PETROL)
    p.at(305,191,'N 的得分 MAE 较 R 降低 16.11%。',9.3,PETROL)

def alerts(p):
    s=p.tab('预测误差与效率下降','方法')
    cases=p.tab('逐省年预测方向').sort_values(['year','province'])
    names=['D','M','R','G','N','Q']
    p.at(14,9,'方法',9.8,MUTE)
    p.ct(95,9,'得分 MAE',9.55,MUTE)
    p.ct(144,9,'名次 MAE',9.55,MUTE)
    p.ct(230,9,'核算分下降 54 次',10.25,PETROL,True)
    p.ct(385,9,'核算分上升 96 次',10.25,BROWN,True)
    p.ct(95,26,'分',9,MUTE)
    p.ct(144,26,'位',9,MUTE)
    p.ct(204,26,'下降事件',9.15,MUTE)
    p.ct(251,26,'命中',8.95,PETROL)
    p.ct(277,26,'漏报',8.95,MUTE)
    p.ct(350,26,'上升事件',9.15,MUTE)
    p.ct(425,26,'误报',8.95,BROWN)
    p.ct(455,26,'排除',8.95,MUTE)
    p.line(14,37,466,37,SEAM,.72)
    for j,m in enumerate(names):
        yy=51+23.4*j
        r=s.loc[m]
        if m=='N':p.band(11,yy-10.95,469,yy+10.95,tint(TEAL,.084),z=0)
        p.at(14,yy,{'D':'直接法 D','R':'分步法 R','M':'中位数 M','G':'全国与地方 G','N':'全国预期 N','Q':'联动法 Q'}[m],9.38,INK,bold=m=='N')
        p.rt(115,yy,fmt(r.得分MAE,6),9.98,INK,m=='N')
        p.rt(157,yy,fmt(r.名次MAE,3),9.98,INK,m in ('N','R'))
        for act,x,coln,col in [(-1,175,18,TEAL),(1,298,32,ORA)]:
            a=cases[(cases.方法==m)&(cases.实际方向==act)]
            for k,hit in enumerate(a.预测方向<0):
                p.dot(x+(k%coln)*3.64,yy+((k//coln)-1)*4.35,1.43,
                     col if hit else tint(BLUE,.17),'s' if hit else 'o')
        for xx,key,word in [(251,'降命中',PETROL),(277,'漏报',INK),(425,'误报',BROWN),(455,'正确非降',INK)]:
            p.ct(xx,yy,int(r[key]),10.8,word,word!=INK)
    p.line(14,109.55,466,109.55,SEAM,.6,(2,2))
    p.line(14,181,466,181,SEAM,.62)
    p.dot(17,193,3.2,TEAL,'s')
    p.at(25,193,'正确报降',9.2,MUTE)
    p.dot(90,193,3.2,ORA,'s')
    p.at(99,193,'误报下降',9.2,MUTE)
    p.dot(161,193,3,tint(BLUE,.23))
    p.at(169,193,'未报降',9.2,MUTE)
    p.rt(466,193,'同一位置对应同一省年。排除指正确判为未下降。',9.1,MUTE)
