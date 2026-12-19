from pathlib import Path
import hashlib,requests,concurrent.futures,time,shutil
import pandas as pd
p=Path(__file__).resolve().parent
a=pd.read_csv(p.parent/'NASA_五省五年试查清单.csv')
raw=p/'原始影像'
raw.mkdir(exist_ok=True)
def meta(x):
    for i in range(4):
        try:
            u='https://cmr.earthdata.nasa.gov/search/concepts/'+x.CMR_ID+'.umm_json'
            r=requests.get(u,timeout=25)
            r.raise_for_status()
            j=r.json()
            assert x.url in [s['URL'] for s in j['RelatedUrls']]
            detail=j['DataGranule']['ArchiveAndDistributionInformation'][0]
            assert detail['Checksum']['Algorithm']=='MD5'
            return [x.year,x.tile,x.CMR_ID,x.url.split('/')[-1],detail['SizeInBytes'],detail['Checksum']['Value'],u]
        except Exception:
            if i==3:raise
            time.sleep(2)
if not (p/'CMR校验值.csv').exists():
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        info=pd.DataFrame(ex.map(meta,a.itertuples()),columns='year tile CMR_ID 文件名 字节 MD5 来源'.split())
        info.to_csv(p/'CMR校验值.csv',index=False,encoding='utf-8-sig')
info=pd.read_csv(p/'CMR校验值.csv')
assert len(info)==15 and info.CMR_ID.tolist()==a.CMR_ID.tolist()
def valid(f,x):
    if not f.exists() or f.stat().st_size!=x.字节:return False
    with f.open('rb') as h:return hashlib.file_digest(h,'md5').hexdigest()==x.MD5
for x in info.itertuples():
    dst=raw/x.文件名
    if not dst.exists():
        for src in (Path.home()/'Downloads').glob(dst.stem+'*.h5'):
            if valid(src,x):
                shutil.copy2(src,dst)
                break
    print(x.year,x.tile,'通过' if valid(dst,x) else '缺失或校验失败')

