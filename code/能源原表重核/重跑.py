"""只替换能源总量，复用论文原求解器与冻结预测机制。分进程导入时所有写入均重定向至独立目录。"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import os,sys,itertools,hashlib,shutil
for var in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[var]='1'
from 核读 import ROOT,SRC
sys.path.insert(0,str(ROOT/'code/全社会能源复核'))
import 数据 as data
import numpy as np,pandas as pd
from 公共 import core,KEY,HI,AN,PO,read,dump,cut,peer,external,vyear
from 共用 import q5,design,growth
import 预测 as five
BR,TO=data.BR,data.TO
REPORT=ROOT/'论文正文/第一至六章/能源口径复核'
DST=REPORT/'复算明细'
BEFORE=data.OUT
def input_data(k):
    x=data.full()
    if k==BR:return x
    s=pd.read_csv(REPORT/'330省年能源底表.csv',float_precision='round_trip').set_index(KEY).sort_index()
    assert x.index.equals(s.index) and len(x)==330
    assert np.abs(s.燃烧能耗-x.energy_total).max()<1e-8
    x['energy_total']=s[k]
    assert np.isfinite(x).all().all() and (x.energy_total>0).all()
    return x
data.OUT=DST
data.inputs=input_data
import 历史 as history
import 历史复算 as hs
import 预测检验 as ev
import 递推 as roll
import 对照 as compare
from 网格来源 import CACHE
import 滚动
from 分项对照 import paths,compare as compare_scores,tri,diff
from 效度旁证 import combine,check
def write(df,n,ds=DST):
    ds.mkdir(exist_ok=True,parents=True)
    dump(df,n,ds)
def one_table(k):
    return DST/k
def task(job):
    k,jobtype,arg=job
    out=one_table(k);out.mkdir(exist_ok=True,parents=True)
    data.OUT=out
    if jobtype=='历史':
        d=history.calc((k,arg))
        write(d,'共同前沿'+arg,out)
    if jobtype=='分解':
        x=input_data(k)
        hs.mainx=lambda:x
        result=hs.section(arg)
        for (nm,n),rows in zip([('省年历史评分',18),('变化精确分解',25),('逐省移出全解',7),('边界同向压力',10)],result):
            if not rows:continue
            cols=read(nm,HI).columns[:n]
            assert len(rows[0])==len(cols),(nm,len(rows[0]),len(cols))
            v=pd.DataFrame(rows,columns=cols)
            if k==BR:
                ori=read(nm,HI).query('year==@arg')[cols].reset_index(drop=True)
                assert ori[KEY].equals(v[KEY])
                numeric=v.select_dtypes('number').columns
                assert np.max(abs(v[numeric].values-ori[numeric].values))<1e-7,nm
            v.columns=[s.replace('燃烧量','能耗') for s in v.columns]
            write(v,nm+str(arg),out)
    if jobtype=='滚动':
        h=cut(input_data(k),arg)
        assert h.index.get_level_values(1).max()==arg-1
        assert len(h)==(arg-2013)*30 and h.notna().all().all()
        # 独立重算改动的特征和两个预测目标，杜绝沿用原分母。
        vv=vyear(h,arg-1);z=design(vv)
        np.testing.assert_allclose(z[:,6],np.log(vv.energy_total/vv.GDP_constant))
        r=q5(vv)
        np.testing.assert_allclose(r[:,3],vv.energy_total)
        np.testing.assert_allclose(r[:,4],vv.Carbon/vv.energy_total)
        pred=roll.fold((k,arg))
        old=five.predict(h,arg)
        for df,nm in zip(pred+list(old[:3]),['滚动基础量预测','冻结预测','预测区间','训练参数','训练窗口','五项组合基础量','五项组合得分','五项组合权重']):
            df.columns=[name.replace('燃烧能耗','能耗') for name in df.columns]
            if '基础量' in df:df['基础量']=df['基础量'].replace('燃烧能耗','能耗')
            write(df.assign(能源=k),nm+str(arg),out)
    if jobtype=='预测评分':
        scale,form=arg
        pred=ev.predicted((k,scale,form))
        assert pred.实绩分.notna().all()
        write(pred,'核算及预测'+scale+form,out)
    print('完成',job,flush=True)
def combine_parts(k,part):
    out=one_table(k)
    def cat(nm,ids):
        return pd.concat([read(nm+str(i),out) for i in ids],ignore_index=True)
    if part==1:
        write(cat('共同前沿',data.SCALES),'共同前沿明细',out)
        for name in ['省年历史评分','变化精确分解','逐省移出全解','边界同向压力']:
            q=cat(name,range(2015 if name=='变化精确分解' else 2014,2023))
            write(q.assign(能源=k),name,out)
        for name in ['滚动基础量预测','冻结预测','预测区间','训练参数','训练窗口','五项组合基础量','五项组合得分','五项组合权重']:
            q=cat(name,range(2018,2024))
            write(q,name,out)
    if part==2:
        df=cat('核算及预测',[s+f for s in data.SCALES for f in data.FORMS])
        p0=read('五项组合得分',out)
        temp=df.query("评分=='F' and 规模=='VRS' and 方法=='R'").sort_values(KEY)
        extra=[]
        for met,q in p0.groupby('方法'):
            q=q.sort_values(KEY)
            assert temp[KEY].reset_index(drop=True).equals(q[KEY].reset_index(drop=True))
            np.testing.assert_allclose(q.上年分,temp.上年分,atol=1e-7)
            if met in ['R','M','直预','S','沿分']:
                code={'直预':'D','沿分':'上年重算'}.get(met,met)
                np.testing.assert_allclose(q.预测得分,df.query("评分=='F' and 规模=='VRS' and 方法==@code").sort_values(KEY).预测分,atol=1e-7)
            if met in ['L','T','MR','MRT','W','H','W18','H18']:
                extra.append(temp.assign(方法={'H':'逐项择优','H18':'冻结择优','W18':'冻结权重'}.get(met,met),预测分=q.预测得分.to_numpy()))
        df=pd.concat([df,*extra],ignore_index=True)
        assert not df.duplicated(['规模','评分','方法',*KEY]).any()
        write(df,'全体预测',out)
def clean_split(k):
    # 只清理这个脚本自己生成、已核对合并的分片，保留完整表。
    out=one_table(k)
    for nm,ids in [('共同前沿',data.SCALES),('核算及预测',[s+f for s in data.SCALES for f in data.FORMS])]+[(nm,range(2014,2024)) for nm in ['省年历史评分','变化精确分解','逐省移出全解','边界同向压力','滚动基础量预测','冻结预测','预测区间','训练参数','训练窗口','五项组合基础量','五项组合得分','五项组合权重']]:
        for i in ids:
            path=out/(nm+str(i)+'.csv')
            if path.is_file() and path.parent.resolve()==out.resolve():path.unlink()
def run_for(k,n=5):
    out=one_table(k);out.mkdir(exist_ok=True,parents=True)
    df=input_data(k)
    write(df.reset_index(),'实际输入',out)
    with ProcessPoolExecutor(max_workers=n) as pool:
        for name,jobs in [('历史',data.SCALES),('分解',range(2014,2023)),('滚动',range(2018,2024))]:
            list(pool.map(task,[(k,name,z) for z in jobs]))
        combine_parts(k,1)
        list(pool.map(task,[(k,'预测评分',p) for p in itertools.product(data.SCALES,data.FORMS)]))
        combine_parts(k,2)
    h=read('共同前沿明细',out).query("规模=='VRS'").set_index(KEY)
    a=read('省年历史评分',out).set_index(KEY)
    assert len(h)==len(a)==270 and (h.F-a.得分).abs().max()<1e-7
    b=read('变化精确分解',out)
    assert b.加总残差.abs().max()<1e-7 and len(b)==240
    clean_split(k)
    print(k,'全部完成',flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or [BR,TO]:run_for(k)

