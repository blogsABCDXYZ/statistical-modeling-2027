"""将项目归档的地区 GDP 历史序列用于敏感性检验，保留原面板。"""
from pathlib import Path
from lxml import html
import pandas as pd,numpy as np,hashlib
root=Path(__file__).resolve().parents[2]; au=root/'数据审计'
dst=root/'论文正文/第三章/复核资料'
eco=pd.read_csv(dst/'经济指标复算依据.csv',encoding='utf-8-sig').set_index(['province','year']).sort_index()
codes=pd.read_csv(au/'交稿复核/EOG校准/年度全省候选.csv').query('year==2017').set_index('province').代码
lst=[];meta=[]
for i in eco.index.levels[0]:
    code=f'{int(codes.loc[i])}0000'
    f=au/'源表追核/历史核对'/(code+'.html')
    d=html.fromstring(f.read_text(encoding='utf-8-sig',errors='ignore'))
    assert i in d.xpath('//title')[0].text
    row={}
    for tr in d.xpath('//tr'):
        fields=[''.join(x.text_content().strip().split()).replace(',','') for x in tr.xpath('./td|./th')]
        if not fields:continue
        if fields[0]=='指标': years=fields[1:]
        if fields[0] in ['地区生产总值(亿元)','地区生产总值指数(上年=100)','第二产业增加值(亿元)']:
            assert len(fields)==len(years)+1 and fields[0] not in row
            row[fields[0]]={int(y):float(v) for y,v in zip(years,fields[1:]) if y in [str(n) for n in range(2013,2024)]}
    for y in range(2013,2024):
        lst.append([i,y,row['地区生产总值(亿元)'][y],row['地区生产总值指数(上年=100)'][y],row['第二产业增加值(亿元)'][y]])
    meta.append([i,f'https://s.askci.com/data/area/{code}/',hashlib.sha256(f.read_bytes()).hexdigest()])
s=pd.DataFrame(lst,columns=['province','year','历史汇编现价GDP','历史汇编GDP指数','历史汇编二产']).set_index(['province','year']).sort_index()
assert s.index.equals(eco.index) and s.gt(0).all().all()
s['主口径现价GDP']=eco.现价GDP
s['主口径GDP指数']=eco.可比价指数上年等于100
# 天津统计局 2025 年年鉴表3-1、3-3，2013—2023，人工复录校验。
tj1=[10075.24,10749.17,10889.18,11487.01,12468.25,13411.12,14097.16,14230.77,16093.24,16588.52,17211.79]
tj3=[110.1,107.5,106.8,105.8,103.2,103.2,104.8,101.5,106.8,101.2,104.5]
assert np.max(abs(s.loc['天津','历史汇编现价GDP'].to_numpy()-tj1))<.051
assert np.max(abs(s.loc['天津','历史汇编GDP指数'].to_numpy()-tj3))<1e-8
s.loc[('天津',slice(None)),'天津年鉴现价核对']=tj1
s.loc[('天津',slice(None)),'天津年鉴指数核对']=tj3
s['主口径Y']=eco.按指数复算实际GDP
def chain(bench,ind):
    q=s[ind].unstack().copy()
    q[2015]=s[bench].xs(2015,level=1)
    for y in [2014,2013]:q[y]=q[y+1]*100/s[ind].xs(y+1,level=1)
    for y in range(2016,2024):q[y]=q[y-1]*s[ind].xs(y,level=1)/100
    return q.stack()
s['仅换基准Y']=chain('历史汇编现价GDP','主口径GDP指数')
s['仅换指数Y']=chain('主口径现价GDP','历史汇编GDP指数')
s['同时替换Y']=chain('历史汇编现价GDP','历史汇编GDP指数')
s['仅换天津基准Y']=s.主口径Y
s.loc[('天津',slice(None)),'仅换天津基准Y']=s.loc['天津','主口径Y'].to_numpy()*tj1[2]/s.at[('天津',2015),'主口径现价GDP']
s.to_csv(dst/'地区生产总值版本核对.csv',encoding='utf-8-sig',float_format='%.15g')
pd.DataFrame(meta,columns=['province','网址','归档页面SHA256']).to_csv(dst/'地区生产总值汇编出处.csv',encoding='utf-8-sig',index=False)
print('2015各省基准差(%)',((s.历史汇编现价GDP/s.主口径现价GDP-1)*100).xs(2015,level=1).sort_values().round(2).to_dict())
print('年度指数差异数', (abs(s.历史汇编GDP指数-s.主口径GDP指数)>.01).sum())
print(s.loc[('天津',2021)].round(5).to_dict())

