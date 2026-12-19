"""默认复用随项目保留的逐年灯光分区统计。指定 --raster 时复算栅格。"""
from pathlib import Path
import subprocess,sys
root=Path(__file__).resolve().parent
tasks=['清单复核.py','备用源.py','合并.py','验收.py']
if '--raster' in sys.argv:tasks=['提取灯光.py','灯光汇总.py']+tasks
if not __debug__:raise RuntimeError('请勿使用 -O 禁用核查断言')
for item in tasks:
    print('运行',item,flush=True)
    subprocess.run([sys.executable,str(root/item)],check=True)
