"""检查修复数据确实进入每一个计算阶段。发布 C 的直接可用 CSV，不更改 A、旧稿或旧实验。"""
from 异常处置 import SOURCES
from 修复底表 import *
import os
NAMES=dict(zip(SCHEMES,'ABC'))
FOLDERS={'上轮':V,**{lab:N/lab for lab in SOURCES}}
def same(x,y,tol=1e-8):np.testing.assert_allclose(x,y,atol=tol,rtol=0)
def countpairs(hist):
    d=np.vstack([z[['B','E','F']].values[i]-z[['B','E','F']].values[j] for _,z in hist.groupby('year') for i,j in [np.triu_indices(len(z),1)]])
    assert (abs(d)>1e-8).all()
    return dict(同年省对=len(d),一般至清单=(d[:,0]*d[:,2]<0).sum(),一般至等比=(d[:,0]*d[:,1]<0).sum(),等比至清单=(d[:,1]*d[:,2]<0).sum())
def validate(folder,label,v):
    history=read('得分和名次',folder/'低碳信息').query("规模=='VRS'").set_index(K).sort_index()
    assert len(history)==270 and history.index.is_unique
    pair=read('改序汇总',folder/'低碳信息').set_index(['能源','规模'])
    checks=[]
    for k in SCHEMES:
        m=folder/'明细'/k
        x=read('实际输入',m).set_index(K).sort_index()
        a=read('实际输入',V/'明细'/BR).set_index(K).sort_index()
        assert x.index.equals(v.index) and np.isfinite(x).all().all() and x.index.is_unique
        assert x.index.get_level_values(1).min()==2013 and x.index.get_level_values(1).max()==2022
        isold=label=='上轮'
        if k!=BR:a['energy_total']=v.全社会修订 if isold else v[SOURCES[label][0]]
        if k==TT:a['Carbon']=v.属地修订Mt if isold else v.修复属地Mt
        pd.testing.assert_frame_equal(x,a,check_exact=True)
        df=read('共同前沿明细',m)
        assert len(df)==540 and df.参照数.eq(269).all()
        for sc,z in df.groupby('规模'):
            z=z.set_index(K).sort_index()
            pd.testing.assert_frame_equal(z[x.columns],x.loc[history.index],check_dtype=False,check_exact=True)
            if sc=='VRS':
                same(history[NAMES[k]],z.F)
                same(history[NAMES[k]+'排名'],z.F.groupby(level='year').rank(ascending=False))
            counts=countpairs(z.reset_index())
            assert counts['同年省对']==3915
            for field,n in counts.items():assert pair.loc[(k,sc),field]==n
        dec=read('变化精确分解',m).set_index(K).sort_index()
        assert len(dec)==240 and dec.index.is_unique
        same(dec.本年正式分,history.loc[dec.index,NAMES[k]])
        same(dec.本年正式分-dec.上年正式分,dec[['人口','资本','实际GDP','能耗','碳能比','参照净贡献']].sum(axis=1),1e-7)
        assert dec.加总残差.abs().max()<1e-7
        for f in ['训练窗口','训练参数','五项组合权重']:
            z=read(f,m)
            if f=='训练窗口':assert ((z.最后训练年<z.误差对应年)&(z.误差对应年<z.预测年)).all()
            if f=='训练参数':assert (z.外部预测发布日期.str[:4].astype(int)<z.预测年).all()
            if f=='五项组合权重':assert (z.内层末年<z.预测年).all()
        checks.append([label,NAMES[k],len(x),len(history),len(dec),dec.加总残差.abs().max(),len(df)])
    perf=read('预测与实绩逐项',folder)
    grp=['能源','规模','评分','方法']
    assert len(perf)==41850 and not perf.duplicated(grp+K).any()
    assert (perf.训练截至==perf.year-1).all() and (perf.训练行数==30*(perf.year-2015)).all()
    assert (perf.参照行数==30*(perf.year-2014)).all() and perf.groupby(grp+['year']).size().eq(30).all()
    assert perf.year.between(2018,2022).all()
    assert np.isfinite(perf[['预测分','实绩分','上年分']]).all().all()
    same((perf.预测分-perf.实绩分).abs(),perf.绝对误差)
    same((perf.实绩分名次-perf.预测分名次).abs(),perf.名次误差)
    allm=read('预测全方法',folder).set_index(grp).sort_index()
    assert len(allm)==279
    same(perf.groupby(grp).绝对误差.mean().sort_index(),allm.得分MAE)
    same(perf.groupby(grp).名次误差.mean().sort_index(),allm.名次MAE)
    assert len(read('重训换资本逐项',folder/'稳健性'))==13500
    assert len(read('单项替回仅诊断',folder/'稳健性'))==9000
    if not isold:
        prior=read('预测与实绩逐项',V)
        sub=lambda t:t[t.能源==BR].set_index(grp+K).sort_index()
        same(sub(prior)[['预测分','实绩分','上年分']],sub(perf)[['预测分','实绩分','上年分']])
        stats=read('同样本反转',folder/'稳健性').set_index(['试验','能源'])
        pr=read('同样本预测逐项',folder/'稳健性')
        ab=read('同样本历史逐项',folder/'稳健性')
        pk=['试验','能源','方法']
        assert (pr.训练截至==pr.year-1).all()
        calc=(pr.实绩分-pr.预测分).abs().groupby([pr[i] for i in pk]).mean().sort_index()
        same(calc,read('同样本预测',folder/'稳健性').set_index(pk).sort_index().得分MAE)
        for idx,z in ab.groupby(['试验','能源']):
            counts=countpairs(z)
            for field in ['等比至清单','一般至清单','同年省对']:assert counts[field]==stats.loc[idx,field]
    return history,checks
def publish(v):
    pieces=[];results=[];proof=[];robust=[];method=[];ch={}
    table={}
    for name,folder in FOLDERS.items():
        score,rows=validate(folder,name,v);proof+=rows;ch[name]=score
        old=ch['上轮']
        for s in ['A','A排名']:same(score[s],old[s])
        hist=read('历史测度',folder).query("规则=='得分'").set_index('能源')
        pp=read('主要预测结果',folder)
        rel=read('能源排放相关',folder).pivot(index='能源',columns='比较',values='Pearson')
        arr=read('改序汇总',folder/'低碳信息').set_index(['规模','能源'])
        method.append(pp.assign(版本=name,方案=pp.能源.map(NAMES)))
        for k in SCHEMES:
            gen=pp[pp.能源==k].set_index('方法')
            d=dict(版本=name,方案=NAMES[k],总量相关=rel.at[k,'总量'],对数变化相关=rel.at[k,'同比对数差'],双向去均值相关=rel.at[k,'双向去均值'],
                VRS得分均值=hist.loc[k,'均分'],得分上升=hist.loc[k,'上升'],上升且增排=hist.loc[k,'同升排放'])
            for field in ['同年省对','一般至清单','一般至等比','等比至清单','仅燃烧至清单']:d[field]=arr.loc[('VRS',k),field]
            d['CRS等比至清单']=arr.loc[('CRS',k),'等比至清单']
            for est,row in gen.iterrows():
                for metric in ['得分MAE','名次MAE','实降','降命中','误报','方向正确率']:d[est+metric]=row[metric]
            d['R比D降低']=1-d['R得分MAE']/d['D得分MAE']
            d['R比M降低']=1-d['R得分MAE']/d['M得分MAE']
            d['Q比N降低']=1-d['Q得分MAE']/d['N得分MAE']
            results.append(d)
        if name=='上轮':continue
        model=read('实际输入',folder/'明细'/TT)
        if name in [DIRECT,GUARD]:
            path='省域效率C_'+name+'_2013_2022'
            write(model,path,DEST)
            pd.testing.assert_frame_equal(read(path,DEST),model,check_exact=True)
        diff=score.C-old.C
        order=old.C排名-score.C排名
        mu=score.C.groupby('province').mean()
        rank=mu.rank(ascending=False)
        mur=old.C.groupby('province').mean()
        pieces.append(dict(版本=name,输入差异省年数=((v[SOURCES[name][0]]!=v.全社会修订)|(v.属地修订Mt!=v.修复属地Mt)).sum(),
            得分变化数=(abs(diff)>1e-8).sum(),平均绝对变化=diff.abs().mean(),最大绝对变化=diff.abs().max(),
            最大变动省份=diff.abs().idxmax()[0],年份=diff.abs().idxmax()[1],变动省年数=(order!=0).sum(),
            最大位移=abs(order).max(),九年平均名次变化省数=(rank!=mur.rank(ascending=False)).sum()))
        sm=folder/'稳健性'
        rt=read('同样本反转',sm)
        pred=read('同样本预测',sm).pivot(index=['试验','能源'],columns='方法',values='得分MAE')
        rsum=rt.merge(pred.reset_index(),on=['试验','能源'],validate='1:1')
        rsum['R比D降低']=1-rsum.R/rsum.D
        robust.append(rsum.assign(版本=name,方案=rsum.能源.map(NAMES)))
    assert len(proof)==12
    for name,score in ch.items():
        table[name+'得分']=score.C
        table[name+'名次']=score.C排名
        if name!='上轮':
            table[name+'分差']=score.C-ch['上轮'].C
            table[name+'名次上升']=ch['上轮'].C排名-score.C排名
    frame=pd.DataFrame(table)
    for k in 'AB':
        frame[k+'得分']=ch[DIRECT][k]
        frame[k+'名次']=ch[DIRECT][k+'排名']
    write(frame.reset_index(),'270省年得分排名变化')
    m=frame.filter(regex='得分$').groupby(level='province').mean()
    for k in list(m):m[k.replace('得分','平均得分排名')]=m[k].rank(ascending=False)
    write(m.sort_values(DIRECT+'得分',ascending=False).reset_index(),'30省九年均分排名')
    write(pd.DataFrame(proof,columns=['版本','方案','输入','VRS历史','分解','最大加总残差','两种规模历史']),'逐版验收')
    changes=pd.DataFrame(pieces).rename(columns={'得分变化数':'得分变化绝对值超过1e-8'})
    write(changes,'修复对历史结果的影响')
    write(pd.DataFrame(results),'方案与版本对照')
    write(pd.concat(method,ignore_index=True),'主要方法分版回测')
    write(pd.concat(robust,ignore_index=True),'各情景重估')
    print(pd.DataFrame(results).query("方案=='C'")[['版本','等比至清单','R比D降低','R比M降低','Q比N降低']].round(6))
    print(changes.to_string(index=False))
def main():
    v=read('300省年修复账本',N).set_index(K).sort_index()
    pd.testing.assert_frame_equal(build()[0],v,check_dtype=False)
    pp=read('上轮55格逐项处理',N)
    assert len(pp)==55 and pp.province.nunique()==22
    assert len(read('本次直接改动',N))==6
    assert pp.原表优先动作.isin(['统一版次','补足精度','过程重估']).sum()==3
    assert len(read('全国新旧六版90格核读',N))==90
    publish(v)
if __name__=='__main__':main()
