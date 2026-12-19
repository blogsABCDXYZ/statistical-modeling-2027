"""附加严格性检查。回归、标准化、中位数以及组合校准不看被评省。保留本省上期输入、本省历史趋势和共同评分规则。"""
from 共用 import *
import 评价 as metrics
from 预测 import classify
def leave(arg):
    i,x=arg
    ps=vyear(x,2014).index.tolist()
    oth=np.delete(np.arange(30),i)
    assert len(oth)==29 and i not in oth
    err=[];vv=[];details=[]
    for t in range(2016,2023):
        # 每次仅从截断的面板建立候选预测。剔除本省全部年份的训练观测。
        tr=cut(x,t)
        gs=np.array([growth(tr,y) for y in range(2015,t)])
        xx=np.array([design(vyear(tr,y-1)) for y in range(2015,t)])
        f=design(vyear(tr,t-1))
        ini=q5(vyear(tr,t-1))
        pred=core.fit_pred(xx[:,oth,:].reshape(-1,8),gs[:,oth,:].reshape(-1,5),f)
        mask=np.tile(np.median(gs[:,oth,:],axis=(0,1)),(30,1))
        cand=np.stack([mask,np.zeros((30,5)),gs[-3:].mean(0),gs[-1],pred])
        if t>=2018:
            err0=np.mean(err,axis=0)
            inv=1/np.maximum(err0,1e-8);w=.1+.5*inv/inv.sum(axis=0);h=(err0<=err0.min(0)+1e-12).argmax(0)
            if t==2018:w0=w.copy();h0=h.copy()
            a=cand[:,i];z=dict(zip(SEEDS,a))
            z['MR']=(z['M']+z['R'])/2;z['MRT']=(z['M']+z['R']+z['T'])/3
            z['S']=np.r_[z['T'][:2],z['MR'][2:4],z['M'][4]]
            z['W']=(a*w).sum(0);z['H']=a[h,np.arange(5)]
            z['W18']=(a*w0).sum(0);z['H18']=a[h0,np.arange(5)]
            for k,v in z.items():vv.append([ps[i],t,k,*(ini[i]*np.exp(v))])
            for j,f in enumerate(TARGETS):details.append([ps[i],t,f,29*(t-2015),len(err),SEEDS[h[j]],*w[:,j]])
        # 本年损失只给下一轮。被评省不参与内层最优选择和收缩权重。
        if t<2022:err.append(abs(cand[:,oth,:]-growth(x,t)[oth]).mean(1))
    return vv,details
def run():
    x=panel()
    with ProcessPoolExecutor(max_workers=3)as ex:ar=list(ex.map(leave,[(i,x)for i in range(30)]))
    a=pd.DataFrame([r for v,k in ar for r in v],columns=KEY+['方法']+TARGETS)
    h=pd.DataFrame([r for v,k in ar for r in k],columns=KEY+['基础量','回归训练行数','校准年数','选择']+['权重'+k for k in SEEDS])
    save(h,'逐省重训_选择与权重',QA)
    s=get('效率名次方向逐项');scores=[];er=[]
    for yr in MAIN:
        ref=peer(cut(x,yr),yr).to_numpy()
        truth=q5(vyear(x,yr))
        by={}
        for k in METHODS:
            g=a[(a.year==yr)&(a.方法==k)].set_index('province').sort_index()
            assert list(g.index)==list(vyear(x,yr).index)
            q=g[TARGETS].values
            by[k]=score5(q,ref)
            for j,tg in enumerate(TARGETS):er.append([yr,k,tg,100*np.mean(abs(np.log(q[:,j]/truth[:,j])))])
        by['分均']=(by['M']+by['R'])/2
        for k,r in by.items():
            b=s[(s.year==yr)&(s.方法==k)].sort_values('province')[KEY+['方法','核算得分','预测得分','上年分','同前沿上年分','上轮当年核算分']].copy()
            if k in ['T','Z','L']:assert max(abs(b.预测得分-r))<1e-8
            b['预测得分']=r;scores.append(b)
    df=classify(pd.concat(scores,ignore_index=True))
    save(df,'逐省重训_逐项预测',QA)
    o=[]
    for k,g in df.groupby('方法'):
        o.append(dict(**names(k),MAE=g.绝对误差.mean(),名次MAE=g.名次误差.mean(),**metrics.perf(g)))
    tab=pd.DataFrame(o)
    save(tab,'逐省重训_效率名次方向')
    e=pd.DataFrame(er,columns=['year','方法','基础量','平均绝对对数误差'])
    save(e,'逐省重训_分项逐年',QA)
    save(e.groupby(['基础量','方法'],as_index=False).平均绝对对数误差.mean(),'逐省重训_分项汇总')
    print(tab[['方法','MAE','名次MAE','方向准确率','下降判对']].round(6).to_string(index=False))
if __name__=='__main__':run()
