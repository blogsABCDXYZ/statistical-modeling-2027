"""独立核对原始表合计、同年省对与预测表现，默认只读。--full 按顺序执行全套重估。"""
from pathlib import Path
import sys,subprocess,re,itertools,hashlib
import pandas as pd,numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
Z=ROOT/'数据审计/属地排放复核'
OLD=ROOT/'论文正文/第一至六章/能源口径复核'
K=['province','year']
names=['燃烧能耗','全社会','全社会与属地']
def read(n,src=Z):return pd.read_csv(src/(n+'.csv'),float_precision='round_trip')
def check():
    d=read('排放逐格核对').set_index(K).sort_index()
    idx=read('清单来源',ROOT/'重建2013_2023/核查').set_index(['类别','年份'])
    for y in range(2013,2023):
        t=idx.loc['排放',y]
        h=hashlib.sha256((ROOT/t.相对路径).read_bytes()).hexdigest()
        assert d.xs(y,level=1).工作簿SHA256.eq(h).all() and t.SHA256==h
    assert len(d)==300 and d.index.is_unique and abs(d.燃烧Mt+d.过程Mt-d.属地Mt).max()<1e-7
    table=read('330省年能源底表',OLD).query('year<=2022').set_index(K).sort_index()
    allpts=read('低碳信息/得分和名次')
    sums=read('低碳信息/改序汇总').set_index(['规模','能源'])
    assert len(allpts)==540
    for k,m in zip(names,'ABC'):
        v=Z/'明细'/k
        x=read('实际输入',v).set_index(K).sort_index()
        assert d.index.equals(x.index) and table.index.equals(d.index)
        np.testing.assert_allclose(x.energy_total,table[names[0 if m=='A' else 1]],atol=1e-8,rtol=0)
        np.testing.assert_allclose(x.Carbon,d['属地Mt' if m=='C' else '燃烧Mt'],atol=1e-7,rtol=0)
        for nm in ['实际输入','共同前沿明细','省年历史评分','变化精确分解','全体预测']:
            u=read(nm,v)
            assert u.year.max()==2022
            if m!='C':
                b=read(nm,OLD/'复算明细'/k).query('year<=2022')
                ix=K+[n for n in ['规模','评分','方法'] if n in b]
                pd.testing.assert_frame_equal(u.set_index(ix).sort_index(),b.set_index(ix).sort_index(),
                    atol=1e-7,rtol=1e-11,check_dtype=False,check_like=True)
        z=read('共同前沿明细',v)
        for sc,t in z.groupby('规模'):
            ref=allpts[allpts.规模==sc].set_index(K).sort_index()
            w=t.set_index(K).sort_index()
            assert w.index.equals(ref.index) and w.参照数.eq(269).all()
            np.testing.assert_allclose(w.F,ref[m],atol=1e-9,rtol=0)
            assert np.array_equal(w.groupby('year').F.rank(ascending=False),ref[m+'排名'])
            cnt=np.zeros(6,int)
            for year,b in t.groupby('year'):
                scores=b.set_index('province')[['B','E','G','F']]
                assert len(scores)==30
                for i,j in itertools.combinations(scores.values,2):
                    n,e,g,f=i>j
                    cnt+=[n!=f,n!=e,e!=f,g!=f,g!=e,g==f and e!=f]
            cols=['一般至清单','一般至等比','等比至清单','代理至清单','等比至代理','与等比相反且代理可复现']
            assert np.array_equal(sums.loc[(sc,k),cols].values,cnt)
            if m=='C':
                assert sums.loc[(sc,k),'仅燃烧至清单']==sums.loc[(sc,k),'过程新增']+sums.loc[(sc,k),'过程抵消']
        q=read('变化精确分解',v)
        assert len(q)==240 and q.加总残差.abs().max()<1e-7
        w=read('训练窗口',v)
        assert (w.误差对应年<w.预测年).all() and (w.最后训练年<w.误差对应年).all()
    predictions=read('预测与实绩逐项')
    ids=['能源','规模','评分','方法']
    assert len(predictions)==41850 and predictions.year.between(2018,2022).all()
    assert not predictions.duplicated(ids+K).any() and (predictions.训练截至==predictions.year-1).all()
    r=predictions.groupby(ids+['year'])[['预测分','实绩分']].rank(ascending=False)
    predictions['位差']=abs(r.预测分-r.实绩分)
    predictions['分差']=abs(predictions.预测分-predictions.实绩分)
    q=predictions.groupby(ids)[['分差','位差']].mean().sort_index()
    p=read('预测全方法').set_index(ids).sort_index()
    assert p.index.equals(q.index)
    np.testing.assert_allclose(q.values,p[['得分MAE','名次MAE']].values,atol=1e-12,rtol=0)
    aux=read('稳健性/固定目标逐项')
    for col in ['上年分','实绩分']:
        assert (aux.groupby(['能源']+K)[col].agg(lambda g:g.max()-g.min())<1e-7).all()
    assert len(read('稳健性/重训换资本逐项'))==13500
    assert len(read('稳健性/同样本反转'))==26
    assert len(read('低碳信息/各规则逐对分差'))==23490
    ex=read('低碳信息/控制后旁证逐年')
    assert len(ex)==1620 and np.max(abs(ex.清单减等比-ex.代理减等比同分母-ex.仅燃烧减代理同分母-ex.过程同分母))<1e-8
    compare=read('低碳信息/外部排序汇总').query("参照=='网格五类中心加矿物碳生产率'")
    for t in compare.itertuples():
        assert t.等比转一致+t.等比转背离==sums.loc[(t.规模,t.能源),'等比至清单']
    for fn in [Z/'三方案复核.md',HERE/'README.md']:
        if fn.exists():
            for link in re.findall(r'\]\(([^)]+)\)',fn.read_text('utf-8')):
                if not link.startswith('http'):assert (fn.parent/link).exists(),link
    print('三套输入、前两组复现、23,490 条省对、41,850 条预测与分解及网格对照通过')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('需要启用断言')
    if '--full' in sys.argv:
        for s in ['三方案','稳健性','增量检查','测度与预测','矿物过程旁证','排序与旁证','对照图']:
            subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/(s+'.py'))],cwd=ROOT,check=True)
    check()
