"""保持省年成对比较。所有移出均删除整省九年，重建参照并按剩余 29 省重排。"""
from 基础 import *
AUX=['同期','序贯','年均人口','年均资本','两项年均','资本B','资本C','仅省固投增速补缺','投资价格仅用省CPI','扣住户',
     '三年原始','三年就业','三年扣住户','三年就业扣住户']
def alt(df,k):
    d=df.copy()
    aux=input_table('投入与排放边界').set_index(KEY).loc[d.set_index(KEY).index].reset_index()
    if k in ('年均人口','两项年均'):d['Population']=aux.年均人口
    if k in ('年均资本','两项年均'):d['Capital']=aux.年均资本
    if k in ['资本B','资本C','仅省固投增速补缺','投资价格仅用省CPI']:d['Capital']=aux[k]
    if '扣住户' in k:
        d['Carbon']=aux.扣住户C;d['energy_total']=aux.扣住户E;d['es']=aux.扣住户煤占比
    if '就业' in k:d['Population']=aux.就业万人
    if k.startswith('三年'):d=d[d.year>=2020]
    assert np.isfinite(arr(d)).all()
    return d.reset_index(drop=True)
def job(t):
    scale,k,skip=t
    b=frame()
    if skip:
        q=b[b.province!=k]
        z=batch(q,scale)
        assert len(z)==261 and (z.参照数==260).all()
        z['移出省份']=k
        return z[['移出省份','规模',*KEY,'参照数',*FORMS,*[s+'名次' for s in FORMS]]]
    q=alt(b,k)
    scope=k if k in ('同期','序贯') else '全期'
    z=batch(q,scale,scope=scope)
    z['条件']=k
    return z
def run():
    with Pool(5) as pool:
        z=pd.concat(list(pool.map(job,[(s,t,False) for t in AUX for s in SCALES])),ignore_index=True)
        assert len(z)==2*(270*(len(AUX)-4)+90*4)
        a=z[(z.规模=='VRS')&(z.条件.isin(['同期','序贯']))].set_index(KEY)
        for t in ['同期','序贯']:
            p=a[a.条件==t]
            assert abs(p.F-read('省年历史评分',HI).set_index(KEY)[t]).max()<TOL
        export(z,'口径与参照变化逐省年')
        print('配对口径',len(z),flush=True)
        jobs=[(s,t,True) for t in sorted(frame().province.unique()) for s in SCALES]
        z=pd.concat(list(pool.map(job,jobs)),ignore_index=True)
        assert len(z)==2*261*30 and not z.duplicated(KEY+['移出省份','规模']).any()
        common=KEY+['移出省份']
        a=z[z.规模=='VRS'].merge(read('逐省移出全解',HI),on=common,validate='1:1')
        print('逐省移出复算偏差',len(a),abs(a.F-a.移出后得分).max(),flush=True)
        assert len(a)==7830 and abs(a.F-a.移出后得分).max()<TOL
        export(z,'逐省移出三种评分')
if __name__=='__main__':run()
