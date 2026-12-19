"""现行合稿以人工编辑的两份 Markdown 为准。历史底稿仅用于复原旧版。"""
from pathlib import Path
import csv
import re
import shutil

HERE = Path(__file__).resolve().parent
PAPER = HERE.parents[1] / '论文正文'
OLD = PAPER / '第三至六章'
SOURCE = OLD / '有效性复核/论文修订稿'
OUT = PAPER / '第一至六章'
TITLE = '省域碳排放效率的测度、分解与预测'
NEW_REFS = {
    68: 'SHEN Y, LI H. [Carbon emission efficiency in China (2010–2025): dual-scale analysis, drivers, and forecasts across the eight comprehensive economic zones](https://doi.org/10.3390/su172210007)[J]. Sustainability, 2025, 17(22): 10007.',
    69: 'SHABANPOUR H, YOUSEFI S, SAEN R F. [Forecasting efficiency of green suppliers by dynamic data envelopment analysis and artificial neural networks](https://doi.org/10.1016/j.jclepro.2016.08.147)[J]. Journal of Cleaner Production, 2017, 142: 1098-1107.',
    70: 'HUBER P J. [Robust regression: asymptotics, conjectures and Monte Carlo](https://doi.org/10.1214/aos/1176342503)[J]. The Annals of Statistics, 1973, 1(5): 799-821.',
}
CITE = re.compile(r'\[(\d{1,2}(?:-\d{1,2})?(?:,\d{1,2}(?:-\d{1,2})?)*)\](?!\()')
EXTRA = re.compile(r'<!--详稿-->\s*(.*?)\s*<!--/详稿-->', re.S)
COPY = {}


def read(path):
    return path.read_text(encoding='utf-8-sig')


def join(*parts):
    return '\n\n'.join(s.strip() for s in parts) + '\n'


def chapters(short):
    def part(num):
        text = read(HERE / f'第{num}章底稿.md')
        text = EXTRA.sub('' if short else r'\1', text)
        assert '<!--' not in text and r'\[' not in text and r'\(' not in text
        return re.sub(r'\n{3,}', '\n\n', text.strip())
    return part('一'), part('二')


def numbers(seq):
    for item in seq.split(','):
        ends = list(map(int, item.split('-')))
        assert ends[0] <= ends[-1]
        yield from range(ends[0], ends[-1]+1)


def first_appearance(s):
    return list(dict.fromkeys(n for seq in CITE.findall(s) for n in numbers(seq)))


def compress(ns):
    ns = sorted(set(ns))
    result = []
    i = 0
    while i < len(ns):
        j = i
        while j+1 < len(ns) and ns[j+1] == ns[j]+1:
            j += 1
        if j-i >= 2:
            result.append(f'{ns[i]}-{ns[j]}')
        else:
            result.extend(map(str, ns[i:j+1]))
        i = j+1
    return '[' + ','.join(result) + ']'


def collect_link(match):
    origin = (SOURCE / match[1]).resolve(strict=True)
    assert OLD in origin.parents
    dest = ('图/' if origin.suffix == '.png' else '附录/') + origin.name
    assert origin.suffix in ('.csv', '.png')
    assert COPY.setdefault(dest, origin) == origin
    return '](' + dest + ')'


def local_links(s):
    return re.sub(r'\]\(((?:\.\./)+[^)]+)\)', collect_link, s)


def read_old(short):
    name = ('课程精简稿' if short else '省域相对效率') + '_第三至六章.md'
    source = read(SOURCE / name)
    a, tail = source.split('# 参考文献\n')
    bib, app = tail.split('# 附录 A')
    assert ('# 参考文献\n'+bib).strip() == read(SOURCE/'参考文献.md').strip()
    # 精简版表 5-3 有两行只含一个竖线的空行。保留手动精简的四种方法和原文。
    if short:
        before, table = a.split('**表 5-3', 1)
        table, after = table.split('\n\n注', 1)
        table = re.sub(r'(?m)^[ \t]*\|[ \t]*\n', '', table)
        assert len(re.findall(r'(?m)^\|', table)) == 6
        a = before + '**表 5-3' + table + '\n\n注' + after
    refs = {int(i): entry for i, entry in re.findall(r'(?m)^\[(\d+)\] (.+)$', local_links(bib))}
    assert set(refs) == set(range(1, 68))
    # 使用第三版教材的 5.10 节直达页，旧网址现已跳转至整章开头。
    refs[64] = refs[64].replace('otexts.com/fpp3/tscv.html','otexts.com/fpptr/tscv.html')
    refs.update(NEW_REFS)
    return local_links(a), local_links('# 附录 A'+app), refs


def guangdong(ch1, body):
    with (OLD/'复核资料/历史测度/省年历史评分.csv').open(encoding='utf-8-sig', newline='') as f:
        data = list(csv.DictReader(f))
    assert len(data) == 270
    gd = {int(row['year']): row for row in data if row['province'] == '广东'}
    for field in ('GDP_constant', 'Carbon', '碳强度'):
        change = float(gd[2021][field]) / float(gd[2020][field]) - 1
        n = f'{change:.2%}'
        assert n in ch1 and n in body.split('**表 6-1')[1], n
    for year in (2020, 2021):
        assert float(gd[year]['得分名次']) == 4
        for col in ('得分','同期'):
            n = format(float(gd[year][col]), '.6f')
            # 绪论仅用共同前沿引出问题。两套前沿的比较保留在后文。
            assert n in body.split('**表 6-1')[1], n
            if col == '得分':
                assert n in ch1, n
    assert '两年均列第 4 位' in ch1


def check_tables(text):
    group = []
    for line in (text+'\n\n').splitlines():
        if line.startswith('|'):
            group.append(line)
        elif group:
            assert len(group) >= 3 and len({row.count('|') for row in group}) == 1, group[:3]
            assert re.match(r'^\|[\- :|]+\|$', group[1]), group[1]
            group = []


def validate(text, short):
    pre, tail = text.split('# 参考文献\n')
    bib, app = tail.split('# 附录 A')
    full = pre+'\n'+app
    assert re.findall(r'(?m)^# 第(\d)章', pre) == list('123456')
    assert first_appearance(full) == list(range(1, 71))
    assert [int(n) for n in re.findall(r'(?m)^\[(\d+)\] ', bib)] == list(range(1, 71))
    assert not re.search(r'(?m)^ *\| *$', text)
    assert '../' not in text and '<!--' not in text
    eq = re.findall(r'\\tag\{([^}]+)\}', full)
    assert full.count('$$') == len(eq)*2 and len(set(eq)) == len(eq)
    assert eq[:13] == [f'2-{i}' for i in range(1,14)]
    assert len(eq) == (54 if short else 55)
    for formula in full.split('$$')[1::2]:
        assert formula.count(r'\tag{') == 1 and formula.count('{') == formula.count('}')
    check_tables(full)
    figs = re.findall(r'(?m)^\*\*图 ([\dA-Z]+-\d+)', full)
    links = re.findall(r'!\[.*?\]\(图/([0-9A-Z-]+)\.png\)', full)
    assert figs == links and len(set(figs)) == 20
    tables = re.findall(r'(?m)^\*\*表 ([\dA-Z]+-\d+)', full)
    assert len(tables) == len(set(tables)) == (41 if short else 42)
    print(f'{len(eq)} 式，{len(figs)} 图，{len(tables)} 表，70 条参考文献')


def build(short):
    one, two = chapters(short)
    remain, app, refs = read_old(short)
    guangdong(one, remain)
    order = first_appearance(join(one, two, remain, app))
    assert set(order) == set(refs), (set(refs)-set(order), set(order)-set(refs))
    mapping = {n: i for i, n in enumerate(order, 1)}

    def update(s):
        def replace(m):
            old_numbers = list(numbers(m[1]))
            new_text = compress(mapping[v] for v in old_numbers)
            assert {order[v-1] for v in numbers(new_text[1:-1])} == set(old_numbers)
            return new_text
        return CITE.sub(replace, s)

    new_refs = join('# 参考文献', *(f'[{mapping[n]}] {refs[n]}' for n in order))
    one, two, remain, app = map(update, [one, two, remain, app])
    text = join('# '+TITLE, one, two, remain, new_refs, app)
    fname = ('课程精简稿' if short else '省域碳排放效率') + '_第一至六章.md'
    print(fname, '前两章汉字数', [len(re.findall(r'[\u4e00-\u9fff]', s)) for s in [one,two]])
    validate(text, short)
    files = {fname: text, '参考文献.md': new_refs}
    if not short:
        files['第1章_绪论.md'] = join(one)
        files['第2章_效率测度、变化分解与预测方法.md'] = join(two)
    return files


def historical():
    global OUT
    # 旧程序会把早期燃烧稿及其图表复制到正式目录。保留复原能力，隔离输出。
    from tempfile import mkdtemp
    import subprocess
    OUT = Path(mkdtemp(prefix='sbm_legacy_'))
    print('旧版合稿仅输出到', OUT)
    (OUT/'图').mkdir(exist_ok=True)
    for n in ('1-1', '2-1'):
        previous = subprocess.check_output(
            ['git','show',f'e9d1dfa:论文正文/第一至六章/图/{n}.png'],cwd=HERE.parents[1])
        (OUT/'图'/(n+'.png')).write_bytes(previous)
    full = build(False)
    brief = build(True)
    assert full['参考文献.md'] == brief['参考文献.md'], '两版引用次序不同'
    OUT.mkdir(parents=True, exist_ok=True)
    for dest, origin in COPY.items():
        target = OUT/dest
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_bytes() != origin.read_bytes():
            shutil.copyfile(origin, target)
        assert target.read_bytes() == origin.read_bytes()
    all_files = {**full, **brief}
    for fname, text in all_files.items():
        for uri in re.findall(r'\]\(((?:附录|图)/[^)]+)\)', text):
            assert (OUT/uri).is_file() and (OUT/uri).stat().st_size > 0, uri
        (OUT/fname).write_bytes(text.encode('utf-8'))
        assert read(OUT/fname) == text
    print('核对广东两期原始结果与表 6-1，核对两版引用编号及本地图和来源索引，已通过。')


def main():
    import subprocess
    import sys
    if sys.argv[1:] == ['--复原旧稿']:
        historical()
    else:
        checker = HERE.parent / '主方案与定稿' / '核验稿件.py'
        subprocess.run([sys.executable, '-X', 'utf8', '-B', str(checker), *sys.argv[1:]], check=True)


if __name__ == '__main__':
    main()
