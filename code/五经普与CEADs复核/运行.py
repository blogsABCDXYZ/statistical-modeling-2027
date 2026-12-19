"""从项目内缓存和原始清单离线重做本轮核验。默认连图表与验证一起执行。"""
from pathlib import Path
import os,sys,subprocess,time
here=Path(__file__).resolve().parent
root=here.parents[1]
g=root/'五经普与CEADs复核'
def run():
    now=time.time()
    for key in ['核验','结果','第三章']:(g/key).mkdir(parents=True,exist_ok=True)
    steps=['经济指标','年鉴校验','年鉴索引','清单取数','匹配燃烧','全流程','分解与诊断','汇总','补充复算','同标尺预测','非能源差额','固定经济口径','本省与参照','发布精度','预测时间检查']
    if '--仅计算' not in sys.argv:steps+=['制图','更新第三章','验证']
    env=os.environ.copy()
    env.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for s in steps:
        print('>>>',s,flush=True)
        subprocess.run([sys.executable,'-B','-X','utf8','-u',str(here/(s+'.py'))],cwd=root,env=env,check=True)
    print('完成',len(steps),'步，用时%.1f秒'%(time.time()-now))
if __name__=='__main__':run()
