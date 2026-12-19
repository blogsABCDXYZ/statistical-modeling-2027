from 能源追核 import *
import requests,time,re
from bs4 import BeautifulSoup
dst=p/'历史核对'
dst.mkdir(exist_ok=True)
ps=pd.read_csv(root/'数据审计/交稿复核/EOG校准/年度全省候选.csv').query('year==2017').sort_values('代码')
rows=[]
for a in ps.itertuples():
    code=str(a.代码)+'0000'
    url=f'https://s.askci.com/data/area/{code}/'
    file=dst/(code+'.html')
    if not file.exists():
        try:
            r=requests.get(url,timeout=(8,18))
            if r.status_code in (429,403):break
            r.raise_for_status();t=r.content
            if '固定资本形成总额' not in t.decode('utf8',errors='ignore'):
                print('未找到字段',code,r.status_code,len(t));continue
            file.write_bytes(t)
            time.sleep(.65)
        except requests.RequestException as ex:
            print(code,type(ex).__name__);continue
    soup=BeautifulSoup(file.read_bytes().decode('utf8',errors='ignore'),'html.parser')
    assert a.province in soup.title.get_text(),soup.title
    for label in soup.find_all(string=re.compile(r'^\s*固定资本形成总额[（(]亿元')):
        tr=label.find_parent('tr')
        if not tr:continue
        get=lambda r:[x.get_text(strip=True) for x in r.find_all(['td','th'])]
        val=get(tr)
        yy=get(tr.find_parent('table').find('tr'))
        if not rows:print('表头',yy,val)
        assert len(yy)==len(val)
        for y,u in zip(yy[1:],val[1:]):
            yr=re.search(r'20\d\d',y)
            if not yr:continue
            if 2013<=int(yr[0])<=2023:rows.append([a.province,int(yr[0]),u,url])
        break
    print(code,len(rows),flush=True)
if rows:
    v=pd.DataFrame(rows,columns=['province','year','公开表原文','来源'])
    v['公开表额']=pd.to_numeric(v.公开表原文,errors='coerce')
    v=v.merge(pd.read_csv(log/'资本递推.csv')[['province','year','名义投资']],on=['province','year'],validate='1:1')
    v['差额']=v.名义投资-v.公开表额
    save(v,'分省历史来源可用性')
    print(v.groupby('year').agg(有值数=('公开表额','count'),最大绝对差=('差额',lambda a:a.abs().max())))
