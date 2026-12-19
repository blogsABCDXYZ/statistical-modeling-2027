"""地方统计部门已公开目录和单表，校验文件头与 SHA256。不读取浏览器登录状态。"""
from 核读 import SRC,ROOT,hashlib
import requests,bs4,concurrent.futures as futures,json,sys,re,os,subprocess
from pathlib import Path
from urllib.parse import urljoin
D=SRC/'地方来源'
D.mkdir(parents=True,exist_ok=True)
def dec(b):
    for coding in ['utf-8-sig','gb18030']:
        try:return b.decode(coding)
        except UnicodeError:pass
    return b.decode('utf-8','replace')
def meta(name):
    return json.loads((D/(name+'.json')).read_text('utf-8-sig'))
def get(n,u):
    p=D/n
    if p.exists():
        m=meta(n)
        assert m['url']==u and m['sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
        return p
    try:
        try:
            r=requests.get(u,timeout=(7,30));r.raise_for_status()
            b=r.content;final=r.url
        except requests.ConnectionError as e:
            if os.name!='nt' or not any(s in str(e) for s in ['BAD_ECPOINT','RemoteDisconnected','LEGACY_RENEGOTIATION','SSL_ERROR_SYSCALL','SSLEOFError']):raise
            # 部分地方站点无法与本机 Python 的 TLS 实现协商，重试 Windows 原生、验证证书的 TLS。
            proc=subprocess.run(['curl.exe','--silent','--show-error','--fail','--location','--max-time','35',
                           '--write-out','\n%{url_effective}',u],capture_output=True)
            if proc.returncode:raise RuntimeError(proc.stderr.decode('utf-8','replace')[:100])
            b,_,end=proc.stdout.rpartition(b'\n');final=end.decode('utf8')
        if p.suffix in ['.pdf','.xlsx','.xls','.zip','.jpg','.png','.rar']:
            assert b.startswith((b'PK',b'\xd0\xcf',b'%PDF',b'\xff\xd8',b'\x89PNG',b'Rar!')),f'未取得表格，响应长度 {len(b)}'
        else:
            txt=bs4.BeautifulSoup(dec(b),'html.parser').get_text(' ',strip=True)
            if len(txt)<8 or re.search('安全验证|访问频繁|访问验证|验证您是真人|网页防火墙|访问过于频繁|人机验证|访问被拦截',txt[:320]):raise ValueError('需核对入口 '+txt[:18])
        p.write_bytes(b);(D/(n+'.json')).write_text(json.dumps(dict(url=u,final=final,sha256=hashlib.sha256(b).hexdigest()),ensure_ascii=False),encoding='utf8')
        print(n,len(b),str(txt[:40]) if p.suffix in ['.htm','.html'] else '',flush=True)
        return p
    except Exception as e: print(n,type(e).__name__,str(e)[:81],flush=True)
def batch(d):
    with futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda item:get(*item),d.items()))
def html(n):return bs4.BeautifulSoup(dec((D/n).read_bytes()),'html.parser')
def txt(n):return html(n).get_text(' ',strip=True)
def links(n,regex='年鉴|能源|202[45]'):
    return [(x.get_text(strip=True)[:80],urljoin(meta(n)['final'],x.get('href'))) for x in html(n).select('a[href]') if re.search(regex,x.get_text(strip=True))]
if __name__=='__main__':
    if not sys.argv[1:]:
        batch(dict((r['文件名'],r['网址']) for r in __import__('csv').DictReader((SRC/'地方公开网址.csv').read_text('utf8').splitlines())))
    else:
        for n in sys.argv[1:]:
            print(n,links(n)[:8])
