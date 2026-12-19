"""只使用标准库，核对新稿、程序、复算表及实际依赖的旧稿和底表。忽略运行缓存。"""
from pathlib import Path
import sys,csv,hashlib
here=Path(__file__).resolve().parent
root=here.parents[1]
paper=root/'论文正文/第三至六章'
folder=paper/'有效性复核'
manifest=folder/'文件指纹.csv'
def inputs():
    files=[]
    for p in [here,folder]:
        files.extend(f for f in p.rglob('*') if f.is_file() and f!=manifest and '__pycache__' not in f.parts and f.suffix.lower() in {'.csv','.py','.png','.svg','.md','.txt'})
    files.extend(paper/f for f in ['课程精简稿_第三至六章.md','省级碳排放效率_第三至六章.md','联合预测检验约定.md','阅读与复算说明.md'])
    for part in ['图/3-*.png','图/4-*.png','图/5-*.png','附录/地方统计年鉴与国家数据逐年核对.csv','附录/年鉴与公报来源索引.csv']:
        files.extend(paper.glob(part))
    files.extend(paper/'复核资料'/x for x in ['联合预测/封存五项.csv','联合预测/效率逐项.csv','历史测度/省年历史评分.csv','历史测度/逐省移出全解.csv'])
    files.extend(root/'code'/x for x in ['联合预测与论文/公共.py','联合预测与论文/约定指纹.json','五项预测检验/评分基线.py','五项预测检验/共用.py','五项预测检验/评价.py','五项预测检验/预测.py','五项预测检验/锁定记录.json'])
    files.extend(root/x for x in ['同口径2013_2023/来源/燃料参数.csv','数据审计/投入敏感性/就业覆盖_2013_2023.csv','数据审计/等权复核/逐年资本对照.csv','数据审计/等权复核/Fu表3省年效率2010_2022.csv','outputs/当期信息与效率口径核对/已发表结果转换名次.csv'])
    files.extend(root/'五经普与CEADs复核'/x for x in ['五项预测检验/检验约定.md','结果/主分析底表_含2013起点.csv','结果/预处理历史逐项.csv','结果/非能源扣减_历史测度.csv','来源/原始燃烧与过程拆分.csv','来源/清单文件清单.csv','核验/清单47个部门行对应.csv'])
    return sorted({f.relative_to(root).as_posix() for f in files})
def row(name):
    p=(root/name).resolve()
    assert p.is_relative_to(root) and p.is_file(),name
    return [name,str(p.stat().st_size),hashlib.sha256(p.read_bytes()).hexdigest()]
def check():
    with manifest.open('r',encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))[1:]
    if len(rows)<100:raise ValueError('指纹记录数量不完整')
    for r in rows:
        if row(r[0])!=r:raise ValueError('版本改变 '+r[0])
    print('SHA-256 逐文件一致',len(rows),'份')
if __name__=='__main__':
    if '--登记' in sys.argv:
        content=[row(f) for f in inputs()]
        with manifest.open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows([['仓库相对路径','字节','SHA256']]+content)
    check()
