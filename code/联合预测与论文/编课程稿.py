"""同源组稿。精简稿只缩写论述，公式、图、表和附录均引用同一份定稿。"""
from 公共 import HOME,PAPER
from 编附录 import STEM
from urllib.parse import unquote
import re
SHORT='课程精简稿_第三至六章.md'
def release():
    base=(PAPER/(STEM+'.md')).read_text('utf-8-sig')
    tail=base[base.index('# 参考文献\n'):]
    doc=base[:-len(tail)].strip()
    src=(HOME/'课程稿底本.txt').read_text('utf-8-sig').strip()
    found={}
    parts=re.split(r'\n\s*\n',doc)
    for i,b in enumerate(parts):
        if b.startswith('$$'):
            key='式 '+re.search(r'\\tag\{([\d-]+)\}',b)[1]
            fragment=b
        elif b.startswith(('**表 ','**图 ')):
            key=b[2:].split('　')[0]
            lo=i-1 if key.startswith('图')else i
            chunk=parts[lo:lo+3]
            assert chunk[-1].startswith('注　'),(key,chunk[-1][:15])
            fragment='\n\n'.join(chunk)
        else:continue
        assert key not in found,key
        found[key]=fragment
    names=re.findall(r'^@@(.+)$',src,re.M)
    assert set(found)-set(names)=={'表 3-7','表 4-7'}
    assert len(names)==len(set(names))
    main=re.sub(r'^@@(.+)$',lambda x:found[x[1]],src,flags=re.M)
    assert '@@' not in main and main.count('$$')==68
    assert not any(t in main for t in ['\\[','\\(','；','：'])
    for kind,totals in [('表',[6,6,8,1]),('图',[5,4,4,0]),('式',[13,9,12,0])]:
        assert [p for p in names if p.startswith(kind)]==[f'{kind} {n}-{z+1}' for n,tot in enumerate(totals,3) for z in range(tot)],kind
    for tag in re.findall(r'(?<!年版)(?<!》)[表图] [3-6]-\d+',main+'\n'+tail):
        assert tag in names,tag
    for tag in re.findall(r'式（(\d+-\d+)）',main+'\n'+tail):
        assert '式 '+tag in names,tag
    ids=[]
    for m in re.findall(r'\[([0-9,\-]+)\]',main):
        for t in m.split(','):
            q=list(map(int,t.split('-')))
            ids+=list(range(q[0],q[-1]+1))
    assert sorted(set(ids))==list(range(1,43)),ids
    assert list(dict.fromkeys(ids))==list(range(1,43)),list(dict.fromkeys(ids))
    for u in re.findall(r'\]\(([^)]+)\)',main+'\n'+tail):
        if not u.startswith(('https://','http://')):assert (PAPER/unquote(u)).is_file(),u
    def length(s):
        return len(re.findall(r'[\u3400-\u9fff]','\n'.join(l for l in s.splitlines() if not l.startswith(('|','!','#','**','注　')))))
    output=main+'\n\n'+tail
    (PAPER/SHORT).write_text(output,'utf-8')
    print('仅计论述汉字，详稿和课程稿分别为',length(doc),length(main),'。课程稿含正文表 21 张、图 13 幅、公式 34 组，附录与引文相同。')
if __name__=='__main__':release()
