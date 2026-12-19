"""固定口径后的额外检查。重建 2018—2022 年资本，再将所有缺额改为本省增速回放同一组模型，不参与选法。"""
from 共用 import *
import 预测 as algo
import 评价 as metric
from tempfile import TemporaryDirectory
def rebuild(k,n,last):
    df=k[k.year.between(2017,last)].copy()
    nat=n[n.year.between(2017,last)].sort_values('year').set_index('year')
    factor=nat.全国当年价固定资本形成总额亿元 / nat.全国当年价固定资本形成总额亿元.shift()
    assert np.allclose(factor.loc[2018:],nat.loc[2018:,'全国固定资本形成增长倍数'],rtol=1e-10,atol=1e-10)
    v=[]
    for p,u in df.groupby('province'):
        u=u.sort_values('year').set_index('year')
        assert list(u.index)==list(range(2017,last+1))
        base=u.loc[2017]
        m=l=base.名义投资
        kd=kb=base.Capital
        price=m/base.不变价投资
        for t in range(2018,last+1):
            r=u.loc[t];price*=r.投资价格/100
            if r.证据类别=='增速外推':
                mult=1+r.固定资产投资增速百分数/100
                m*=np.sqrt(factor.loc[t]*mult)
                l*=mult
            else:m=l=r.名义投资
            kd=.8904*kd+m/price;kb=.8904*kb+l/price
            assert abs(kd-r.Capital)<1e-6 and abs(m-r.名义投资)<1e-6,(p,t,kd,r.Capital,m,r.名义投资)
            v.append([p,t,r.证据类别,r.Capital,kd,kb,kd-r.Capital])
    return pd.DataFrame(v,columns=KEY+['当年金额类别','原资本','复算等权资本','仅按本省增速补缺的资本','资本复算差']).set_index(KEY).sort_index()
def run():
    p=panel()
    k=pd.read_csv(ROOT/'论文正文/第三章/复核资料/资本递推底表.csv')
    n=pd.read_csv(ROOT/'论文正文/第三章/复核资料/全国价格与资本形成.csv')
    a=rebuild(k,n,2022)
    for last in MAIN:
        tmp=rebuild(k,n,last)
        pd.testing.assert_frame_equal(a.loc[tmp.index],tmp,check_exact=True)
    assert np.max(np.abs(p.loc[a.index,'Capital']-a.原资本))<1e-6
    save(a.reset_index(),'资本按截至年回放',QA)
    p.loc[a.index,'Capital']=a.仅按本省增速补缺的资本
    with TemporaryDirectory(dir=QA) as tmp:
        dst=Path(tmp)
        algo.make_preds(p,MAIN,dst);algo.evaluate(p,MAIN,dst)
        s=get('效率名次方向逐项',dst);u=get('分项预测逐项',dst)
        summary=metric.stats(s)
        save(s,'替代资本_逐项得分',QA)
        save(get('逐项选法与权重',dst),'替代资本_逐项选法与权重',QA)
        save(metric.component(u),'替代资本_分项误差',QA)
        save(summary,'替代资本_效率名次方向',QA)
        save(pd.concat([metric.stats(x).assign(预测年=t)for t,x in s.groupby('year')]),'替代资本_逐年评价',QA)
        print('资本逐期复原最大差',a.资本复算差.abs().max())
        print(summary[['方法','MAE','名次MAE','方向准确率','下降判对','下降数','误报下降']].round(6).to_string(index=False))
if __name__=='__main__':run()
