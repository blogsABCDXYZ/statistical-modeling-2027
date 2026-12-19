"""在项目或独立解压目录下执行。所有新增结果均在五项预测检验内。"""
from pathlib import Path
import sys,os,subprocess,time
HERE=Path(__file__).resolve().parent
def run():
    if not __debug__:raise RuntimeError('请勿禁用断言')
    env=os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONUTF8='1')
    steps=[['预测'],['预测','--压力'],['时间审计'],['评价'],['诊断'],['逐省重训'],['逐项换法'],['资本回放'],['验收']]
    if '--仅数值' not in sys.argv:steps += [['绘图'],['制作查阅页']]
    t0=time.monotonic()
    for i,(name,*options) in enumerate(steps,1):
        print(f'\n[{i}/{len(steps)}] {name} {" ".join(options)}',flush=True)
        subprocess.run([sys.executable,'-X','utf8','-B','-u',str(HERE/(name+'.py')),*options],
                       env=env,cwd=HERE.parents[1],check=True)
    print(f'\n完成，耗时 {time.monotonic()-t0:.1f} 秒。',flush=True)
if __name__=='__main__':run()
