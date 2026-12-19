"""固定修订后事实、参照和上期水平，移植不同版本模型预测的增长倍数。只作可比性分解。"""
from 全流程 import *
from itertools import product

def run():
    raw=pd.read_csv(out/'各方案五项还原.csv')
    x=getpanel('111')
    obs=read(out/(names['111']+'_滚动标签.csv'))
    def col(t):return [t+k for k in fields]
    bag=[]
    for year in range(2018,2024):
        r0=period(x[fields],2014,year-1).to_numpy()
        prev=x[fields].xs(year-1,level=1)
        target=obs.xs(year,level=1).核算
        assert prev.index.equals(target.index)
        assert abs(frozen(x[fields].xs(year,level=1).to_numpy(),r0)-target.values).max()<1e-7
        for (m,s),h in raw[raw.year.eq(year)].groupby(['方法','方案']):
            h=h.sort_values('province')
            assert h.province.tolist()==list(prev.index)
            ratio=h[col('预测')].to_numpy()/h[col('上年')].to_numpy()
            val=prev.to_numpy()*ratio
            score=frozen(val,r0)
            if s==names['111']:
                assert abs(score-h.预测分).max()<1e-7
            bag.extend([[p,year,m,s,*a,k,y]for p,a,k,y in zip(prev.index,ratio,score,target.values)])
    v=pd.DataFrame(bag,columns=keys+['方法','增速来源']+col('预测倍数')+['统一重评分','新核算分'])
    v['时期']=np.where(v.year.eq(2023),'2023','2018—2022')
    v['绝对误差']=abs(v.统一重评分-v.新核算分)
    g=v.groupby(['方法','增速来源','year'])
    v['名次误差']=abs(g.统一重评分.rank(ascending=False)-g.新核算分.rank(ascending=False))
    put(v,'固定新基数与前沿_增速移植逐项')
    allx=[]
    for (m,per),t in v.groupby(['方法','时期']):
        for k in ('绝对误差','名次误差'):
            pv=t.pivot(index=keys,columns='增速来源',values=k)
            for s in names.values():
                gain=(pv[s]-pv[names['111']]).unstack()
                p=gain.mean(axis=1).values;y=gain.mean(axis=0).values
                rg=np.random.default_rng(21219)
                boot=p[rg.integers(0,30,(19999,30))].mean(axis=1)
                if len(y)>1:
                    flip=np.array(list(product([-1.,1.],repeat=len(y))))@y/len(y)
                    r=(abs(flip)>=abs(y.mean())-1e-12).mean()
                else:r=np.nan
                allx.append([m,per,k,s,len(pv),pv[s].mean(),pv[names['111']].mean(),p.mean(),(p>1e-10).sum(),(y>1e-10).sum(),*np.quantile(boot,[.025,.975]),r])
    agg=pd.DataFrame(allx,columns=['方法','时期','指标','增速来源','样本','统一标尺误差','修订误差','修订版较之减少','修订胜省','修订胜年','按省重抽下限','按省重抽上限','按年翻号双侧比例'])
    put(agg,'固定新基数与前沿_增速移植汇总')
    print(agg.query("时期=='2018—2022' and 指标=='绝对误差' and 方法=='分步原八项'").iloc[:,3:].round(6).to_string(index=False))
if __name__=='__main__':run()
