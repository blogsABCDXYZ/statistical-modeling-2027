"""仅重定向旧实验的输入及写入目录，逐项重建、核验三组。"""
from pathlib import Path
import sys,os,functools
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/属地排放复核'))
import 三方案 as t
from 三方案 import r,pd,np,K,BR,TO,TT,SCHEMES,get,sn,gd,read
V=ROOT/'数据审计/水泥与能耗修订'
ORIG=t.OUT
os.environ.setdefault('SBM_WORKERS','10')
def write(q,n,path=V):
    t.write(q,n,path)

@functools.lru_cache(None)
def panel():
    x,e,f=t.base()
    v=read('水泥过程排放核对',V).set_index(K).sort_index()
    assert len(v)==300 and v.index.equals(x.index)
    np.testing.assert_allclose(v[['燃烧Mt','过程Mt','属地Mt']],f[['燃烧Mt','过程Mt','属地Mt']],rtol=0,atol=1e-9)
    df=read('1_全部候选值和取舍',ROOT/'数据审计/能源原表重核')
    sd=df.query("province=='山东' and 版年==2023 and 表号=='7-9'").set_index(K).sort_index()
    assert sd.值.tolist()==[40580.5,41390,43649,45935.1,48166.9]
    assert sd.知网表号.eq('N2024030190000111').all()
    assert t.hashlib.sha256((ROOT/sd.本地相对路径.iloc[0]).read_bytes()).hexdigest()==sd.SHA256.iloc[0]
    assert e.loc[sd.index[:2],TO].equals(sd.值.iloc[:2].astype(float))
    v['原全社会']=e[TO];v['全社会修订']=sd.值.reindex(x.index).fillna(e[TO])
    for n,src in [('来源','采用来源'),('知网表号','知网表号'),('版年','年鉴或文献版年'),('表号','表号'),('行列','行列'),('本地相对路径','原件'),('网址','网址')]:
        v['能耗'+n]=sd[n].reindex(x.index).combine_first(e[src])
    v['能耗原表']=e.原表可核
    v['过程修订Mt']=v.过程Mt
    j=('江西',2022)
    assert np.isclose(v.loc[j,'过程Mt']*10,v.loc[j,'按产量估算Mt'],rtol=0,atol=1e-10)
    v.loc[j,'过程修订Mt']=v.loc[j,'按产量估算Mt']
    v['属地修订Mt']=v.属地Mt+v.过程修订Mt-v.过程Mt
    v.loc[v.index!=j,'属地修订Mt']=v.loc[v.index!=j,'属地Mt']
    v['过程处置']=np.where(v.index==j,'十倍错位，按年鉴×文献系数修订（非官方更正）','保留原清单')
    v['能耗处置']=np.where(v.index.isin(sd.index),'采用山东2023版7-9连续段','沿用原底表')
    assert sum(v.原全社会!=v.全社会修订)==3 and sum(v.属地修订Mt!=v.属地Mt)==1
    return v

def inputs(k):
    assert k in SCHEMES
    x=t.base()[0].copy();v=panel()
    if k!=BR:x['energy_total']=v.全社会修订
    if k==TT:x['Carbon']=v.属地修订Mt
    assert np.isfinite(x).all().all() and (x[['energy_total','Carbon']]>0).all().all()
    return x

t.DET=r.DST=V/'明细'
r.input_data=gd.input_data=sn.input_data=t.inputs=inputs
for mod in [r.data,r.history,r.roll,r.ev]:mod.inputs=inputs

def source():
    write(panel().reset_index(),'300省年修订账本')
    # 在独立目录重读原始清单，避免改写此前核查文件。
    f=t.write
    try:
        t.write=lambda q,n,path=V:f(q,n,path)
        t.source()
    finally:t.write=f
    pd.testing.assert_frame_equal(read('排放逐格核对',V),read('排放逐格核对',ORIG))
def verify(k):
    # B、C 都改变了输入，只对 A 要求复现旧结果。沿用全部结构及时序断言。
    old=t.TT
    try:
        if k==TO:t.TT=TO
        t.check(k)
    finally:t.TT=old
    pd.testing.assert_frame_equal(inputs(k),get(k,'实际输入').set_index(K))
def run(stage):
    if stage=='全部':source()
    for k in SCHEMES:write(inputs(k).reset_index(),'实际输入',t.DET/k)
    with t.ProcessPoolExecutor(max_workers=int(os.environ['SBM_WORKERS'])) as pool:
        if stage=='全部':
            jobs=[(k,n,v) for n,ids in [('历史',r.data.SCALES),('分解',t.HIST),('滚动',t.PERIOD)] for v in ids for k in SCHEMES]
            list(pool.map(t.calc,jobs))
        if stage in ('全部','评分'):
            for k in SCHEMES:t.gather(k)
            list(pool.map(t.calc,[(k,'预测评分',z) for z in t.itertools.product(r.data.SCALES,r.data.FORMS) for k in SCHEMES]))
    for k in SCHEMES:
        if stage in ('全部','评分','合并'):r.combine_parts(k,2)
        verify(k)
        if stage!='核验':
            for n in ['滚动基础量预测','五项组合基础量','训练参数','五项组合权重','训练窗口','预测区间']:
                q=get(k,n)
                q.columns=[c.replace('燃烧排放','口径内排放') for c in q]
                write(q,n,t.DET/k)
            r.clean_split(k)
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else '全部')
