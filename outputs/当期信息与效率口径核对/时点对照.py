"""仅作当期信息诊断，不改正文、历史数据或主模型。放在 outputs 下运行。"""
from pathlib import Path
import sys
HERE0=Path(__file__).resolve().parent
root=HERE0.parents[1]
sys.path.insert(0,str(root/'code/联合预测与论文'))
from 公共 import *
from scipy.optimize import linprog
# 当年信息的三组替换。所有年份沿用相同特征定义，对历年训练行也按新规则取值。
rules={'上年八项':(), '当年四项经济社会特征':(0,1,2,3),'当年煤类热量占比':(4,),
       '当年前五项':(0,1,2,3,4),'当年后三项比率':(5,6,7),'当年八项':tuple(range(8))}
def feat(rows):
    # 刻意不读取当年排放列。三个对数比率本身需要四个效率指标的当年值。
    a=rows[XS[:5]].copy()
    a['lnKY']=np.log(rows.Capital/rows.GDP_constant)
    a['lnEY']=np.log(rows.energy_total/rows.GDP_constant)
    a['lnYP']=np.log(rows.GDP_constant/rows.Population)
    assert a.columns.tolist()==XS
    return a.to_numpy()
def xfeat(prev,curr,cols):
    z=feat(prev)
    if len(cols):z[:,cols]=feat(curr)[:,cols]
    return z
def assess(g):
    d=g.模型分.to_numpy()-g.核算分.to_numpy()
    hit=(g.实际方向==g.预测方向)
    dec=g.实际方向<0;flag=g.预测方向<0
    TP=int((dec&flag).sum());FP=int((~dec&flag).sum())
    return dict(样本=len(g),得分MAE=abs(d).mean(),得分RMSE=np.sqrt(np.mean(d*d)),
                名次MAE=(g.模型名次-g.核算名次).abs().mean(),方向命中率=hit.mean(),实际下降=int(dec.sum()),
                下降命中=TP,下降误报=FP,下降漏报=int(dec.sum()-TP),
                下降召回率=TP/dec.sum(),下降精确率=TP/(TP+FP) if TP+FP>0 else np.nan)
def time_trial():
    frozen=read('效率逐项')
    x=mainx()
    rec=[];item=[];checks=[]
    for t in range(2018,2023):
        tr=cut(x,t);hist=peer(tr,t).to_numpy()
        last=vyear(tr,t-1)
        n=len(last)
        base=prior(tr,t)
        nx=vyear(x,t)
        assert nx.index.equals(last.index)
        # 先按当时的历史前沿重建每个训练年度的分差和五项增量
        inc=np.vstack([growth(tr,k)for k in range(2015,t)])
        target,prev=oldalgo.direct_train(tr,t)
        y=np.c_[inc,target]
        inp=nx.drop(columns=['Carbon'])
        assert 'Carbon'not in inp and list(inp.columns)==[c for c in DATA if c!='Carbon']
        forecasts={}
        for scheme,cols in rules.items():
            A=np.vstack([xfeat(vyear(tr,k-1),vyear(tr,k),cols) for k in range(2015,t)])
            assert A.shape==(30*(t-2015),8)
            B=xfeat(last,inp,cols)
            est=core.fit_pred(A,y,B)
            levels=q5(last)*np.exp(est[:,:5])
            forecasts[scheme,'R']=score5(levels,hist)
            forecasts[scheme,'D']=base+est[:,5]
            item.append((t,scheme,levels))
        actual=core.frozen(nx[core.fields].to_numpy(),hist)
        assert len(actual)==n==30
        for (scheme,route),est in forecasts.items():
            if scheme=='上年八项':
                old=frozen.query('year==@t and 方法==@route').set_index('province').loc[last.index]
                for key,v in [('预测得分',est),('核算得分',actual),('上年分',base)]:
                    delta=np.max(np.abs(old[key].to_numpy()-v))
                    assert delta<1e-9,(t,key,delta)
                    checks.append([t,route,key,n,delta])
            rec.append(pd.DataFrame(dict(province=last.index,year=t,方法=route,特征时点=scheme,
                       模型分=est,核算分=actual,上年重算分=base,模型名次=rank(est),核算名次=rank(actual),
                       预测方向=sign(est-base),实际方向=sign(actual-base))))
    frame=pd.concat(rec,ignore_index=True)
    assert len(frame)==1800
    rows=[];byyear=[]
    for (r,scope),g in frame.groupby(['方法','特征时点'],sort=False):
        rows.append(dict(方法=r,特征时点=scope,**assess(g)))
        for t,one in g.groupby('year'):
            byyear.append(dict(方法=r,特征时点=scope,年份=t,**assess(one)))
    summary=pd.DataFrame(rows).sort_values('方法',ascending=False,kind='stable')
    yearly=pd.DataFrame(byyear)
    for data,name in [(summary,'时点对照汇总'),(yearly,'时点对照分年'),(frame,'时点对照逐省年'),
         (pd.DataFrame(checks,columns=['年','方法','核对项','行数','最大绝对差']),'正式结果复现误差')]:
        save(data,name,HERE0)
    comp=[]
    for t,sch,lev in item:
        err=100*np.abs(np.log(lev/q5(vyear(x,t))))
        comp.append(dict(年份=t,特征时点=sch,**dict(zip(TARGETS,err.mean(0)))))
    save(pd.DataFrame(comp),'分步基础量绝对对数误差乘百',HERE0)
    print(summary.to_string(index=False))
    print(yearly[yearly.特征时点.isin(['上年八项','当年八项'])].pivot(index='年份',columns=['方法','特征时点'],values='得分MAE').to_string())
if __name__=='__main__':time_trial()
