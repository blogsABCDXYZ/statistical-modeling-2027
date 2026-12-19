"""离线复算。仅用同目录树中冻结输入。完整运行不依赖 Word、账户、网络或原始授权工作簿。"""
import sys,subprocess,os,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def main():
    if not __debug__:raise ValueError('请勿禁用断言')
    env=os.environ.copy()
    env.update(PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    steps=[]
    if '--含原试验' in sys.argv:steps.append((HERE.parent/'五项预测检验/复算.py',['--仅数值']))
    for name in ['历史复算','滚动','评价扩展','预测审计','数据复核','外推诊断','边界复核','编附录','论文绘图','论文核验','编课程稿','图表索引']:
        if name=='论文绘图' and '--仅数值' in sys.argv:continue
        if name in ['论文核验','编课程稿','图表索引'] and '--跳过文稿' in sys.argv:continue
        steps.append((HERE/(name+'.py'),['--原表']if name=='数据复核' and '--原表'in sys.argv else []))
    t0=time.monotonic()
    for j,(p,flags)in enumerate(steps,1):
        print(f'[{j}/{len(steps)}] {p.parent.name}/{p.stem}',flush=True)
        subprocess.run([sys.executable,'-B','-X','utf8','-u',str(p),*flags],check=True,cwd=ROOT,env=env)
    print(f'复算结束，用时 {time.monotonic()-t0:.1f} 秒。')
if __name__=='__main__':main()

