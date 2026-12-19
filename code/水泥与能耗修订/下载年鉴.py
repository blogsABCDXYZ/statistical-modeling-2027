"""只下载公开的统计表。"""
from pathlib import Path
import hashlib,concurrent.futures as cf,time
from urllib.parse import urljoin
import requests,bs4,pandas as pd,re
ROOT=Path(__file__).resolve().parents[2]
V=ROOT/'数据审计/水泥与能耗修订'
N=V/'年鉴'
N.mkdir(parents=True,exist_ok=True)
def download(url,p):
    if p.exists():return p.read_bytes()
    for j in range(3):
        try:
            z=requests.get(url,timeout=(12,38));z.raise_for_status()
            if p.suffix=='.jpg':assert z.content[:2]==b'\xff\xd8'
            p.write_bytes(z.content);return z.content
        except Exception:
            if j==2:raise
            time.sleep(1+j)
def table(y):
    url=f'https://www.stats.gov.cn/sj/ndsj/{y}/left.htm'
    raw=download(url,N/f'{y}_目录.htm')
    s=bs4.BeautifulSoup(raw,'html.parser')
    href,=[a['href'] for a in s.find_all('a',href=True) if '地区' in a.text and '工业产品产量' in a.text]
    p=N/(str(y)+'_'+Path(href).name)
    url=urljoin(url,href)
    if y in (2014,2021):
        url=url.rsplit('.',1)[0]+'.xls'
        p=N/f'{y}.xls'
    data=download(url,p)
    import io
    from PIL import Image
    dim=Image.open(io.BytesIO(data)).size if p.suffix=='.jpg' else ''
    print(y,dim,len(data))
    return [y-1,y,'中国统计年鉴','13-13 分地区工业产品产量',url,p.name,hashlib.sha256(data).hexdigest()]
if __name__=='__main__':
    with cf.ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(table,range(2014,2024)))
    pd.DataFrame(rows,columns=['year','版年','来源','表','网址','文件','SHA256']).to_csv(V/'水泥原表索引.csv',index=False,encoding='utf-8-sig')
