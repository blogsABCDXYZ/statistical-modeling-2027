"""由年鉴原文、逐格摘录与可追溯的辅助证据构造候选表。版本选择只依赖出版信息和口径，不读评分或预测结果。"""
from 核读 import ROOT,SRC,CN
from pathlib import Path
import hashlib,json,functools,math,re
from decimal import Decimal
import numpy as np
import pandas as pd
R=ROOT
D=SRC/'地方来源'
OLD=R/'论文正文/第三至六章/全社会能源复核'
OUT=R/'论文正文/第一至六章/能源口径复核'
OUT.mkdir(parents=True,exist_ok=True)
KEY=['province','year']
CURL='https://data.cnki.net/'
def get(p):
    return pd.read_csv(p,dtype=str,keep_default_na=False,encoding='utf-8-sig')
def save(x,n,d=OUT):
    x.to_csv(d/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.15g')
def rel(p):return p.relative_to(R).as_posix()
def md(p):return json.loads(Path(str(p)+'.json').read_text('utf-8-sig'))
@functools.lru_cache(maxsize=None)
def sha(p):
    with p.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def shanxi():
    # 山西 6-1 资源端已含回收能，因此两端各自核算时都要减回收能，不能把回收能计作新增能源。
    d=pd.read_csv(SRC/'山西平衡分项.csv')
    d['供给侧']=(d.资源-d.外调出口-d.年末库存-d.回收能).round(2)
    d['消费侧']=(d.终端消费+d.转换投入产出差额+d.损失量-d.回收能).round(2)
    d['两侧差额']=(d.供给侧-d.消费侧).round(2)
    assert len(d)==8 and abs(d.两侧差额).max()<=.01
    d['表号']='6-1'
    d['原件']=d.版年.apply(lambda y:rel(D/f'山西{y}年鉴6-1.jpg'))
    d['网址']=d.原件.apply(lambda p:info(p)[0])
    d['SHA256']=d.原件.apply(lambda p:info(p)[2])
    return d
def info(code):
    if code.startswith('http'):return code,'',''
    if code.startswith('N') and code[1:].isdigit():
        f=CN/(code+'.xls')
        return CURL,rel(f),sha(f) if f.exists() else ''
    f=R/code
    m=md(f)
    digest=m.get('sha256',m.get('sha',''))
    if f.exists():assert sha(f)==digest,(f,digest)
    return m['url'],rel(f),digest
def oldlocal(p,y):
    base='数据审计/全社会能源/原表/'
    if p in ('北京','天津','河北','辽宁','福建','河南','陕西','吉林'):
        name,tb,typ={
            '北京':('北京C0702.jpg','7-2','未明示'),'天津':('天津09-03.jpg','9-3','等价值'),
            '河北':('河北0802.jpg','8-2','未明示'),'辽宁':('辽宁07-02.jpg','7-2','当量' if y<2015 else '发电煤耗'),
            '福建':('福建05-02.jpg','5-2','未明示'),'河南':('河南0702.jpg','7-2','未明示'),
            '陕西':('陕西0701.jpg','7-1','等价值'),'吉林':('吉林7-2.html','7-2','等价值')}[p]
        return base+name,2025,tb,typ,'能源消费总量' if p!='天津' else '能源消耗'
    if p=='云南':
        return rel(D/'云南2025年鉴08.xlsx'),2025,'8-12','等价值','能源消费列'
    if p=='山西':
        yy,name={2018:(2020,'晋20-06-15-0'),2019:(2020,'晋20-06-16-0'),2020:(2021,'晋21-06-14'),2021:(2022,'晋22-06-14'),2022:(2024,'晋24-06-14'),2023:(2025,'山西06-16')}[y]
        # 文件名前缀可为“晋20-”或“山西”。只从章号 06 之后读取表号。
        num=re.search(r'06-(\d+)',name).group(1)
        assert int(num)=={2018:15,2019:16,2020:14,2021:14,2022:14,2023:16}[y]
        return base+name+'.jpg',yy,'6-'+num,'未明示','分行业能源消费总量 合计'
    if p=='重庆':
        code='数据审计/地方资本/原表/'
        yy,loc,pg={2018:(2020,base+'2020渝.pdf',171),2019:(2020,base+'2020渝.pdf',171),2020:(2021,base+'2021渝.pdf',157),
                         2021:(2023,code+'渝23.pdf',157),2022:(2023,code+'渝23.pdf',157),2023:(2025,code+'渝25.pdf',145)}[y]
        return loc,yy,'5.8' if yy<2024 else '5-8','等价值','综合能源平衡表 等价值列 PDF第%d页'%pg
    raise KeyError((p,y))
def build():
    old=pd.read_csv(OLD/'省年来源及候选原值.csv',float_precision='round_trip')
    nat=get(SRC/'全国原表与EPS.csv')
    bal=get(SRC/'标准量平衡复算.csv')
    assert len(old)==330 and len(nat)==210 and len(bal)==30 and not old.duplicated(KEY).any()
    records=[]
    def add(p,y,v,src,scope,level,ed,tb,pp,pos,typ,note,kind='采用',loc='',url='',cnid='',digest=''):
        y=int(y)
        if loc:
            ul,path,h=info(loc)
            if digest and h:assert h==digest,loc
            url=ul;digest=digest or h
            if re.match(r'^N\d+$',loc):cnid=loc
        else:path=''
        raw=str(v);prec=len(raw.partition('.')[2])
        records.append([p,y,raw,float(v),prec,src,scope,level,int(ed),str(tb),str(pp),pos,typ,note,kind,cnid,url,path,digest])
    for _,r in nat.iterrows():
        v=int(float(r.能源年鉴原表))
        note='知网导出为负，EPS及福建省表均为正。保留原错格，仅使用福建省表' if v<0 else '全国年鉴分地区分品种能源消费量，原表整数。EPS同值'
        add(r.province,r.year,v,'中国能源统计年鉴','全国','A',r.年鉴版,r.表号,r.印刷页,r.单元格,'原表能源合计',note,
            '排除' if v<0 else '采用',loc=r.知网编号,digest=r.SHA256)
        add(r.province,r.year,r.EPS预览,'EPS 双碳研究数据库','平台','B',r.年鉴版,'','','能源消费量（万吨标煤）','平台标煤列',
            '年鉴分省系列，登录预览核读，未获得导出文件。与全国表存在共同来源，不能当作独立统计','对照',url='https://www.epsnet.com.cn/index.html#/Index')
    for _,r in bal.iterrows():
        src='A' if r.知网编号 else 'B'
        add(r.province,2023,r.消费量合计,'中国能源统计年鉴','全国',src,2024,r.表号,r.印刷页,r.单元格,'发电煤耗',
            '地区标准量表，消费量合计。'+r.核读方式+'。EPS同列同值。'+r.复核说明,loc=r.知网编号,url=CURL,digest=r.SHA256)
        add(r.province,2023,r.EPS标准量,'EPS 中国能源数据库','平台','B',2024,r.表号,r.印刷页,'年度（分省）中国能源平衡表（标准量）能源消费量合计（发电煤耗计算法）','发电煤耗',
            '登录预览核读。2023 年与知网来自同一年鉴，可排查转录、定位和列选择，不是独立统计。未获得导出文件',
            '对照',url='https://www.epsnet.com.cn/index.html#/Index')
    for _,r in old[old.类别=='地方原表'].iterrows():
        p,y=r.province,r.year;loc,ed,tb,typ,pos=oldlocal(p,y)
        assert info(loc)[0]==r.依据,(loc,info(loc)[0],r.依据)
        dec=0 if p=='河南' else 1 if p in ('辽宁','吉林') else 2
        use='排除' if typ=='当量' else '对照' if (p,y)==('吉林',2023) else '采用'
        note=r.说明 if pd.notna(r.说明) else ''
        if p=='辽宁' and y==2015:note+='。切换年份措辞为2015年后，2015本身与全国表一致到整数位'
        add(p,y,format(r.全社会,'.%df'%dec),p+'统计年鉴','地方','A',ed,tb,'',pos,typ,note,use,loc=loc)
    for nm in ('地方表核读','指标核读'):
        a=pd.read_csv(SRC/(nm+'.psv'),sep='|',dtype=str,keep_default_na=False)
        for _,r in a.iterrows():
            loc=r.get('原表文件或代号','')
            if loc.endswith('/湖北.zip'):loc=rel(D/'湖北2025年鉴06-04.xls')
            for i,v in enumerate(r.取数_万吨标准煤.split()):
                p=r.省份;year=int(r.起年)+i
                source='新疆统计局统计资料篇' if p=='新疆' and r.表号=='表19' else p+'统计年鉴'
                add(p,year,v,source,'地方','A' if loc else 'B',r.年鉴版,r.表号,r.印刷页,r.get('指标位置',r.get('指标','')),r.电力口径,
                    r.get('注释',r.get('说明','')),r.用途,loc=loc,url=CURL)
    # 只有下列省年允许降级。湖南不用留出年反推，估值保留运算位数但不声称相应精度。
    add('湖南',2020,16275,'湖南省“十四五”能源发展规划','其他','C',2022,'','','2020年基期披露','未明示',
        '湖南省能源协会转载。16001×1.0171=16274.6171，按整数取值吻合',url='https://www.hnnyxh.cn/ghzc_1/138.html')
    v=Decimal('16275')
    for y,growth in ((2021,'0.039'),(2022,'0.007')):
        v*=1+Decimal(growth)
        add('湖南',y,v,'湖南统计年鉴增速推算','其他','D',2024,'9-6','','能源消费总量增长速度','增速推算',
            '2020规划值16275，顺推2021年3.9%、2022年0.7%。不接2025五经普增速，不用2023年反推',loc=rel(D/'湖南24年鉴9-6.jpg'))
    add('新疆',2021,'20667.22','石河子大学博士论文转录','其他','C',2022,'4-11','68-69','新疆地区能源消耗总量','未明示',
        '引用《新疆统计年鉴2006—2022》，与整理表同值。2022为被引年鉴的最后一年，非论文年份。未核到该册原件',
        url='https://lwtj.shzu.edu.cn/openfile?dbid=72&lwsing=18da8a033f495c28f7034095cfe9538d&objid=50_53_48_50_53#page=83')
    add('新疆',2022,21000,'关于自治区2022年度节约能源工作情况的报告','其他','D',2023,'第1号','59','PDF第63页 全区能源消费量','未明示',
        '2.1亿吨标准煤，报告标注未经国家统计局审定。作为约数，非年鉴确数',
        url='https://www.xjpcsc.gov.cn/uploads/20250829/1756445140681026629.pdf#page=63')
    sx=shanxi()
    for _,r in sx.iterrows():
        add('山西',r.year,f'{r.消费侧:.2f}','山西统计年鉴分项复算','地方','D',r.版年,'6-1','','能源生产、外调、使用平衡表','平衡复算',
            '按终端消费加转换投入产出差额加损失减回收能复算，无总量单元格。2025版明确调整2019—2023年','对照',loc=r.原件)
    a=pd.DataFrame(records,columns=KEY+['原始读数','值','小数位','来源','范围','证据','版年','表号','印刷页','行列','折标口径','说明','用途','知网表号','网址','本地相对路径','SHA256'])
    assert a.值.notna().all() and a.year.between(2013,2023).all()
    assert ((a.值>0)|(a.用途=='排除')).all()
    return a,old
def choose(a,old):
    # 先定入选资格，再按年份/系列/出版时间选。全国表的2023年统一保留，差异另列。
    a['原表']=a.证据.eq('A')
    a['在用']=False
    j=shanxi()
    base=j[(j.year==2020)&(j.版年==2025)].消费侧.item()
    assert base==19438.21
    sx={2020:base,2021:base*1.045,2022:base*1.045*1.016}
    rows=[]
    for (p,y),g in a.groupby(KEY,sort=True):
        o=old[(old.province==p)&(old.year==y)].iloc[0]
        use=g[g.用途=='采用']
        l=use[use.范围=='地方'].sort_values(['版年','原表','小数位'],ascending=False,kind='stable')
        n=use[use.范围=='全国']
        assert len(n)<=1
        if y==2023:
            s=n.iloc[0]
            why='留出年全部按2024版全国标准量表的同一列'
        elif len(l):
            s=l.iloc[0]
            same=l[(l.版年==s.版年)&(l.原表==s.原表)&(l.小数位==s.小数位)]
            assert same.值.nunique()==1,(p,y,same)
            why='当地可用新版能源专表，原表优先'
            if (p,y)==('福建',2017):why='排除全国表负号，以两版省表的同一正数替代'
            if len(n) and s.版年<n.iloc[0].版年 and abs(s.值-n.iloc[0].值)>0.501:
                s=n.iloc[0];why='本地早期版本与后发全国修订表冲突'
        elif len(n):
            s=n.iloc[0]
            why='无可用同口径地方新版，选全国分省表'
        else:
            s=use.iloc[0];assert s.证据 in ('C','D')
            why='暂无年鉴总量原值，仅作试算并另做整省剔除'
        a.loc[s.name,'在用']=True
        # 与所选值在两者较粗的刊载精度内吻合，不能证明统计来源独立。
        ok=g[(g.用途!='排除')&(g.证据=='A')&(g.值.sub(s.值).abs()<=.5*10.0**(-np.minimum(g.小数位,s.小数位))+1e-7)]
        val=s.值;nat=n.iloc[0].值 if len(n) else np.nan
        local=l.iloc[0].值 if len(l) else np.nan
        # 旧表缺2023七格，上一轮方案只比较2014—2022；这里统一用全国表填满留出年，绝不补进历史。
        prev=o.全社会 if y<2023 else val
        assert np.isfinite(prev)
        m=dict(province=p,year=y,燃烧能耗=o.燃烧能耗,全社会=val,上轮原值=o.全社会,相对上轮百分比=(val/o.全社会-1)*100 if o.全社会>0 else np.nan,
             全国同年=nat,本地优先值=local,地方减全国=local-nat,
             采用来源=s.来源,取数层级=s.证据,原表可核=bool(len(ok)),有地方原表=bool((ok.范围=='地方').any()),
             有地方年鉴数据=bool(l.来源.str.endswith('统计年鉴').any()),年鉴或文献版年=s.版年,表号=s.表号,印刷页=s.印刷页,行列=s.行列,折标口径=s.折标口径,
             取舍=why,注意=s.说明,网址=s.网址,原件=s.本地相对路径,知网表号=s.知网表号,
             角色='压力留出' if y==2023 else '仅保留' if y==2013 else '主期',
             上轮历史=prev,全国优先=nat if np.isfinite(nat) else val,地方优先=local if np.isfinite(local) else val,
             湖南新版增速=val,新疆约数低=val,新疆约数高=val,冲突旧版=val)
        if p=='湖南' and 2020<=y<=2022:m['湖南新版增速']=16001*np.prod([.99,1.023,.976][:y-2019])
        if (p,y)==('新疆',2022):m.update(新疆约数低=20500,新疆约数高=21500)
        m['山西新版顺推']=sx[y] if p=='山西' and y in sx else val
        m['晋湘新版顺推']=m['山西新版顺推'] if p=='山西' else m['湖南新版增速']
        if p=='山西' and 2019<=y<=2022:
            m['注意']+='。2025年鉴6-1指明五经普修订，尚缺连续修订总量。主对照保留原刊段，另用新版2020分项和6-12增速压力检验'
            m['取舍']='保留可直接核读的2019—2022原刊序列，未冒充五经普修订值'
        # 仅涉及有实据的同表或同册冲突，以旧版合计作联合压力试验。
        if (p,y)==('广东',2022):m['冲突旧版']=36519.05
        if p=='贵州' and 2020<=y<=2023:m['冲突旧版']=[10668.12,11311.78,11024.84,11148.31][y-2020]
        if p=='山东' and 2020<=y<=2022:m['冲突旧版']=[43649.,45935.1,48166.9][y-2020]
        if p=='宁夏' and 2020<=y<=2022:m['冲突旧版']=[7933,8047.9,8679][y-2020]
        if p=='四川' and 2020<=y<=2022:m['冲突旧版']=[21185.9,22569.39,22545.02][y-2020]
        if len(ok):
            matched=ok.sort_values(['在用','小数位','版年'],ascending=False).iloc[0]
            m.update(可核原表=matched.来源,可核表版年=matched.版年,可核表号=matched.表号,
                     可核行列=matched.行列,可核读数=matched.原始读数,可核网址=matched.网址,
                     可核原件=matched.本地相对路径,可核知网表号=matched.知网表号,可核SHA256=matched.SHA256,
                     核读类别='原表直接取数' if s.证据=='A' else '与整表同值' if abs(matched.值-s.值)<1e-7 else '仅较粗精度吻合')
        else:m['核读类别']='未核到同值整表'
        rows.append(m)
    s=pd.DataFrame(rows)
    assert len(s)==330 and not s.duplicated(KEY).any() and s.groupby('year').province.nunique().eq(30).all()
    assert s.全社会.gt(0).all() and a.在用.sum()==330 and not a[a.在用].折标口径.isin(['当量','一次能源']).any()
    assert np.allclose(s[s.year==2023].全社会,s[s.year==2023].全国同年)
    assert s.query("province=='福建' and year==2017").全社会.iat[0]==12554.74
    j=j.merge(s.query("province=='山西'")[['year','全社会','山西新版顺推']],on='year',validate='m:1')
    j['分项减原刊']=(j.消费侧-j.全社会).round(2)
    assert j.loc[j.year.between(2018,2022)&(j.版年!=2025),'分项减原刊'].eq(0).all()
    assert abs(j.loc[j.year==2023,'分项减原刊'].item())<=.01
    j['新版增速百分比']=j.year.map({2020:0.8,2021:4.5,2022:1.6,2023:3.4})
    j['新版增速出处']=info('数据审计/全社会能源/原表/山西06-12.jpg')[0]
    j['仅作核验的新版外推']=j.year.map(sx)
    j.loc[j.year==2023,'仅作核验的新版外推']=sx[2022]*1.034
    save(j,'山西两侧复算及修订')
    s['年变化百分比']=s.groupby('province').全社会.pct_change(fill_method=None)*100
    s['大变动留查']=s.年变化百分比.abs()>=10
    s['主值较上轮变化']=np.select([s.上轮原值.isna(),(s.全社会-s.上轮原值).abs()<=1e-6,s.相对上轮百分比.abs()>=1],
                                 ['补齐','同值','差异至少1%'],default='差异小于1%')
    a=a.merge(s[KEY+['全社会','取舍']],on=KEY,validate='m:1')
    a['相对采用值百分比']=(a.值/a.全社会-1)*100
    a=a.sort_values(KEY+['在用','范围','版年'],ascending=[True,True,False,True,False])
    save(a,'1_全部候选值和取舍',SRC)
    save(s,'330省年能源底表')
    save(s[~s.原表可核],'待补原表')
    save(s[(s.主值较上轮变化.isin(['差异至少1%','补齐']))|s.大变动留查],'较大变化及补齐')
    for by in KEY:
        ag=s.groupby(by).agg(合计=('year','size'),有原表支持=('原表可核','sum'),有地方原表支持=('有地方原表','sum'),
                        有可用地方年鉴=('有地方年鉴数据','sum'),上轮空缺=('上轮原值',lambda v:v.isna().sum()),
                        实质变化=('主值较上轮变化',lambda v:v.eq('差异至少1%').sum()))
        ag=ag.join(pd.crosstab(s[by],s['取数层级']).reindex(columns=list('ABCD'),fill_value=0))
        save(ag.reset_index(),'分'+('省' if by=='province' else '年')+'来源覆盖')
    urls=[]
    for f in sorted(D.glob('*.json')):
        m=json.loads(f.read_text('utf-8-sig'))
        if 'member' in m:continue
        urls.append([f.name[:-5],m['url'],m['sha256']])
    save(pd.DataFrame(urls,columns=['文件名','网址','SHA256']),'地方公开网址',SRC)
    print('总数',len(s),'有原表',s.原表可核.sum(),'选择来源',s.取数层级.value_counts().to_dict())
    print(s.主值较上轮变化.value_counts().to_dict())
    print(s.groupby('year')[['原表可核','有地方原表','有地方年鉴数据']].sum().to_string())
    return s
if __name__=='__main__':choose(*build())


