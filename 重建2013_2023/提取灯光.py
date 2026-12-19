"""按公开 COG 的磁盘块下载中国区域和头部。缓存文件只可读取指定窗口，非完整全球影像。"""
from pathlib import Path
import numpy as np, requests, time, struct, math, concurrent.futures as cf, tempfile, json, os
root=Path(__file__).resolve().parent
cache=Path(tempfile.gettempdir())/'vnl27'
cache.mkdir(exist_ok=True)
def url(y):
    return f'https://data-geo.baobabtech.app/vnl/v{21 if y<=2021 else 22}/{y}/average_masked.tif'
def fetch(y,a,b):
    for trial in range(6):
        try:
            r=requests.get(url(y),headers={'Range':f'bytes={a}-{b}'},timeout=65)
            assert r.status_code==206 and r.headers['Content-Range'].startswith(f'bytes {a}-{b}/') and len(r.content)==b-a+1,(r.status_code,r.headers.get('Content-Range'))
            return r.content
        except Exception as ex:
            if trial>=5: raise
            time.sleep(1+trial)
def tags(buf):
    assert buf[:4]==b'II+\0'
    base=struct.unpack_from('<Q',buf,8)[0]
    out={}
    for i in range(struct.unpack_from('<Q',buf,base)[0]):
        j=base+8+i*20
        k,t,n,v=struct.unpack_from('<HHQQ',buf,j)
        if k in [256,257,322,323,324,325,33550,33922]:
            dtype={3:'<H',4:'<I',16:'<Q',12:'<d'}[t]
            out[k]=np.frombuffer(buf,dtype=dtype,count=n,offset=v if n*np.dtype(dtype).itemsize>8 else j+12)
    return out
def getyear(y):
    path=cache/f'{y}.tif'
    if path.exists():return path
    data=fetch(y,0,1048575)
    t=tags(data)
    w,h,bw,bh=[int(t[k][0]) for k in (256,257,322,323)]
    sx,sy=t[33550][:2]; x,y0=t[33922][3:5]
    cols=math.ceil(w/bw)
    start=(math.floor((y0-55)/sy/bh)-1)*cols
    end=(math.ceil((y0-16)/sy/bh)+1)*cols
    offs,sizes=t[324][start:end],t[325][start:end]
    a=int(offs[sizes>0].min());b=int((offs+sizes).max())-1
    print(y,w,h,bw,bh,x,y0,sx,a,b,b-a,flush=True)
    assert 0<b-a<350000000 and len(t[324])==cols*math.ceil(h/bh)
    part=path.with_suffix('.part')
    with part.open('wb') as f:
        f.write(data)
        for p in range(a,b+1,12582912):
            stop=min(b,p+12582911)
            block=cache/f'{y}_{p}_{stop}.bin'
            if not block.exists() or block.stat().st_size!=stop-p+1:
                block.write_bytes(fetch(y,p,stop))
            f.seek(p);f.write(block.read_bytes())
    os.replace(part,path)
    print('完成',y,flush=True)
    return path
def download():
    with cf.ThreadPoolExecutor(4) as pool:
        tasks=[pool.submit(getyear,y) for y in [2013,2017,2021,2023,2014,2015,2016,2018,2019,2020,2022]]
        for t in cf.as_completed(tasks):
            t.result()
if __name__=='__main__':download()
