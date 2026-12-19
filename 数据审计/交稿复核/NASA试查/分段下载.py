"""Earthdata 官方云端文件续传。用户自备临时令牌，仅向 NASA 官方分发入口提交。"""
from pathlib import Path
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor,as_completed
import csv,threading,time,hashlib,requests,os,re
p=Path(__file__).resolve().parent
raw=p/'原始影像'
raw.mkdir(exist_ok=True)
tmp=p/'临时令牌.txt'
source='https://data.laadsdaac.earthdatacloud.nasa.gov/prod-lads/VNP46A4/'
def digest(f):
    with f.open('rb') as h:return hashlib.file_digest(h,'md5').hexdigest()
rows=list(csv.DictReader((p/'CMR校验值.csv').read_text(encoding='utf-8-sig').splitlines()))
assert len(rows)==15
for r in rows:
    assert re.fullmatch(r'VNP46A4\.A(2016|2017|2021|2022|2023)001\.h(28|29|30)v05\.002\.\d{13}\.h5',r['文件名'])
allrows=rows.copy()
rows=[r for r in rows if not (raw/r['文件名']).exists() or digest(raw/r['文件名'])!=r['MD5']]
if not rows:raise SystemExit('文件已全部通过，无需提供令牌。')
if tmp.is_symlink() or not tmp.is_file():raise SystemExit('没有临时令牌文件')
token=tmp.read_text(encoding='utf-8-sig').strip().removeprefix('Bearer ').strip()
if not re.fullmatch(r'[a-zA-Z0-9._=~-]{40,}',token):raise SystemExit('令牌格式需检查')
print('收到临时令牌，所有文件校验通过后删除',flush=True)
tls=threading.local()
def client():
    if not hasattr(tls,'client'):tls.client=requests.Session()
    return tls.client
def geturl(r):
    for i in range(6):
        try:
            with client().get(source+r['文件名'],headers={'Authorization':'Bearer '+token,'Range':'bytes=0-15'},allow_redirects=False,stream=True,timeout=(12,35)) as resp:
                location=resp.headers.get('location','')
                parsed=urlparse(location)
                if resp.status_code in (301,302,303,307,308) and parsed.scheme=='https' and ((parsed.hostname or '').endswith('.amazonaws.com') or (parsed.hostname or '').endswith('.cloudfront.net')):
                    return location
                if resp.status_code in (401,403) or parsed.hostname=='urs.earthdata.nasa.gov':raise ValueError('NASA 授权失败')
                if resp.status_code in (200,206):return source+r['文件名']
                print('NASA 分发响应',resp.status_code,parsed.hostname,flush=True)
        except requests.RequestException:pass
        time.sleep(1+i)
    raise ValueError('NASA 分发失败')
def part(r,link,start,end):
    file=raw/(r['文件名']+'.part'+str(start))
    if file.is_file() and file.stat().st_size==end-start+1:return file
    for i in range(8):
        try:
            h={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'}
            if link.startswith(source):h['Authorization']='Bearer '+token
            with client().get(link,headers=h,timeout=(12,30),allow_redirects=False,stream=True) as res:
                if res.status_code==206 and res.headers.get('Content-Range','')==f"bytes {start}-{end}/{r['字节']}":
                    data=res.content
                    if len(data)==end-start+1:
                        file.write_bytes(data)
                        return file
                if res.status_code==200 and link!=source+r['文件名']:
                    if start:
                        raise ValueError('源站未按段返回')
                    whole=raw/(r['文件名']+'.whole')
                    with whole.open('wb') as stream:
                        for chunk in res.iter_content(chunk_size=1024**2):
                            stream.write(chunk)
                    if digest(whole)==r['MD5']:whole.replace(raw/r['文件名'])
                    raise ValueError('整文件传输完成后另核验')
                if res.status_code in (401,403):link=geturl(r)
                if not i:print('响应重试',r['tile'],start,res.status_code,flush=True)
        except requests.RequestException:pass
        time.sleep(min(5,1+i))
    raise ValueError('分段未完成 '+str(start))
def save(r,pool):
    link=geturl(r)
    print('收到 NASA 下载地址',r['year'],r['tile'],urlparse(link).hostname,flush=True)
    n=int(r['字节'])
    step=4*1024**2
    name=r['文件名']
    dst=raw/name
    jobs=[pool.submit(part,r,link,i,min(i+step,n)-1) for i in range(0,n,step)]
    fs=[j.result() for j in jobs]
    file=raw/(name+'.partial')
    with file.open('wb') as w:
        for f in fs:w.write(f.read_bytes())
    if file.stat().st_size!=n or digest(file)!=r['MD5']:raise ValueError('校验失败')
    file.replace(dst)
    for f in fs:f.unlink()
    print(name,'MD5 通过',flush=True)
with ThreadPoolExecutor(9) as pool,ThreadPoolExecutor(2) as manager:
    for attempt in range(5):
        batch=[r for r in rows if not (raw/r['文件名']).exists()]
        if not batch:break
        for job in as_completed([manager.submit(save,r,pool) for r in batch]):
            try:job.result()
            except Exception as e: print('未完成',type(e).__name__,str(e) if type(e)==ValueError else '',flush=True)




if not all((raw/r['文件名']).is_file() and digest(raw/r['文件名'])==r['MD5'] for r in allrows):
    raise SystemExit('部分文件尚未通过，令牌文件未删除，可继续下载')
if tmp.is_file() and not tmp.is_symlink() and tmp.read_text(encoding='utf-8-sig').strip().removeprefix('Bearer ').strip()==token:
    tmp.unlink()
    print('所有 MD5 通过，本次临时令牌文件已删除')

