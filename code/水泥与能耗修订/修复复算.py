"""在隔离目录复算，旧实验及 A 的数据源均保持不变。父子进程共用同一份修复账本。"""
import sys,os,functools
from 修复底表 import *
import 扩展复核 as ex
from 重算 import get,gd,sn
if __name__=='__main__':
    os.environ['C_REPAIR_VER']=sys.argv[1] if len(sys.argv)>1 else DIRECT
VER=os.environ.get('C_REPAIR_VER',DIRECT)
assert VER in [DIRECT,LINK,GUARD]
D=N/VER
def put(x,n,path=D):
    t.write(x,n,path)
@functools.lru_cache(None)
def fixed():
    v=read('300省年修复账本',N).set_index(K).sort_index()
    assert v.index.equals(t.base()[0].index) and len(v)==300
    return v
def inputs(k):
    assert k in SCHEMES
    x=t.base()[0].copy()
    if k!=BR:x['energy_total']=fixed()[{DIRECT:'原表优先能耗',LINK:'衔接能耗',GUARD:'条件衔接能耗'}[VER]]
    if k==TT:x['Carbon']=fixed().修复属地Mt
    assert np.isfinite(x).all().all() and (x[['energy_total','Carbon']]>0).all().all()
    return x
def source():
    pd.testing.assert_frame_equal(fixed(),build()[0],check_dtype=False)
    rawwrite=t.write
    try:
        t.write=lambda q,n,path=D:rawwrite(q,n,path)
        t.source()
    finally:t.write=rawwrite
    pd.testing.assert_frame_equal(read('排放逐格核对',D),read('排放逐格核对',V))
    for k in SCHEMES:
        x=inputs(k)
        before=read('实际输入',V/'明细'/k).set_index(K)
        pd.testing.assert_frame_equal(x.drop(columns=['energy_total','Carbon']),before.drop(columns=['energy_total','Carbon']))
        assert x.energy_total.ne(before.energy_total).sum()==(0 if k==BR else {DIRECT:5,LINK:55,GUARD:45}[VER])
        assert x.Carbon.ne(before.Carbon).sum()==(1 if k==TT else 0)
prev.write=ex.write=put
prev.inputs=ex.inputs=t.inputs=r.input_data=gd.input_data=sn.input_data=inputs
prev.source=source
t.DET=r.DST=D/'明细'
for mod in [r.data,r.history,r.roll,r.ev]:mod.inputs=inputs
for mod in [ex.m,ex.p,ex.h,ex.st]:
    mod.write=put
    mod.OUT=D
    mod.inputs=inputs
ex.p.SUB=D/'低碳信息'
ex.h.S=D/'稳健性'
def sensitivity(job):
    label,k,drop=job
    def alternative(s):
        x=inputs(s)
        if s==BR:return x
        v=fixed()
        if label in ['上轮','只改内蒙古']:x['energy_total']=v.全社会修订
        if label in ['上轮','只改能源'] and s==TT:x['Carbon']=v.属地修订Mt
        if label=='最初未修':
            x['energy_total']=v.原全社会
            if s==TT:x['Carbon']=v.属地Mt
        if label=='统一水泥系数' and s==TT:x['Carbon']=v.燃烧Mt+v.按产量估算Mt
        if label in ['只换38个过程争议值','只换津粤两格'] and s==TT:
            # 事后对照，只动过程项。不得用于挑选面板或拟合预测模型的超参数。
            mask=(v.修复过程Mt/v.按产量估算Mt-1).abs().gt(.10)
            assert mask.sum()==38
            if label=='只换津粤两格':
                mask=mask & v.index.isin([('天津',2018),('广东',2022)])
                assert mask.sum()==2
            x.loc[mask,'Carbon']=v.loc[mask,'燃烧Mt']+v.loc[mask,'按产量估算Mt']
        if label=='上海过程置零' and s==TT:
            ix=(x.index.get_level_values(0)=='上海')&(x.index.get_level_values(1)>=2016)
            x.loc[ix,'Carbon']=v.loc[ix,'燃烧Mt']
        if label=='上海2017按产量' and s==TT:
            ix=('上海',2017)
            x.loc[ix,'Carbon']=v.loc[ix,'燃烧Mt']+v.loc[ix,'按产量估算Mt']
        if label in ['重叠三年四省衔接','版本差至少5%衔接','版本差至少1%衔接']:
            ratio=(v.衔接能耗/v.原表优先能耗-1).abs()
            mask={'重叠三年四省衔接':x.index.get_level_values(0).isin(['吉林','重庆','四川','贵州']),
                  '版本差至少5%衔接':ratio>=.05,'版本差至少1%衔接':ratio>=.01}[label]
            x['energy_total']=v.衔接能耗.where(mask,v.原表优先能耗)
        orig=t.base()[1]
        if label in ['湖南新版增速','新疆约数低','新疆约数高','山西新版顺推','晋湘新版顺推','冲突旧版']:
            x['energy_total']=x.energy_total.where(orig[label].eq(orig[TO]),orig[label])
        return x
    ex.st.inputs=alternative
    try:return ex.st.sensitivity((label,k,drop,None))
    finally:ex.st.inputs=inputs
def trials():
    x=inputs(TT)
    vol=x.energy_total.groupby(level=0).pct_change(fill_method=None).abs()>=.10
    bad=tuple(x.index.get_level_values(0)[vol].unique())
    runs=[('完整',()),('剔除湘新',('湖南','新疆')),('剔除北京',('北京',)),
          ('剔除能耗波动至少10%省份',bad),('剔除波动及缺表省份',tuple(sorted(set(bad)|{'湖南','新疆'})))]
    jobs=[(label,k,drop) for label,drop in runs for k in SCHEMES]
    mods=['统一水泥系数','只换38个过程争议值','只换津粤两格','上海过程置零','上海2017按产量','湖南新版增速','新疆约数低','新疆约数高','山西新版顺推','晋湘新版顺推']
    if VER==DIRECT:mods+=['上轮','只改能源','只改内蒙古','最初未修','重叠三年四省衔接','版本差至少5%衔接','版本差至少1%衔接']
    jobs.extend((s,k,()) for s in mods for k in (TO,TT))
    with t.ProcessPoolExecutor(max_workers=int(os.environ['SBM_WORKERS'])) as pool:
        ex.st.summarize(list(pool.map(sensitivity,jobs)))
def run(stage):
    print('复算',VER,stage,flush=True)
    if stage in ['全部','核心','核验','评分']:prev.run('全部' if stage in ['全部','核心'] else stage)
    if stage in ['全部','核心','汇总','评分']:ex.main('汇总')
    if stage in ['全部','推广']:ex.main('推广')
    if stage in ['全部','固定']:ex.main('固定')
    if stage in ['全部','稳健']:trials()
    print('通过',VER,stage,flush=True)
if __name__=='__main__':
    run(sys.argv[2] if len(sys.argv)>2 else '全部')
