"""保留正文高清 PNG 和同名矢量图。--预览 路径 可另存低分辨率校样。"""
from 基准 import *
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
import warnings
warnings.filterwarnings('error',message='Glyph .*missing.*')
def export(f,n):
    target=PAPER/'图'
    target.mkdir(parents=True,exist_ok=True)
    mpl.rcParams.update({'svg.fonttype':'path','svg.hashsalt':'sbm2014-2022'})
    f.set_dpi(154)
    f.canvas.draw()
    w,h=f.bbox.width,f.bbox.height
    box=f.get_tightbbox(f.canvas.get_renderer()).transformed(f.dpi_scale_trans)
    assert box.x0>=-1 and box.y0>=-1 and box.x1<=w+1 and box.y1<=h+1,(n,box,f.bbox)
    if '--预览' in sys.argv:
        preview=Path(sys.argv[sys.argv.index('--预览')+1])
        preview.mkdir(parents=True,exist_ok=True)
        f.savefig(preview/(n+'.png'),dpi=154,metadata={'Software':'Matplotlib'})
    if '--仅预览' not in sys.argv:
        f.savefig(target/(n+'.png'),dpi=420,metadata={'Software':'Matplotlib'})
        f.savefig(target/(n+'.svg'),metadata={'Date':None})
        svg=target/(n+'.svg')
        svg.write_text('\n'.join(l.rstrip() for l in svg.read_text('utf-8').splitlines())+'\n',encoding='utf-8',newline='\n')
    print(n,'图幅检查通过',flush=True)
    plt.close(f)
