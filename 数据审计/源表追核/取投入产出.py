from pathlib import Path
import requests,hashlib,json,sys
p=Path(__file__).resolve().parent/'投入产出'
p.mkdir(exist_ok=True)
for key in (sys.argv[1:] or ['29927291']):
    assert key.isdigit()
    dst=p/f'{key}.json'
    if not dst.exists():
        r=requests.get('https://api.figshare.com/v2/articles/'+key,timeout=30);r.raise_for_status();dst.write_bytes(r.content)
    j=json.loads(dst.read_bytes())
    print(j['title'],j['doi'],j['license'],flush=True)
    for t in j['files']:
        print(t['name'],t['size'],t['computed_md5'],flush=True)
        if t['size']>250000000:continue
        f=p/Path(t['name']).name
        if not f.exists():
            assert t['download_url'].startswith('https://ndownloader.figshare.com/files/')
            r=requests.get(t['download_url'],timeout=80);r.raise_for_status()
            assert hashlib.md5(r.content).hexdigest()==t['computed_md5']
            f.write_bytes(r.content)
        assert hashlib.md5(f.read_bytes()).hexdigest()==t['computed_md5']
        print('MD5 OK',flush=True)
