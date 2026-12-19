"""复算第三章的测度、预处理情景和逐项去除检验。
Python 3.12，NumPy、pandas、SciPy。输入使用已整理的省年量，程序不更改原项目。
默认输出在脚本旁的“对照结果”子目录。用 --输出目录 指定其他路径。
"""
from pathlib import Path
import numpy as np
import pandas as pd
import argparse
from scipy.optimize import linprog

here=Path(__file__).resolve().parent
keys=['province','year']
fields=['Population','Capital','energy_total','GDP_constant','Carbon']
features=['ind','urb','rd','open','es','lnKY','lnEY','lnYP']
raw=pd.read_csv(here/'省年核对输入.csv',encoding='utf-8-sig').set_index(keys).sort_index()
assert len(raw)==330 and raw.index.is_unique
def period(x,start,end):
    yrs=x.index.get_level_values('year')
    return x.loc[(yrs>=start)&(yrs<=end)]
def solve(obj,ub,eq):
    r=linprog(obj,A_ub=ub,b_ub=np.zeros(5),A_eq=eq,b_eq=np.array([1.,0.]),method='highs',bounds=(0,None),options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if not r.success and r.status!=2: raise RuntimeError(r.message)
    return r
def score(i,X):
    a=(np.delete(X,i,axis=0)/X[i]).T
    n=a.shape[1]
    ub=np.column_stack([a,-np.ones(5)])
    ub[3]*=-1
    balance=np.r_[np.ones(n),-1]
    eq=np.vstack((np.r_[.5*(a[3]-a[4]),1.],balance))
    r=solve(np.r_[a[:3].mean(axis=0),0],ub,eq)
    if r.success and r.fun<1-1e-8:return r.fun
    eq=np.vstack((np.r_[np.zeros(n),1,0,0,0,-.5,-.5],np.r_[balance,np.zeros(5)]))
    r=solve(np.r_[np.zeros(n),1,np.ones(3)/3,0,0],np.column_stack([ub,-np.eye(5)]),eq)
    if not r.success:raise RuntimeError(r.message)
    return r.fun


def frozen(x,R):
    return np.array([score(len(R),np.vstack([R,t])) for t in x])
def fit_pred(X,Y,T,std=True):
    # 设计矩阵不含当年信息。每个输出方程各自从训练目标计算 Huber 阈值。
    mu=X.mean(axis=0)
    sd=X.std(axis=0,ddof=0) if std else np.ones(X.shape[1])
    sd[sd<1e-9]=1.
    Z=np.c_[np.ones(len(X)),(X-mu)/sd]
    test=np.c_[np.ones(len(T)),(T-mu)/sd]
    L=np.eye(Z.shape[1])*.1*len(X);L[0,0]=0
    result=[]
    for y in Y.T:
        b=np.linalg.solve(Z.T@Z+L,Z.T@y)
        c=max(1e-8,1.345*1.4826*np.median(np.abs(y-np.median(y))))
        for it in range(300):
            w=np.clip(c/np.maximum(abs(y-Z@b),1e-12),0,1)
            Zw=Z.T*w
            bb=np.linalg.solve(Zw@Z+L,Zw@y)
            change=np.max(abs(bb-b));b=bb
            if change<1e-11:break
        if change>=1e-11:raise ArithmeticError('Huber 迭代未收敛')
        result.append(test@b)
    return np.array(result).T
def forecast_frame(x):
    Z=x[features[:5]].copy()
    Z['lnKY']=np.log(x.Capital/x.GDP_constant)
    Z['lnEY']=np.log(x.energy_total/x.GDP_constant)
    Z['lnYP']=np.log(x.GDP_constant/x.Population)
    Y=np.log(x[['Population','Capital','GDP_constant','energy_total']])
    Y['F']=np.log(x.Carbon/x.energy_total)
    return Z.groupby(level=0).shift(),Y.groupby(level=0).diff()
def pred(x,Z,Y,yr,start=2014,which=features,std=True):
    z=period(Z[which],start,yr-1)
    zp=Z[which].xs(yr,level='year')
    gy=Y.loc[z.index]
    assert len(z)==30*(yr-start)
    assert z.notna().all().all() and gy.notna().all().all() and zp.notna().all().all()
    inc=fit_pred(z.to_numpy(),gy.to_numpy(),zp.to_numpy(),std)
    last=x[fields].xs(yr-1,level='year')
    assert last.index.equals(zp.index)
    # P K Y E F 增量依次还原 P K E Y C，最后一项必须同时包含 E 和 F。
    e=inc[:,[0,1,3,2,3]]
    e[:,4]+=inc[:,4]
    return last.to_numpy()*np.exp(e)
def history(x):
    a=period(x,2014,2022)
    X=a[fields].to_numpy()
    ret=a[fields].copy()
    ret['得分']=[score(i,X) for i in range(len(X))]
    ret['名次']=ret.得分.groupby(level=1).rank(ascending=False,method='min').astype(int)
    ret['强度']=ret.Carbon/ret.GDP_constant
    d=ret[['得分','Carbon','强度']].groupby(level=0).diff()
    ret['背离']=d.gt(0).all(axis=1).astype('boolean').mask(d.得分.isna())
    return ret
def replay(x,ref_truth=None,which=features,std=True):
    Z,Y=forecast_frame(x)
    if '灯光' in which:
        lamp=pd.read_csv(here/'灯光附加项输入.csv',encoding='utf-8-sig').set_index(keys).sort_index()
        assert len(lamp)==300 and lamp.dlntl_1.notna().all()
        Z['灯光']=lamp.dlntl_1
    frames=[]
    for yr in range(2018,2024):
        R=period(x[fields],2014,yr-1).to_numpy()
        v=x[fields].xs(yr,level=1)
        truth=frozen(v.to_numpy(),R) if ref_truth is None else ref_truth.xs(yr,level=1).values
        for first in (2014,2015):
            forecast=frozen(pred(x,Z,Y,yr,first,which,std),R)
            ff=pd.DataFrame({'核算':truth,'预测':forecast},index=v.index)
            ff['year']=yr;ff['首个训练目标年']=first
            ff['绝对误差']=abs(forecast-truth)
            ff['名次绝对误差']=abs(ff.预测.rank(ascending=False)-ff.核算.rank(ascending=False))
            frames.append(ff.reset_index())
    return pd.concat(frames,ignore_index=True).set_index(['首个训练目标年']+keys).sort_index()
def run(dest):
    dest.mkdir(parents=True,exist_ok=True)
    def save(tab,file,index=True):
        tab.to_csv(dest/(file+'.csv'),index=index,encoding='utf-8-sig',float_format='%.15g')
    cols=fields+features[:5]
    x=raw[cols].copy()
    scenarios={'主口径':x,'合并净量后截零':x.assign(energy_total=raw.合并E,Carbon=raw.合并C,es=raw.合并es),
        '发电供热分别截零':x.assign(energy_total=raw.分项E,Carbon=raw.分项C,es=raw.分项es),
        '清单燃烧排放':x.assign(Carbon=raw.清单C),'仅省固投增速补缺':x.assign(Capital=raw.仅省增速K),
        '2020年起仅用省CPI':x.assign(Capital=raw.仅CPI价格K)}
    # 改变底表时重建历史及滚动前沿。只改特征时沿用同一核算分和参照。
    # 另设两个仅用于九年历史测度的诊断。2013 年缺上一期数据，不把近似年均人口用于滚动预测。
    eco=pd.read_csv(here/'经济指标复算依据.csv',encoding='utf-8-sig').set_index(keys).sort_index()
    assert eco.index.equals(x.index)
    mid=(x.Population+x.Population.groupby(level=0).shift())/2
    scenarios['首末人口均值']=x.assign(Population=mid)
    scenarios['改用现价GDP']=x.assign(GDP_constant=eco.现价GDP)
    hist=pd.read_csv(here/'地区生产总值版本核对.csv',encoding='utf-8-sig').set_index(keys).sort_index()
    assert hist.index.equals(x.index)
    assert abs(hist.主口径Y-x.GDP_constant).max()<.000051
    for n,k in [('仅换天津2015基准','仅换天津基准Y'),('仅换各省2015基准','仅换基准Y'),('仅换各省增长指数','仅换指数Y'),('同时换各省基准与指数','同时替换Y')]:
        # 保留原面板最后一位小数。未受本情景影响的省年不得因舍入改变。
        scenarios[n]=x.assign(GDP_constant=x.GDP_constant*(hist[k]/hist.主口径Y))
    predictions={}; detail={};hs=[];res=[]
    for nm,data in scenarios.items():
        h=history(data); detail[nm]=h
        if nm=='主口径':
            h0=h.copy()
            assert np.max(abs(h.得分-raw.loc[h.index,'历史参照得分核对']))<1e-7
        hdiff=abs(h.得分-h0.得分);rankdiff=abs(h.名次-h0.名次)
        hs.append([nm,int(((h[fields]/h0[fields]-1).abs()>1e-8).any(axis=1).sum()),int((hdiff>1e-6).sum()),hdiff.mean(),hdiff.max(),int((rankdiff>0).sum()),int(rankdiff.max()),int(h.背离.sum()),int((h.背离&h0.背离).sum())])
        if nm in ('首末人口均值','改用现价GDP','仅换天津2015基准','仅换各省2015基准','仅换各省增长指数'):
            print(nm,'历史测度已复算',flush=True)
            continue
        predictions[nm]=replay(data)
        print(nm,'历史和滚动已复算',flush=True)
    save(pd.concat(detail,names=['情景']),'历史口径逐省年')
    save(pd.DataFrame(hs,columns=['条件','基础量变化省年数','分差超百万分之一','平均绝对分差','最大绝对分差','名次改变','最大位差','背离数','主口径重合数']),'历史口径对照',False)
    d0=predictions['主口径']
    actual=d0.xs(2014,level=0).核算
    assert np.max(abs(actual-raw.loc[actual.index,'滚动核算核对']))<1e-7
    for first,lbl in [(2014,'扩展预测核对'),(2015,'同窗预测核对')]:
        s=d0.xs(first,level=0).预测
        assert np.max(abs(s-raw.loc[s.index,lbl]))<1e-7
    for nm,case in [('恢复四处错误二产占比',x.assign(ind=raw.ind原整理)),('二产开放度用未舍入比值',x.assign(ind=raw.ind精确比,open=raw.open精确比)),('开放度在1截顶',x.assign(open=x.open.clip(upper=1)))]:
        predictions[nm]=replay(case,actual)
    predictions['只中心化不除标准差']=replay(x,actual,std=False)
    predictions['追加滞后灯光变化']=replay(x,actual,which=features+['灯光'])
    sample=predictions['追加滞后灯光变化'].xs(2014,level=0)
    check=pd.read_csv(here/'滞后灯光增量检验.csv',encoding='utf-8-sig')
    for k,yr in [('2018—2022',range(2018,2023)),('2023',[2023])]:
        m=sample[sample.index.get_level_values('year').isin(yr)].绝对误差.mean()
        assert abs(check[(check.方法=='追加滞后灯光变化')&(check.阶段==k)].MAE.item()-m)<1e-7
    for var in features:
        predictions['去掉'+var]=replay(x,actual,which=[k for k in features if k!=var])
    for nm,z in predictions.items():
        z['较主预测变动']=z.预测-d0.预测
        z['较主核算变动']=z.核算-d0.核算
        for first in [2014,2015]:
            for lo,hi in [(2018,2022),(2023,2023)]:
                f=period(z.xs(first,level=0),lo,hi)
                ref=period(d0.xs(first,level=0),lo,hi)
                ma=f.绝对误差.mean()
                pct=ma/ref.绝对误差.mean()-1
                res.append([nm,first,str(lo)+'—'+str(hi) if lo!=hi else str(lo),len(f),ma,ma-ref.绝对误差.mean(),100*pct,np.sqrt((f.绝对误差**2).mean()),f.名次绝对误差.mean(),int((f.绝对误差<ref.绝对误差-1e-9).sum()),abs(f.较主预测变动).max(),abs(f.较主核算变动).mean()])
    tab=pd.DataFrame(res,columns=['条件','首个训练目标年','时期','省年数','MAE','MAE差','相对主误差变化百分数','RMSE','名次MAE','较主绝对误差更小数','最大预测分差','平均绝对核算分差'])
    save(tab,'滚动口径与特征对照',False)
    save(pd.concat(predictions,names=['条件']),'滚动逐项核验')
    print(tab.query("时期=='2018—2022' and 首个训练目标年==2014")[['条件','MAE','MAE差','相对主误差变化百分数']].round(6).to_string(index=False))
if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--输出目录',type=Path,default=here/'对照结果')
    run(arg.parse_args().输出目录)
