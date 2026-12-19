"""分层随机抽取同一组像元行。仅保存 GeoTIFF 原始片段与响应记录，不将部分下载伪装成完整影像。"""
import time,json,requests,struct,hashlib,sys,threading
import concurrent.futures as cf
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent
years=[2016,2017,2021,2022,2023]
source={f['key']:f for f in json.loads((p/'记录.json').read_bytes())['files']}
sub=p/'原片段'
sub.mkdir(exist_ok=True)
# 30°–40°N 覆盖五省，划分成 80 个等高纬度层，每层随机抽一行
rows=(np.arange(80)*30+3255+np.random.default_rng(20261216).integers(0,30,80)).tolist()
first,last=6300,12300 # 约99.75–124.75°E
def getname(y,i):return sub/f'{y}_{i}.bin'
def tags(data):
    assert data[:4]==b'II*\x00'
    loc=struct.unpack_from('<I',data,4)[0]
    out={}
    for ix in range(struct.unpack_from('<H',data,loc)[0]):
        k,t,n,v=struct.unpack_from('<HHII',data,loc+2+ix*12)
        if k in (273,279,33550,33922):
            out[k]=np.frombuffer(data,dtype={3:'<u2',4:'<u4',12:'<f8'}[t],count=n,offset=v)
        else:out[k]=v
    assert out[256]==14783 and out[257]==9464 and out[258]==32 and out[259]==1 and out[278]==1 and out[339]==3
    assert (out[279]==4*14783).all()
    return out
tls=threading.local()
lock=threading.Lock()
next_at=0
def part(y,i,a,b):
    global next_at
    target=getname(y,i)
    if target.exists() and target.stat().st_size==b-a+1:return
    if not hasattr(tls,'session'):tls.session=requests.Session()
    key=f'{y}_CNVIIRS.tif'
    size=source[key]['size']
    url='https://zenodo.org/records/21200037/files/'+key+'?download=1'
    for tr in range(5):
        with lock:
            wait=max(0,next_at-time.monotonic())
            next_at=time.monotonic()+wait+.60
        time.sleep(wait)
        try:
            with tls.session.get(url,headers={'Range':f'bytes={a}-{b}','Accept-Encoding':'identity'},stream=True,timeout=(8,16)) as r:
                if r.status_code==429:
                    with lock:next_at=max(next_at,time.monotonic()+float(r.headers.get('Retry-After',60)))
                    continue
                if r.status_code!=206:
                    print('HTTP',r.status_code,y,i,flush=True)
                    if r.status_code==403:return
                    time.sleep(5)
                    continue
                assert r.headers['Content-Range']==f'bytes {a}-{b}/{size}',r.headers['Content-Range']
                buf=r.content
                assert len(buf)==b-a+1
                target.write_bytes(buf)
                with lock:
                    with (p/'下载日志.tsv').open('a',encoding='utf-8') as log:
                        print(y,i,a,b,hashlib.sha256(buf).hexdigest(),r.headers.get('ETag',''),r.headers.get('Last-Modified',''),file=log,sep='\t')
                return
        except (requests.RequestException,AssertionError) as e:
            print(y,i,type(e).__name__,flush=True)
            time.sleep(1+tr)
    print('待重试',y,i,flush=True)
def one(pair):
    y,i=pair
    if i=='head':part(y,i,0,57185)
    else:
        off=int(tables[y][273][i])
        part(y,i,off+4*first,off+4*last-1)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(7) as pool:
        list(pool.map(one,[(y,'head') for y in years]))
        tables={y:tags(getname(y,'head').read_bytes()) for y in years}
        print('文件头通过',tables[2016][33922],flush=True)
        for j in [0,2,1,3]:
            if len(sys.argv)>1 and j not in map(int,sys.argv[1:]):continue
            for start in range(j,80,20):
                jobs=[(y,i) for i in rows[start:start+20:4] for y in years]
                list(pool.map(one,jobs))
                n=sum(getname(y,i).is_file() for y,i in jobs)
                print(j,start,n,len(jobs),flush=True)
                if n<5:raise SystemExit('暂停检查')

