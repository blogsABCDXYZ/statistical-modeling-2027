"""本次论文的输入、参照、版本和数据目录。旧实验与清单原件均只读。"""
from pathlib import Path
import os,sys,hashlib
for env in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[env]='1'
import pandas as pd,numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FINAL=ROOT/'data/最终数据'
PAPER=ROOT/'论文正文/第一至六章'
OLD=ROOT/'论文正文/第三至六章'
OUT=PAPER/'核对资料'
VAL=OUT/'复算表'
REC=ROOT/'数据审计/水泥与能耗修订/修复版'
RUN=REC/'原表优先'
MAIN='全社会与属地'
CHECK='燃烧能耗'
C_DIR=RUN/'明细'/MAIN
A_DIR=RUN/'明细'/CHECK
KEY=['province','year']
BASE=ROOT/'五经普与CEADs复核/结果'
MODEL=['Population','Capital','energy_total','GDP_constant','Carbon']
PRIMARY='正式面板_2013_2022'
TEST='燃烧口径稳健性面板_2013_2022'
SRC='省域效率C_原表优先_2013_2022'
HISTORY='正式测度_2014_2022'
def get(name,folder=VAL):
    return pd.read_csv(folder/(name+'.csv'),float_precision='round_trip')
def put(x,name,folder=VAL):
    folder.mkdir(parents=True,exist_ok=True)
    x.to_csv(folder/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.17g')
def keyed(name,folder=VAL):
    x=get(name,folder).set_index(KEY).sort_index()
    assert x.index.is_unique
    return x
def check(x,y,tol=1e-8):
    np.testing.assert_allclose(x,y,atol=tol,rtol=0)
def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def panel():
    return keyed(PRIMARY,FINAL)
def declare():
    """切换正式入口。两份输入是供求解器读取的平衡面板，目标得分单独保存。"""
    x=keyed(SRC,FINAL)
    a=keyed('实际输入',A_DIR)
    pd.testing.assert_frame_equal(x,keyed('实际输入',C_DIR),check_exact=True)
    for xx in (x,a):
        assert xx.shape==(300,10) and xx.groupby(level=0).size().eq(10).all()
        assert xx.groupby(level=1).size().to_dict()==dict.fromkeys(range(2013,2023),30)
        assert np.isfinite(xx).all().all() and (xx[MODEL]>0).all().all()
    same=x.columns.difference(['Carbon','energy_total'])
    pd.testing.assert_frame_equal(x[same],a[same],check_exact=True)
    z=keyed('300省年修复账本',REC).loc[x.index]
    check(x.energy_total,z.原表优先能耗)
    check(x.Carbon,z.修复属地Mt)
    check(x.Carbon,a.Carbon+z.修复过程Mt)
    check(a.Carbon,z.燃烧Mt)
    assert set(x.index[(x.Carbon-z.属地Mt).abs()>1e-8])=={('内蒙古',2017),('江西',2022)}
    assert z.原表优先能源性质.eq('年鉴或统计局直接披露').sum()==295
    assert ((x.es>0)&(x.es<1)).all()
    for name,frame in [(PRIMARY,x),(TEST,a)]:
        put(frame.reset_index(),name,FINAL)
        pd.testing.assert_frame_equal(keyed(name,FINAL),frame,check_exact=True,check_dtype=False)
    h=keyed('省年历史评分',C_DIR)
    f=x.loc[h.index].join(h[['得分','阶段','同期','序贯','普通VRS','普通CRS','规模效率','CRS']])
    f['同年名次']=f.得分.groupby(level=1).rank(ascending=False).astype(int)
    f['碳能比_吨每吨标煤']=100*f.Carbon/f.energy_total
    f['碳强度_吨每万元']=100*f.Carbon/f.GDP_constant
    assert len(f)==270
    compare=keyed('270省年得分排名变化',REC).loc[f.index]
    check(f.得分,compare.原表优先得分)
    check(f.同年名次,compare.原表优先名次)
    put(f.reset_index(),HISTORY,FINAL)
    w=z[['本次原表依据','本次来源版年','本次原表定位','本次知网表号','本次原表链接','原表优先能源性质',
         '本次能源处理','能耗处置','原表优先能耗','燃烧Mt','过程Mt','修复过程Mt','属地Mt','修复属地Mt','本次过程处理','页签','工作簿SHA256']].copy()
    w=w.join(a.energy_total.rename('燃烧估计万吨标煤')).join(a.es.rename('燃烧煤类份额'))
    # 直接引用的是石河子大学 2025 年学位论文表 4-11，不能拿年鉴版次给论文标年份。
    assert w.loc[('新疆',2021),'原表优先能源性质']=='学位论文转录'
    w.loc[('新疆',2021),'本次来源版年']=2025
    w['年份用途']=np.select([w.index.get_level_values(1)==2013,w.index.get_level_values(1)<2018],['仅作滞后和增长基期','历史测度及训练'],default='历史测度及逐年回测')
    put(w.reset_index(),'正式面板逐格来源',OUT)
    # 居民敏感性仅扣除清单可识别的直接化石燃料，居民用电、热力不重分配。
    aux=keyed('投入与排放边界',OLD/'有效性复核/核对输入').loc[x.index]
    check(aux.核对E,a.energy_total)
    check(aux.核对C,a.Carbon)
    check(aux.煤类E/a.energy_total,x.es)
    aux['扣住户E']=x.energy_total-aux.城镇直接E-aux.乡村直接E
    aux['扣住户C']=x.Carbon-aux.城镇直接C-aux.乡村直接C
    aux['住户E占比']=1-aux.扣住户E/x.energy_total
    aux['住户C占比']=1-aux.扣住户C/x.Carbon
    aux=aux.rename(columns={'核对E':'原燃烧E','核对C':'原燃烧C'})
    aux['核对E']=x.energy_total
    aux['核对C']=x.Carbon
    assert aux[['扣住户E','扣住户C']].min().min()>0
    put(aux.reset_index(),'投入与排放边界',OUT/'核对输入')
    print('正式面板与燃烧对照各 300 行，历史测度 270 行，修订与阶段标记已核验。',flush=True)
if __name__=='__main__':declare()
