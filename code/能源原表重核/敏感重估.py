"""改口径、改版本和移出低等级数据的整省重估。先复现两套30省正式结果，再应用到可变样本。"""
from 重跑 import *
from 分项对照 import ranks
from 公共 import read
from 共用 import years
SC=REPORT/'敏感性'
MAIN=pd.read_csv(REPORT/'330省年能源底表.csv')
XWEAK=('湖南','新疆')
NOSEC=tuple(sorted(MAIN[~MAIN.原表可核].province.unique()))
JOBS=[('完整',BR,()),('完整',TO,()),('剔除湘新',BR,XWEAK),('剔除湘新',TO,XWEAK),
      ('十一年原表省',BR,NOSEC),('十一年原表省',TO,NOSEC),
      ('剔除北京',BR,('北京',)),('剔除北京',TO,('北京',)),
      ('剔除晋吉琼',BR,('山西','吉林','海南')),('剔除晋吉琼',TO,('山西','吉林','海南'))]
JOBS += [(v,v,()) for v in ['全国优先','上轮历史','湖南新版增速','新疆约数低','新疆约数高','冲突旧版','地方优先','山西新版顺推','晋湘新版顺推']]
TARGETS=['D','R','M','N','G','Q','上年重算']
def branch(x,k):
    b=core.period(x,2014,2022).reset_index()
    v=data.batch(b,'VRS',data.FORMS,ext=False)
    if k==BR:v['G']=v.E
    else:
        g=b.copy()
        g['Carbon']=input_data(BR).loc[pd.MultiIndex.from_frame(g[KEY])].energy_total.to_numpy()
        v['G']=data.batch(g,'VRS',['F'],ext=False).F
    v['G名次']=ranks(v,'G')
    return v
def forecast(x,last_year=2023):
    # t期实绩只有在得到当期预测之后才会进入本轮评分和下一轮历史。
    n=len(vyear(x,2014));ext=external()
    xs=[];ys=[];delta=[];errors=[];out=[]
    for t in range(2015,last_year+1):
        h=cut(x,t);z=vyear(h,t-1);ids=z.index
        last=data.arr(z)
        ref0=h.loc[years(h)>=2014,core.fields];ref=ref0.to_numpy()
        ix=np.flatnonzero(years(ref0)==t-1)
        assert np.array_equal(ref[ix],last) and len(ref)==(t-2014)*n and years(h).max()==t-1
        pre=np.array([core.sb(ref[i],np.delete(ref,i,axis=0)) for i in ix])
        F=design(z)
        if t>2015:
            X=np.vstack(xs);Y=np.vstack(ys);L=np.concatenate(delta)[:,None]
            assert len(L)==len(X)==len(Y)==(t-2015)*n
            R=core.fit_pred(X,Y,F)
        if t>=2018:
            assert len(errors)==t-2016
            M=np.tile(np.median(Y,axis=0),(n,1))
            macro=ext.at[t]
            N=R.copy();N[:,2]=macro
            yr=Y[-3*n:,2].reshape(3,n)
            loc=.5*np.median(yr-np.median(yr,axis=1)[:,None],axis=0)
            G=R.copy();G[:,2]=macro+loc
            cov=np.cov(np.vstack(errors).T,ddof=1)
            proj=.5*cov[:,2]/cov[2,2];proj[2]=1
            Q=R+(G[:,2]-R[:,2])[:,None]*proj[None,:]
            forecasts={'D':(pre+core.fit_pred(X,L,F).ravel(),None),'上年重算':(pre,None)}
            for name,p in zip(['R','M','N','G','Q'],[R,M,N,G,Q]):
                vals=core.recover(last,p)
                forecasts[name]=(core.frozen(vals,ref),vals[:,4])
        actual=vyear(x,t)
        y=core.frozen(data.arr(actual),ref)
        if t>=2018:
            for name,(fit,c) in forecasts.items():
                out.append(pd.DataFrame(dict(province=ids,year=t,方法=name,预测分=fit,实绩分=y,上年分=pre,
                         预测排放=c if c is not None else np.nan,燃烧排放=actual.Carbon.values,训练截至=t-1,训练行数=len(Y),参照行数=len(ref))))
        if t==last_year:break
        delta.append(y-pre);xs.append(F);ys.append(growth(x,t))
        if t>2015:errors.append(ys[-1]-R)
    return pd.concat(out,ignore_index=True)
def runjob(z):
    label,k,drop=z
    x=input_data(k)
    x=x[~x.index.get_level_values('province').isin(drop)].sort_index()
    n=len(vyear(x,2014))
    assert n==30-len(drop) and len(x)==n*11
    v=branch(x,k);u=forecast(x)
    if label=='完整':
        r=read('共同前沿明细',one_table(k)).query("规模=='VRS'").set_index(KEY).sort_index()
        assert (r[['B','E','G','F']]-v.set_index(KEY)[['B','E','G','F']]).abs().max().max()<1e-7
        old=read('全体预测',one_table(k)).query("规模=='VRS' and 评分=='F' and 方法 in @TARGETS")
        order=KEY+['方法']
        old=old.set_index(order).sort_index()
        new=u.set_index(order).sort_index()
        assert old.index.equals(new.index)
        cols=['实绩分','预测分','上年分']
        assert (old[cols]-new[cols]).abs().max().max()<1e-7
    out=dict(试验=label,取数=k,能源=BR if k==BR else TO,规模='VRS',评分='F',样本省数=n,剔除='、'.join(drop))
    v=v.assign(**out);u=u.assign(**out)
    print('通过',label,k,n,flush=True)
    return v,u
def evaluate(results):
    histories=[];pred=[];detail=[]
    full=pd.concat([v for v,u in results],ignore_index=True)
    for v,u in results:
        tag={m:v.iloc[0][m] for m in ['试验','取数','能源','样本省数','剔除']}
        k=tag['能源'];n=int(tag['样本省数'])
        b=full[(full.取数==k)&(full.试验=='完整')]
        br=full[(full.试验==tag['试验'])&(full.能源==BR)]
        if not len(br):br=full[(full.试验=='完整')&(full.能源==BR)]
        assert len(br)==len(v)==9*n
        ix=['year','province']
        h=v.merge(b[ix+['F','F名次']],on=ix,suffixes=('','全'),validate='1:1')
        a=v.merge(br[ix+['F','F名次']],on=ix,suffixes=('','燃'),validate='1:1')
        # 移出省后只在相同剩余省份中重排旧分数。
        prev=ranks(h,'F全')
        i,j=tri(v);E,G,F=[diff(v,i,j,c) for c in 'EGF']
        g=v.sort_values(KEY).copy()
        up=g.groupby('province').F.diff()>0
        cu=g.groupby('province').Carbon.diff()>0
        ci=(g.Carbon/g.GDP_constant).groupby(g.province).diff()>0
        histories.append(dict(**tag,**paths(v),等比至燃烧=sum(E!=G),其中燃烧可复现=sum((E!=F)&(G==F)),燃烧至清单=sum(F!=G),
             均分=v.F.mean(),相对完整同口径分差绝对均值=abs(h.F-h.F全).mean(),相对完整同口径最大绝对分差=abs(h.F-h.F全).max(),
             相对完整同口径位差均值=abs(prev-h.F名次).mean(),相对完整同口径名次变化=sum(prev!=h.F名次),
             相对同省集燃烧分差绝对均值=abs(a.F-a.F燃).mean(),相对同省集燃烧位差均值=abs(a.F名次-a.F名次燃).mean(),
             相对同省集燃烧最大位差=abs(a.F名次-a.F名次燃).max(),能碳相关=v.energy_total.corr(v.Carbon),
             得分上升=sum(up),同升排放=sum(up&cu),三项同升=sum(up&cu&ci)))
        for yr,sd in (('2018至2022',u[u.year<2023]),('2023压力检验',u[u.year==2023])):
            d,s,_=ev.measure(sd.copy(),yr)
            score=(sd.预测排放/sd.燃烧排放-1).abs().groupby(sd.方法).mean()
            s['排放MAPE']=s.方法.map(score)
            pred.append(s.assign(**tag))
            detail.append(d)
    write(pd.DataFrame(histories),'同省集历史对照',SC)
    write(pd.concat(pred,ignore_index=True),'各方案预测比较',SC)
    write(full[KEY+['试验','能源','取数','样本省数','B','E','G','F','F名次']],'各方案逐省年',SC)
    write(pd.concat(detail,ignore_index=True),'各方案逐年回测',SC)
    print('版本与样本敏感性通过',len(results))
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:evaluate(list(pool.map(runjob,JOBS)))

