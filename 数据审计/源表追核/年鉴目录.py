from pathlib import Path
import requests,re,hashlib
from concurrent.futures import ThreadPoolExecutor
p=Path(__file__).resolve().parent/'年鉴'
p.mkdir(exist_ok=True)
def fetch(y):
    base=f'https://www.stats.gov.cn/sj/ndsj/{y}/'
    def get(t):
        file=p/(str(y)+'_'+t.split('/')[-1])
        if file.exists():return file.read_bytes()
        res=requests.get(base+t,timeout=15)
        res.raise_for_status()
        file.write_bytes(res.content)
        return res.content
    try:
        b=get('left.htm')
        for enc in ['utf-8','gb18030']:
            s=b.decode(enc,errors='ignore')
            if '支出法' in s:break
        print(y,len(b),[r.strip()[:190] for r in s.splitlines() if '支出法' in r][:4],flush=True)
        if y==2020:
            for table in ['C1005','C1008','C1006']:get('html/'+table+'.jpg')
        if 2019<=y<=2024: get('html/C1007.jpg' if y<=2020 else 'html/C10-07.jpg')
        if y in [2016,2017,2018]:
            x=get('html/0315CH.jpg' if y==2016 else 'html/CH0313.jpg')
            print(y,x[:5],len(x))
    except Exception as err:print(y,str(err)[:150])
with ThreadPoolExecutor(3) as ex:list(ex.map(fetch,range(2016,2026)))



