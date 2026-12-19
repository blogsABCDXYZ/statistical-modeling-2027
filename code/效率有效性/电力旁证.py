"""可选联网复取。读国家能源局公开表 1、2 及生态环境部、国家统计局表 3。只保留省级数值与来源指纹。"""
from 基础 import *
from pathlib import Path
import tempfile,re,requests,bs4,pymupdf,docx
from urllib.parse import urljoin
U={
  "消纳2022": "https://zfxxgk.nea.gov.cn/2023-09/07/c_1310741874.htm",
  "消纳2020": "https://zfxxgk.nea.gov.cn/2021-07/02/c_1310039970.htm",
  "消纳2016": "https://zfxxgk.nea.gov.cn/auto87/201704/t20170418_2773.htm",
  "消纳2018": "https://zfxxgk.nea.gov.cn/auto87/201906/t20190610_3673.htm",
  "消纳2017": "https://zfxxgk.nea.gov.cn/auto87/201805/t20180522_3179.htm",
  "消纳2019": "https://zfxxgk.nea.gov.cn/2020-05/06/c_139059627.htm",
  "消纳2015": "https://zfxxgk.nea.gov.cn/auto87/201608/t20160823_2289.htm",
  "消纳2021": "https://www.nea.gov.cn/2022-09/16/c_1310663387.htm",
  "排放2022": "https://www.mee.gov.cn/xxgk2018/xxgk/xxgk01/202412/t20241226_1099413.html",
  "排放2021": "https://www.mee.gov.cn/xxgk2018/xxgk/xxgk01/202404/t20240412_1070565.html"
}
def source(k,wd):
    f=wd/(k+'.html')
    def fetch(u):
        r=requests.get(u,timeout=45)
        r.raise_for_status()
        return r.content
    if not f.exists():f.write_bytes(fetch(U[k]))
    s=bs4.BeautifulSoup(f.read_bytes(),'html.parser')
    links=[urljoin(U[k],a['href']) for a in s.select('a[href]') if re.search(r'\.(pdf|docx?)$',a['href'],re.I)]
    u=links[0] if links else U[k]
    p=wd/(k+'.'+u.split('.')[-1])
    if not p.exists():p.write_bytes(fetch(u))
    return p,dict(项目=k,公告=U[k],取数附件=u,位置='表1和表2第3列' if k.startswith('消纳') else '表3',附件SHA256=digest(p))
def renew(p,yr,prov):
    if p.suffix=='.docx':
        tables=docx.Document(p).tables[:2]
        rows=[[[c.text for c in r.cells[:3]] for r in t.rows] for t in tables]
    else:
        assert p.suffix=='.doc' and p.read_bytes().startswith(bytes.fromhex('d0cf11e0'))
        # 这三份特定附件的表 1、2 文本连续，以 Word 表格分隔符切开。未解析其他年份与其他文件。
        data=p.read_bytes().decode('utf-16-le','ignore')
        rows=[]
        for i in (1,2):
            title='\r表'+str(i)+'  '+str(yr)+'年各省'
            pos=data.index(title)
            cells=data[pos:pos+1650].split('\x07\x07')
            assert '消纳' in cells[0] and '比重' in cells[0]
            rows.append([t.split('\x07')[:3] for t in cells[:33]])
    rs=[]
    for i,tab in enumerate(rows):
        typ=['可再生','非水可再生'][i]
        d={}
        for row in tab:
            r=[re.sub(r'\s+','',c).replace('％','%') for c in row]
            if not r or r[0] not in prov:continue
            flag=int(any(x.endswith('*') for x in r))
            r=[z.rstrip('*') for z in r]
            assert r[0] not in d and r[2].endswith('%'),(yr,r)
            d[r[0]]=[float(r[1].replace(',','')),float(r[2][:-1]),flag]
        assert set(d)==prov,(yr,typ,prov-set(d))
        rs.append(pd.DataFrame.from_dict(d,orient='index',columns=[typ+'亿千瓦时',typ+'比重百分数',typ+'星注']))
    d=pd.concat(rs,axis=1).rename_axis('province').reset_index()
    d['year']=yr
    assert (d.可再生比重百分数<=100).all() and (d.非水可再生比重百分数>0).all()
    assert (d.可再生比重百分数>=d.非水可再生比重百分数).all()
    d['消纳性质']='报告消纳比重' if yr<=2019 else '责任权重实际完成情况'
    return d
def co2(p,yr,prov):
    if yr==2021:
        with pymupdf.open(p) as pdf:text='\n'.join(page.get_text() for page in pdf)
        text=re.split('表\\s*3',text)[1].split('表4')[0]
    else:
        s=bs4.BeautifulSoup(p.read_bytes(),'html.parser')
        text=s.find_all('table')[2].get_text(' ',strip=True)
    tab=re.findall('('+'|'.join(sorted(prov))+r')\s*([01]\.\d{4})',text)
    assert len(tab)==len(set(a for a,_ in tab))==30,(yr,prov-{a for a,_ in tab})
    return pd.DataFrame([[a,yr,float(b)] for a,b in tab],columns=KEY+['平均电力因子kgCO2每kWh'])
def build(wd):
    wd.mkdir(exist_ok=True,parents=True)
    prov=set(frame().province.unique())
    items=[];r=[];c=[]
    for k in sorted(U):
        p,meta=source(k,wd)
        year=int(k[2:]);items.append(meta)
        if k.startswith('消纳'):r.append(renew(p,year,prov))
        else:c.append(co2(p,year,prov))
    panel=pd.concat(r).merge(pd.concat(c),on=KEY,how='left',validate='1:1').sort_values(KEY)
    assert len(panel)==240 and panel.平均电力因子kgCO2每kWh.notna().sum()==60
    dump(panel,'电力对照逐省年',B);dump(pd.DataFrame(items),'电力对照附件索引',B)
    print(panel.iloc[6:8].to_string(index=False))
if __name__=='__main__':
    if len(sys.argv)==2:build(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as wd:build(Path(wd))
