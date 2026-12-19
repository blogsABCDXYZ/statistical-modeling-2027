from pathlib import Path
b=Path(__file__).resolve().parent;r=b.parents[1];p=r/'省级资本暂存';o=r/'同口径2013_2023'
assert p.exists() and (o/'面板/省级面板_燃烧估计_2013_2023.csv').read_bytes()==(b/'本轮基准.csv').read_bytes()
s=(o/'重算.py').read_text('utf-8-sig')
s=s.replace("px=cap.前版价格.unstack()", """# 地方原表优先，尾年缺项仅接续本省当年增速，不回写未来信息。
reg=root/'数据审计/地方资本'
assert sha(reg/'地方投资输入.csv')=='a6ebf038b206ee27cb7fd6785287018a1564c1dea63b70adb620eb28e661dccf'
obs=read(reg/'地方投资输入.csv')
assert len(obs)==192 and obs.index.is_unique and obs.index.isin(cap.index).all()
cap['证据类别']=np.where(cap.index.get_level_values(1)>=2018,'增速外推','历史底表')
cap.loc[('北京',slice(None)),'证据类别']='年鉴原表'
cap.loc[obs.index,'证据类别']=obs.级别
for (v,y),amt in obs.固定资本形成总额.items():cf.loc[v,y]=amt
for y in range(2018,2024):
    m=cap.证据类别.xs(y,level=1).eq('增速外推')
    cf.loc[m,y]=cf.loc[m,y-1]*(1+fix.固定资产投资增速百分数.unstack().loc[m,y]/100)
cap['名义投资']=cf.stack()
assert np.allclose(cap.loc[obs.index,'名义投资'],obs.固定资本形成总额)
assert cap.证据类别.eq('增速外推').sum()==131
px=cap.前版价格.unstack()""")
x=s.index("assert cap.loc[(cap.index.get_level_values(1)<2020)")
s=s[:x]+"""cap.loc[obs.index,'投资来源']=obs.来源
cap['本轮前存量']=read(reg/'本轮基准资本.csv').Capital
cap['本轮存量变动_pct']=100*(cap.Capital/cap.本轮前存量-1)
cap['跨版接续']=False
for v in ['上海','广东','江西','浙江','安徽','宁夏','四川','青海']:
    cap.loc[(v,obs.loc[v].index.min()),'跨版接续']=True
assert cap.loc[~cap.index.get_level_values(0).isin(obs.index.get_level_values(0)),'本轮存量变动_pct'].abs().max()<1e-7
"""+s[s.index("save(cap.reset_index()",x):]
s=s.replace("(flag.index.get_level_values('year')>=2018)&(flag.index.get_level_values(0)!='北京')","""cap.证据类别.eq('增速外推')
flag['名义投资证据']=cap.证据类别
flag['年鉴跨版接续']=cap.跨版接续
flag['日均推算']=cap.证据类别.eq('日均推算')""")
(p/'重算.py').write_text(s,encoding='utf-8-sig')
s=(o/'核验.py').read_text('utf-8-sig')
x=s.index("verify('仅北京资本")
s=s[:x]+"""reg=root/'数据审计/地方资本'
assert hashlib.sha256((reg/'本轮基准.csv').read_bytes()).hexdigest()=='0c9a404d1a9515b6f4b78d3ee57ab0a392ed0e70111c82ee9e8358ee23343bfb'
assert hashlib.sha256((reg/'地方投资输入.csv').read_bytes()).hexdigest()=='a6ebf038b206ee27cb7fd6785287018a1564c1dea63b70adb620eb28e661dccf'
prior=read(reg/'本轮基准.csv')
obs=read(reg/'地方投资输入.csv')
prev=read(reg/'本轮基准资本.csv')
verify('上轮仅北京资本及各省效率可变',330,prior.drop(columns=['eff','Capital']).equals(before.drop(columns=['eff','Capital'])) and (prior.Capital.ne(before.Capital)==(a.index.get_level_values(0)=='北京')).all())
verify('上轮仅北京名义投资有变化',720,(prev.名义投资.ne(prev.修订前名义投资)==(prev.index.get_level_values(0)=='北京')).all())
verify('本轮仅地方资本及各省效率可变',330,a.drop(columns=['eff','Capital']).equals(prior.drop(columns=['eff','Capital'])) and np.allclose(k.投资价格,prev.投资价格,atol=1e-10,rtol=0) and np.allclose(k.本轮前存量,prev.Capital))
verify('原页与地方表项及日均推算',len(obs),len(obs)==192 and obs.index.is_unique and np.allclose(k.loc[obs.index,'名义投资'],obs.固定资本形成总额,atol=1e-7,rtol=0) and obs.级别.equals(k.loc[obs.index,'证据类别']) and f.日均推算.sum()==1 and abs(k.loc[('青海',2019),'名义投资']-66583*365/10000)<1e-8)
for v,t0 in k.groupby(level=0):
    t=t0.droplevel(0)
    for y in range(2000,2024):
        if v=='北京' or (v,y) in obs.index:continue
        if y<2018:
            expected=prev.at[(v,y),'名义投资']
            assert t.at[y,'证据类别']=='历史底表'
        else:
            expected=t.at[y-1,'名义投资']*(1+growth.at[(v,y),'年鉴表10_7增速']/100)
            assert t.at[y,'证据类别']=='增速外推'
        assert abs(t.at[y,'名义投资']-expected)<1e-7
    real=t.名义投资/(t.投资价格/100).cumprod()
    assert np.allclose(real,t.不变价投资,atol=1e-7,rtol=0)
    init=real[2001]/(.1096+np.mean([real.loc[y]/real.loc[y-1]-1 for y in range(2001,2006)]))
    assert abs(init-t.at[2000,'Capital'])<1e-7
    for y in range(2001,2024):
        init=init*.8904+real[y]
        assert abs(init-t.at[y,'Capital'])<1e-6
verify('全省初值平减递推及增速逐年续接',720,f.投资增速外推.sum()==131 and f.投资增速外推.equals(k.loc[f.index,'证据类别'].eq('增速外推')) and f.名义投资证据.equals(k.loc[f.index,'证据类别']) and f.年鉴跨版接续.sum()==8)
"""+s[s.index("bk=k.loc['北京']",x):]
s=s.replace("if start==2018:contribution.loc['北京']=0.","""if start==2018:
        contribution=sum(k.xs(y,level=1).不变价投资*k.xs(y,level=1).证据类别.eq('增速外推')*.8904**(2023-y) for y in range(2018,2024))""")
s=s.replace("verify('2023资本来源留存比例范围'", """for what in ['年鉴原表','年鉴索引','日均推算']:
    shares['2018起'+what+'留存占比']=sum(k.xs(y,level=1).不变价投资*k.xs(y,level=1).证据类别.eq(what)*.8904**(2023-y) for y in range(2018,2024))/stock
verify('各类投资留存及2017年末余额合计',30,np.allclose(shares.filter(regex='2018起').sum(axis=1)+k.xs(2017,level=1).Capital*.8904**6/stock,1,atol=1e-10,rtol=0))
verify('2023资本来源留存比例范围'""")
(p/'核验.py').write_text(s,encoding='utf-8-sig')
