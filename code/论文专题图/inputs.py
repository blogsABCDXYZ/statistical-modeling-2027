"""本次图件只读输入。按文件内容摘要缓存画像，任一数据源变化须显式重新核对。"""
import os,sys,json,hashlib
from pathlib import Path
from functools import lru_cache
import pandas as pd
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PAPER=ROOT/'论文正文/第一至六章'
SHORT=PAPER/'课程精简稿_第一至六章.md'
GROUP=PAPER/'省域碳排放效率的测度、分解与预测_小组讲解.md'
EVAL=PAPER/'核对资料/复算表'
PANEL=ROOT/'data/最终数据'
BASE=ROOT/'数据审计/水泥与能耗修订/修复版/原表优先/明细'
CAP=ROOT/'论文正文/第三章/复核资料'
SOURCE=PAPER/'附录'
SKILL=Path(os.environ.get('ACADEMIC_PLOT_ROOT',Path.home()/'.codex/skills/academic-plot'))
if not (SKILL/'scripts/quality.py').exists():
    raise RuntimeError('请将 ACADEMIC_PLOT_ROOT 指向已安装的 academic-plot 技能目录。')
sys.path.insert(0,str(SKILL/'scripts'))
from tables import read_table,profile

def fp(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def csvfile(path,n):return path/(n+'.csv')
def rel(p):return p.relative_to(ROOT).as_posix()
def md(p):return p.read_text(encoding='utf-8-sig')
def jsonfile(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
FILES={
    '历史':csvfile(PANEL,'正式测度_2014_2022'),
    '原表':csvfile(PANEL,'正式面板_2013_2022'),
    '能耗资料':csvfile(SOURCE,'能源与排放来源索引'),
    '资本':csvfile(CAP,'资本递推底表'),
    '移出':csvfile(BASE/'全社会与属地','逐省移出全解'),
    '燃烧':csvfile(BASE/'燃烧能耗','共同前沿明细'),
    **{k:csvfile(EVAL,k) for k in [
        '资本估计占比','预处理测度逐项','预处理测度汇总','九年均值与排序','逐省移出汇总',
        '变化精确分解','全部相邻年度','主对照逐省年','成对反转路径',
        '滚动信息隔离检验','滚动预测逐省年','基础量预测逐省年','基础量预测误差','预测分差贡献',
        '评分规则与预测表现','排放下降识别','产出误差分年','上海边界曲线','上海边界解',
        '替回真值诊断','产出误差分解','稳健性得分误差','能耗与碳能比年度分布'
    ]}
}
@lru_cache(None)
def _load(k):
    return read_table(FILES[k],float_precision='round_trip')
def get(k):
    return _load(k).copy()
def manifest():
    return {rel(p):fp(p) for p in [*FILES.values(),SHORT,GROUP]}
def check_inputs():
    stored=json.loads((HERE/'inputs.sha256.json').read_text('utf8'))
    current=manifest()
    errors=[name for name in sorted(set(current)|set(stored)) if current.get(name)!=stored.get(name)]
    if errors:raise ValueError('画图输入已变化，请先核查数据与文稿后再生成新组合。'+repr(errors))
def profiles(outfile):
    cached=json.loads(outfile.read_text('utf-8')) if outfile.exists() else {}
    out={}
    for k,p in FILES.items():
        h=fp(p)
        if k in cached and cached[k]['sha256']==h:
            out[k]=cached[k]
        else:
            frame=_load(k)
            out[k]={'sha256':h,'source':rel(p),'profile':profile(frame)}
    jsonfile(outfile,out)
    return out
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    z=profiles(args.out)
    for k,item in z.items():
        d=item['profile']
        print(k,d['rows'],d['n_columns'],'重复行',d['duplicate_rows'],'非有限',sum(c.get('nonfinite',0) for c in d['columns'].values()),'缺失列',sum(c['missing']>0 for c in d['columns'].values()))
