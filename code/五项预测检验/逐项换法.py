"""附加解释。每次只改一个增长方程，其他四项固定用 R。对全部已封存预测对称计算，不新增决策规则。"""
from 共用 import *
import 预测 as algo
import 评价
def year_one(yr):
    r=peer(cut(panel(),yr),yr).to_numpy()
    f=get('封存_预测量').query('year==@yr').set_index(['方法','province']).sort_index()
    s=get('效率名次方向逐项').query("year==@yr and 方法=='R'").sort_values('province').reset_index(drop=True)
    assert f.loc['R'].index.to_list()==s.province.to_list()
    col=['预测'+t for t in TARGETS]
    q=f.loc['R',col].to_numpy()
    cache={q.tobytes():s.预测得分.to_numpy()}
    result=[]
    for j,tg in enumerate(TARGETS):
        for k in METHODS:
            u=q.copy()
            u[:,j]=f.loc[k,col[j]].to_numpy()
            if u.tobytes() not in cache:cache[u.tobytes()]=score5(u,r)
            df=s[KEY+['方法','核算得分','上年分','同前沿上年分','上轮当年核算分']].copy()
            df['预测得分']=cache[u.tobytes()]
            z=algo.classify(df)
            z['基础量']=tg;z['替代方法']=k
            result.append(z[KEY+['基础量','替代方法','核算得分','预测得分','绝对误差','名次误差','实际方向','预测方向','方向命中']])
    return pd.concat(result,ignore_index=True)
def run():
    with ProcessPoolExecutor(max_workers=3)as ex:
        df=pd.concat(ex.map(year_one,MAIN),ignore_index=True)
    save(df,'单项更换预测方法_仅诊断',QA)
    a=get('基础量误差').set_index(['基础量','方法'])
    summ=[]
    for tg,g in df.groupby('基础量',sort=False):
        base=g[g.替代方法=='R'].set_index(KEY).sort_index()
        for k,f in g.groupby('替代方法',sort=False):
            j=f.set_index(KEY).sort_index()
            assert len(j)==150 and j.index.equals(base.index)
            delta=base.绝对误差-j.绝对误差
            u=delta.groupby(level='year').mean()
            summ.append(dict(基础量=tg,替代方法=k,方法说明=LABEL[k],分项误差=a.loc[(tg,k),'平均绝对对数误差'],
                     得分MAE=j.绝对误差.mean(),得分MAE减少=delta.mean(),胜年=sum(u>1e-12),负年=sum(u< -1e-12),
                     名次MAE=j.名次误差.mean(),**评价.perf(j),**{str(t)+'年MAE减少':v for t,v in u.items()}))
    save(summ,'单项更换预测方法_仅诊断')
    s=get('效率名次方向逐项')
    comp=s[s.方法=='R'][KEY+['预测方向','方向命中','绝对误差','名次误差']].rename(columns=lambda k:k if k in KEY else '岭'+k)
    diff=s.merge(comp,on=KEY,validate='m:1')
    diff['纠正']=(~diff.岭方向命中)&diff.方向命中
    diff['新增误判']=diff.岭方向命中&(~diff.方向命中)
    diff['得分绝对误差减少']=diff.岭绝对误差-diff.绝对误差
    diff['名次误差减少']=diff.岭名次误差-diff.名次误差
    d=diff[~diff.方法.isin(['沿分','旧分','R'])]
    save(d.groupby(['方法','实际方向']).agg(样本=('year','size'),原命中=('岭方向命中','sum'),现命中=('方向命中','sum'),纠正=('纠正','sum'),新增误判=('新增误判','sum'),平均得分误差减少=('得分绝对误差减少','mean'),平均名次误差减少=('名次误差减少','mean')).reset_index(),'与稳健岭相比升降命中变动')
    save(d[d.纠正|d.新增误判][KEY+['方法','实际方向','岭预测方向','预测方向','纠正','新增误判','得分绝对误差减少','名次误差减少']],'升降命中变化明细',QA)
    print('单项换法与方向命中变动诊断完成',len(df))
if __name__=='__main__':run()
