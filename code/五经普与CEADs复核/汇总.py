"""所有比较保留省及时间键。只用同一评分目标下的配对结果比较预测方法。"""
from 全流程 import *
from itertools import product
from scipy.stats import spearmanr
old=names['000'];new=names['111']
both=[old,new]
core=['分步原八项','分步同窗八项','直接同窗八项','沿用上年','同窗五项中位数','三年趋势']
def load(n):return pd.read_csv(out/(n+'.csv'))
def corr(a,b):return spearmanr(a,b).statistic
def rankstats(tbl):
    t=tbl[tbl.方案==old].set_index(keys)
    summary=[];years=[];tab=[];prt=[]
    for tag in names.values():
        s=tbl[tbl.方案==tag].set_index(keys).loc[t.index]
        d=s.得分-t.得分; r=t.得分名次-s.得分名次
        z=pd.DataFrame({'旧分':t.得分,'新分':s.得分,'分差':d,'旧名次':t.得分名次,'新名次':s.得分名次,'名次提升':r,'旧三项同升':t.三项同升,'新三项同升':s.三项同升})
        rs=[]
        for yr,g in z.groupby(level=1):
            a=corr(g.旧名次,g.新名次);rs.append(a)
            years.append([tag,yr,g.旧分.mean(),g.新分.mean(),g.分差.abs().mean(),g.名次提升.abs().mean(),(g.名次提升!=0).sum(),g.名次提升.abs().max(),a,((g.旧名次<=5)&(g.新名次<=5)).sum()])
        matches=(s.三项同升.eq(True)&t.三项同升.eq(True)).sum()
        summary.append([tag,len(s),s.得分.mean(),s.得分.median(),d.mean(),d.abs().mean(),d.abs().max(),(s.得分>1+1e-8).sum(),(r!=0).sum(),r.abs().mean(),r.abs().max(),(r.abs()>=3).sum(),np.mean(rs),min(rs),s.三项同升.sum(),matches])
        pr=s.groupby(level=0).得分.mean(); prt.append(pr.rename(tag))
        if tag==new:
            put(z.reset_index().sort_values(['year','新名次']),'修订前后逐年效率排名')
            put(z.loc[z.旧三项同升.eq(True)|z.新三项同升.eq(True)].reset_index(),'三项同升案例进出')
            put(s.reset_index().sort_values(['year','得分名次']),'修订后历史效率与名次')
            zz=z.groupby(level=0).agg(旧均分=('旧分','mean'),新均分=('新分','mean'),平均分差=('分差','mean'),旧平均名次=('旧名次','mean'),新平均名次=('新名次','mean'),年均绝对位移=('名次提升',lambda x:x.abs().mean()),最大绝对位移=('名次提升',lambda x:x.abs().max()))
            zz['旧均分名次']=zz.旧均分.rank(ascending=False,method='min').astype(int);zz['新均分名次']=zz.新均分.rank(ascending=False,method='min').astype(int)
            zz['均分名次提升']=zz.旧均分名次-zz.新均分名次
            for yr in (2014,2022):
                for x in ['旧名次','新名次','名次提升']:zz[str(yr)+x]=z.xs(yr,level=1)[x]
            put(zz.reset_index().sort_values('新均分名次'),'30省九年均分与名次')
    ma=pd.DataFrame(summary,columns=['方案','N','均分','中位分','平均分差','平均绝对分差','最大绝对分差','超效率数','名次变化数','平均名次差','最大名次差','变动至少三名','年均Spearman','最低年度Spearman','三项同升数','与原名单重合数'])
    put(ma,'历史测度汇总')
    put(pd.DataFrame(years,columns=['方案','year','旧均分','新均分','平均绝对分差','平均名次差','名次变化数','最大名次差','Spearman','前五重合人数']),'各年名次核对')
    put(pd.concat(prt,axis=1).reset_index(),'各方案省均分')
    return ma
def metrics(g):
    up=g.核算>g.上年分;dn=g.核算<g.上年分;pu=g.预测>g.上年分;pdn=g.预测<g.上年分
    mat=[len(g),g.绝对误差.mean(),np.sqrt(g.平方误差.mean()),g.绝对误差.median(),g.绝对误差.max(),g.误差.mean(),g.名次误差.mean(),g.名次误差.max(),(g.名次误差<1e-8).sum(),(g.名次误差<=1).sum(),g.异侧.sum(),g.方向命中.mean(),up.sum(),dn.sum(),(up&pu).sum(),(dn&pdn).sum(),(dn&pdn).sum()/max(1,dn.sum()),g.核算.std(),g.绝对误差.mean()/g.核算.std(),np.mean([corr(t.预测,t.核算)for _,t in g.groupby('year')])]
    return mat
def results(z):
    m=['样本数','MAE','RMSE','中位绝误','最大绝误','平均误差','名次MAE','最大名次误差','名次一致数','名次误差至多一位','跨一分数','方向命中比例','实际上升','实际下降','命中上升','命中下降','下降召回率','核算样本标准差','标准化MAE','平均年内Spearman']
    tabs=[]
    for col in ['时期','year']:
        rows=[]
        for k,t in z.groupby(['方案','评分','方法',col]):
            rows.append([*k,*metrics(t)])
        tbl=pd.DataFrame(rows,columns=['方案','评分','方法',col]+m)
        ref0=tbl.loc[tbl.方法=='沿用上年',['方案','评分',col,'MAE','名次MAE']].rename(columns={'MAE':'沿用MAE','名次MAE':'沿用名次MAE'})
        tab=tbl.merge(ref0,on=['方案','评分',col],validate='m:1')
        tab['较沿用得分改进百分比']=100*(1-tab.MAE/tab.沿用MAE)
        tab['较沿用名次改进百分比']=100*(1-tab.名次MAE/tab.沿用名次MAE)
        tab.loc[tab.方法.eq('沿用上年'),['下降召回率','命中上升','命中下降']]=np.nan
        put(tab,'预测分期汇总' if col=='时期' else '预测逐年汇总')
        tabs.append(tab)
    x=z[z.方案.isin(both)&z.评分.eq('原SBM')&z.方法.isin(core)]
    cols=['核算','预测','核算名次','预测名次','绝对误差','名次误差','上年分']
    fcols=keys+['方法','时期']
    pairs=x[x.方案==old].set_index(fcols)[cols].add_prefix('原').join(x[x.方案==new].set_index(fcols)[cols].add_prefix('新'))
    pairs['绝对误差变化']=pairs.新绝对误差-pairs.原绝对误差
    pairs['预测名次提升']=pairs.原预测名次-pairs.新预测名次
    put(pairs.reset_index(),'六种方法修订前后逐项')
    put(x[x.方案==new],'修订后预测核心方法')
    return tabs[0]
def compare(z):
    pairs=[]
    for (tag,metric,phase),g in z[z.方案.isin(both)].groupby(['方案','评分','时期']):
        for label in ['绝对误差','名次误差']:
            wide=g.pivot(index=keys,columns='方法',values=label)
            for m0 in ['分步同窗八项','分步原八项']:
                for m1 in core:
                    if m1==m0:continue
                    h=(wide[m1]-wide[m0]).unstack()
                    p=h.mean(axis=1).to_numpy();y=h.mean(axis=0).to_numpy()
                    rng=np.random.default_rng(20261218)
                    ps=p[rng.integers(0,len(p),(19999,len(p)))].mean(axis=1)
                    if len(y)>1:
                        ys=y[rng.integers(0,len(y),(19999,len(y)))].mean(axis=1)
                        null=np.array(list(product([-1.,1.],repeat=len(y))))@y/len(y)
                        r=np.mean(abs(null)>=abs(y.mean())-1e-12);drop=(y.sum()-y)/(len(y)-1)
                    else:ys=drop=np.array([np.nan]);r=np.nan
                    pairs.append([tag,metric,phase,label,m0,m1,h.size,wide[m0].mean(),wide[m1].mean(),h.values.mean(),100*(1-wide[m0].mean()/wide[m1].mean()),(p>0).sum(),(y>0).sum(),(h.values>0).sum(),*np.quantile(ps,[.025,.975]),*np.quantile(ys,[.025,.975]),r,drop.min(),drop.max(),(p.sum()-p.max())/(len(p)-1),(p.sum()-p.min())/(len(p)-1)])
    put(pd.DataFrame(pairs,columns=['方案','评分','时期','指标','方法','对照','N','均值','对照均值','平均减少','相对改善百分比','胜省','胜年','胜省年','分省下限','分省上限','分年下限','分年上限','年符号双侧比例','留一年最小','留一年最大','留一省最小','留一省最大']),'同一目标配对比较')


def explain_changes(x):
    rows=[]
    for k,g in x.groupby('方案'):
        h=g.set_index(keys).sort_index().join(load('评分边界与碳列诊断').query('方案==@k').set_index(keys)[['方向分','统一碳能比','无碳列','无能耗列']])
        h0=h.三项同升.eq(True)
        y=h.groupby(level=0)[['得分','CRS','同期','序贯','方向分','统一碳能比','无碳列','无能耗列','Carbon','碳强度']].diff().dropna()
        assert len(y)==240
        for m in y.columns[:-2]:
            u=y[m]>0;v=y.Carbon>0;r=y.碳强度>0;cross=u&v&r
            ranks=h.groupby(level=1)[m].rank(ascending=False)
            dev=abs(ranks-h.得分名次)
            rows.append([k,m,len(y),u.sum(),(u&v).sum(),(u&r).sum(),cross.sum(),(cross&h0.loc[cross.index]).sum(),dev.mean(),dev.max(),(dev>=3).sum(),np.mean([corr(t[m],t.得分)for _,t in h.groupby(level=1)])])
    put(pd.DataFrame(rows,columns=['方案','评分','相邻数','上升数','分升且碳升','分升且强度升','三项同升','与本版共同前沿重叠数','比本版平均名次差','最大名次差','至少三名','年均排名相关']),'评分替代与同升')
    w=load('历史变化五项分解')
    d=load('预测及误差五项分解')
    summaries=[]
    for k,t in w.groupby('方案'):
        for field in growth+['参照净贡献']:
            summaries.append([k,'历史','2015—2022','九年共同',field,len(t),t[field].abs().mean(),(t.最大绝对项==field).sum()])
    d['时期']=np.where(d.year.eq(2023),'2023','2018—2022')
    for (k,u,y,m),t in d.groupby(['方案','区间','时期','方法']):
        for field in growth+['上年自身入参照']:
            summaries.append([k,u,y,m,field,len(t),t[field].abs().mean(),(t.最大绝对项==field).sum()])
    put(pd.DataFrame(summaries,columns=['方案','区间','时期','方法','因素','样本数','平均绝对贡献','绝对贡献最大次数']),'分解汇总')
def amount_errors():
    t=load('各方案五项还原')
    t['时期']=np.where(t.year==2023,'2023','2018—2022')
    cols=[]
    for k,g in t.groupby(['方案','时期','方法']):
        for v0 in fields+['碳能比']:
            if v0=='碳能比': u=g.核算Carbon/g.核算energy_total;v=g.预测Carbon/g.预测energy_total
            else:u=g['核算'+v0];v=g['预测'+v0]
            er=v/u-1
            cols.append([*k,v0,len(g),er.abs().mean()*100,er.mean()*100,er.abs().max()*100,g.loc[er.abs().idxmax(),'province'],g.loc[er.abs().idxmax(),'year']])
    put(pd.DataFrame(cols,columns=['方案','时期','方法','基础量','N','MAPE百分比','有符号百分差','最大绝对百分差','最大省份','最大年份']),'基础量误差')
def attribute(m,x,y):
    # 三组数据变更的六种置换。用于分摊数值变化，与历史五项Shapley含义分开。
    def shap(wide):
        v=np.array([wide[names[f'{i:03b}']].values for i in range(8)])
        piece=np.zeros((len(wide),3))
        for pr in permutations(range(3)):
            j=0
            for p in pr:
                j2=j|(4>>p)
                piece[:,p]+=(v[j2]-v[j])/6
                j=j2
        assert np.max(abs(piece.sum(1)-v[7]+v[0]))<1e-9
        return pd.DataFrame(np.c_[v[0],v[7],v[7]-v[0],piece],index=wide.index,columns=['旧值','新值','总变化','经济修订贡献','能源匹配贡献','排放直接采用贡献'])
    s=shap(x.pivot(index=keys,columns='方案',values='得分'))
    r=shap(-x.pivot(index=keys,columns='方案',values='得分名次'))
    r[['旧值','新值']]*=-1
    put(s.add_prefix('效率').join(r.add_prefix('名次提升')).reset_index(),'三项修订分解_逐省年')
    a=y.query("评分=='原SBM' and 方法=='分步原八项'")
    m=m.set_index('方案')[['均分','平均绝对分差','平均名次差','名次变化数']]
    for yr in ['2018—2022','2023']:
        m=m.join(a[a.时期==yr].set_index('方案')[['MAE','名次MAE']].add_prefix(yr))
    put(shap(m.T).rename_axis('指标').reset_index(),'三项修订分解_总体')
def run():
    x=load('各方案历史测度');z=load('各方案滚动预测')
    ma=rankstats(x);m=results(z);compare(z)
    explain_changes(x[x.方案.isin(both)]);amount_errors()
    attribute(ma,x,m)
    print(ma[['方案','均分','平均名次差','年均Spearman','三项同升数']].round(5).to_string(index=False))
    print(m[(m.方案==new)&m.评分.eq('原SBM')&m.方法.isin(core)][['时期','方法','MAE','RMSE','名次MAE','命中下降','实际下降']].round(6).to_string(index=False))
if __name__=='__main__':run()
