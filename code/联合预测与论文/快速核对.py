"""独立核对纸面结论。仅使用 Python 标准库，从逐行计分重新排位、判别方向和汇总。"""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import mean
from hashlib import sha256
import csv,math,sys,re
from zipfile import ZipFile
from urllib.parse import unquote
ROOT=Path(__file__).resolve().parents[2]
PAPER=ROOT/'论文正文/第三至六章'
E=PAPER/'复核资料'
def tab(f):
    with f.open('r',encoding='utf-8-sig',newline='')as v:return list(csv.DictReader(v))
def valid(ok,msg):
    if not ok:raise ValueError(msg)
def close(a,b):
    valid(math.isclose(float(a),float(b),rel_tol=2e-12,abs_tol=1e-11),f'复核不一致 {a} 与 {b}')
def key(r):return r['province'],int(r['year'])
def rank(arr):
    # 本研究逐年、逐方法各有 30 个互不相同的分数。
    valid(len(set(arr))==len(arr)==30,'年度数据不全或出现并列分数，须另行核对排名规则')
    return {s:i+1 for i,s in enumerate(sorted(arr,reverse=True))}
def history():
    samples=tab(E/'历史测度/省年历史评分.csv')
    h={key(r):r for r in samples}
    valid(len(h)==len(samples)==270,'省年键异常')
    for year in range(2014,2023):
        sub=[r for (p,y),r in h.items() if year==y]
        ranks=rank([float(r['得分'])for r in sub])
        for r in sub:
            close(r['得分名次'],ranks[float(r['得分'])])
            close(r['分式复核'],r['得分'])
            close(r['碳强度'],100*float(r['Carbon'])/float(r['GDP_constant']))
            close(r['普通CRS'],float(r['规模效率'])*float(r['普通VRS']))
    c=Counter()
    for (p,y),r in h.items():
        if y==2014:continue
        prev=h[p,y-1]
        def inc(n):return float(r[n])>float(prev[n])
        if not inc('得分'):continue
        c['效率升']+=1
        if not inc('Carbon'):continue
        c['同时增排']+=1
        if not inc('碳强度'):continue
        c['三项同升']+=1
        if not all(inc(x) for x in ('CRS','序贯','方向分','序贯方向')):continue
        c['五法同升']+=1
        if not inc('同期'):continue
        c['六法同升']+=1
        if all(float(r[n])>1.01*float(prev[n])for n in ['Carbon','碳强度']) and float(r['得分'])-float(prev['得分'])>.01:
            c['六法再加幅度']+=1
    valid([c[x]for x in ['效率升','同时增排','三项同升','五法同升','六法同升','六法再加幅度']]==[133,76,17,9,6,0],str(c))
    decomp=tab(E/'历史测度/变化精确分解.csv')
    valid(len(decomp)==len({key(r)for r in decomp})==240,'变化分解不完整')
    for r in decomp:
        p,y=key(r)
        close(sum(float(r[k])for k in ('人口','资本','实际GDP','燃烧量','碳能比','参照净贡献')),
              float(h[p,y]['得分'])-float(h[p,y-1]['得分']))
    print('历史评分 270 行，分差还原 240 对。效率上升 133 次，伴随总量增加 76 次，三项同升 17 次，六法保留 6 次。')
def sign(x):return int(x>1e-9)-int(x< -1e-9)
def scores(where,years):
    d=E/where
    summ={s['方法']:s for s in tab(d/'效率总表.csv') if s['方法']!='全升'}
    sealed=tab(d/'封存得分.csv')
    estimated={(*key(r),r['方法']):r for r in sealed}
    details=tab(d/'效率逐项.csv')
    valid(len(summ)==19 and len({(*key(r),r['方法'])for r in details})==len(details)==len(estimated)==len(sealed)==30*len(years)*19,'预测数量错误')
    truth={}
    groups=defaultdict(list)
    for r in details:
        ident=key(r)
        truth.setdefault(ident,float(r['核算得分']))
        close(truth[ident],r['核算得分'])
        v=estimated[(*ident,r['方法'])]
        for col in ('预测得分','上年分'):close(r[col],v[col])
        groups[r['方法'],ident[1]].append(r)
    results={}
    for m,record in summ.items():
        loss=[];pos=[];tp=fp=right=downs=0
        for year in years:
            rows=groups[m,year]
            real=rank([float(r['核算得分']) for r in rows])
            pred=rank([float(r['预测得分']) for r in rows])
            for row in rows:
                s=float(row['核算得分']);guess=float(row['预测得分']);prior=float(row['上年分'])
                loss.append(abs(s-guess));pos.append(abs(real[s]-pred[guess]))
                close(row['核算得分名次'],real[s]);close(row['预测得分名次'],pred[guess])
                a,b=sign(s-prior),sign(guess-prior)
                downs+=a<0;right+=a==b;tp+=a==b==-1;fp+=a>=0 and b==-1
        mae=mean(loss)
        for k,v in [('得分MAE',mae),('名次MAE',mean(pos)),('RMSE',math.sqrt(mean(q*q for q in loss)))]:close(record[k],v)
        if m not in ('上年重算','上轮得分'):
            for k,v in [('下降判对',tp),('下降数',downs),('误报下降',fp),('判对数',right)]:close(record[k],v)
        results[m]=mae
        if m in ['D','R','M','N','Q','上年重算']:
            detail=f'下降判对 {tp}/{downs}，误报 {fp}' if m!='上年重算' else '名次基准'
            print(f'{m}  得分 MAE {mae:.6f}，名次 MAE {mean(pos):.3f}，{detail}')
    if len(years)==5:
        for new,old,x in [('R','D',22.08),('R','M',0.68),('Q','R',14.27),('Q','N',0.76)]:
            close(round((1-results[new]/results[old])*100,2),x)
    else:close(round(results['R'],6),.010661)
def check_files():
    links=0
    for f in PAPER.rglob('*.md'):
        s=f.read_text('utf-8-sig')
        for u in re.findall(r'\]\(([^)\n]+)\)',s):
            if u.startswith(('http://','https://','#')):continue
            dst=(f.parent/unquote(u)).resolve()
            valid(dst.is_relative_to(ROOT) and dst.exists(),f'{f.name} 链接无效 {u}')
            links+=1
    for i,stem in enumerate(['省级碳排放效率_第三至六章','课程精简稿_第三至六章']):
        f=PAPER/(stem+'.md');text=f.read_text('utf-8-sig')
        valid((text.count('**图 '),text.count('**表 '),text.count(r'\tag{'))==(13,[32,30][i],34),'编号不全')
        if f.with_suffix('.docx').exists():
            with ZipFile(f.with_suffix('.docx'))as z:
                xml=z.read('word/document.xml')
                valid(xml.count(b'<m:oMath>')==57 and xml.count(b'<w:drawing>')==13,'Word 对象不完整')
    print('两个版本的本地链接合计',links,'条，目标均存在。')
    manifest=ROOT/'SHA256SUMS.txt'
    if manifest.is_file() and '--文件指纹' in sys.argv:
        lines=manifest.read_text('utf8').splitlines()
        for l in lines:
            expected,rel=l.split('  ',1);p=(ROOT/rel).resolve()
            valid(p.is_relative_to(ROOT) and p.is_file() and sha256(p.read_bytes()).hexdigest()==expected,'文件与原包不同 '+rel)
        print(len(lines),'项原包指纹相符。')
    elif '--文件指纹' in sys.argv:raise FileNotFoundError('原包指纹清单只随完整压缩包提供')
if __name__=='__main__':
    history()
    print('2018—2022 年')
    scores('联合预测',range(2018,2023))
    print('2023 年，仅作压力检验')
    scores('2023压力检验',[2023])
    check_files()
    print('核对通过。本程序重算已存分数的统计结果，完整求解请运行复算.py。')
