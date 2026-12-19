"""同一前沿规则和同一标尺下更换能源列。G 仅用原燃烧能耗作为不良产出。"""
from 数据 import *
from 分项对照 import compare,paths,tri,diff
def calc(job):
    k,sc=job
    data=inputs(k)
    x=core.period(data,2014,2022).reset_index()
    d=batch(x,sc,FORMS2,ext=True)
    assert len(d)==270 and d.参照数.eq(269).all()
    burn=core.period(inputs(BR),2014,2022).reset_index()
    assert x[KEY].equals(burn[KEY])
    if k==BR:
        orig=tbl('主对照逐省年').query("规模==@sc")
        assert (d.set_index(KEY)[FORMS2]-orig.set_index(KEY)[FORMS2]).abs().max().max()<1e-8
        d['G']=d.E
    else:
        v=x.copy();v.Carbon=burn.energy_total
        d['G']=batch(v,sc,['F']).F
    d['G名次']=rank(d,'G')
    d['能源']=k
    print(k,sc,flush=True)
    return d
if __name__=='__main__':
    with Pool(max_workers=3) as ex:
        d=pd.concat(list(ex.map(calc,[(k,sc) for k in [BR,TO] for sc in SCALES])),ignore_index=True)
    put(d,'共同前沿明细')
