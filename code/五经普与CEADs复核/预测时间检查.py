"""分别改变2018—2023年当年及未来的源面板，调用原预测代码，核对本年预测是否完全一致。"""
from 全流程 import *
import 全流程 as pl
def trial(t):
    d=getpanel('111')
    z=pd.read_csv(out/'各方案滚动预测.csv')
    k=['province','评分','方法']
    ref0=z[(z.year==t)&(z.方案==names['111'])].set_index(k).sort_index()
    flag=d.index.get_level_values('year')>=t
    rng=np.random.default_rng(30100+t)
    change=np.exp(rng.normal(0,.023,d.loc[flag].shape))
    d=d.astype(float)
    d.loc[flag]=d.loc[flag]*change
    # 仅替换本进程输出函数和灯光附加输入的未来观测，不改变任何已保存的文件。
    before=pl.put;reader=pl.read
    def lamp(path):
        data=reader(path)
        if path.name=='灯光附加项输入.csv':
            ii=data.index.get_level_values(1)>t
            for col in ['lntl_1','dlntl_1']:data.loc[ii,col]=data.loc[ii,col]+.02
        return data
    try:
        pl.put=lambda *a,**k:None
        pl.read=lamp
        a,_=pl.replay('111',d)
    finally:
        pl.put=before;pl.read=reader
    h=a[a.year==t].set_index(k).sort_index()
    assert h.index.equals(ref0.index)
    dis=(h[['上年分','核算','预测']]-ref0[['上年分','核算','预测']]).abs()
    assert dis.预测.max()<1e-7 and dis.上年分.max()<1e-7
    assert dis.核算.max()>.001
    return [t,int(flag.sum()),len(h)//30,len(h),dis.上年分.max(),dis.预测.max(),dis.核算.max(),int((dis.核算>1e-7).sum())]
def run():
    with ProcessPoolExecutor(max_workers=3) as ex:rows=list(ex.map(trial,range(2018,2024)))
    info=pd.DataFrame(rows,columns=['目标年','人为扰动省年数','评分与方法组合','核对预测数','上年分最大变化','预测最大变化','事后核算最大变化','事后核算发生变化数'])
    dump(info,QA/'目标年及未来数据扰动检查.csv')
    print(info.to_string(index=False))
if __name__=='__main__':run()
