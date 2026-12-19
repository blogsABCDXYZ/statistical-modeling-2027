"""独立重数同年严格反转，检查预测误差和版本变更，输出简表。"""
from 重算 import *
def run():
    new=lambda n:read(n,V)
    lx=lambda n:read(n,V/'低碳信息')
    sx=lambda n:read(n,V/'稳健性')
    z=panel().copy()
    assert z.index.is_unique and z.能耗原表.sum()==295
    np.testing.assert_allclose(z.过程修订Mt+z.燃烧Mt,z.属地修订Mt,atol=1e-7,rtol=0)
    cols=['燃烧Mt','过程Mt','过程修订Mt','属地Mt','属地修订Mt','原全社会','全社会修订','过程处置','能耗处置']
    q=z[(z.过程Mt!=z.过程修订Mt)|(z.原全社会!=z.全社会修订)]
    write(q[cols].reset_index(),'四处变动')
    for var in ['原全社会','全社会修订']:
        z[var+'同比']=z.groupby(level='province')[var].pct_change()
    z['标记']=np.select([~z.能耗原表,(z.原全社会!=z.全社会修订),z.原全社会同比.abs()>=.1],
        ['无总量原表','山东连续版替换','原表变动达到10%，保留并整省排除检验'],'保留')
    write(z[['原全社会','全社会修订','原全社会同比','全社会修订同比','标记','能耗来源','能耗版年','能耗表号','能耗行列','能耗知网表号','能耗本地相对路径','能耗网址']].reset_index(),'能耗版本与异常')
    v=lx('得分和名次').query("规模=='VRS'").set_index(K)
    old=read('得分和名次',ORIG/'低碳信息').query("规模=='VRS'").set_index(K)
    np.testing.assert_allclose(v.A,old.A,atol=1e-8,rtol=0)
    v=v[['A','A排名','B','B排名','C','C排名']].copy()
    v['修订前C']=old.C;v['修订前C排名']=old.C排名
    for nm in ['A','B','修订前C']:
        v['C减'+nm]=v.C-v[nm]
        v['C较'+nm+'名次上升']=v[nm+'排名']-v.C排名
    assert (v.C减修订前C.abs()>1e-8).sum()==4 and (v.C较修订前C名次上升!=0).sum()==2
    write(v.reset_index(),'270省年得分排名对比')
    a=sx('同样本历史逐项')
    b=sx('同样本预测逐项')
    assert not a.duplicated(['试验','能源']+K).any() and not b.duplicated(['试验','能源','方法']+K).any()
    assert b.year.max()==2022 and (b.训练截至==b.year-1).all()
    ab=b[b.能源.eq(TT)].pivot(index=K+['方法'],columns='试验',values='预测分')
    # 江西末年修订只可改变核算目标，不能进入任何拟合。
    for l,u in [('原版','仅改江西'),('仅调山东','完整')]:
        np.testing.assert_allclose(ab[l],ab[u],atol=1e-9,rtol=0)
    hist=sx('同样本反转').set_index(['试验','能源'])
    pred=sx('同样本预测').set_index(['试验','能源','方法'])
    rows=[]
    for (label,k),d in a.groupby(['试验','能源']):
        rec={'试验':label,'方案':dict(zip(SCHEMES,'ABC'))[k],'省数':d.province.nunique(),'均分':d.F.mean()}
        pts=np.vstack([p[['B','E','F']].values[i]-p[['B','E','F']].values[j] for _,p in d.groupby('year') for i,j in [np.triu_indices(len(p),1)]])
        assert (abs(pts)>1e-8).all()
        rec['同年省对']=len(pts)
        for nm,i,j in [('一般至清单',0,2),('一般至等比',0,1),('等比至清单',1,2)]:
            rec[nm]=sum(pts[:,i]*pts[:,j]<0)
            if nm!='一般至等比': assert rec[nm]==hist.loc[(label,k),nm]
        rec['反转占比']=rec['等比至清单']/len(pts)
        if k==TT:rec['仅燃烧至清单']=hist.loc[(label,k),'过程改序']
        for method,g in b[(b.试验==label)&(b.能源==k)].groupby('方法'):
            err=abs(g.预测分-g.实绩分).mean()
            assert len(g)==rec['省数']*5 and abs(err-pred.loc[(label,k,method),'得分MAE'])<1e-9
            rec[method]=err
        rec['R相对D改善']=1-rec['R']/rec['D']
        rec['N相对R改善']=1-rec['N']/rec['R']
        rec['Q相对R改善']=1-rec['Q']/rec['R']
        rows.append(rec)
    res=pd.DataFrame(rows).sort_values(['方案','试验'])
    write(res,'结论敏感性总表')
    print(res[res.方案.eq('C')][['等比至清单','R相对D改善','N相对R改善','Q相对R改善']].agg(['min','max']))
    d=new('预测与实绩逐项')
    assert len(d)==41850
    p=new('预测全方法')
    ids=['能源','规模','评分','方法']
    np.testing.assert_allclose(d.assign(差=abs(d.预测分-d.实绩分)).groupby(ids).差.mean().sort_index(),p.set_index(ids).得分MAE.sort_index(),atol=1e-9,rtol=0)
    s=new('主要预测结果')
    o=read('主要预测结果',ORIG).query('能源==@TT')
    t=pd.concat([s.assign(方案=s.能源.map(dict(zip(SCHEMES,'ABC')))),o.assign(方案='修订前C')])
    write(t[['方案','方法','名称','省年','得分MAE','名次MAE','实降','判降','降命中','误报','漏报','方向正确率']],'预测对比简表')
    assert len(sx('重训换资本逐项'))==13500 and len(sx('单项替回仅诊断'))==9000
    print('独立验收通过。',len(res),'组重估，',len(p),'组预测，',len(v),'省年。')
if __name__=='__main__':run()
