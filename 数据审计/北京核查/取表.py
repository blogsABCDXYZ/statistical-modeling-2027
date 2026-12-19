from pathlib import Path
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
import hashlib,requests,bs4, re
p=Path(__file__).resolve().parent/'年鉴'
def download(y):
    u=f'https://nj.tjj.beijing.gov.cn/nj/main/{y}-tjnj/zk/left.htm'
    if y<=2022:u=u.replace('zk/left','zk/e/left')
    def get(u,f):
        path=p/f
        if path.exists():return path.read_bytes()
        r=requests.get(u,timeout=18);r.raise_for_status()
        if f.endswith('jpg'):assert r.content.startswith(b'\xff\xd8')
        else:assert b'href' in r.content.lower()
        path.write_bytes(r.content)
        return r.content
    try:
        soup=bs4.BeautifulSoup(get(u,f'{y}.htm'),'html.parser')
        for x in soup.select('a[href]'):
            if not re.search('电力平衡表|能源平衡表.*实物|支出法地区生产总值|地区生产总值构成|能源消费总量及构成',x.text):continue
            if y<2025 and not re.search('电力平衡表|能源平衡表.*实物',x.text):continue
            dst=urljoin(u,x['href'])
            if not dst.startswith('https://nj.tjj.beijing.gov.cn/') or not dst.lower().endswith('.jpg'):print(y,dst);continue
            n=str(y)+'_'+dst.rsplit('/',1)[1];b=get(dst,n)
            print(n,x.text.strip(),len(b),flush=True)
    except Exception as e:print(y,str(e)[:140])
with ThreadPoolExecutor(4) as pool:list(pool.map(download,[2025,2022,2026,2024,2023,2021,2020,2019,2018,2017,2016,2015,2014]))


