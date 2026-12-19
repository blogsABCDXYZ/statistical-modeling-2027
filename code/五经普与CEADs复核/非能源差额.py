"""只改变超出五行业承接量的非能源用途处理，保留第16项历史处理和原始排放。"""
from 全流程 import *
def run():
    z=pd.read_csv(QA/'17类燃料逐项核验.csv')
    p=z.序号.ne(16)&((z.非能源-z.五行业终端)>1e-9)
    z['超额']=p
    z['超额实物量']=np.where(p,z.非能源-z.五行业终端,0.)
    z['替代情景实物量']=np.where(p,z.旧燃烧量,z.文献燃烧量)
    z['替代折标']=z.替代情景实物量*z.热值PJ每原单位/.292712
    z['替代煤类']=np.where(z.序号<=8,z.替代折标,0)
    z['替代零正差']=((z.替代情景实物量>1e-9)!=(z.原始燃烧Mt>1e-9))
    z['对应零正差']=((z.文献燃烧量>1e-9)!=(z.原始燃烧Mt>1e-9))
    z['五行业无承接量']=p&(z.五行业终端<=1e-9)
    dump(z[p][keys+['品种','序号','原单位','终端','五行业终端','非能源','超额实物量','文献燃烧量','替代情景实物量','文献量折标万吨','替代折标','原始燃烧Mt','对应零正差','替代零正差']],QA/'非能源用途超过五行业用量.csv')
    g=z.groupby(keys)[['超额','五行业无承接量','文献量折标万吨','替代折标','替代煤类','替代零正差','对应零正差']].sum()
    g['能源变化百分比']=100*(g.替代折标/g.文献量折标万吨-1)
    dump(g.reset_index(),QA/'改用全省扣减的能耗差.csv')
    x=getpanel('111')
    x2=x.copy()
    assert x.index.equals(g.index) and np.allclose(x.energy_total,g.文献量折标万吨)
    x2.energy_total=g.替代折标
    x2.es=g.替代煤类/g.替代折标
    assert np.array_equal(x.Carbon,x2.Carbon)
    base=read(out/'修订后历史效率与名次.csv')
    t=period(x2[fields],2014,2022)
    assert t.index.equals(base.index)
    val=t.values
    ans=base[['得分','得分名次']].copy()
    ans['替代得分']=[sb(a,np.delete(val,i,axis=0)) for i,a in enumerate(val)]
    ans['替代名次']=ans.替代得分.groupby(level=1).rank(ascending=False,method='min')
    ans['绝对分差']=abs(ans.得分-ans.替代得分)
    ans['绝对名次差']=abs(ans.得分名次-ans.替代名次)
    ans['三项同升']=base.三项同升
    ans['替代三项同升']=(ans.替代得分.groupby(level=0).diff()>0)&(base.变化Carbon>0)&(base.变化碳强度>0)
    ans.loc[ans.index.get_level_values(1)==2014,'替代三项同升']=False
    ans['替代三项同升']=ans.替代三项同升.astype('boolean').mask(ans.三项同升.isna())
    put(ans.join(g).reset_index(),'非能源扣减_历史测度')
    z0,y0=forecast_frame(x2)
    tab=pd.read_csv(out/'各方案滚动预测.csv')
    b=tab[(tab.方案==names['111'])&(tab.评分=='原SBM')].set_index(keys+['方法']).sort_index()
    rows=[]
    for yr in range(2018,2024):
        front=period(x2[fields],2014,yr-1)
        cur=x2[fields].xs(yr,level=1)
        actual=frozen(cur.to_numpy(),front.to_numpy())
        for st,label in [(2014,'分步原八项'),(2015,'分步同窗八项')]:
            vv=pred(x2,z0,y0,yr,start=st)
            h=frozen(vv,front.to_numpy())
            old=b.xs((yr,label),level=(1,2)).loc[cur.index]
            rows.extend([[p,yr,st,v,u,a0,p0] for p,v,u,a0,p0 in zip(cur.index,actual,h,old.核算,old.预测)])
    df=pd.DataFrame(rows,columns=keys+['起点','替代核算','替代预测','主核算','主预测'])
    df['时期']=np.where(df.year.eq(2023),'2023','2018—2022')
    for col in ['替代','主']:
        df[col+'误差']=abs(df[col+'核算']-df[col+'预测'])
        gg=df.groupby(['起点','year'])
        df[col+'名次误差']=abs(gg[col+'核算'].rank()-gg[col+'预测'].rank())
    put(df,'非能源扣减_逐年预测')
    z1=period(g,2014,2022)
    rec=[len(ans),z1.超额.sum(),z1.五行业无承接量.sum(),(z1.超额>0).sum(),z1.对应零正差.sum(),z1.替代零正差.sum(),
        100*(z1.替代折标.sum()/z1.文献量折标万吨.sum()-1),z1.能源变化百分比.min(),z1.能源变化百分比.max(),
        ans.得分.mean(),ans.替代得分.mean(),ans.绝对分差.mean(),ans.绝对分差.max(),
        (ans.绝对名次差>0).sum(),ans.绝对名次差.mean(),ans.绝对名次差.max(),ans.三项同升.sum(),ans.替代三项同升.sum(),(ans.三项同升&ans.替代三项同升).sum()]
    summary=pd.DataFrame([rec],columns=['省年','超额格','无承接格','覆盖省年','原零正差','替代零正差','合计能耗差百分比','最小省能耗差百分比','最大省能耗差百分比','原均分','替代均分','平均绝对差','最大绝对差','名次变动数','平均名次差','最大名次差','同升原','同升替代','保留数'])
    put(summary,'非能源扣减_汇总')
    print(summary.T.round(7))
    sub=df.groupby(['起点','时期'])[['主误差','替代误差','主名次误差','替代名次误差']].mean()
    put(sub.reset_index(),'非能源扣减_预测汇总')
    print(sub.round(7))
if __name__=='__main__':run()
