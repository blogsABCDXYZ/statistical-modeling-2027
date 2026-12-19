"""区分修订经济资料和更换燃烧口径，补充固定经济版本下的逐省对比。"""
from 全流程 import *
from scipy.stats import spearmanr

def run():
    d=pd.read_csv(out/'各方案历史测度.csv').set_index(['方案']+keys).sort_index()
    met=pd.read_csv(out/'预测分期汇总.csv')
    m=met[(met.评分=='原SBM')&(met.方法=='分步原八项')&(met.时期=='2018—2022')].set_index('方案')
    h=[]
    for k in ['000','100','011','101','110','010','001']:
        a,b=d.loc[names[k]],d.loc[names['111']]
        assert a.index.equals(b.index)
        delta=b.得分-a.得分
        win=a.得分名次-b.得分名次
        pm=a.得分.groupby(level=0).mean().rank(ascending=False)-b.得分.groupby(level=0).mean().rank(ascending=False)
        old=a.三项同升.eq(True);new=b.三项同升.eq(True)
        h.append([names[k],names['111'],a.得分.mean(),b.得分.mean(),delta.mean(),delta.abs().mean(),delta.abs().max(),
           win.ne(0).sum(),win.abs().mean(),win.abs().max(),np.mean([spearmanr(a.xs(y,level=1).得分,b.xs(y,level=1).得分).statistic for y in range(2014,2023)]),
           pm.ne(0).sum(),pm.abs().max(),old.sum(),new.sum(),(old&new).sum(),m.loc[names[k],'MAE'],m.loc[names['111'],'MAE']])
        if k=='100':
            z=a[['得分','得分名次','energy_total','Carbon','三项同升']].add_prefix('修订经济后旧燃烧')
            u=b[['得分','得分名次','energy_total','Carbon','三项同升']].add_prefix('修订经济后新燃烧')
            v=z.join(u).assign(分差=delta,名次提升=win).reset_index()
            put(v,'固定新版经济数据_更换能源排放逐项')
    v=pd.DataFrame(h,columns=['对照版本','采用版本','对照均分','采用均分','平均分差','平均绝对分差','最大绝对分差','年度名次变化数','年度平均名次差','年度最大名次差','年均Spearman','九年均分排序变化省数','九年均分最大名次差','原同升','新同升','同升交集','各自目标对照扩展MAE','各自目标采用扩展MAE'])
    put(v,'各版本相对修订面板的变化')
    print(v.iloc[:2].round(6).to_string(index=False))
if __name__=='__main__':run()
