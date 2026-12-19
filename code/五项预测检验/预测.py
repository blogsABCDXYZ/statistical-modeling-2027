"""先预测再取目标值。预测和选权函数只接受截至上一年的小面板。"""
from 共用 import *
def learner(x,t):
    assert years(x).max()==t-1 and len(x)==(t-2013)*30 and t>=2016
    G=np.stack([growth(x,s) for s in range(2015,t)])
    X=np.vstack([design(vyear(x,s-1)) for s in range(2015,t)])
    Y=G.reshape(-1,5)
    test=design(vyear(x,t-1))
    assert len(X)==len(Y)==30*(t-2015)
    pred=core.fit_pred(X,Y,test)
    return np.stack([np.tile(np.median(Y,axis=0),(30,1)),np.zeros((30,5)),G[-3:].mean(0),G[-1],pred]),X,Y,test
def calibrate(x,t):
    assert years(x).max()==t-1 and t>=2018
    per=[];log=[];audit=[]
    for s in range(2016,t):
        tr=cut(x,s)
        a,xt,yt,zt=learner(tr,s)
        y=growth(x,s)
        per.append(np.abs(a-y).mean(1))
        audit.append(dict(预测年=t,内层验证年=s,内层训练首年=2015,内层训练末年=years(tr).max(),训练行=len(xt),最晚特征年=s-1,验证行=30,趋势可用年=min(3,s-2015)))
        for i,k in enumerate(SEEDS):
            for j,targ in enumerate(TARGETS):
                log.append(dict(预测年=t,内层验证年=s,基础量=targ,候选=k,平均绝对对数误差百分数=per[-1][i,j]*100))
    loss=np.array(per).mean(0)
    inv=1/np.maximum(loss,1e-8)
    w=.5*(inv/inv.sum(0))+.5/len(SEEDS)
    h=(loss<=loss.min(0)+1e-12).argmax(axis=0)
    assert np.allclose(w.sum(0),1) and w.min()>=.1-1e-10 and w.max()<=.6+1e-10
    return loss,w,h,log,audit
def direct_train(x,t):
    rows=[];prior_real=None
    for sy in range(2015,t):
        past=cut(x,sy)
        pr=prior(past,sy)
        truth=core.frozen(vyear(x,sy)[core.fields].to_numpy(),peer(past,sy).to_numpy())
        rows.append(truth-pr)
        prior_real=truth
    return np.concatenate(rows)[:,None],prior_real
def predict(x,t):
    assert years(x).max()==t-1 and list(x.index.levels[1])==list(range(2013,t))
    loss,w,h,log,audit=calibrate(x,t)
    if t==2018:w0,h0=w,h
    else:_,w0,h0,_,_=calibrate(cut(x,2018),2018)
    v,X,Y,T=learner(x,t)
    z=dict(zip(SEEDS,v))
    z['MR']=.5*(z['M']+z['R'])
    z['MRT']=(z['M']+z['R']+z['T'])/3
    z['S']=np.column_stack([z['T'][:,:2],z['MR'][:,2:4],z['M'][:,4]])
    for key,wt,sel in [('',w,h),('18',w0,h0)]:
        z['W'+key]=(v*wt[:,None,:]).sum(0)
        z['H'+key]=np.column_stack([v[idx,:,j] for j,idx in enumerate(sel)])
    assert list(z)==METHODS
    params=[]
    for i,tg in enumerate(TARGETS):
        params.append(dict(预测年=t,基础量=tg,内层首年=2016,内层末年=t-1,内层年数=t-2016,择优=SEEDS[h[i]],冻结择优=SEEDS[h0[i]],
            **{'内层误差'+k:loss[j,i]*100 for j,k in enumerate(SEEDS)},**{'权重'+k:w[j,i] for j,k in enumerate(SEEDS)}))
    last=vyear(x,t-1);base=q5(last)
    ref=peer(x,t).to_numpy()
    pre,reapp=score_lags(x,t)
    obs={}
    levels={k:base*np.exp(y)for k,y in z.items()}
    for k,a in levels.items():
        seen=next((obs[j] for j in obs if np.array_equal(levels[j],a)),None)
        obs[k]=score5(a,ref) if seen is None else seen
    assert max(abs(obs['Z']-reapp))<1e-7
    delta,prev=direct_train(x,t)
    assert delta.shape==(len(X),1)
    obs['分均']=(obs['M']+obs['R'])/2
    obs['直预']=pre+core.fit_pred(X,delta,T).ravel()
    obs['沿分']=pre
    obs['旧分']=prev
    assert list(obs)==SCORES
    # 这里没有任何目标年的真实量。增长与得分在读取目标行之前封存。
    vb=[];sr=[]
    for k,a in levels.items():
        for idx,p in enumerate(last.index):
            vb.append([p,t,k,*z[k][idx],*a[idx],a[idx,3]*a[idx,4]])
    for k,score in obs.items():
        for idx,p in enumerate(last.index):
            sr.append([p,t,k,score[idx],pre[idx],reapp[idx],prev[idx]])
    return (pd.DataFrame(vb,columns=KEY+['方法']+['预测增量'+j for j in TARGETS]+['预测'+j for j in ALL]),
            pd.DataFrame(sr,columns=KEY+['方法','预测得分','上年分','同前沿上年分','上轮当年核算分']),
            pd.DataFrame(params),pd.DataFrame(log),pd.DataFrame(audit))
def do_one(args):
    t,x=args
    return predict(x,t)
def make_preds(x,ys,folder,parallel=True):
    jobs=[(t,cut(x,t))for t in ys]
    if parallel and len(jobs)>1:
        with ProcessPoolExecutor(max_workers=3) as pool:out=list(pool.map(do_one,jobs))
    else:out=[do_one(j)for j in jobs]
    for name,d in zip(['封存_预测量','封存_得分','逐项选法与权重','内层逐年损失','内层时间清单'],zip(*out)):
        save(pd.concat(d,ignore_index=True),name,folder)
    ds=[folder/(n+'.csv')for n in ['封存_预测量','封存_得分','逐项选法与权重','内层逐年损失','内层时间清单']]
    pd.DataFrame(statrows(ds),columns=['文件','字节','SHA256']).to_csv(folder/'预测文件指纹.csv',encoding='utf-8-sig',index=False)
def derive(x,t):
    row=vyear(x,t);last=vyear(x,t-1);ref=peer(cut(x,t),t).to_numpy()
    actual=q5(row);base=q5(last)
    audit=core.frozen(row[core.fields].to_numpy(),ref)
    assert np.allclose(sbminput(actual),row[core.fields].to_numpy())
    return pd.DataFrame([[p,t,*q,q[3]*q[4],*l,l[3]*l[4],a] for p,q,l,a in zip(row.index,actual,base,audit)],columns=KEY+['核算'+j for j in ALL]+['上期'+j for j in ALL]+['核算得分'])
def classify(y):
    df=y.copy()
    df['名称']=df.方法.map(LABEL)
    for n in ['核算得分','上年分','预测得分','同前沿上年分','上轮当年核算分']:
        df[n+'名次']=df.groupby(['year','方法'])[n].rank(ascending=False)
    df['误差']=df.预测得分-df.核算得分
    df['绝对误差']=abs(df.误差)
    df['名次误差']=abs(df.预测得分名次-df.核算得分名次)
    for k,v in [('',df.上年分),('同前沿',df.同前沿上年分)]:
        df[k+'实际方向']=sign(df.核算得分-v)
        df[k+'预测方向']=sign(df.预测得分-v)
        df[k+'方向命中']=df[k+'实际方向']==df[k+'预测方向']
    df['跨界误判']=(df.核算得分>1+EPS)!=(df.预测得分>1+EPS)
    df['上年超效率']=df.上年分>1+EPS
    df['真实两期跨界']=df.上年超效率!=(df.核算得分>1+EPS)
    df['前五命中']=(df.预测得分名次<=5)&(df.核算得分名次<=5)
    df['名次升降实际']=sign(df.上轮当年核算分名次-df.核算得分名次)
    df['名次升降预测']=sign(df.上轮当年核算分名次-df.预测得分名次)
    return df
def evaluate(x,ys,folder):
    truths=pd.concat([derive(x,t) for t in ys],ignore_index=True)
    pred=get('封存_预测量',folder)
    obs=get('封存_得分',folder)
    assert set(obs.year)==set(ys)
    data=pred.merge(truths,on=KEY,validate='m:1')
    tab=[]
    for j in ALL:
        calc=data['核算'+j]; forecast=data['预测'+j];last=data['上期'+j]
        z=data[KEY+['方法']].copy()
        z['名称']=z.方法.map(LABEL);z['基础量']=j
        z['核算量']=calc;z['预测量']=forecast;z['上期量']=last
        z['实际增长']=np.log(calc/last);z['预测增长']=np.log(forecast/last)
        z['带符号对数误差']=100*np.log(forecast/calc)
        z['绝对对数误差']=abs(z.带符号对数误差)
        z['绝对百分误差']=100*abs(forecast/calc-1)
        tab.append(z)
    z=pd.concat(tab,ignore_index=True)
    df=classify(obs.merge(truths[KEY+['核算得分']],on=KEY,validate='m:1'))
    assert len(df)==len(ys)*30*len(SCORES) and len(z)==len(ys)*30*6*len(METHODS)
    save(z,'分项预测逐项',folder);save(df,'效率名次方向逐项',folder)
    save(truths,'核算值与上期值',folder)
def calc_main():
    p=panel()
    make_preds(p,MAIN,OUT);evaluate(p,MAIN,OUT)
    print('主样本已封存并评分')
def calc_stress():
    p=panel()
    assert (OUT/'预测文件指纹.csv').exists()
    make_preds(p,[2023],TEST)
    # 在2023年预测落盘后才打开含留出的面板
    evaluate(stress(p),[2023],TEST)
    print('跨版本样本已封存并评分')
if __name__=='__main__':
    if '--压力' in sys.argv:calc_stress()
    else:calc_main()
