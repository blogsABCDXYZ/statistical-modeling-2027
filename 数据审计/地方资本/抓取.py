from pathlib import Path
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
import requests,bs4,re,hashlib,json,sys,io,os
p=Path(__file__).resolve().parent
src=p/'原表'
def decode(buf):
 if buf.startswith((b'\xff\xd8',b'PK',b'%PDF',b'\xd0\xcf',b'\x89PNG')): return 'BINARY'
 try:return buf.decode('utf-8-sig')
 except:return buf.decode('gb18030','ignore')
def sha(buf):return hashlib.sha256(buf).hexdigest()
def get(k,url):
 try:
    url=url.strip();f=src/k
    if not f.exists():
        res=requests.get(url,timeout=(7,22))
        res.raise_for_status()
        f.write_bytes(res.content)
        (src/(k+'.json')).write_text(json.dumps(dict(url=url,final=res.url,sha=sha(res.content)),ensure_ascii=False),encoding='utf8')
    else:assert info(k)['url']==url
    return decode(f.read_bytes())
 except Exception as err:return 'ERROR '+str(err)[:130]
def info(k):return json.loads((src/(k+'.json')).read_text(encoding='utf8'))
def ht(k):return decode((src/k).read_bytes())
def soup(k):return bs4.BeautifulSoup(ht(k),'html.parser')
def links(k,pat='支出法|资本形成|生产总值.*支出|[资資]金流量|国民经济核算'):
 return [(x.get_text(strip=True),urljoin(info(k)['url'],x['href'])) for x in soup(k).select('a[href]') if re.search(pat,x.get_text(strip=True))]
def show(k,pat='支出法|资本形成|生产总值.*支出|资金流量|国民经济核算',limit=4):
 if not (src/k).exists():return
 s=ht(k);t=re.sub(r'\s+','',soup(k).get_text()) if s!='BINARY' else 'BINARY'
 print(k,(src/k).stat().st_size,t[:36],links(k,pat)[:limit] if s!='BINARY' else '',flush=True)
def batch(items,pat='支出法|资本形成|生产总值.*支出|资金流量|国民经济核算',limit=4):
 def work(pair):
    k,url=pair;s=get(k,url)
    if s.startswith('ERROR'):print(k,s,flush=True)
    else:show(k,pat,limit)
 with ThreadPoolExecutor(6) as pool:list(pool.map(work,items.items()))

