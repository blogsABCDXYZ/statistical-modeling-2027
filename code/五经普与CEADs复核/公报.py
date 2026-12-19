"""读取国家统计局逐年全国科技经费投入统计公报，保留金额及当时的原强度。"""
from pathlib import Path
import pandas as pd, requests, re,bs4,hashlib,concurrent.futures
R=Path(__file__).resolve().parents[2]; D=R/'五经普与CEADs复核'; SRC=D/'来源'; RD=SRC/'全国科技经费投入统计公报';RD.mkdir(exist_ok=True)
ref=R/'论文正文/第三章/复核资料'
urls=pd.read_csv(ref/'年鉴与公报来源索引.csv').query("主题=='研发'").set_index('数据年').来源链接.to_dict()
urls={int(k):v for k,v in urls.items()}
def get(pair):
    y,url=pair
    path=RD/(str(y)+'.html')
    if not path.is_file():
        r=requests.get(url,timeout=(8,24)); r.raise_for_status(); data=r.content
        assert '北京' in re.sub(r'\s+','',bs4.BeautifulSoup(data,'html.parser',from_encoding="utf-8").get_text()),y
        path.write_bytes(data)
    data=path.read_bytes()
    soup=bs4.BeautifulSoup(data,'html.parser',from_encoding="utf-8")
    tables=[[[re.sub(r'\s+','',c.get_text()) for c in tr.select('th,td')] for tr in tb.select('tr')] for tb in soup.select('table')]
    return tables,hashlib.sha256(data).hexdigest()
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(3) as p:
        jobs={p.submit(get,v):v[0] for v in urls.items()}
        for f in concurrent.futures.as_completed(jobs):
            try:
                tabs,_=f.result();print(jobs[f],[(len(t),[r for r in t if r and r[0]=='北京'][:1]) for t in tabs][:5])
            except Exception as e:print(jobs[f],str(e)[:120])
