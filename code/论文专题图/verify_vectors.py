"""从实际 SVG 路径回读关键数字、量尺和标记，再按源表复算并匹配。"""
from pathlib import Path
from collections import Counter
import re,sys
import xml.etree.ElementTree as ET
import numpy as np
from inputs import check_inputs,get,md,jsonfile
from canvas import INK,TEAL,ORA,BLUE,W
from render import fname
from topics import TOPICS

def parse(p,slide):
    svg=ET.parse(p)
    width,height=map(float,svg.getroot().attrib['viewBox'].split()[-2:])
    scale=width/480
    top=49 if slide else 32
    sy=(height/scale-top-29)/200
    labels=[n.text for n in svg.findall('.//{*}text')]
    paths=[]
    for q in svg.findall('.//{*}path'):
        s=q.attrib.get('style','')
        color=lambda k: (re.search(k+r': (#[\da-f]+)',s) or [None,None])[1]
        a=np.array(re.findall(r'-?\d+(?:\.\d+)?',q.get('d','')),dtype=float).reshape(-1,2)
        a/=scale
        a[:,1]=(a[:,1]-top)/sy
        l,b=a.min(axis=0)
        r,t=a.max(axis=0)
        paths.append(((l+r)/2,(t+b)/2,r-l,t-b,(color('fill') or '').upper(),(color('stroke') or '').upper(),a))
    return labels,paths

def audit(base,mode,i):
    labels,ps=parse(base/fname(i,mode,'svg'),mode=='讲解')
    assert TOPICS[i]['topic'] in labels and TOPICS[i]['scope'] in labels
    def check(v,tol=.00012):
        if not abs(float(v))<tol:raise AssertionError((mode,i,v))
    def match(x,y,c,dy=.0008):
        fit=[z for z in ps if abs(z[0]-x)<.00015 and abs(z[1]-y)<dy and z[4]==c.upper()]
        assert len(fit)==1,(mode,i,x,y,c,len(fit))
        return fit[0]
    def texts(values):
        needed=Counter(str(v) for v in values)
        missing=needed-Counter(labels)
        if missing:raise AssertionError((mode,i,missing))
    if i==1:
        d=get('历史').query("province=='广东'").set_index('year').sort_index()
        rates=d[['GDP_constant','Carbon']].pct_change().dropna()*100
        for k,row in rates.iterrows():
            match(36+row.GDP_constant*19.2,161-(row.Carbon+2)*137/14,ORA if k==2021 else TEAL)
        texts([f'{q:.6f}' for q in d.loc[[2020,2021],'得分']])
        return '8 个点按 GDP 和排放同比回读，跨年得分与原值一致'
    if i==2:
        z=get('上海边界解').set_index('口径').loc['滚动240']
        texts([f'{z.左侧:.6f}',f'{z.右侧:.6f}',f'{z.两侧差:.6f}',f'{z.临界增幅百分数:.4f}%'])
        for b,v,c in [(-.0001,z.左侧,TEAL),(.0001,z.右侧,ORA)]:
            match(277+(z.临界增幅百分数+b)*186/.8,149-(v-.82)*590,c)
        match(43+.2*185/.8,149-(.9/1.05-.82)*590,TEAL)
        return '算例边界点和上海临界两侧点的位置、数值一致'
    if i==3:
        d=get('资本').query('2018<=year<=2022').sort_values(['province','year'])
        q=d[d.year==2022].set_index('province').外推流量留存占比.sort_values(ascending=False,kind='stable')
        src=d.pivot(index='province',columns='year',values='证据类别')
        marker={'年鉴原表':TEAL,'年鉴索引':W,'日均推算':INK,'增速外推':ORA}
        for k,(pr,v) in enumerate(q.items()):
            x=50+k*409/29
            for n in range(5):
                key=src.loc[pr,2018+n]
                match(x,31+n*13.75,marker[key],dy=1.0 if key=='日均推算' else .001)
            if v>0:
                height=100*v*46/70
                z=match(x,159-height/2,BLUE if k else TEAL)
                check(z[3]-height)
            else:match(x,159,W)
        return '150 个取数符号、25 根留存柱与 5 个零值标记逐省匹配'
    if i==4:
        d=get('预处理测度逐项').pivot(index=['year','province'],columns='条件',values='名次')
        g=d.sub(d.主口径,axis=0).abs()
        order=['旧基准新指数','改用现价GDP','燃烧口径','新基准旧指数','仅省固投增速补缺','年均人口','跨版衔接','投资价格仅用省CPI','原清单未订正']
        for j,k in enumerate(order):
            x0=129
            for count,c in [(sum(g[k]==1),TEAL),(sum((g[k]>1)&(g[k]<5)),BLUE),(sum(g[k]>=5),ORA),(sum(g[k]==0),'#e6edf2')]:
                w=count*117/270
                if count:
                    a=match(x0+w/2,45+j*18.1,c)
                    check(a[2]-w)
                x0+=w
            check(x0-246)
        return '9 组名次位差四档计数复算，条长各还原为 270'
    if i==5:
        d=get('历史').groupby('province')[['得分','CRS']].mean().rank(ascending=False)
        for pr,row in d.iterrows():
            match(40+(row.得分-1)*175/29,26+(row.CRS-1)*134/29,ORA if pr in ['海南','青海','宁夏'] else BLUE if pr=='河北' else TEAL)
        return '30 个省的两套均分名次均与点坐标匹配'
    if i==6:
        d=get('移出').query('增量>1e-8')
        for j,pr in enumerate(d.移出省份.value_counts().index):
            values=np.sort(d[d.移出省份==pr].增量.to_numpy())
            y=46+j*20
            lines=np.sort([(z[0]-209)/230 for z in ps if abs(z[1]-y)<.001 and z[5]==BLUE and z[2]<1e-5])
            np.testing.assert_allclose(lines,values,atol=1e-7)
            match(209+max(values)*230,y,ORA)
            check(match(51+len(values)*52/261,y,TEAL)[2]-len(values)*104/261)
        return f'{len(d)} 个正增量的短线及 7 个最大值和计数条一致'
    if i==7:
        d=get('变化精确分解').query("province=='广东' and year==2021").iloc[0]
        for j,k in enumerate(['实际GDP','能耗','资本','碳能比','人口']):
            u=78+(d[k]+.06)*241/.22
            match(u,46+j*20.9,TEAL if d[k]>0 else ORA)
        texts([f'{d[k]:.6f}' for k in ['固定参照分差','参照净贡献','正式得分变动']])
        return '五项贡献点和两项小计还原正式分差'
    if i==8:
        v=get('历史').sort_values(['province','year']).groupby('province')[['得分','Carbon','碳强度_吨每万元']].diff().dropna().gt(0)
        observed=[]
        for x,y,w,h,c,s,a in ps:
            if abs(w-221)>.001:continue
            check((a[4,1]-a[3,1])-(a[7,1]-a[0,1]))
            observed.append([a[0,1],a[3,1],(a[4,1]-a[3,1])/.63])
        real=np.array(sorted(observed))
        exp=[((v.得分==eff)&(v.Carbon==u)&(v.碳强度_吨每万元==w)).sum() for eff in [True,False] for u,w in [(True,True),(True,False),(False,False)]]
        np.testing.assert_allclose(real[:,2],exp,atol=5e-5)
        assert list(real[:,1].argsort())==[0,3,1,4,2,5]
        return '六条分流带两端厚度相等，带宽还原为 18、57、54、26、49、36'
    if i==9:
        for j,file in enumerate(['主对照逐省年','燃烧']):
            d=get(file).query("规模=='VRS'")
            groups=Counter()
            for _,r in d.groupby('year'):
                for ix,v in enumerate(r[['B','E','F']].values):
                    a=r[['B','E','F']].values[ix+1:]>v
                    groups.update(zip(a[:,0]!=a[:,1],a[:,0]!=a[:,2]))
            common,loss,gain=groups[True,True],groups[True,False],groups[False,True]
            for col,(lo,hi,color) in enumerate([(0,common+loss,INK),(common,common+loss,ORA),(0,common,BLUE),(common,common+gain,TEAL),(0,common+gain,INK)]):
                z=match(54+j*232+col*39.5,145-(lo+hi)*57/270,color)
                check(z[3]-(hi-lo)*114/270)
        return '两套口径分别枚举 3,915 对，十个柱段与反转交集和差集一致'
    if i==10:
        for j in range(5):
            match(53+(4+j)*21.375,46+25.7*j,ORA)
            for ix,c in enumerate([BLUE,TEAL,INK]):
                l,r=53+21.375*ix-9.3,53+21.375*(j+3)+9.3
                z=match((l+r)/2,46+25.7*j+(ix-1)*6.8,c)
                check(z[2]-(r-l))
        r=get('滚动预测逐省年').query("year==2018 and province=='贵州'").set_index('方法')
        texts([f'{z:.6f}' for z in [r.loc['D','预测分'],r.loc['R','预测分'],r.loc['R','实绩分']]]+[f'上年 {r.loc["R","上年分"]:.6f}'])
        for j,(score,c) in enumerate([(r.loc['D','预测分'],ORA),(r.loc['R','预测分'],TEAL),(r.loc['R','实绩分'],INK)]):
            match(318+(score-r.loc['R','上年分']+.0016)*81/.0032,86+27.3*j,c)
        return '15 个历史时间条、5 个目标年标记与贵州四个分值一致'
    if i==11:
        d=get('基础量预测逐省年')
        t=get('滚动预测逐省年').groupby('方法').绝对误差.mean()
        raw=[]
        for j,key in enumerate(['M','L','T','R','MR','MRT','W','逐项择优']):
            z=d[d.方法==key]
            for tag in ['人口','资本存量','实际GDP','能耗','碳能比']:
                raw.append(f'{np.log(z["预测"+tag]/z["核算"+tag]).abs().mean()*100:.4f}')
            raw.append(f'{t[key]:.6f}')
            match(323+(t[key]-.013)*90/.007,45+j*16.6+(3.5 if j==7 else 0),TEAL if key=='MR' else ORA if j==7 else BLUE)
        texts(raw)
        return '40 个基础量误差、8 个得分误差及点位置均与未舍入数据一致'
    if i==12:
        d=get('基础量预测逐省年')
        s=get('滚动预测逐省年').groupby(['year','方法']).绝对误差.mean()
        for j,yr in enumerate(range(2018,2023)):
            for k,m,offset,c in [('H','R',-3.3,W),('G','N',3.3,TEAL)]:
                grp=d[(d.year==yr)&(d.方法==k)]
                bias=abs(np.log(grp.预测实际GDP/grp.核算实际GDP).mean()*100)
                match(58+bias*36,76+j*17.2+offset,c)
                match(311+s[yr,m]*1000*147/25,76+j*17.2+offset,c)
        return '五年共同偏差和得分误差共 20 个点的横坐标匹配'
    if i==13:
        d=get('滚动预测逐省年').sort_values(['year','province'])
        for j,k in enumerate(['D','M','R','G','N','Q']):
            s=d[d.方法==k]
            for group,x0,n,c in [(s[s.实绩分<s.上年分],175,18,TEAL),(s[s.实绩分>s.上年分],298,32,ORA)]:
                assert len(group)==3*n
                for k1,v in enumerate(group.预测分<group.上年分-1e-8):
                    match(x0+3.64*(k1%n),51+23.4*j+(k1//n-1)*4.35,c if v else '#d7e2ea')
        return '6 种方法 × 150 个点逐一核对升降类别与省年排列'
    raise ValueError(i)

def check_all(root):
    check_inputs()
    return {mode:{str(i):audit(root,mode,i) for i in TOPICS} for mode in ['论文','讲解']}
if __name__=='__main__':
    data=check_all(Path(sys.argv[1]))
    if len(sys.argv)>2:jsonfile(Path(sys.argv[2]),data)
    for i,msg in data['论文'].items():
        assert msg==data['讲解'][i]
        print(i,msg)
