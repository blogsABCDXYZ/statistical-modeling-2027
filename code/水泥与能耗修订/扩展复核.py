"""将项目既有测度、分解、预测、推广、外部旁证和压力检验接入本轮输入。"""
from 重算 import *
import 测度与预测 as m
import 排序与旁证 as p
import 增量检查 as h
import 稳健性 as st
for mod in [m,p,h,st]:
    mod.write=write
    mod.OUT=V
    mod.inputs=inputs
p.SUB=V/'低碳信息'
h.S=V/'稳健性'
def variant(job):
    label,k,drop,ver=job
    v=panel();orig=t.base()[1]
    def vary(s):
        x=inputs(s)
        if s==BR:return x
        if ver in ['原版','仅改江西']:
            x['energy_total']=v.原全社会
        if ver in ['原版','仅调山东'] and s==TT:
            x['Carbon']=v.属地Mt
        if ver=='统一水泥系数' and s==TT:
            x['Carbon']=v.燃烧Mt+v.按产量估算Mt
        if ver=='上海过程置零' and s==TT:
            j=(x.index.get_level_values('province')=='上海')&(x.index.get_level_values('year')>=2016)
            x.loc[j,'Carbon']=v.loc[j,'燃烧Mt']
        if ver in orig:
            x['energy_total']=v.全社会修订.where(orig[ver]==orig[TO],orig[ver])
        return x
    st.inputs=vary
    try:return st.sensitivity((label,k,drop,None))
    finally:st.inputs=inputs
def main(stage):
    if stage in ['汇总','全部']:
        m.run()
        p.main()
    with t.ProcessPoolExecutor(max_workers=int(os.getenv('SBM_WORKERS','9'))) as pool:
        if stage in ['稳健','全部']:
            trials=[('完整',()),('剔除湘新',('湖南','新疆')),('剔除北京',('北京',)),
                    ('剔除晋吉琼',('山西','吉林','海南')),('剔除绝对增降超10%的八省',tuple(t.base()[1].query('abs(年变化百分比)>=10').index.get_level_values(0).unique()))]
            assert len(trials[-1][1])==8
            jobs=[(label,k,drop,None) for label,drop in trials for k in SCHEMES]
            jobs.extend((s,k,(),s) for s in ['原版','仅调山东','仅改江西','统一水泥系数','上海过程置零','湖南新版增速','新疆约数低','新疆约数高','冲突旧版','山西新版顺推','晋湘新版顺推'] for k in (TO,TT))
            st.summarize(list(pool.map(variant,jobs)))
        if stage in ['推广','全部']:
            st.extension(list(pool.map(gd.one,t.itertools.product(SCHEMES,t.PERIOD))))
        if stage in ['固定','全部']:
            frames=pd.concat(list(pool.map(h.control,t.PERIOD)),ignore_index=True)
            write(frames,'固定目标逐项',h.S)
            frame=[]
            for name,g in frames.groupby('对照'):
                u=r.ev.measure(g,'2018至2022')[1]
                u=u.merge(g.groupby(['能源','方法']).排放相对绝对误差.mean().reset_index(),on=['能源','方法'],validate='1:1')
                frame.append(u.assign(对照=name))
            write(pd.concat(frame,ignore_index=True),'固定目标汇总',h.S)
            h.stage()
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else '全部')
