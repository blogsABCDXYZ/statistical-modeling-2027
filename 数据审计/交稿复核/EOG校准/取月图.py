"""下载 HKU v2 的 2021、2022 和 2023 三份年度 ZIP，各含 12 幅 EOG 派生月图，按发布 MD5 验收。"""
from pathlib import Path
import requests,hashlib,json,concurrent.futures as cf,time,threading,random,sys,zipfile
p=Path(__file__).resolve().parent
raw=p/'月图'
raw.mkdir(exist_ok=True)
meta=p/'HKU元数据.json'
if not meta.exists():
    r=requests.get("https://api.figshare.com/v2/articles/31321315/versions/2",timeout=40);r.raise_for_status();meta.write_bytes(r.content)
fs={x['name']:x for x in json.loads(meta.read_bytes())['files']}
years=[2020] if '--placebo' in sys.argv else [2021,2022,2023]
tls=threading.local()
def md(f):
    with f.open('rb') as h:return hashlib.file_digest(h,'md5').hexdigest()
def part(item):
    y,start,end=item
    fn=raw/f'{y}.zip'
    out=raw/(str(y)+'_'+str(start)+'.ok')
    if out.exists():return
    d=fs[fn.name]
    if not hasattr(tls,'s'):tls.s=requests.Session()
    for i in range(7):
        try:
            with tls.s.get(d['download_url'],headers={'Range':f'bytes={start}-{end}'},stream=True,timeout=(12,45)) as r:
                if r.status_code==429:
                    time.sleep(max(15,int(r.headers.get('Retry-After','30'))))
                    continue
                if r.status_code!=206 or r.headers['Content-Range']!=f"bytes {start}-{end}/{d['size']}":
                    raise ValueError(r.status_code)
                b=r.content
            if len(b)!=end-start+1:raise ValueError('length')
            with fn.open('r+b') as h:
                h.seek(start);h.write(b)
            out.write_text(str(len(b)))
            return
        except Exception as ex:
            if i==6:raise RuntimeError((item,type(ex).__name__)) from None
            time.sleep(i+1)
jobs=[]
step=8388608
for y in years:
    fn=raw/f'{y}.zip';d=fs[fn.name]
    assert d['download_url'].startswith('https://ndownloader.figshare.com/files/')
    if fn.exists() and fn.stat().st_size==d['size'] and md(fn)==d['computed_md5']:continue
    fn.touch(exist_ok=True)
    jobs.extend((y,i,min(i+step,d['size'])-1) for i in range(0,d['size'],step) if not (raw/f'{y}_{i}.ok').exists())
jobs.sort(key=lambda q:q[1])
t=time.time()
with cf.ThreadPoolExecutor(10) as ex:
    fut=[ex.submit(part,k) for k in jobs]
    for n,f in enumerate(cf.as_completed(fut),1):
        f.result()
        if n in [1,5] or n%40==0:print(n,len(jobs),round(n*step/(time.time()-t)/1e6,2),'MB/s',flush=True)
for y in years:
    fn=raw/f'{y}.zip'
    assert md(fn)==fs[fn.name]['computed_md5']
    print(y,'MD5一致',len(zipfile.ZipFile(fn).namelist()))
    for i in range(0,fn.stat().st_size,step):
        flag=raw/f'{y}_{i}.ok'
        if flag.exists():flag.unlink()


