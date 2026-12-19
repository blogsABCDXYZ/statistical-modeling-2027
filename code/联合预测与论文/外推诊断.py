"""事后稳定性诊断。逐省重训与资本口径替换不参与模型选择。另将效率改善分摊给信息变化与其余项联动。"""
from 公共 import *
import 评价扩展 as ev
import 滚动 as model
import 资本回放 as cap
from 诊断 import phi
names=['R','M','S','H','N','G','Q','QH','J','R9','D','D9','DG']
def leaving_one(t,x,ext):
    tr=cut(x,t);q=q5(vyear(tr,t-1));ids=vyear(tr,t-1).index.tolist()
    _,X,Y,T=oldalgo.learner(tr,t)
    delta,old,_=model.direct_history(tr,t)
    y=np.c_[Y,delta]
    mac=np.repeat(ext.loc[2015:t-1].values,30)
    vec=ext.at[t];ox=np.arange(len(X))
    hold={k:[] for k in names}
    for i,p in enumerate(ids):
        fit=ox[ox%30!=i]
        assert len(fit)==29*(t-2015)
        a,b,c=X[fit],y[fit],T[i:i+1]
        r=core.fit_pred(a,b,c).ravel()
        r9=core.fit_pred(np.c_[a,mac[fit]],b,np.c_[c,vec]).ravel()
        j=model.fitjoint(a,b[:,:5],c)[0].ravel()
        m=np.median(b[:,:5],axis=0)
        oof=[]
        for year in range(2016,t):
            n=29*(year-2015)
            e=core.fit_pred(a[:n],b[:n],a[n:n+29]);oof.append(b[n:n+29]-e)
        assert sum(map(len,oof))==29*(t-2016)
        cov=np.cov(np.vstack(oof).T)
        theta=.5*cov[:,2]/cov[2,2];theta[2]=1
        loc=Y[-90:].reshape(3,30,5)
        common=np.median(np.delete(loc[:,:,2],i,axis=1),axis=1)
        diff=.5*np.median(loc[:,i,2]-common)
        h=np.median(common)+diff;g=vec+diff
        def only(u):
            s=r[:5].copy();s[2]=u;return s
        for k,z in [('R',r[:5]),('M',m),('S',np.r_[loc[:,i,:2].mean(0),(r[2:4]+m[2:4])/2,m[4]]),('H',only(h)),('N',only(vec)),('G',only(g)),
                    ('Q',r[:5]+theta[:5]*(g-r[2])),('QH',r[:5]+theta[:5]*(h-r[2])),
                    ('J',j),('R9',r9[:5]),('D',r[5]),('D9',r9[5]),('DG',r[5]+theta[5]*(g-r[2]))]:
            hold[k].append(z)
    return {k:np.array(v)for k,v in hold.items()},old
def one(t):
    ext=external().loc[:t]
    p=mainx()
    alt=p.copy()
    k=pd.read_csv(TOP/'论文正文/第三章/复核资料/资本递推底表.csv')
    n=pd.read_csv(TOP/'论文正文/第三章/复核资料/全国价格与资本形成.csv')
    cap1=cap.rebuild(k,n,t)
    alt.loc[cap1.index,'Capital']=cap1.仅按本省增速补缺的资本
    trv=[];tabs=[]
    for lab,x in [('逐省重训',p),('仅省内增速补缺',alt)]:
        tr=cut(x,t)
        ref=peer(tr,t).values
        last=q5(vyear(tr,t-1));ids=vyear(tr,t-1).index
        if lab=='逐省重训':pre,old=leaving_one(t,p,ext)
        else:
            ls,dr,old,*_=model.components(tr,t,ext,dual=False);pre={**ls,**dr}
        start,same=score_lags(tr,t)
        forecasts={}
        for k in names:
            if k in LEV:
                q=last*np.exp(pre[k])
                forecasts[k]=score5(q,ref)
            else:forecasts[k]=start+pre[k]
        forecasts['上年重算']=start;forecasts['上轮得分']=old
        actual=oldalgo.derive(x,t)
        assert list(ids)==actual.province.to_list()
        for k,v in forecasts.items():
            z=pd.DataFrame({'province':ids,'year':t,'方法':k,'预测得分':v,'上年分':start,'同前沿上年分':same,'上轮当年核算分':old,'核算得分':actual.核算得分.values})
            tabs.append(oldalgo.classify(z).assign(检查=lab))
            if k in LEV:
                e=100*(pre[k]-growth(x,t))
                for i,pn in enumerate(ids):trv.append([lab,t,pn,k,*abs(e[i])])
    return pd.concat(tabs,ignore_index=True),trv
def parts(t):
    p=mainx();ref=peer(cut(p,t),t).values
    f=read('封存五项');f=f[f.year==t].set_index(['province','方法'])
    s=read('效率逐项');s=s[s.year==t].set_index(['province','方法'])
    data=[]
    for pn in vyear(p,t).index:
        v={k:f.loc[(pn,k),PCOL[:5]].values.astype(float)for k in ['R','Q','G','N']}
        target=s.loc[(pn,'Q'),'核算得分']
        cache={}
        for a,k in [('R','Q'),('G','Q'),('N','Q')]:
            vals=[]
            for y in np.where(core.mask,v[k],v[a]):
                key=tuple(y)
                if key not in cache:cache[key]=score5(y[None,:],ref)[0]
                vals.append(abs(cache[key]-target))
            assert abs(vals[0]-s.loc[(pn,a),'绝对误差'])<1e-8 and abs(vals[-1]-s.loc[(pn,k),'绝对误差'])<1e-8
            data.append([pn,t,a,k,vals[0],vals[31],vals[0]-vals[31],*phi(-np.asarray(vals))])
    return data
def run():
    with ProcessPoolExecutor(max_workers=4)as pool:
        tests=list(pool.map(one,MAIN))
        ps=list(pool.map(parts,MAIN))
    df=pd.concat([k for k,v in tests],ignore_index=True)
    df['名称']=df.方法.map(FLAG)
    dump(df,'重训与换资本逐省年',AUD)
    dump(pd.concat([ev.stats(q).assign(检查=m)for m,q in df.groupby('检查')]),'重训与换资本')
    a=pd.DataFrame([r for k,v in tests for r in v],columns=['检查','年份','省份','方法']+TARGETS)
    dump(a,'重训与换资本分项误差',AUD)
    dump(a.groupby(['检查','方法'])[TARGETS].mean().reset_index(),'重训与换资本分项均值')
    c=pd.DataFrame([r for z in ps for r in z],columns=KEY+['起点','终点','起点误差','终点误差','得分误差减少']+TARGETS)
    assert np.max(abs(c[TARGETS].sum(axis=1)-c.得分误差减少))<1e-8
    dump(c,'联动贡献逐省年',AUD)
    cols=['起点误差','终点误差','得分误差减少']+TARGETS
    vc=c.groupby('起点')[cols].mean().reset_index().assign(year=0)
    dump(pd.concat([vc,c.groupby(['year','起点'])[cols].mean().reset_index()]),'联动贡献')
    print(vc.round(7).to_string(index=False))
if __name__=='__main__':run()
