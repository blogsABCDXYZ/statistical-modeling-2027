"""将各筛查条件分列，绝不把合并标记当作数据错误。"""
from 波动原表 import K,V,A,S,save,load,pd,np,ROOT
def zscore(x):
    m=x.median()
    return .67448975*(x-m)/(x-m).abs().median()
def derive():
    z=load('300省年修订账本').sort_values(K).reset_index(drop=True)
    q=load('能源取数层次',S)
    z=z.merge(q[K+['核对层次','本轮重读']],on=K,validate='1:1')
    t=load('实际输入',V/'明细/全社会与属地').set_index(K).sort_index()
    assert t.index.equals(z.set_index(K).index)
    np.testing.assert_allclose(t[['energy_total','Carbon']],z[['全社会修订','属地修订Mt']],atol=1e-8,rtol=0)
    z['碳能比']=z.属地修订Mt/z.全社会修订*100
    columns={'原能耗同比':'原全社会','现能耗同比':'全社会修订','属地排放同比':'属地修订Mt','碳能比同比':'碳能比','燃烧排放同比':'燃烧Mt'}
    for k,col in columns.items():
        # 滞后相除，与数据底表及压力检验的pct_change独立复数。
        cur=z[col]
        assert np.isfinite(cur).all() and cur.gt(0).all()
        prev=z[['province','year',col]].copy()
        prev.year+=1
        last=z[K].merge(prev,on=K,how='left',validate='1:1')[col]
        assert last.isna().equals(z.year==2013)
        z[k]=100*(cur/last-1)
        assert z[k].count()==270
        if col=='全社会修订':z['上年能耗']=last
    z['修订前过程偏差']=(z.过程Mt/z.按产量估算Mt-1)*100
    z['修订后过程偏差']=(z.过程修订Mt/z.按产量估算Mt-1)*100
    z['同年能耗增速中位数']=z.groupby('year').现能耗同比.transform('median')
    z['能耗偏离分']=zscore(z.现能耗同比-z.同年能耗增速中位数)
    z['碳能比偏离分']=zscore(z.碳能比同比)
    z['原能耗10']=z.原能耗同比.abs()>=10
    z['现能耗10']=z.现能耗同比.abs()>=10
    z['现能耗8']=z.现能耗同比.abs()>=8
    z['排放10']=z.属地排放同比.abs()>=10
    z['燃烧10']=z.燃烧排放同比.abs()>=10
    z['原过程10']=z.修订前过程偏差.abs()>10
    z['现过程10']=z.修订后过程偏差.abs()>10
    z['无总量原表']=~z.能耗原表
    z['能耗偏离']=z.能耗偏离分.abs()>3.5
    z['碳能比偏离']=z.碳能比偏离分.abs()>3.5
    z['能耗或排放']=z.现能耗10|z.排放10
    z['能耗或缺表']=z.现能耗10|z.无总量原表
    z['能耗或相对偏离']=z.现能耗10|z.能耗偏离
    z['四项并集']=z.能耗或排放|z.现过程10|z.无总量原表
    cols=['原能耗10','现能耗10','现能耗8','排放10','燃烧10','原过程10','现过程10','无总量原表','能耗偏离','碳能比偏离','能耗或排放','能耗或缺表','能耗或相对偏离','四项并集']
    tests=load('重建前沿与回测',S)
    match={'原能耗10':'移出原10%组','现能耗10':'移出现10%组','现能耗8':'移出现8%组','能耗或排放':'移出能耗或排放10%组','能耗或缺表':'移出现10%及缺表组','碳能比偏离':'移出碳能比稳健偏离组'}
    summary=[]
    for flag in cols:
        sel=z[z[flag]]
        names='、'.join(sorted(sel.province.unique()))
        summary.append(dict(条件=flag,省份数=sel.province.nunique(),省年数=len(sel),省份=names))
        if flag in match:
            r=tests.loc[tests.样本==match[flag]]
            assert len(r)==2 and r.排除省份.eq(names).all()
            assert r.同年省对.eq(r.省数*(r.省数-1)*9//2).all()
    save(pd.DataFrame(summary),'条件分别计数')
    result=[]
    for p,x in z.groupby('province'):
        a=x.loc[x.现能耗同比.abs().idxmax()]
        item=dict(省份=p,能耗最大波动年=a.year,能耗同比百分比=a.现能耗同比)
        for flag in cols[:10]:
            item[flag]='、'.join(map(str,x.loc[x[flag],'year'].tolist())) or '—'
        result.append(item)
    out=pd.DataFrame(result)
    assert len(out)==30
    save(out,'三十省逐项筛查')
    keep=K+['原全社会','上年能耗','全社会修订','原能耗同比','现能耗同比','同年能耗增速中位数','能耗偏离分','属地修订Mt','属地排放同比','燃烧排放同比','碳能比','碳能比同比','碳能比偏离分','水泥万吨','按产量估算Mt','过程Mt','过程修订Mt','修订前过程偏差','修订后过程偏差']+cols+['核对层次','能耗来源','能耗表号','能耗版年','能耗网址']
    save(z[keep],'省年标记明细')
    main=z[z.现能耗10|z.原能耗10].copy()
    main['上年原值']=z.groupby('province').原全社会.shift().loc[main.index]
    main['比较取数']=z.groupby('province').本轮重读.shift().loc[main.index]
    assert main.比较取数.notna().all() and main.本轮重读.notna().all()
    np.testing.assert_allclose(main.比较取数,main.上年能耗,atol=.005,rtol=0)
    np.testing.assert_allclose(main.本轮重读,main.全社会修订,atol=.005,rtol=0)
    save(main[K+['上年能耗','原全社会','全社会修订','原能耗同比','现能耗同比','现能耗10','核对层次','能耗版年','能耗表号','能耗本地相对路径']],'原八省逐格复核')
    print(pd.DataFrame(summary).iloc[:,:3].to_string(index=False))
    print('原八省相邻两年原值全部复核，筛查名单与回测样本一致。')
if __name__=='__main__':derive()
