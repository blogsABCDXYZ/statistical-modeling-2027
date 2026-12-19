"""五经普经济口径。NBS三表按页面显示顺序校验，输出全精度比率。"""
from 公报 import get,urls,R,D,SRC,ref
import pandas as pd,numpy as np
QA=D/'核验'
keys=['province','year']
url='https://data.stats.gov.cn/dg/website/page.html#/pc/national/fsYearData'
def dump(z,p):z.to_csv(p,encoding='utf-8-sig',index=False,float_format='%.16g')
P='北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 陕西 甘肃 青海 宁夏 新疆'.split()
def full(p):
    return {'内蒙古':'内蒙古自治区','广西':'广西壮族自治区','宁夏':'宁夏回族自治区','新疆':'新疆维吾尔自治区'}.get(p,p+('市' if p in ('北京','上海','天津','重庆') else '省'))
def fhash(v):
    h=2166136261
    for c in '|'.join(map(str,v)):h=((h^ord(c))*16777619)%4294967296
    return h
def check(d,c):
    a=d.pivot(index="province",columns="year",values=c).loc[P,2013:2023]
    assert not a.isna().any().any()
    z=(a*10).round().astype(int)
    v=[[full(p),*z.loc[p].tolist()] for p in P]
    return fhash(sum(v,[])),int(z.values.sum()),[fhash(u)%100000 for u in v]
V=[(1491244741,102010239),(3759674584,40065281),(1637793732,351678)]
row_signatures=[[86000,35031,59253,42023,74789,80198,10618,40773,79495,76780,56455,60408,33828,51372,9993,31071,33803,73213,4441,81792,56416,58394,89932,99954,66767,85241,21241,18654,72232,99841],
[65492,22900,75295,59700,45857,61028,58768,14397,98158,3734,86768,80579,69427,33510,90703,96443,79620,3848,87975,95912,99049,9955,66916,22700,22368,95964,91434,2023,80571,88175],
[38968,61111,29880,26681,62593,64089,11092,94238,2039,84369,81659,88040,98636,96332,24342,30252,7709,73304,2243,99578,70125,19663,82345,48125,37731,99573,53356,1295,16339,5848]]
def nbs():
    fields=['现价GDP亿元','二产增加值亿元','GDP指数上年100']
    file=SRC/'国家数据分省年度_五经普.csv'
    # 页面显示值与离线历史转录底单（一位小数）同省同序校验，表及按省指纹均来自国家数据表。
    hist=pd.read_csv(ref/'地区生产总值版本核对.csv').rename(columns=dict(历史汇编现价GDP=fields[0],历史汇编二产=fields[1],历史汇编GDP指数=fields[2]))[keys+fields]
    display=[t.split()for t in (SRC/'国家数据三表显示值_放大十倍.txt').read_text("utf-8-sig").splitlines()if t.strip()]
    assert [l[0] for l in display]==P and all(len(row)==34 for row in display)
    data=pd.DataFrame([[r[0],2013+i,*[int(r[1+i+11*j])/10 for j in range(3)]] for r in display for i in range(11)],columns=keys+fields)
    if file.exists():pd.testing.assert_frame_equal(data.sort_values(keys).reset_index(drop=True),pd.read_csv(file).sort_values(keys).reset_index(drop=True),check_exact=True)
    assert data.shape==(330,5) and not data.duplicated(keys).any() and data.year.between(2013,2023).all()
    signs=[]
    for j,c in enumerate(fields):
        a=check(data,c)
        assert a[:2]==V[j] and a[2]==row_signatures[j] and (data[c]>0).all()
        for i,p in enumerate(P):
            signs.append([full(p),c,11,row_signatures[j][i],a[2][i],a[0],a[1],url])
    pd.testing.assert_frame_equal(data.sort_values(keys).reset_index(drop=True),hist.sort_values(keys).reset_index(drop=True),check_exact=True)
    dump(pd.DataFrame(signs,columns=['地区','统计项','年数','国家数据分省校验','本地分省校验','整表FNV1a','整表十倍之和','发布库']),QA/'国家数据三表90组校验.csv')
    dump(data.sort_values(keys),file)
    return data.sort_values(keys).reset_index(drop=True)
def rd():
    o=[]
    paths={**urls,2024:'https://www.stats.gov.cn/sj/zxfb/202509/t20250929_1961429.html'}
    for year,link in sorted(paths.items()):
        tables,h=get((year,link))
        hits=[{row[0]:row[1:] for row in t if row and row[0] in P} for t in tables if any(row and row[0]=='北京' for row in t)]
        assert hits and len(hits[0])==30 and all(v==hits[0] for v in hits),(year,set(P)-set(hits[0]))
        for p,row in hits[0].items():
            o.append([p,year,float(row[0]),float(row[1]),float(row[-1]) if year==2024 else np.nan,link,h])
    t=pd.DataFrame(o,columns=keys+['研发经费亿元','当时公报强度百分点','次年公报修订2023强度百分点','国家统计局公报','SHA256'])
    dump(t,SRC/'全社会研发经费及公报强度.csv')
    return t.query("year<2024").drop(columns='次年公报修订2023强度百分点').merge(t.loc[t.year==2024,['province','次年公报修订2023强度百分点']].assign(year=2023),on=keys,how='left',validate='1:1')
def run():
    d=nbs().merge(rd(),on=keys,validate='1:1')
    old=pd.read_csv(ref/'经济指标复算依据.csv').rename(columns={'现价GDP':'旧现价GDP','二产增加值':'旧二产','可比价指数上年等于100':'旧GDP指数','按指数复算实际GDP':'旧实际GDP'})
    raw=pd.read_csv(ref/'省年核对输入.csv')[keys+['rd','ind','open','GDP_constant']].rename(columns=dict(rd='旧rd',ind='旧ind',open='旧open'))
    d=d.merge(old,on=keys,validate='1:1').merge(raw,on=keys,validate='1:1').sort_values(keys)
    assert len(d)==330
    assert np.allclose(d.旧实际GDP,d.GDP_constant) and np.allclose(d.旧rd*100,d.当时公报强度百分点)
    d['GDP_constant']=np.nan
    for p,t in d.groupby('province'):
        b=t.set_index('year')
        idx=b.GDP指数上年100/100
        y={2015:b.loc[2015,'现价GDP亿元']}
        for year in range(2016,2024):y[year]=y[year-1]*idx[year]
        for year in (2014,2013):y[year]=y[year+1]/idx[year+1]
        d.loc[t.index,'GDP_constant']=t.year.map(y)
    assert np.max(abs(d.groupby('province').GDP_constant.pct_change()*100+100-d.GDP指数上年100).dropna())<1e-10
    d['ind']=d.二产增加值亿元/d.现价GDP亿元
    d['rd']=d.研发经费亿元/d.现价GDP亿元
    d['open']=d.进出口亿元/d.现价GDP亿元
    d['实际GDP调整百分比']=100*(d.GDP_constant/d.旧实际GDP-1)
    d['现价GDP调整百分比']=100*(d.现价GDP亿元/d.旧现价GDP-1)
    d['指数调整点数']=d.GDP指数上年100-d.旧GDP指数
    d['强度与官方修订值差百分点']=d.rd*100-d.次年公报修订2023强度百分点
    d['考虑公报两次舍入后相容']=np.where(d.year.eq(2023),np.where(abs(d.强度与官方修订值差百分点)<=.005+5.1/d.现价GDP亿元,'是','否'),'')
    dump(d,QA/'经济口径逐省年对照.csv')
    print('2023 RD',d.query('year==2023').考虑公报两次舍入后相容.value_counts().to_dict())
    print(d.query("year>=2014")[['现价GDP调整百分比','实际GDP调整百分比','指数调整点数']].agg(['min','max','mean']).round(3))
    return d
if __name__=='__main__':run()
