"""核验两份合稿与表图。--同步 只写分章、参考文献和核对清单，从不从旧底稿重拼合稿。"""
from 基准 import *
from 表格核对 import tables,proof
from PIL import Image
from collections import Counter
import argparse,re,subprocess,xml.etree.ElementTree as ET

FILES={'精简稿':'课程精简稿_第一至六章.md','完整稿':'省域碳排放效率_第一至六章.md'}
OLD_REV='e9d1dfa'
FIG_INPUTS={
    '1-1':'研究设计与年份分工','2-1':'单参照解析式与线性规划复核',
    '3-1':'资本估计占比','3-2':'正式面板逐格来源','3-3':'清单年度核验汇总、分品种年度清单核对',
    '3-4':'预处理测度逐项','3-5':'预处理预测汇总','4-1':'年度分布、省年历史评分',
    '4-2':'变化精确分解','4-3':'全部相邻年度','4-4':'上海边界曲线、上海边界解',
    '4-5':'成对反转路径','4-6':'内部和外部效度逐年','4-7':'浙江广东排放边界、三种前沿两类指标升降',
    '5-1':'滚动信息隔离检验','5-2':'产出误差分年','5-3':'滚动预测分年','5-4':'评分规则与预测表现',
    'F-1':'六种单点扰动汇总','F-2':'各省九年评分与名次'}
TAB_INPUTS={
    '1-1':'研究设计','2-1':'普通阶段目标及约束','3-1':'正式面板、正式测度、滚动预测逐省年',
    '3-2':'正式测度','3-3':'17类燃料逐项核验','3-4':'滚动上年特征','3-5':'预处理测度汇总',
    '3-6':'预处理测度汇总','3-7':'预处理预测汇总','4-1':'正式测度','4-2':'逐省移出汇总',
    '4-3':'变化贡献汇总','4-4':'正式测度逐省差分','4-5':'各前沿对照','4-6':'边界同向压力',
    '4-7':'主对照逐省年，逐年重排两两比较','4-8':'内部和外部效度','5-1':'基础量预测逐省年',
    '5-2':'基础量预测误差','5-3':'评分规则与预测表现','5-4':'替回真值诊断','5-5':'产出误差分解',
    '5-6':'评分规则与预测表现','5-7':'评分规则与预测表现','5-8':'稳健性得分误差',
    '5-9':'评分规则与预测表现','6-1':'正式测度，广东两期','A-1':'17类燃料逐项核验',
    'A-2':'历年十月对中国次年实际GDP预测','B-1':'正式测度各省九年均值','C-1':'三项同升清单',
    'C-2':'三项同升清单逐级加条件','D-1':'滚动预测逐省年','D-2':'得分误差配对',
    'E-1':'来源索引、资本估计占比、燃料实物量回查','E-2':'能源与排放来源索引','E-3':'预测边界标记',
    'F-1':'投入边界与参照敏感性','F-2':'方向和弱可处置对照','F-3':'内部和外部效度',
    'F-4':'内部和外部效度','F-5':'三种前沿两类指标升降','F-6':'同一反转的口径稳定性'}
def section_counts(doc):
    """按标题独占内容统计。正文排除表、图、图表注、标题和展示公式。"""
    index={}
    math=False
    head=None
    for l in doc.split('# 参考文献')[0].splitlines():
        if l.startswith('#'):
            if l.startswith('# 省域碳排放效率的测度'):continue
            head=l.lstrip('# ').split('　')[0]
            assert head not in index,head
            index[head]=[l.lstrip('# '),0,0,0,[]]
        if not head:continue
        v=index[head];v[4].append(l)
        if l=='$$':math=not math;continue
        if math or not l or l.startswith(('#','|','!','注　','**表 ','**图 ')):continue
        v[1]+=len(re.findall('[。！？]',l));v[2]+=1
        v[3]+=len(re.findall(r'[\u4e00-\u9fff]',l))
    assert not math
    return index

def audit_sections(name,p,doc):
    block=section_counts(doc)
    try:
        old=subprocess.check_output(['git','show',OLD_REV+':'+p.relative_to(ROOT).as_posix()],cwd=ROOT,stderr=subprocess.DEVNULL).decode('utf-8-sig')
    except (OSError,subprocess.CalledProcessError):
        print('当前环境缺少原提交，跳过句数对比，保留已有记录。')
        return []
    ob=section_counts(old)
    assert list(ob)==list(block), '六章分节或顺序已改变，请核查'
    data=[]
    for n,(h,s,p0,c,ls) in block.items():
        oh,os0,op,oc,ols=ob[n]
        data.append([name,n,h,oh,os0,s,s-os0,op,p0,oc,c,'有调整' if ls!=ols else '原文沿用'])
    diff=[v[1] for v in data if v[6]]
    print(name,'正文标题',len(block),'句数',sum(v[4] for v in data),'→',sum(v[5] for v in data),'句数不同',diff)
    return data

def citation_order(text):
    seen=[]
    for seq in re.findall(r'\[(\d{1,2}(?:-\d{1,2})?(?:,\d{1,2}(?:-\d{1,2})?)*)\](?!\()',text):
        for piece in seq.split(','):
            ns=list(map(int,piece.split('-')))
            for n in range(ns[0],ns[-1]+1):
                if n not in seen:seen.append(n)
    return seen

def numbering(ns):
    c=Counter(n.split('-')[0] for n in ns)
    assert list(ns)==[f'{k}-{i+1}' for k,m in c.items() for i in range(m)],ns

def figures():
    for n in FIG_INPUTS:
        path=PAPER/'图'/(n+'.png')
        svg=path.with_suffix('.svg')
        with Image.open(path) as pic:
            assert pic.format=='PNG' and min(pic.size)>=950,(n,pic.size)
            assert min(pic.info['dpi'])>=419.9
            pic.verify()
        data=svg.read_text('utf8')
        ET.fromstring(data)
        assert 'SimSun' in data and 'TimesNewRoman' in data,n
        labels='\n'.join(re.findall(r'<!-- (.*?) -->',data))
        assert ('2023' in labels)==(n=='3-3'),n

def audit(name,s,asset_rows):
    brief=name=='精简稿'
    assert s.startswith('# 省域碳排放效率的测度、分解与预测\n')
    body,bib_rest=s.split('# 参考文献\n')
    bib,tail=bib_rest.split('# 附录 A')
    assert re.findall(r'(?m)^# 第(\d)章',body)==list('123456')
    assert '2023' not in body.split('# 第3章')[0]+body.split('# 第4章')[1]+tail
    assert not re.search(r'方案\s*[ABC](?![a-z])|[ABC]\s*方案|2023 年留出|2023 年外推',body+tail)
    assert not re.search(r'(?m)^(?:<<<<<<<|>>>>>>>|=======| *\| *$)',s)
    assert not any(x in s for x in [r'\[',r'\(',r'\]',r'\)'])
    assert citation_order(body+tail)==list(range(1,81))
    assert list(map(int,re.findall(r'(?m)^\[(\d+)\] ',bib)))==list(range(1,81))
    for uri in re.findall(r'\]\(([^)]+)\)',s):
        if not uri.startswith(('http://','https://')):
            dest=(PAPER/uri.split('#')[0]).resolve()
            assert dest.is_relative_to(PAPER) and dest.is_file() and dest.stat().st_size,uri
    eq=re.findall(r'\\tag\{(.*?)\}',s)
    numbering(eq)
    assert len(eq)==(54 if brief else 55) and s.count('$$')==2*len(eq)
    assert not set(re.findall(r'（([1-6A-F]-\d+)）',body+tail))-set(eq)
    for math in s.split('$$')[1::2]:
        assert math.count(r'\tag{')==1 and math.count('{')==math.count('}'),math
    figs=re.findall(r'(?m)^\*\*图 ([A-F\d]-\d+)　(.*?)\*\*$',s)
    ids=[v[0] for v in figs]
    assert ids==list(FIG_INPUTS)==re.findall(r'!\[.*?\]\(图/([0-9A-Z-]+)\.png\)',s)
    assert set(re.findall(r'图 ([1-6A-F]-\d+)',s))==set(ids)
    for n,title in figs:asset_rows.append([name,'图 '+n,title,'图/'+n+'.png','图/'+n+'.svg',FIG_INPUTS[n],''])
    tab=tables(s)
    numbering(tab)
    assert set(tab)==set(TAB_INPUTS)-({'3-7'} if brief else set())
    assert len(tab)==len(re.findall(r'(?m)^\*\*表 ',s))
    # 第三章引用的年鉴外表可能与论文表号相同，表号排查时仅豁免明确的出版物表号。
    extra=set(re.findall(r'表 ([1-6A-F]-\d+)',body+tail))-set(tab)
    assert not extra-{'2-5','2-6','4-11','1-15','2-10','5-16'},extra
    sens=get('口径与缺表稳健性').query("方案=='C'").set_index('试验')
    for variant in ['剔除湘新','只换38个过程争议值']:
        u=sens.loc[variant]
        fmt=f'{u.等比至清单:.0f} / {u.同年省对:,.0f}（{u.等比至清单/u.同年省对:.2%}）'
        assert fmt in tail.split('**表 E-2')[1].split('## E.2')[0],fmt
    verified=proof(tab)
    for n,(title,fields,rows) in tab.items():
        asset_rows.append([name,'表 '+n,title,'','',TAB_INPUTS[n],verified.get(n,'文字或设计')])
    print(name,len(eq),'式',len(figs),'图',len(tab),'表，80 篇参考文献，',sum(verified.values()),'处表格数字核对一致。')
    return tab

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--同步',action='store_true')
    args=parser.parse_args()
    if not __debug__:raise RuntimeError('必须启用断言')
    figures()
    rows=[];assets=[];tabs=[]
    docs=[]
    for name,fname in FILES.items():
        p=PAPER/fname
        s=p.read_text('utf-8-sig')
        docs.append(s)
        rows.extend(audit_sections(name,p,s))
        tabs.append(audit(name,s,assets))
    short,full=docs
    assert short.split('# 参考文献')[1]==full.split('# 参考文献')[1]
    assert re.findall(r'(?m)^\*\*图 .+',short)==re.findall(r'(?m)^\*\*图 .+',full)
    for n,tab in tabs[0].items():
        if n=='5-3':
            assert tab[:2]==tabs[1][n][:2] and all(r in tabs[1][n][2] for r in tab[2])
        else:assert tab==tabs[1][n],n
    for fname,start,end in [('第1章_绪论.md','# 第1章','# 第2章'),('第2章_效率测度、变化分解与预测方法.md','# 第2章','# 第3章'),('参考文献.md','# 参考文献','# 附录 A')]:
        text=full[full.index(start):full.index(end)].strip()+'\n'
        f=PAPER/fname
        if args.同步:f.write_text(text,'utf-8',newline='\n')
        assert f.read_text('utf-8-sig')==text,(fname,'请先核查分章版修改，再运行 --同步')
    if args.同步:
        if rows:
            put(pd.DataFrame(rows,columns='版本 章节点 标题 原标题 原句数 现在句数 句差 原段数 现在段数 原汉字 现在汉字 该节直接内容'.split()),'逐节核对',OUT)
        put(pd.DataFrame(assets,columns='版本 编号 标题 位图 矢量图 依据或复算表 核过的数值数'.split()),'图表核对索引',OUT)
    print('核验完成。两稿共享表格、图题、参考文献及附录一致，分章版与完整稿一致。')

if __name__=='__main__':main()
