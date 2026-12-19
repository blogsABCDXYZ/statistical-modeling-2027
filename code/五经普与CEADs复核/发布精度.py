"""一位小数的显示量化压力测试。每省九年整体切换，保留相邻指数的累乘结构。"""
from 全流程 import *
def run():
    x=read(out/'修订面板_2013至2023_含用途.csv')
    z=x.copy()
    for s,col in [(-1,'向下'),(1,'向上')]:
        by=x.现价GDP亿元.xs(2015,level=1)+.05*s
        data={2015:by}
        for y in range(2016,2023):
            data[y]=data[y-1]*(x.GDP指数上年100.xs(y,level=1)+s*.05)/100.
        data[2014]=data[2015]*100./(x.GDP指数上年100.xs(2015,level=1)-s*.05)
        z[col]=pd.DataFrame(data).stack().rename_axis(keys)
    main=period(z,2014,2022)
    ref=read(out/'修订后历史效率与名次.csv')
    assert main.index.equals(ref.index)
    k=main.index.get_level_values(0).values
    tab=main[fields].values.copy()
    assert (main.向上>main.GDP_constant).all() and (main.向下<main.GDP_constant).all()
    # 每个被评单元先让本省各年取较低水平、所有外省取较高水平，再互换。
    a=main[['GDP_constant','向下','向上']].copy().join(ref[['得分','得分名次']])
    a['最大输入相对位移百分比']=100*(a.向上/a.GDP_constant-1)
    for col,one,two in [('本省下外省上',main.向下,main.向上),('本省上外省下',main.向上,main.向下)]:
        score=[]
        # 每个省对应一套独立情景，仅核对被评单元得分，不能把不同情景的得分混合排名。
        def row(m):
            v=tab.copy()
            v[:,3]=np.where(k==m,one,two)
            return v
        for i,p in enumerate(k):
            x0=row(p)
            score.append(sb(x0[i],np.delete(x0,i,axis=0)))
        a[col]=score
    a['最大绝对位移']=np.maximum(abs(a.本省下外省上-a.得分),abs(a.本省上外省下-a.得分))
    a['跨1']=(a.本省下外省上-1)*(a.本省上外省下-1)<0

    for s,col in [(-1,'向下'),(1,'向上')]:
        v=tab.copy();v[:,3]=main[col]
        a['所有省同时'+col]=[sb(a0,np.delete(v,i,axis=0))for i,a0 in enumerate(v)]
        a['共同'+col+'名次']=a['所有省同时'+col].groupby(level=1).rank(ascending=False)
    put(a.reset_index(),'GDP显示精度_两项各半个末位')
    print(a[['最大输入相对位移百分比','最大绝对位移']].agg(['mean','median','max']).round(7))
    print(a.nlargest(3,'最大绝对位移')[['得分','本省下外省上','本省上外省下','最大绝对位移']].round(6))
    print('跨1',a.跨1.sum(),'共同下与上变动名次',(a.共同向下名次!=a.得分名次).sum(),(a.共同向上名次!=a.得分名次).sum())
if __name__=='__main__':run()
