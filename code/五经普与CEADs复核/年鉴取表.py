"""地方统计年鉴公开原表取证。保留 URL、原始内容与 SHA256，已缓存在项目内的文件无需重复下载。"""
from pathlib import Path
import hashlib,concurrent.futures,json,requests,bs4,sys,re
from urllib.parse import urljoin
R=Path(__file__).resolve().parents[2];D=R/'五经普与CEADs复核';SRC=D/'来源';F=SRC/'地方年鉴';F.mkdir(exist_ok=True)
M=R/'数据审计/地方资本/原表'
def dec(b):
    for enc in ['utf-8-sig','gb18030']:
        try:return b.decode(enc)
        except UnicodeDecodeError:pass
    return b.decode('utf-8','replace')
def file(k):return F/k
def meta(k):return json.loads(file(k+'.json').read_text('utf-8'))
def store(k,url,b,final):
    if not b or (k.endswith('.jpg') and not b.startswith((b'\xff\xd8',b'\x89PNG'))) or (k.endswith('.pdf') and b'%PDF' not in b[:16]) or (k.endswith(('.xls','.xlsx','.zip')) and b[:2] not in [b'PK',b'\xd0\xcf']): raise ValueError('非预期表体 '+dec(b[:50]))
    file(k).write_bytes(b)
    file(k+'.json').write_text(json.dumps(dict(url=url,final=final,sha256=hashlib.sha256(b).hexdigest()),ensure_ascii=False),encoding='utf-8')
def go(t):
    k,link=t
    if isinstance(link,tuple):url,p=link
    else:url,p=link,None
    try:
        if file(k).exists():
            assert meta(k)['url']==url and meta(k)['sha256']==hashlib.sha256(file(k).read_bytes()).hexdigest()
            return
        if p:store(k,url,p.read_bytes(),url)
        else:
            r=requests.get(url,timeout=(6,35));r.raise_for_status()
            store(k,url,r.content,r.url)
        print(k,file(k).stat().st_size,flush=True)
    except Exception as e:print(k,'未取到',str(e)[:95],flush=True)
def batch(d):
    with concurrent.futures.ThreadPoolExecutor(5) as p:list(p.map(go,d.items()))
def html(k):return bs4.BeautifulSoup(dec(file(k).read_bytes()),'html.parser')
def links(k,pat='生产总值|增加值指数|国民经济核算'):
    return [(a.get_text(strip=True),urljoin(meta(k)['final'],a['href'])) for a in html(k).select('a[href]') if re.search(pat,a.get_text(strip=True))]
def local(k):
    s=M/k
    j=json.loads((M/(k+'.json')).read_text('utf8'))
    assert hashlib.sha256(s.read_bytes()).hexdigest()==j['sha']
    return j["url"],s
if __name__=='__main__':
    batch({'天津.htm':local('津25.htm'),'河北.htm':local('冀25.htm'),'福建.htm':local('闽25.htm'),
       '北京.htm':('https://nj.tjj.beijing.gov.cn/nj/main/2025-tjnj/zk/left.htm',R/'数据审计/北京核查/年鉴/2025.htm'),
       '重庆.pdf':local('渝25.pdf'),'海南.pdf':local('琼25.pdf'),
       '山西入口.htm':'https://tjj.shanxi.gov.cn/tjsj/tjnj/nj2025/zk/indexch.htm',
       '吉林入口.htm':'https://tjj.jl.gov.cn/tjsj/tjnj/2025/',
       '河南入口.htm':'https://oss.henan.gov.cn/sbgt-wztipt/attachment/hntjj/hntj/lib/tjnj/2025/zk/indexch.htm',
       '湖南入口.htm':'https://tjj.hunan.gov.cn/hntj/tjfx/hntjnj/hntjnjwlb/202601/t20260119_33896874.html',
       '陕西入口.htm':'https://tjj.shaanxi.gov.cn/tjsj/ndsj/tjnj/sxtjnj/index.html?2025',
       '广东入口.htm':'https://stats.gd.gov.cn/gdtjnj/content/post_4810393.html',
       '上海入口.htm':'https://tjj.sh.gov.cn/tjnj/tjnj2025.htm'})
    d={}
    for nm,ids in {'天津':[0,2,3],'北京':[0,1,2],'河北':[0,2],'福建':[0,2]}.items():
        T=links(nm+'.htm','生产总值')
        for i in ids:d[nm+T[i][0].split()[0]+'.jpg']=T[i][1]
    batch(d)
