"""在原始项目根目录确认为第三章完成生成后，执行本文件。生成压缩包并在隔离目录进行离线复算。"""
from pathlib import Path
import re,sys,os,tempfile,hashlib,subprocess,zipfile
import pandas as pd,numpy as np
from PIL import Image
import pymupdf
root=Path(__file__).resolve().parents[2]
th=root/'论文正文/第三章'
docs=[*th.glob('*.md'),*(th/'复核资料').glob('*.md')]
assert len(docs)==2
def validate_md(path):
    s=path.read_text(encoding='utf-8-sig')
    assert '\ufffd' not in s
    rels=re.findall(r'\]\(([^)\n]+)\)',s)
    for rel in rels:
        if rel.startswith('https://'):continue
        assert (path.parent/rel).resolve().is_relative_to(path.parent.parent.resolve())
        assert (path.parent/rel).is_file(),rel
    print(path.name,'内部链接',sum(not u.startswith('https://') for u in rels),'外部链接',sum(u.startswith('https://') for u in rels))
    if not path.name.startswith('第3章'):return
    body,bib=s.split('## 本章参考文献')
    refs=re.findall(r'^\[(\d+)\] ',bib,flags=re.M)
    assert refs==[str(i) for i in range(1,25)]
    calls={}
    for group in re.findall(r'\[([\d,\-]+)\]',body):
        for part in group.split(','):
            pair=part.split('-')
            for n in range(int(pair[0]),int(pair[-1])+1):calls[n]=1
    assert list(calls)==list(range(1,25)),list(calls)
    assert len(re.findall(r'^### 3\.',body,re.M))==25
    assert len(re.findall(r'^## 3\.',body,re.M))==8
    for tag,n in [('图',5),('表',7)]:
        assert re.findall(r'^\*\*'+tag+r' 3-(\d+)',body,re.M)==[str(i) for i in range(1,n+1)]
        for i in range(1,n+1):
            c=f'{tag} 3-{i}'
            assert c in body.split('**'+c)[0],c
    assert all(q not in s for q in ['\\[','\\(','TODO','此处插入','填写','【待','TBD','C:/Users'])
    print('参考文献',len(refs),'公式',body.count('\\tag{'),'纯中文字符',len(re.findall(r'[\u4e00-\u9fff]',body)))
def img_check(dirpath):
    for i in range(1,6):
        with Image.open(dirpath/'图'/f'3-{i}.png') as im:
            assert im.width==4500 and abs(im.info['dpi'][0]-600)<.1
            im.verify()
        with pymupdf.open(dirpath/'图'/f'3-{i}.pdf') as doc:
            assert len(doc)==1
            page=doc[0]
            fonts=[n[3].split('+')[-1] for n in page.get_fonts()]
            assert set(fonts)=={'SimSun','TimesNewRomanPSMT'}
            for b in page.get_text('blocks'):
                assert min(b[0],b[1])>-.6 and b[2]<page.rect.width+.6 and b[3]<page.rect.height+.6
    print('插图分辨率、字体及页面边界通过')
for f in docs: validate_md(f)
img_check(th)
assert len(list(th.rglob('*.csv')))==38
for f in th.rglob('*.csv'):
    contents=f.read_text(encoding='utf-8-sig')
    assert all(k not in contents for k in ['C:\\Users\\','C:/Users/','Bearer ','sessionid=', '1Password','access_token='])
def digest(z):return hashlib.sha256(z.read_bytes()).hexdigest()
outfile=th.parent/'第三章_正文图表与复核资料.zip'
def files():
    return sorted(p for p in th.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.txt','.png','.pdf','.csv'] and '预览' not in p.parts)
with zipfile.ZipFile(outfile,mode='w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
    for f in files():z.write(f,'第三章/'+f.relative_to(th).as_posix())
print('包内文件',len(files()),'字节',outfile.stat().st_size,flush=True)
if '--只打包' in sys.argv:quit()
dst=Path(tempfile.mkdtemp(prefix='stats27_chapter3_'))
with zipfile.ZipFile(outfile) as z:
    assert z.testzip() is None
    for n in z.namelist():assert '..' not in Path(n).parts and n.startswith('第三章/')
    z.extractall(dst)
new=dst/'第三章'
for f in files():assert digest(f)==digest(new/f.relative_to(th))
for f in docs:validate_md(new/f.relative_to(th))
lib=new/'复核资料'
def run(file,*args):
    cmd=[sys.executable,'-B','-X','utf8',file+'.py',*args]
    r=subprocess.run(cmd,cwd=lib,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',timeout=280)
    if r.returncode:
        print(r.stdout[-1520:])
        raise RuntimeError((file,r.returncode))
    print(file,'通过',flush=True)
run('复核指标与案例')
run('重算本章对照','--输出目录','独立重算')
run('复核指标与案例','--对照目录','独立重算')
run('绘制本章插图')
for p in sorted((lib/'对照结果').glob('*.csv')):
    a=pd.read_csv(p);b=pd.read_csv(lib/'独立重算'/p.name)
    pd.testing.assert_frame_equal(a,b,rtol=1e-10,atol=1e-10)
    print(p.name,len(b),'复算一致')
for p in sorted((th/'图').glob('*.png')):
    imgname=new/'图'/p.name
    assert digest(p)==digest(imgname),p
img_check(new)
print('重绘与交付 PNG 逐字节一致')
print('验证完成',outfile)
print(dst)

