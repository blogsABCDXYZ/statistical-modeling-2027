"""按 Zenodo 21200037 发布清单读取五个年度中国 GeoTIFF，支持续传和 MD5 核验。"""
import requests,json,hashlib,time,concurrent.futures as cf,sys
from pathlib import Path
p=Path(__file__).resolve().parent
raw=p/'原始影像'
raw.mkdir(exist_ok=True)
record=p/'记录.json'
if not record.exists():
    r=requests.get('https://zenodo.org/api/records/21200037',timeout=40)
    r.raise_for_status()
    record.write_bytes(r.content)
files={f['key']:f for f in json.loads(record.read_bytes())['files']}
def get(y):
    key=f'{y}_CNVIIRS.tif'
    info=files[key]
    dst=raw/key
    tmp=dst.with_suffix('.partial')
    url=info['links']['self']
    assert url==f'https://zenodo.org/api/records/21200037/files/{key}/content'
    size=info['size']
    for i in range(7):
        try:
            present=tmp.stat().st_size if tmp.exists() else 0
            if not dst.exists() and present<size:
                h={'Range':f'bytes={present}-'} if present else {}
                with requests.get(url,headers=h,stream=True,timeout=(15,70)) as r:
                    print(y,r.status_code,present,r.headers.get('Content-Range'),r.headers.get('Content-Length'),flush=True)
                    if r.status_code==429:
                        time.sleep(max(10,int(r.headers.get('Retry-After',60))))
                        continue
                    r.raise_for_status()
                    if r.status_code==206:
                        assert r.headers['Content-Range'].startswith('bytes '+str(present)+'-')
                    elif r.status_code==200:present=0
                    assert 'text/html' not in r.headers.get('Content-Type','')
                    with tmp.open('ab' if present else 'wb') as fh:
                        for block in r.iter_content(512*1024):
                            fh.write(block)
                            if fh.tell()>size:raise ValueError('超过文件大小')
            target=dst if dst.exists() else tmp
            if target.stat().st_size<size:continue
            with target.open('rb') as fh: md=hashlib.file_digest(fh,'md5').hexdigest()
            assert target.stat().st_size==size and 'md5:'+md==info['checksum'],(y,md)
            if target==tmp:tmp.rename(dst)
            print(y,'MD5 通过',flush=True)
            return
        except requests.RequestException as e:
            print(y,type(e).__name__,flush=True)
            time.sleep(5*(i+1))
    raise RuntimeError(key)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(3) as pool:list(pool.map(get,[2016,2017,2022,2021,2023]))

