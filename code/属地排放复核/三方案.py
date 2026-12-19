"""从项目上轮底表和 CEADs 原件复算三组，输出独立于论文。项目根目录下运行。"""
from pathlib import Path
import sys,os,itertools,hashlib,functools
from concurrent.futures import ProcessPoolExecutor
for name in ['MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[name]='1'
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/能源原表重核'))
import 重跑 as r
import 推广重验 as gd
import 敏感重估 as sn
import pandas as pd,numpy as np
K=r.KEY
OLD=r.REPORT
OUT=ROOT/'数据审计/属地排放复核'
DET=OUT/'明细'
BR,TO,TT=r.BR,r.TO,'全社会与属地'
SCHEMES=(BR,TO,TT)
PERIOD=range(2018,2023)
HIST=range(2014,2023)
def write(q,n,path=OUT):
    path.mkdir(exist_ok=True,parents=True)
    q.to_csv(path/(n+'.csv'),encoding='utf-8-sig',index=False)
def read(n,path=OUT):
    return pd.read_csv(path/(n+'.csv'),float_precision='round_trip')
def get(k,n):
    return read(n,DET/k)
def source():
    import openpyxl
    j=read('清单来源',ROOT/'重建2013_2023/核查').set_index(['类别','年份'])
    base=read('原始燃烧与过程拆分',ROOT/'五经普与CEADs复核/来源').set_index(K).sort_index()
    out=[]
    for y in range(2013,2023):
        v=j.loc['排放',y];path=ROOT/v.相对路径
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        assert v.SHA256==digest
        wb=openpyxl.load_workbook(path,read_only=True,data_only=True)
        rows=base.xs(y,level='year')
        assert len(rows)==30 and set(rows.sheet)==set(wb.sheetnames)-{'NOTE'}
        for p,line in rows.iterrows():
            c=list(wb[line.sheet].iter_rows(max_row=51,max_col=23,values_only=True))
            assert c[0][21:23]==('Process','Scope_1_Total') and c[3][0]=='TotalEmissions'
            assert all(str(a).strip()=='Mt CO2' for a in c[1][1:23])
            f=sum(c[3][1:18]);a,b=c[3][21:23]
            np.testing.assert_allclose([f,a,b,f+a],[line.原始燃烧Mt,line.过程Mt,line.范围1合计Mt,b],rtol=0,atol=1e-7)
            np.testing.assert_allclose([sum(t[col] or 0 for t in c[4:51]) for col in (21,22)],[a,b],atol=1e-7,rtol=0)
            out.append([p,y,line.sheet,f,a,b,a/b,abs(f+a-b),digest])
        wb.close()
    q=pd.DataFrame(out,columns=K+['页签','燃烧Mt','过程Mt','属地Mt','过程占比','加总误差','工作簿SHA256'])
    assert len(q)==300 and not q.duplicated(K).any()
    write(q,'排放逐格核对')
@functools.lru_cache(None)
def base():
    x=r.data.full().query('year<=2022').copy()
    e=read('330省年能源底表',OLD).query('year<=2022').set_index(K).sort_index()
    f=read('排放逐格核对').set_index(K).sort_index()
    assert len(x)==300 and x.index.equals(e.index) and x.index.equals(f.index)
    np.testing.assert_allclose(x.Carbon,f.燃烧Mt,rtol=0,atol=1e-7)
    np.testing.assert_allclose(x.energy_total,e[BR],rtol=0,atol=1e-8)
    return x,e,f
def inputs(k):
    x,e,f=base()
    x=x.copy()
    if k!=BR:x['energy_total']=e[TO if k==TT else k]
    if k==TT:x['Carbon']=f.属地Mt
    assert x.index.get_level_values('year').max()==2022 and np.isfinite(x).all().all()
    assert (x[['Carbon','energy_total']]>0).all().all()
    return x
# 只把本进程所导入的计算模块指向本次目录与同一份输入，保留旧实验目录。
r.DST=DET
r.input_data=gd.input_data=sn.input_data=inputs
for mod in [r.data,r.history,r.roll,r.ev]:
    mod.inputs=inputs
def calc(job):
    k,jobtype,arg=job
    if jobtype!='预测评分':return r.task(job)
    r.data.OUT=DET/k
    v=r.ev.predicted((k,*arg),last_year=2022)
    assert v.year.max()==2022 and v.实绩分.notna().all()
    write(v,'核算及预测'+''.join(arg),DET/k)
def gather(k):
    for names,ids in [(['共同前沿'],r.data.SCALES),(['省年历史评分','逐省移出全解','边界同向压力'],HIST),
            (['变化精确分解'],range(2015,2023)),
            (['滚动基础量预测','冻结预测','预测区间','训练参数','训练窗口','五项组合基础量','五项组合得分','五项组合权重'],PERIOD)]:
        for n in names:
            z=pd.concat([get(k,n+str(t)) for t in ids],ignore_index=True)
            write(z.assign(能源=k),n+'明细' if n=='共同前沿' else n,DET/k)
def check(k):
    z=get(k,'共同前沿明细').query("规模=='VRS'").set_index(K)
    a=get(k,'省年历史评分').set_index(K)
    assert len(z)==len(a)==270 and (z.F-a.得分).abs().max()<1e-7
    b=get(k,'变化精确分解')
    assert len(b)==240 and b.加总残差.abs().max()<1e-7
    for n in ['实际输入','共同前沿明细','省年历史评分','变化精确分解','全体预测']:
        q=get(k,n)
        assert q.year.max()==2022
        if k!=TT:
            old=read(n,OLD/'复算明细'/k).query('year<=2022')
            ix=K+[j for j in ['规模','评分','方法'] if j in q]
            pd.testing.assert_frame_equal(q.set_index(ix).sort_index(),old.set_index(ix).sort_index(),
                atol=1e-7,rtol=1e-11,check_dtype=False,check_like=True)
    win=get(k,'训练窗口')
    assert (win.最后训练年<win.误差对应年).all() and (win.误差对应年<win.预测年).all()
    pars=get(k,'训练参数')
    assert (pars.外部预测发布日期.str[:4].astype(int)<pars.预测年).all()
    w=get(k,'五项组合权重')
    assert (w.内层末年<w.预测年).all()
    p=get(k,'全体预测')
    assert (p.训练截至==p.year-1).all() and (p.训练行数==30*(p.year-2015)).all()
    assert (p.参照行数==30*(p.year-2014)).all() and p.groupby(['规模','评分','方法','year']).size().eq(30).all()
    assert not p.duplicated(K+['规模','评分','方法']).any()
    print('已验证',k,len(p),flush=True)
def run(stage):
    if stage=='全部':source()
    for k in SCHEMES:write(inputs(k).reset_index(),'实际输入',DET/k)
    with ProcessPoolExecutor(max_workers=int(os.getenv('SBM_WORKERS','8'))) as pool:
        if stage=='全部':
            jobs=[(k,n,v) for n,ids in [('历史',r.data.SCALES),('分解',HIST),('滚动',PERIOD)] for v in ids for k in SCHEMES]
            list(pool.map(calc,jobs))
        if stage in ('全部','评分'):
            for k in SCHEMES:gather(k)
            jobs=[(k,'预测评分',z) for z in itertools.product(r.data.SCALES,r.data.FORMS) for k in SCHEMES]
            list(pool.map(calc,jobs))
        for k in SCHEMES:
            if stage in ('全部','评分','合并'):r.combine_parts(k,2)
            check(k)
            if stage!='核验':
                for n in ['滚动基础量预测','五项组合基础量','训练参数','五项组合权重','训练窗口','预测区间']:
                    q=get(k,n)
                    q.columns=[c.replace('燃烧排放','口径内排放') for c in q]
                    write(q,n,DET/k)
                r.clean_split(k)
if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)>1 else '全部')
