"""在独立临时目录复算并逐项比较。默认不联网、不覆盖报告，不从已发表的得分复制预测。"""
from 基础 import *
from 网格来源 import CACHE,YEARS,SECTORS
from pathlib import Path
import tempfile,subprocess,shutil,argparse,time
from pandas.testing import assert_frame_equal

def equal(d,f):
    assert list(d.columns)==list(f.columns)
    assert_frame_equal(d.reset_index(drop=True),f.reset_index(drop=True),check_dtype=False,check_exact=False,
                       rtol=2e-9,atol=2e-9,check_like=False)
def compare_all(dest,grid,raw):
    checked=0
    for source in sorted((DOCUMENTED/'复算表').glob('*.csv')):
        k=source.stem
        if k=='验收结果':continue
        if k=='网格分配差异' and not grid:continue
        if k=='网格覆盖核对' and not raw:continue
        d=read(k,source.parent)
        if not grid:
            if k in ['内部和外部效度','内部和外部效度逐年']:d=d[d.类别!='独立编制的排放网格']
            if k in ['相同投入产出条件下的排放核对','最小排放比与外部核对']:
                col='排放口径' if '排放口径' in d else '对照排放'
                d=d[d[col]=='Carbon']
            if k=='逐省移出外部一致性':d=d[~d.指标.str.startswith('五类')]
        try:equal(d,read(k,dest/'复算表'))
        except Exception:
            print('与原记录不符',k,flush=True)
            raise
        checked+=1
    assert checked>=40
    for p in sorted((DOCUMENTED/'论文修订稿').glob('*.md')):
        r=(dest/'论文修订稿'/p.name).read_text(encoding='utf-8-sig')
        assert p.read_text(encoding='utf-8-sig')==r,p
    print('计算表核对通过',checked,'张。修订稿一致。',flush=True)
def replay():
    if not __debug__:raise RuntimeError('本项目使用 assert 核验，不允许使用 -O 或 -OO。')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--原始清单',action='store_true',help='从本地 20 份 CEADs 工作簿核对 2013—2022 年')
    p.add_argument('--电力原件',metavar='目录',type=Path,help='读取指定文件夹内的消纳、因子附件和 ember.csv，缺少的原件联网获取')
    p.add_argument('--重绘',action='store_true',help='在临时目录重绘，需 Times New Roman 和 SimSun')
    p.add_argument('--仅验收',action='store_true',help='快速核验已保存结果及文稿，不另求解')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--无网格',action='store_true',help='纯版本库重放，包括电力和已发表结果，跳过 EDGAR 的独立复算')
    group.add_argument('--网格原件',action='store_true',help='用本地 54 份网格及省界重做空间汇总')
    group.add_argument('--下载网格',action='store_true',help='先从 JRC 补齐 54 份网格再汇总。需要本地省界')
    opt=p.parse_args()
    start=time.monotonic()
    assert V.resolve()==DOCUMENTED.resolve(),'请先清除 SBM_AUDIT_OUTPUT 环境变量'
    cmd=[sys.executable,'-B','-X','utf8','-u']
    def call(name,*args,env=None):
        print('复核',name,flush=True)
        subprocess.run(cmd+[str(LOC/(name+'.py'))]+list(map(str,args)),cwd=TOP,env=env,check=True)
    if opt.仅验收:
        call('验收')
        return
    raw=opt.网格原件 or opt.下载网格
    internal=CACHE/'内部核对.csv'
    grid=raw or (not opt.无网格 and internal.is_file())
    if not grid:print('本次仅检验已保存的网格汇总统计，未从网格重算。',flush=True)
    with tempfile.TemporaryDirectory(prefix='province_sbm_') as temp:
        dest=Path(temp)
        env=dict(os.environ,SBM_AUDIT_OUTPUT=str(dest),SBM_AUDIT_GRID='1' if grid else '0')
        def run(name,*args):call(name,*args,env=env)
        shutil.copytree(DOCUMENTED/'核对输入',dest/'核对输入')
        if opt.原始清单:run('提取口径')
        if opt.电力原件:
            wd=opt.电力原件.resolve()
            run('电力旁证',wd)
            run('发电旁证',*([wd/'ember.csv'] if (wd/'ember.csv').is_file() else []))
        if raw:
            shape=TOP/'data/外部资料/中国_省.geojson'
            assert shape.exists() and (tbl('网格覆盖核对').边界文件SHA256==digest(shape)).all(),shape
            if opt.下载网格:run('网格来源')
            for row in input_table('网格文件校验').itertuples(index=False):
                loc=CACHE/f'{row.部门}_{row.year}.nc'
                assert loc.exists() and digest(loc)==row.SHA256,loc
            run('网格汇总')
        if grid:
            assert digest(internal)=='def4763d924dfcd00a133ef4f40a6f1a11a041c5fceb284ae0794df90dd92b33','网格汇总版本不一致，请用原环境核对网格原件'
        for src in sorted((DOCUMENTED/'核对输入').glob('*.csv')):
            equal(read(src.stem,src.parent),read(src.stem,dest/'核对输入'))
        for job in ['主对照','边界与参照','分项对照','计分与投影','预测含义','效度旁证','规模和旁证复核','碳能比与单项','同升机制','名次核对']:
            run(job)
        if opt.重绘:
            run('复核图')
            from PIL import Image
            for f in sorted((DOCUMENTED/'图').glob('*.png')):
                if not grid and f.stem=='4-6':continue
                with Image.open(f) as a, Image.open(dest/'图'/f.name) as b:
                    assert a.size==b.size
                    print('重绘',f.name,'尺寸一致','像素一致' if a.tobytes()==b.tobytes() else '渲染环境有差别')
        run('修订正文')
        compare_all(dest,grid,raw)
    call('验收')
    print('完成。用时',round(time.monotonic()-start,1),'秒。')
if __name__=='__main__':replay()
