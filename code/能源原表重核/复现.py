"""重跑能源对照或检查已存输出。所有写入只涉及本实验的独立目录。"""
from pathlib import Path
import argparse, subprocess, sys, os, hashlib, tempfile

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
AUDIT=ROOT/'数据审计/能源原表重核'
OUT=ROOT/'论文正文/第一至六章/能源口径复核'
def run(name):
    f=BASE/(name+'.py')
    print('开始',name,flush=True)
    subprocess.run([sys.executable,'-B','-X','utf8',str(f)],cwd=ROOT,check=True)
def sha(p):
    with p.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def check():
    import numpy as np,pandas as pd
    keys=['province','year']
    def read(folder,key):
        return pd.read_csv(OUT/folder/(key+'.csv'),float_precision='round_trip')
    q=read('','330省年能源底表').set_index(keys).sort_index()
    v=pd.read_csv(AUDIT/'1_全部候选值和取舍.csv',float_precision='round_trip')
    z=v[v.在用].set_index(keys).sort_index()
    assert q.index.equals(z.index) and len(q)==330 and q.index.is_unique
    assert np.isfinite(q[['全社会','燃烧能耗']]).all().all() and q[['全社会','燃烧能耗']].gt(0).all().all()
    np.testing.assert_allclose(q.全社会,z.值,atol=1e-9,rtol=1e-12)
    assert (q.表号.fillna('')==z.表号.fillna('')).all() and q.网址.notna().all()
    files=v[['本地相对路径','SHA256']].dropna().drop_duplicates()
    missing=[]
    for name,digest in files.values:
        p=ROOT/name
        if p.is_file():assert sha(p)==digest,name
        else:missing.append(name)
    print('核对候选原件哈希',len(files)-len(missing),'件，缺少文件',len(missing),'件')
    if missing:print('仅有元数据的原件',*missing,sep='\n')
    models=[]
    for k in ['燃烧能耗','全社会']:
        d=read('复算明细/'+k,'实际输入').set_index(keys).sort_index()
        assert d.index.equals(q.index)
        np.testing.assert_allclose(d.energy_total,q[k],atol=1e-8,rtol=1e-12)
        models.append(d.drop(columns='energy_total'))
        x=read('复算明细/'+k,'变化精确分解')
        assert len(x)==240 and x.加总残差.abs().max()<1e-7
    pd.testing.assert_frame_equal(*models)
    p=read('复算明细','同样本预测逐项')
    labels=['能源','规模','评分','方法','时期']
    assert not p.duplicated(labels+keys).any() and p.训练截至.eq(p.year-1).all()
    p['误差复算']=(p.预测分-p.实绩分).abs()
    rank=p.groupby(labels+['year'])[['预测分','实绩分']].rank(ascending=False)
    p['名次复算']=(rank.预测分-rank.实绩分).abs()
    summary=p.groupby(labels)[['误差复算','名次复算']].mean().sort_index()
    exp=read('复算明细','预测比较').set_index(labels).sort_index()
    assert summary.index.equals(exp.index)
    np.testing.assert_allclose(summary.values,exp[['得分MAE','名次MAE']].values,atol=1e-12,rtol=0)
    fixed=read('同目标对照','固定计分逐省年')
    t=fixed.groupby(['能源','方法']+keys).实绩分
    assert t.nunique().eq(1).all() and t.size().eq(2).all()
    z=read('核对','年度省对反转计数')
    assert len(z)==36 and z.总对数.eq(435).all()
    assert (z.等比至清单==z.其中燃烧量即可复现+z.清单新增).all()
    assert (z.等比至燃烧==z.其中燃烧量即可复现+z.清单抵消).all()
    assert (z.燃烧至清单==z.清单新增+z.清单抵消).all()
    x=read('核对','同控制排放旁证逐年')
    assert len(x)==1728 and np.max(np.abs(x.清单减等比-x.燃烧减等比同分母-x.清单减燃烧同分母))<1e-10
    b=pd.read_csv(AUDIT/'标准量平衡复算.csv')
    assert len(b)==30 and b.知网减EPS.eq(0).all() and b.供给侧尾差.eq(0).all() and b.消费侧尾差.abs().max()<=.02
    print('核验通过，省年',len(q),'整表直接取数',(q.取数层级=='A').sum(),'预测记录',len(p),'固定目标记录',len(fixed),'排放旁证',len(x))
def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--full',action='store_true',help='从已核读的原表记录开始完整重建，重算历史、预测、稳健性与图件')
    arg.add_argument('--source',action='store_true',help='先用本地获授权的知网 Excel 重提取全国表，需要 Java 和 POI，须与 --full 同用')
    cfg=arg.parse_args()
    if not __debug__:raise RuntimeError('核验依赖断言，请不要使用 Python 的 -O 参数')
    if cfg.source and not cfg.full:arg.error('--source 需要同时传入 --full')
    if cfg.full:
        cache=Path(tempfile.gettempdir())/'sbm_edgar_ghg2025'/'内部核对.csv'
        if not cache.is_file():
            raise FileNotFoundError(f'外部效度复算缺少 {cache}。按本目录 README 中的网格来源和网格汇总步骤重建，或不加参数直接核验已保存的结果。')
        os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
        if cfg.source:
            if len(list((AUDIT/'知网原表').glob('N2026030239*.xls')))<18:raise FileNotFoundError('缺少已核读的 2023 年本地工作簿')
            run('全国表');run('标准量平衡')
        for script in ['拼表','重跑','汇总','敏感重估','推广重验','同目标比较','交叉核验','电量对读','排放旁证','绘图']:
            run(script)
    check()
if __name__=='__main__':main()

