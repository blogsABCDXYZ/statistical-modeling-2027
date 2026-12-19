"""主评估与跨批次评估分开落盘。仅从规定的修订面板读取模型输入。"""
from pathlib import Path
import os,sys,json,hashlib
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import numpy as np
import 评分基线 as core
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REPO=ROOT/'五经普与CEADs复核'
BASE=REPO/'结果'
D=REPO/'五项预测检验'
OUT=D/'结果'
TEST=D/'2023压力检验'
QA=D/'核对'
FIG=D/'图'
for folder in (OUT,TEST,QA,FIG):folder.mkdir(exist_ok=True,parents=True)
KEY=['province','year']
XS=core.features
DATA=core.fields+XS[:5]
TARGETS=['人口','资本存量','实际GDP','燃烧能耗','碳能比']
ALL=TARGETS+['燃烧排放']
SEEDS=['M','Z','T','L','R']
METHODS=SEEDS+['MR','MRT','S','W','H','W18','H18']
SCORES=METHODS+['分均','直预','沿分','旧分']
LABEL={'M':'总体中位数','Z':'五项水平不变','T':'本省三年趋势','L':'本省上次增速','R':'八变量稳健岭','MR':'中位数与岭等权','MRT':'中位数、岭与趋势等权','S':'按变量固定分工','W':'逐项收缩加权','H':'逐项择优','W18':'冻结首轮权重','H18':'冻结首轮选法','分均':'先评分再等权','直预':'直接预测分差','沿分':'沿用上年重算分','旧分':'沿用上轮已评分','全升':'全部预测上升'}
STABLE=['M','R','T','MR','MRT','S','W','H','分均','直预','沿分','旧分']
PRIMARY=['MR','W']
DETAIL=['M','R','MR','W']
MAIN=range(2018,2023)
EPS=1e-9
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def save(v,n,folder=OUT):
    if not isinstance(v,pd.DataFrame):v=pd.DataFrame(v)
    v.to_csv(folder/(n+'.csv'),index=False,encoding='utf-8-sig',float_format='%.17g')
def get(n,folder=OUT):
    return pd.read_csv(folder/(n+'.csv'),float_precision='round_trip')
def locked():
    spec=json.loads((HERE/'锁定记录.json').read_text('utf-8'))
    for f in [BASE/'主分析底表_含2013起点.csv',HERE/'评分基线.py',D/'检验约定.md']:
        assert digest(f)==spec['files'][f.name],f
def panel():
    locked()
    f=BASE/'主分析底表_含2013起点.csv'
    x=pd.read_csv(f,usecols=KEY+DATA).set_index(KEY).sort_index()[DATA].astype(float)
    assert x.index.is_unique and len(x)==300 and x.groupby(level=0).size().eq(10).all()
    assert list(x.index.levels[1])==list(range(2013,2023))
    assert np.isfinite(x).all().all() and (x>0).all().all()
    return x
def stress(panel0):
    p=pd.read_csv(BASE/'修订面板_2013至2023_含用途.csv',usecols=KEY+DATA).set_index(KEY).sort_index()[DATA].astype(float)
    pd.testing.assert_frame_equal(panel0,cut(p,2023),check_exact=True)
    assert len(p)==330 and p.index.is_unique
    return p
def cut(x,yr):
    v=x[x.index.get_level_values(1)<yr].copy()
    v.index=v.index.remove_unused_levels()
    return v
def q5(row):
    a=row[core.fields].to_numpy()
    b=a[:,[0,1,3,2,4]].copy()
    b[:,4]/=a[:,2]
    return b
def sbminput(q):
    a=q[:,[0,1,3,2,4]].copy()
    a[:,4]*=a[:,2]
    return a
def design(row):
    a=q5(row); P,K,Y,E,F=a.T
    return np.column_stack([row[XS[:5]].to_numpy(),np.log(K/Y),np.log(E/Y),np.log(Y/P)])
def vyear(x,t):return x.xs(t,level='year')
def growth(x,t):return np.log(q5(vyear(x,t)))-np.log(q5(vyear(x,t-1)))
def names(c):
    return dict(方法=c,名称=LABEL[c])
def sign(a):return np.where(a>EPS,1,np.where(a< -EPS,-1,0))
def rank(a):return pd.Series(a).rank(ascending=False,method='average').to_numpy()
def years(x):return x.index.get_level_values('year')
def score5(q,ref):
    assert q.shape[1]==5 and np.isfinite(q).all() and (q>0).all()
    return core.frozen(sbminput(q),ref)
def peer(x,yr):
    assert years(x).max()==yr-1
    r=x.loc[years(x)>=2014,core.fields]
    assert len(r)==(yr-2014)*30
    return r
def prior(x,t):
    p=peer(x,t);ref=p.to_numpy()
    idx=np.flatnonzero(years(p)==t-1)
    pts=vyear(x,t-1)[core.fields]
    assert np.array_equal(pts.to_numpy(),ref[idx])
    return np.array([core.sb(ref[i],np.delete(ref,i,axis=0))for i in idx])
def score_lags(x,t):
    assert years(x).max()==t-1
    p=prior(x,t)
    ref=peer(x,t).to_numpy()
    p0=core.frozen(vyear(x,t-1)[core.fields].to_numpy(),ref)
    assert np.max(abs(p0-p.clip(max=1)))<1e-7
    return p,p0
def statrows(f):return [(str(p.relative_to(ROOT)),p.stat().st_size,digest(p))for p in f]
