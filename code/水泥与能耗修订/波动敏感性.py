"""对照原阈值、修订面板和较宽口径。筛查系事后诊断，不作为真实预测时的选样规则。"""
from 重算 import V,ROOT,K,read,write,inputs,BR,TT,t,sn,r,np,pd
S=V/'异常复核'
def trials():
    v=read('300省年修订账本',V).sort_values(K)
    before=v.groupby('province').原全社会.pct_change(fill_method=None)
    after=v.groupby('province').全社会修订.pct_change(fill_method=None)
    carbon=v.groupby('province').属地修订Mt.pct_change(fill_method=None)
    ratio=(1+carbon)/(1+after)-1
    def group(mask):return tuple(sorted(v[mask].province.unique()))
    def robust(x):
        diff=(x-x.median()).abs()
        return .67448975*diff>3.5*diff.median()
    no=v.能耗原表.eq(False)
    return {
        '完整':(), '移出原10%组':group(abs(before)>=.10),
        '移出现10%组':group(abs(after)>=.10),
        '移出现8%组':group(abs(after)>=.08),
        '移出现10%及缺表组':group((abs(after)>=.10)|no),
        '移出碳能比稳健偏离组':group(robust(ratio)),
        '移出能耗或排放10%组':group((abs(after)>=.10)|(abs(carbon)>=.10)),
        '陕西用2024版连续段':()
    }
def paired(x,omit=False):
    """另算 D/R。仅在18省压力情景中，两法同步删去不可定义的2015海南训练行。"""
    rows=[];xx=[];ys=[];deltas=[]
    for y in range(2015,2023):
        h=r.cut(x,y); last=r.vyear(h,y-1)
        ref0=h.loc[sn.years(h)>=2014,r.core.fields];ref=ref0.to_numpy()
        ix=np.flatnonzero(sn.years(ref0)==y-1)
        assert np.array_equal(ref[ix],r.data.arr(last))
        valid=np.ones(len(last),dtype=bool)
        if omit and y==2015:
            valid=last.index!='海南'
            assert sum(~valid)==1
            i=ix[~valid][0]; other=np.delete(ref,i,axis=0)
            # VRS下其他点的最小排放已超过本省的三倍，归一化分母必为非正。
            assert min(other[:,4]/ref[i,4])>3
            try:r.core.sb(ref[i],other)
            except RuntimeError as err:
                if 'infeasible' not in str(err).lower():raise
            else:raise AssertionError('预期出现无可行解')
        pre=np.array([r.core.sb(ref[i],np.delete(ref,i,axis=0)) for i in ix[valid]])
        feat=sn.design(last)[valid]
        if y>=2018:
            X=np.vstack(xx);Y=np.vstack(ys);L=np.concatenate(deltas)[:,None]
            assert len(X)==len(Y)==len(L)==(y-2015)*len(last)-int(omit)
            direct=pre+r.core.fit_pred(X,L,feat).ravel()
            pred=r.core.recover(r.data.arr(last),r.core.fit_pred(X,Y,feat))
            split=r.core.frozen(pred,ref)
        actual=r.core.frozen(r.data.arr(r.vyear(x,y))[valid],ref)
        if y>=2018:
            rows.append(pd.DataFrame(dict(province=last.index,year=y,训练截止=y-1,训练行数=len(X),实绩=actual,D=direct,R=split)))
        xx.append(feat);ys.append(r.growth(x,y)[valid]);deltas.append(actual-pre)
    out=pd.concat(rows,ignore_index=True)
    assert len(out)==len(last)*5 and out.notna().all().all()
    return out

def calc(job):
    label,drop,k=job
    x=inputs(k)
    if label=='陕西用2024版连续段' and k==TT:
        u=read('1_全部候选值和取舍',ROOT/'数据审计/能源原表重核')
        z=u.query("province=='陕西' and 版年==2024 and 表号=='7-1' and 2018<=year<=2022").set_index(K).sort_index()
        assert list(z.值)==[12900.38,13478.06,13512.26,14515.23,16099.28]
        x.loc[z.index,'energy_total']=z.值
    x=x.loc[~x.index.get_level_values('province').isin(drop)].sort_index()
    m=30-len(drop)
    hist=sn.branch(x,k).sort_values(K)
    assert len(hist)==m*9 and not hist.duplicated(K).any()
    gap=label=='移出现8%组'
    if not gap:
        f=sn.forecast(x,last_year=2022)
        assert len(f)==m*5*len(sn.TARGETS)
        assert (f.训练截至==f.year-1).all() and (f.参照行数==m*(f.year-2014)).all()
        assert (f.训练行数==m*(f.year-2015)).all()
        assert not f.duplicated(K+['方法']).any()
        err=f.assign(差=(f.实绩分-f.预测分).abs()).groupby('方法').差.mean()
    if gap or label=='完整':
        extra=paired(x,gap)
        if gap:
            write(extra,'18省仅D与R_'+k,S)
            err=pd.Series(dict(M=np.nan,N=np.nan,Q=np.nan,D=(extra.D-extra.实绩).abs().mean(),R=(extra.R-extra.实绩).abs().mean()))
        else:
            for method in ['D','R']:
                prev=f[f.方法==method].set_index(K).sort_index()
                np.testing.assert_allclose(extra.set_index(K).sort_index()[['实绩',method]],prev[['实绩分','预测分']],atol=1e-8,rtol=0)
    i,j=r.tri(hist)
    assert len(i)==m*(m-1)//2*9
    df=hist[['B','E','F']].to_numpy()
    ab=df[i]-df[j]
    assert np.min(np.abs(ab))>1e-8
    flags=np.sign(ab)
    a,b,c=flags.T
    rev=int((b!=c).sum())
    item=dict(样本=label,方案='A' if k==BR else 'C',省数=m,排除省份='、'.join(drop),同年省对=len(i),一般至清单=int((a!=c).sum()),一般至等比=int((a!=b).sum()),等比至清单=rev,反转率=rev/len(i),D=err.D,R=err.R,M=err.M,N=err.N,Q=err.Q,R较D降低=1-err.R/err.D)
    item['回测说明']='仅D和R，各剔除2015年海南训练行1条，测试集完整' if gap else '原有规则'
    if label in ('完整','移出原10%组'):
        p=read('结论敏感性总表',V)
        name='完整' if label=='完整' else '剔除绝对增降超10%的八省'
        prev=p[(p.试验==name)&(p.方案==item['方案'])].iloc[0]
        for col in ['一般至清单','一般至等比','等比至清单','D','R','M','N','Q']:
            assert abs(prev[col]-item[col])<1e-8
    print(label,k,m,rev,flush=True)
    return item
if __name__=='__main__':
    with t.ProcessPoolExecutor(max_workers=7) as pool:
        records=list(pool.map(calc,[(l,d,k) for l,d in trials().items() for k in [BR,TT]]))
    out=pd.DataFrame(records)
    write(out,'重建前沿与回测',S)
    halves=[]
    label='移出能耗或排放10%组'
    for k,name in [(BR,'A'),(TT,'C')]:
        x=inputs(k)
        g=paired(x[~x.index.get_level_values('province').isin(trials()[label])].sort_index())
        g['方案']=name
        g['直接误差']=abs(g.D-g.实绩)
        g['分步误差']=abs(g.R-g.实绩)
        g['分步减直接']=g.分步误差-g.直接误差
        ref=out[(out.样本==label)&(out.方案==name)].iloc[0]
        np.testing.assert_allclose(g[['直接误差','分步误差']].mean(),[ref.D,ref.R],rtol=0,atol=1e-8)
        halves.append(g)
    write(pd.concat(halves,ignore_index=True),'极端剔除15省逐项复算',S)
