"""本机对已获授权的年鉴工作簿只读核查。原件仍留在下载位置，按表 ID 索引本机副本。"""
from pathlib import Path
import hashlib, os, re, shutil, subprocess, sys
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'数据审计/能源原表重核'
CN=SRC/'知网原表'
TEMP=SRC/'临时核读'
POI=Path(os.getenv('ENERGY_POI',str(Path(os.getenv('TEMP','.'))/'energy_recheck_1219/java')))
def readxls(paths):
    if not (POI/'BookRows.class').exists():
        subprocess.run(['javac','-encoding','UTF-8','-d',str(POI),'-cp',str(POI/'*'),str(Path(__file__).with_name('BookRows.java'))],check=True)
    cmd=['java','-cp',str(POI/'*')+os.pathsep+str(POI),'BookRows']
    t=subprocess.run(cmd+list(map(str,paths)),capture_output=True,encoding='utf-8',check=True)
    return {v.partition('\n')[0]:v.partition('\n')[2] for v in t.stdout.split('>>>')[1:]}
def incoming():
    CN.mkdir(exist_ok=True)
    TEMP.mkdir(exist_ok=True)
    # Only approved year's data-table imports are passed as explicit file IDs or names.
    targets = sys.argv[1:]
    inp=sorted((Path.home()/'Downloads').glob('*_N*.xls'))
    if targets and targets[0]=='list':
        for f in inp:
            if re.fullmatch(r'2026_12_(?:19|20)_.*_N\d{12,}(?: \(\d+\))?\.xls',f.name):
                if not (CN/(f.stem.split('_')[-1].split(' ')[0]+'.xls')).is_file(): print(f.name,f.stat().st_size)
        return
    for key in targets:
        if not re.fullmatch('N[0-9]+',key): raise ValueError(key)
        f=next(x for x in inp if x.stem.endswith('_'+key))
        dest=CN/(key+'.xls')
        if not dest.is_file():shutil.copyfile(f,dest)
        assert dest.read_bytes()==f.read_bytes()
    paths=[f for f in CN.glob('*.xls') if not (TEMP/(f.stem+'.tsv')).exists()]
    if not paths:return
    for fn,s in readxls(paths).items():
        assert 'ERROR ' not in s, (fn,s[:150])
        (TEMP/(Path(fn).stem+'.tsv')).write_text(s,encoding='utf8')
        print(Path(fn).stem,' '.join(s.splitlines()[:2])[:65])
        for line in s.splitlines():
            if re.search(r'能源消费总量|二、消费量|总消费量|注[:：]|(?:19|20)[0-9]{2}\s+20[0-9]{2}',line.replace(' ','')):
                print(line[:155])
if __name__=='__main__':incoming()
