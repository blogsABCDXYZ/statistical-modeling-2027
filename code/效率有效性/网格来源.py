"""IEA-EDGAR CO₂ 2025 年版公开年网格。按 ZIP 中央目录只取 2014—2022 年，逐个验证长度和 CRC。"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import io,sys,zipfile,zlib,time,struct,hashlib,re,requests
from tempfile import gettempdir
SECTORS=['ENE','REF_TRF','IND','TRO','TNR_Other','RCO']
YEARS=list(range(2014,2023))
CACHE=Path(gettempdir())/'sbm_edgar_ghg2025'
def source(s):
    assert s in SECTORS
    return f'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EDGAR/datasets/EDGAR_2025_GHG/CO2/{s}/{s}_emi_nc.zip'
def get(u,span):
    for j in range(5):
        try:
            r=requests.get(u,headers={'Range':'bytes='+span,'Accept-Encoding':'identity'},timeout=(20,100),stream=True)
            with r:
                r.raise_for_status()
                m=re.match(r'bytes (\d+)-(\d+)/(\d+)',r.headers.get('Content-Range',''))
                if r.status_code!=206 or not m:raise IOError('站点未返回分段数据')
                a,b,n=map(int,m.groups())
                assert span==f'{a}-{b}' or (span.startswith('-') and a==n+int(span))
                data=r.content
                if len(data)!=b-a+1:raise IOError('传输不完整')
                return data,a
        except (requests.RequestException,IOError,AssertionError):
            if j>=4:raise
            time.sleep(j+1)
def index(s):
    u=source(s)
    raw,end=get(u,'-32768')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:all_=z.infolist()
    records={}
    for year in YEARS:
        items=[i for i in all_ if str(year) in i.filename and i.filename.lower().endswith('.nc')]
        assert len(items)==1,[i.filename for i in all_[:5]]
        info=items[0];info.header_offset+=end
        records[year]=info
    return records
def getfile(k):
    s,yr,i,wd=k
    p=wd/f'{s}_{yr}.nc'
    if p.exists() and p.stat().st_size==i.file_size and zlib.crc32(p.read_bytes())==i.CRC:return p
    a=i.header_offset
    blob,_=get(source(s),f'{a}-{a+i.compress_size+512}')
    assert blob[:4]==b'PK\x03\x04'
    l,e=struct.unpack_from('<HH',blob,26)
    assert blob[30:30+l].decode()==i.filename
    offset=30+l+e
    b=blob[offset:offset+i.compress_size]
    v=zlib.decompress(b,-15) if i.compress_type==8 else b
    assert len(v)==i.file_size and zlib.crc32(v)==i.CRC
    p.write_bytes(v)
    print(s,yr,i.filename,hex(i.CRC),len(v),flush=True)
    return p
def download(wd=CACHE,test=False):
    wd=Path(wd);wd.mkdir(exist_ok=True,parents=True)
    secs=SECTORS[:1] if test else SECTORS
    with ThreadPoolExecutor(3) as pool:
        idx=list(pool.map(index,secs))
        tasks=[(s,y,d[y],wd) for s,d in zip(secs,idx) for y in (YEARS[:1] if test else YEARS)]
        return list(pool.map(getfile,tasks))
if __name__=='__main__':download(*[Path(x) for x in sys.argv[1:] if x!='--test'],test='--test' in sys.argv)
