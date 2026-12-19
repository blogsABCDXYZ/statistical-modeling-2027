"""从能源清单计算 E 与煤比重，从排放清单直接读 C。分期校验系数从不进入面板。"""
from 清单取数 import R,D,SRC,QA,keys,ref,P,dump,pd,np,extract
from pathlib import Path
import warnings
TCE=.292712
def quantities(X,N,A,H):
    # 唯一输入为能源表，实物量分开处理。第16类终端全扣，不重复扣减发电供热。
    denom=X[:,21:26].sum(1)
    prop=np.divide(N,denom,out=np.zeros_like(N),where=denom>0)
    base=X.copy()
    base[:,21:26]*=1-prop[:,None,:]
    base[:,38]+=A+H
    simple=np.maximum(base,0)
    q=simple.copy()
    q[:,:,15]=0.
    q[:,38,15]=np.maximum(A[:,15]+H[:,15],0)
    return q,simple
def calibration(q,c,yr):
    # 仅用于数据核验，绝不反推年度能耗。只接收2013—2017年输入。
    assert max(yr)==2017 and min(yr)==2013 and len(yr)==150
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",category=RuntimeWarning)
        ratio=np.divide(c,q,out=np.full_like(q,np.nan),where=(q>1e-6)&(c>1e-8))
        coef=np.nanmedian(ratio,axis=0)
        raw=coef.copy()
        # 5至17品种，早期可观测的同行业间系数近似一致。缺失的行业用该燃料跨行业中位数。
        for j in range(4,17):
            assert np.nanmax(coef[:,j])-np.nanmin(coef[:,j])<1e-7
            coef[:,j]=np.where(np.isnan(coef[:,j]),np.nanmedian(coef[:,j]),coef[:,j])
        # 煤炭1至4列的行业相对比值从有数据的行业中恢复，仅对缺格使用。
        s=np.nanmedian(coef[:,:4]/np.nanmedian(coef[:,:4],axis=0),axis=1)
        for j in range(4):
            coef[:,j]=np.where(np.isnan(coef[:,j]),s*np.nanmedian(coef[:,j]/s),coef[:,j])
    return coef,raw,np.isfinite(ratio).sum(axis=0)
def calc():
    d=pd.read_csv(SRC/'原始燃烧与过程拆分.csv')
    pars=pd.read_csv(ref/'燃料参数.csv')
    h=pars.每原单位PJ.values
    k=h*pars.吨碳每TJ.values*44/12/1000
    M=np.load(QA/'工作簿核验缓存.npz')
    X,C,N,A,H=[M[t] for t in 'XCNAH']
    assert X.shape==C.shape==(330,47,17)
    assert np.allclose(C.sum((1,2)),d.原始燃烧Mt,atol=1e-7,rtol=0)
    assert np.allclose(d.原始燃烧Mt,d.范围1合计Mt-d.过程Mt,atol=1e-7,rtol=0)
    Q,Q2=quantities(X,N,A,H)
    q=Q.sum(1);q2=Q2.sum(1);c=C.sum(1)
    old=np.maximum(X.sum(1)-N,0)+np.maximum(A+H,0)
    # 验证旧口径与既有省年底表、逐燃料量均相符
    for label,qty in [('旧',old),('匹配',q),('取消第16类全扣',q2)]:
        z=qty*h/TCE
        d[label+'E']=z.sum(1)
        d[label+'es']=z[:,:8].sum(1)/z.sum(1)
        d[label+'固定因子C']=qty@k
    hist=pd.read_csv(ref/'省年核对输入.csv').set_index(keys).loc[d.set_index(keys).index]
    for col,col0 in [('旧E','energy_total'),('旧es','es'),('旧固定因子C','Carbon'),('原始燃烧Mt','清单C')]:
        assert np.allclose(d[col],hist[col0],atol=1e-7,rtol=1e-10),col
    check=pd.read_csv(R/'数据审计/源表追核/全期燃料追核.csv').set_index(keys+['序号'])
    T=d.year<=2017
    coef,raw,n=calibration(Q[T],C[T],d.year[T])
    assert not np.any(np.isnan(coef)&(Q.max(0)>1e-9))
    assert not np.any(np.isnan(coef)&(Q2.max(0)>1e-9))
    cc=np.nan_to_num(coef)
    dump(pd.DataFrame([[j+4,b+1,pars.品种[b],int(n[j,b]),raw[j,b],coef[j,b]] for j,b in np.ndindex(coef.shape)],columns=['能源表行','序号','品种','校准正值样本','直接中位比','核验用每原单位Mt']),QA/'早期单位排放关系_不入面板.csv')
    err=Q*cc-C
    err2=Q2*cc-C
    def annual_err(label,e,q0):
        d[label+'排放差Mt']=e.sum((1,2))
        d[label+'相对差百分比']=d[label+'排放差Mt']/d.原始燃烧Mt*100
        d[label+'部门绝对差之和Mt']=np.abs(e).sum((1,2))
        d[label+'品种绝对差之和Mt']=np.abs(e.sum(1)).sum(1)
        d[label+'部门超差格']=(np.abs(e)>1e-7).sum((1,2))
        d[label+'部门零正不一致']=((q0>1e-9)!=(C>1e-9)).sum((1,2))
    annual_err('旧文献',err,Q)
    annual_err('取消全扣',err2,Q2)
    d['E调整百分比']=100*(d.匹配E/d.旧E-1)
    d['C调整百分比']=100*(d.原始燃烧Mt/d.旧固定因子C-1)
    d['时期']=np.select([d.year<=2017,d.year<=2022],['识别期','跨年复核'],'2023压力')
    d['核对标志']=np.select([d.year.eq(2023),d.旧文献部门超差格.gt(0)],['跨版，排放与能源边界待核','部门有差异'],'未见超过阈值的部门差异')
    dump(d,QA/'清单省年核对.csv')
    details=pd.DataFrame([[d.province[i],int(d.year[i]),j+4,j+5,b+1,pars.品种[b],Q[i,j,b],Q2[i,j,b],C[i,j,b],err[i,j,b],err2[i,j,b]] for i,j,b in zip(*np.where((abs(err)>1e-7)|((Q>1e-9)!=(C>1e-9))))],columns=keys+['能源表行','排放表行','序号','品种','文献实物量','取消全扣量','清单Mt','文献量配早期系数差Mt','取消全扣配早期系数差Mt'])
    dump(details,QA/'部门量值或零正差异明细.csv')
    z=d.loc[d.index.repeat(17),keys+['sheet']].reset_index(drop=True)
    z['序号']=np.tile(np.arange(1,18),330)
    z['品种']=np.tile(pars.品种,330);z['原单位']=np.tile(pars.原单位,330)
    z['热值PJ每原单位']=np.tile(h,330)
    for col,v in [('终端',X.sum(1)),('五行业终端',X[:,21:26].sum(1)),('非能源',N),('火电',A),('供热',H),('旧燃烧量',old),('文献燃烧量',q),('取消全扣量',q2),('文献量折标万吨',q*h/TCE),('旧固定因子Mt',old*k),('原始燃烧Mt',c),('文献量与早期系数差Mt',err.sum(1)),('取消全扣与早期系数差Mt',err2.sum(1)),('旧文献零正差格',((Q>1e-9)!=(C>1e-9)).sum(1)),('取消全扣零正差格',((Q2>1e-9)!=(C>1e-9)).sum(1))]:
        z[col]=v.ravel()
    cmp=check.loc[z.set_index(keys+['序号']).index]
    assert np.allclose(cmp.文献分配量,z.文献燃烧量,rtol=0,atol=1e-7)
    assert np.allclose(cmp.原排放Mt,z.原始燃烧Mt,rtol=0,atol=1e-7)
    dump(z,QA/'17类燃料逐项核验.csv')
    z['文献量与早期系数差绝对值Mt']=z.文献量与早期系数差Mt.abs()
    z['原清单为正而旧量为零']=((z.原始燃烧Mt>1e-9)&(z.旧燃烧量<=1e-9)).astype(int)
    z['原清单为零而旧量为正']=((z.原始燃烧Mt<=1e-9)&(z.旧燃烧量>1e-9)).astype(int)
    z['原清单为正而文献量为零']=((z.原始燃烧Mt>1e-9)&(z.文献燃烧量<=1e-9)).astype(int)
    z['原清单为零而文献量为正']=((z.原始燃烧Mt<=1e-9)&(z.文献燃烧量>1e-9)).astype(int)
    sums=z.groupby(['year','序号','品种','原单位'],as_index=False)[list(z.columns[7:])].sum()
    dump(sums,QA/'分品种年度清单核对.csv')
    ss=[]
    for y,t in d.groupby('year'):
        u=z[z.year==y]
        ss.append([y,t.旧E.sum(),t.匹配E.sum(),t.旧固定因子C.sum(),t.原始燃烧Mt.sum(),t.旧文献部门零正不一致.sum(),t.取消全扣部门零正不一致.sum(),t.旧文献部门超差格.sum(),t.旧文献部门绝对差之和Mt.sum(),t.旧文献品种绝对差之和Mt.sum(),t.旧文献排放差Mt.abs().sum(),t.旧文献相对差百分比.abs().max(),(t.旧文献排放差Mt.abs()>1e-6).sum(),(t.旧文献相对差百分比.abs()>5).sum(),t.取消全扣相对差百分比.abs().max(),*list(u.iloc[:,-4:].sum())])
    annum=pd.DataFrame(ss,columns=['year','旧E','匹配E','旧固定因子Mt','原始燃烧Mt','旧文献部门零正差','取消全扣部门零正差','部门超差格','部门绝对差之和Mt','品种绝对差之和Mt','各省绝对差之和Mt','最大省级相对差百分比','省级超差数','省级差超5%数','取消全扣最大省级相对差百分比',*z.columns[-4:]])
    dump(annum,QA/'清单年度核验汇总.csv')
    print(annum[['year','部门超差格','各省绝对差之和Mt','最大省级相对差百分比','省级超差数']].round(6).to_string(index=False))
    return d
if __name__=='__main__':calc()
