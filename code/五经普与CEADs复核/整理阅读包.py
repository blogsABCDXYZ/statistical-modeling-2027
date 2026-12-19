"""本地阅读与结果存档。仅打包本轮构造的面板、分析、文稿和复算代码，不打包源清单工作簿。"""
import csv,hashlib,io,re,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[2]
C=Path(__file__).parent
G=R/'五经普与CEADs复核'
O=R/'outputs/五经普复核_20261218'
W=O/'省级碳排放效率_修订对照.xlsx'
dest=O/'五经普与CEADs复核_本地阅读包.zip'
def run():
    docs=list(G.rglob("*.md"))
    files=set(docs+[W]+list((G/'结果').glob("*.csv"))+list((G/'核验').glob("*.csv"))+list((G/'第三章/图').glob('*'))+list(C.glob('*.py'))+list(C.glob('requirements.txt')))
    files.update([p for p in (G/'来源').iterdir() if p.is_file() and p.suffix in ('.csv','.txt')])
    for q in docs:
        for ref in re.findall(r'\]\(([^)]+)\)',q.read_text('utf-8-sig')):
            if ref.startswith(('http://','https://','#')):continue
            f=(q.parent/ref.split('#')[0].strip('<>')).resolve()
            assert f.is_relative_to(R) and f.exists()
            if f.is_file():files.add(f)
    top='省级效率复核/'
    table=io.StringIO()
    writer=csv.writer(table);writer.writerow(['文件','字节','SHA256'])
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as pkg:
        for p in sorted(files):
            assert p.is_file() and (p.suffix in ('.py','.png','.pdf','.csv','.txt','.md') or p==W)
            s=p.relative_to(R).as_posix();data=p.read_bytes()
            writer.writerow([s,len(data),hashlib.sha256(data).hexdigest()])
            pkg.writestr(top+s,data)
        pkg.writestr(top+'内容校验.csv',table.getvalue().encode('utf-8-sig'))
        pkg.writestr(top+'从这里开始.md',("""# 省级效率复核本地阅读包

完整解压后先读[复核结论](五经普与CEADs复核/复核结论.md)，再看[第三章修订稿](五经普与CEADs复核/第三章/第3章_数据来源、预处理与口径验证.md)与[后续章节数字核对](五经普与CEADs复核/后续章节数字核对.md)。[工作簿](outputs/五经普复核_20261218/省级碳排放效率_修订对照.xlsx)可单独打开。

这个压缩包保留正文图片和分析结果的相对路径，并附核对脚本。原始 CEADs 工作簿、地方年鉴大文件及其他数据产品仍在原项目内。重新从原始清单复算须在完整项目根目录按[复算说明](五经普与CEADs复核/复算说明.md)运行。有些底表和派生数据受数据源的使用条款约束，请保留在本地研究环境。
""").encode('utf-8'))
    with zipfile.ZipFile(dest) as pkg:
        assert pkg.testzip() is None
        import posixpath
        names=set(pkg.namelist())
        for q in names:
            if not q.endswith('.md'):continue
            for ref in re.findall(r'\]\(([^)]+)\)',pkg.read(q).decode('utf-8-sig')):
                if ref.startswith(('http://','https://','#')):continue
                k=posixpath.normpath(posixpath.join(posixpath.dirname(q),ref.split('#')[0].strip('<>')))
                assert k in names or any(t.startswith(k+'/') for t in names),k
        print('本地阅读包校验完成',len(names),'项',dest.stat().st_size,'字节')
if __name__=='__main__':run()
