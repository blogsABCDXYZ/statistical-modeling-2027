"""从同一基准出发。本目录新增模型不编辑此前的输入和结果。"""
from pathlib import Path
import sys,os,hashlib,json
HOME=Path(__file__).resolve().parent
TOP=HOME.parents[1]
PRED=TOP/'code/五项预测检验'
sys.path.insert(0,str(PRED))
from 共用 import *
import 预测 as oldalgo
import 评价 as oldeval
PAPER=TOP/'论文正文/第三至六章'
EX=PAPER/'复核资料'
IMF=EX/'IMF'
AN=EX/'联合预测'
PO=EX/'2023压力检验'
HI=EX/'历史测度'
AUD=EX/'审计'
ART=PAPER/'图'
TAB=PAPER/'附录'
for f in [IMF,AN,PO,HI,AUD,ART,TAB]:f.mkdir(exist_ok=True,parents=True)
def checklock():
    locked()
    spec=json.loads((HOME/'约定指纹.json').read_text('utf-8'))
    for name,h in spec['files'].items():assert digest(TOP/name)==h,name
def dump(df,k,folder=AN):save(df,k,folder)
def read(k,folder=AN):return get(k,folder)
def external():
    a=read('历年十月对中国次年实际GDP预测',IMF)
    assert (a.目标年==a.发布年+1).all() and a.目标年.tolist()==list(range(2015,2024))
    return np.log1p(a.set_index('目标年').增速百分数/100)
def mainx():
    checklock()
    return panel()
DETAIL2=['R','M','D','S','得分等权','上年重算','上轮得分']
IND=['H','J','QH','U','I','U均']
EXT=['N','G','R9','D9','Q','DG']
ALLS=DETAIL2+IND+EXT
LEV=['R','M','S','H','J','QH','N','G','R9','Q']
DCOL=['核算'+t for t in ALL]
PCOL=['预测'+t for t in ALL]
FLAG={'R':'同窗稳健岭','M':'增长中位数','D':'直接预测得分','S':'分项固定分工','上年重算':'上年重算得分','上轮得分':'上轮原分','得分等权':'两法得分等权','H':'本地偏离与历史中枢','J':'多元稳健岭','QH':'历史增速联动','U':'联合情景中位数','I':'打乱相关性情景','U均':'联合情景均值','N':'只用全国预测替换GDP','G':'全国预测与本地偏离','Q':'外部GDP联动','R9':'加宏观预测的分步岭','D9':'加宏观预测的直接岭','DG':'外部GDP修正直接得分','全升':'全部判上升'}
def info(k):return '外部预期' if k in EXT else '既有面板'

