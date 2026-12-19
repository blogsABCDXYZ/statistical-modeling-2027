"""与事先选定的一篇同题省级研究和一份公开的综合绿色发展公报对照。
默认读取随核对材料存档的派生排序，--重新取表 时从公开网页重新生成。
排序相似性只作描述，不按结果择模型。
"""
from 时点对照 import *
from scipy.stats import spearmanr
from urllib.request import urlopen
import re,hashlib
PKU='https://xbna.pku.edu.cn/fileup/0479-8023/HTML/2021-1-181.html'
GOV='https://www.stats.gov.cn/sj/zxfb/202302/t20230203_1899792.html'
def urls(retrieve):
    from lxml import html
    data=retrieve(PKU)
    t=html.fromstring(data.decode('utf-8').split('?>')[-1])
    table=next(e.text_content()for e in t.xpath('//p[@class="table_content"]') if '2007年2008年' in e.text_content()and '北京1.126' in e.text_content())
    assert '2014年2015年2016年均值标准差' in table
    nums=re.findall(r'([\u4e00-\u9fff]{2,3})((?:\d\.\d{3}){12})(?!\d)',table)
    assert len(nums)==30 and len(dict(nums))==30
    rows=[]
    for p,st in nums:
        q=np.array([int(v.replace('.',''))for v in re.findall(r'\d\.\d{3}',st)])
        assert abs(q[:10].mean()-q[10])<=1.00001,(p,q[:10].mean(),q[10])
        for j in range(7,10):
            rows.append((p,2007+j,q[j],np.sign(q[j]-q[j-1])))
    pub=pd.DataFrame(rows,columns=KEY+['原表千分位','文献分差方向'])
    pub.loc[pub.year==2014,'文献分差方向']=np.nan
    pub['同题论文名次']=pub.groupby('year').原表千分位.rank(ascending=False,method='average')
    data2=retrieve(GOV)
    w=html.fromstring(data2.decode('utf-8'))
    out=[]
    for tab in w.xpath('//table'):
        g=[[re.sub(r'\s','',''.join(x.itertext()))for x in tr.xpath('./td')]for tr in tab.xpath('.//tr')]
        if g[0][:2]==['地区','绿色发展指数'] and g[1][0]=='资源利用指数'and g[2][1]=='1':
            a=pd.DataFrame([(u[0],float(u[1]),float(u[2]))for u in g[2:] if len(u)==9],columns=['province','绿色发展名次','资源利用名次'])
            assert len(a)==a.province.nunique()==31 and '西藏'in list(a.province)
            a=a.loc[a.province!='西藏'].copy()
            for k in a.columns[1:]:a[k]=a[k].rank(method='average')
            a['year']=2016
            out.append(a)
    assert len(out)>=1
    for o in out[1:]:pd.testing.assert_frame_equal(out[0],o)
    joined=pub.drop(columns='原表千分位').merge(out[0],on=KEY,how='left',validate='one_to_one')
    assert len(joined)==90 and joined.绿色发展名次.notna().sum()==30
    save(joined,'已发表结果转换名次',HERE0)
    save(pd.DataFrame([dict(文献='宁论辰等，表3',链接=PKU,原网页SHA256=hashlib.sha256(data).hexdigest()),
                       dict(文献='2016年生态文明建设年度评价结果公报，表1',链接=GOV,原网页SHA256=hashlib.sha256(data2).hexdigest())]),'外部对照出处',HERE0)
def compare_ext():
    pub=read('已发表结果转换名次',HERE0)
    h=read('省年历史评分',HI).query('year<=2016').copy()
    h['碳生产率']=h.GDP_constant/h.Carbon
    z=h.merge(pub,on=KEY,validate='one_to_one').sort_values(KEY).reset_index(drop=True)
    assert len(z)==90
    changes=[]
    z['本文分差方向']=np.sign(z.groupby('province').得分.diff())
    for o in ['得分','普通VRS','CRS','同期','序贯','无碳列','碳生产率']:
        key=o+'名次'
        z[key]=z.groupby('year')[o].rank(ascending=False,method='average')
        for a in ['同题论文名次','绿色发展名次','资源利用名次']:
            for y,v in z[z[a].notna()].groupby('year'):
                assert len(v)==30
                changes.append(dict(年份=y,对照=a,本研究口径=o,省份数=30,Spearman=spearmanr(v[key],v[a]).statistic,
                    平均绝对位差=abs(v[key]-v[a]).mean(),前五重叠=int(((v[key]<=5)&(v[a]<=5)).sum()),
                    两端名次差至少十位=int((abs(v[key]-v[a])>=10).sum())))
    c=pd.DataFrame(changes)
    save(c,'外部一致程度',HERE0)
    save(z[KEY+['得分名次','普通VRS名次','CRS名次','同期名次','同题论文名次','绿色发展名次','资源利用名次','本文分差方向','文献分差方向']],'外部名次对照',HERE0)
    print(c.pivot(index=['年份','对照'],columns='本研究口径',values='Spearman').to_string())
    print(c[c.本研究口径=='得分'].to_string(index=False))
    print(z[z.province.isin(['北京','青海','宁夏','广东','上海'])][KEY+['得分名次','CRS名次','同题论文名次','绿色发展名次']].to_string(index=False))
    print(pd.crosstab(z.本文分差方向,z.文献分差方向))
if __name__=='__main__':
    if '--重新取表'in sys.argv:urls(lambda u:urlopen(u,timeout=35).read())
    compare_ext()
