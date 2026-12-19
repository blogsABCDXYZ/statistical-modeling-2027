"""在项目根目录执行 python code/主方案与定稿/复算.py。只再生面板、分析表、图和核验清单，保留人工修改的合稿。"""
from 基准 import *
import argparse
import subprocess
from tempfile import gettempdir

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--仅图',action='store_true',help='使用现有复算表，重画图件并核验')
    parser.add_argument('--仅核验',action='store_true',help='不重估，不重绘，不改动正文')
    parser.add_argument('--同步',action='store_true',help='按完整稿同步现有分章与参考文献，并刷新核对索引')
    args=parser.parse_args()
    if not __debug__:raise RuntimeError('请勿使用 -O，复算需要启用断言。')
    def run(path,*extra):
        src=HERE/(path+'.py')
        print('\n正在执行',src.name,flush=True)
        subprocess.run([sys.executable,'-X','utf8','-B','-u',str(src),*extra],cwd=ROOT,check=True)
    if not (args.仅图 or args.仅核验):
        cache=Path(gettempdir())/'sbm_edgar_ghg2025/内部核对.csv'
        if not cache.is_file() or fingerprint(cache)!='def4763d924dfcd00a133ef4f40a6f1a11a041c5fceb284ae0794df90dd92b33':
            raise RuntimeError('完整重算需要原版 EDGAR 内部汇总缓存，见同目录 README.md。现有表和稿件仍可用 --仅核验 检查。')
        for name in ['基准','来源索引','复算效度','预处理检验','历史与对照','预测隔离','预测核对']:
            run(name)
    if not args.仅核验:
        for name in ['../前两章与合稿/绘制插图','绘制论文图','绘制效度图']:
            run(name)
    run('核验稿件',*(['--同步'] if args.同步 else []))
if __name__=='__main__':
    main()
