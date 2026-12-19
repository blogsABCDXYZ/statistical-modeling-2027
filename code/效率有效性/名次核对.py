"""跟踪同一组反转是否在其他可比处理下仍以相同方向出现。先有主结果，后做的描述性核查。"""
from 基础 import *
from 分项对照 import paths,compare

def replacement():
    orig=frame()
    d=orig.merge(read('非能源扣减_历史测度',BASE),on=KEY,validate='1:1')
    assert len(d)==270 and close(d.文献量折标万吨,d.energy_total)
    d['energy_total']=d.替代折标
    d['es']=d.替代煤类/d.替代折标
    dst=[]
    for sc in SCALES:
        q=batch(d[orig.columns],sc)
        if sc=='VRS':assert close(q.F,d.替代得分)
        dst.append(q)
    ans=pd.concat(dst,ignore_index=True)
    export(ans,'改用全省扣减的三种评分')
    return ans
def close(a,b):
    return np.allclose(a,b,atol=1e-7,rtol=1e-10)
def extract(x):
    d=paths(x,True)
    assert len(d)==3915 and not (d.路径=='有并列').any()
    return d.set_index(['年份','甲省','乙省']).sort_index()
def analyze(alt_input=None,alt_name='非能源用途超额时全省扣减'):
    changed=replacement() if alt_input is None else alt_input
    alt=tbl('口径与参照变化逐省年')
    raw=tbl('主对照逐省年')
    weights=tbl('投影与不同目标逐项')
    leave=tbl('逐省移出三种评分')
    lst=[];detail=[]
    for sc in SCALES:
        m=raw[raw.规模==sc].sort_values(KEY).copy()
        choices={'基准':m,alt_name:changed[changed.规模==sc]}
        for key in ['同期','序贯','资本B','资本C','投资价格仅用省CPI','年均人口','年均资本','两项年均','扣住户']:
            choices[key]=alt[(alt.规模==sc)&(alt.条件==key)]
        v=weights[weights.规模==sc]
        for w in ['25','75']:
            choices['权重'+w]=v.assign(E=v['E'+w],F=v['F'+w])
        path=extract(m)
        key=(path.等比甲减乙符号*path.实际甲减乙符号<0)
        restricted=path[key].copy()
        restricted['规模']=sc
        restricted['较小绝对分距']=np.minimum(abs(restricted.E甲减乙),abs(restricted.F甲减乙))
        for name,df in choices.items():
            a=extract(df)
            assert a.index.equals(path.index)
            flip=(a.等比甲减乙符号*a.实际甲减乙符号<0)
            same=flip&key&(a.实际甲减乙符号==path.实际甲减乙符号)
            restricted[name+'仍反转']=same.loc[restricted.index]
            lst.append(dict(规模=sc,条件=name,原反转=key.sum(),本次反转=flip.sum(),原方向保留=same.sum(),
                            反向保留=(flip&key&~same).sum(),原反转消失=(key&~flip).sum(),其他对新增=(flip&~key).sum(),
                            本次两端分距均超千分之一=(flip&(abs(a.E甲减乙)>.001)&(abs(a.F甲减乙)>.001)).sum(),
                            本次相对主清单位差=compare(m.assign(替代=df.sort_values(KEY).F.to_numpy()),'F','替代')['平均位差']))
        active=pd.Series(0,index=restricted.index);n=active.copy()
        for p,q in leave[leave.规模==sc].groupby('移出省份'):
            a=paths(q,True).set_index(['年份','甲省','乙省']).reindex(restricted.index)
            sel=a.实际甲减乙符号.notna()
            n+=sel.astype(int)
            active+=(sel&(a.实际甲减乙符号==restricted.实际甲减乙符号)&(a.等比甲减乙符号==restricted.等比甲减乙符号)).astype(int)
        assert (n==28).all()
        restricted['其余28省移出时保留次数']=active
        detail.append(restricted.reset_index())
    a=pd.DataFrame(lst);b=pd.concat(detail,ignore_index=True)
    export(a,'同一反转的口径稳定性')
    export(b,'逐对反转稳定性明细')
    print('同一反转的保留次数',a[['规模','条件','本次反转','原方向保留']].to_string(index=False))
if __name__=='__main__':analyze()
