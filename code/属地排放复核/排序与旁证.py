"""同年逐对识别评分、能耗定义与过程排放的作用。全部外部参照只作事后效度检验。"""
from 三方案 import *
from 分项对照 import compare
from 效度旁证 import NAMES
SUB=OUT/'低碳信息'
def put(x,n):write(pd.DataFrame(x),n,SUB)
def data(sc):
    v=[]
    for k in SCHEMES:
        z=get(k,'共同前沿明细').query('规模==@sc').sort_values(K).reset_index(drop=True)
        assert len(z)==270 and z.参照数.eq(269).all()
        v.append(z)
    a,b,c=v
    for x in [b,c]:
        pd.testing.assert_frame_equal(a[K+['Population','Capital','GDP_constant']],x[K+['Population','Capital','GDP_constant']])
    np.testing.assert_allclose(a.Carbon,b.Carbon,atol=1e-8,rtol=0)
    np.testing.assert_allclose(b[['B','E','G','energy_total']],c[['B','E','G','energy_total']],atol=1e-8,rtol=0)
    for x in v:
        x['燃烧投入']=a.energy_total
        x['全社会投入']=b.energy_total
        x['本地燃烧']=b.Carbon
        x['总量']=c.Carbon
        x['过程']=c.Carbon-b.Carbon
        x['过程占比']=x.过程/x.总量
        x['不含过程得分']=a.F if x.能源.iloc[0]==BR else b.F
    return v
def pairs(sc,x):
    k=x.能源.iloc[0]
    i,j=r.tri(x)
    d=pd.DataFrame(dict(规模=sc,能源=k,year=x.year.values[i],省甲=x.province.values[i],省乙=x.province.values[j]))
    for col,k2 in zip(['B','E','G','不含过程得分','F'],['一般','等比','代理','仅燃烧','清单']):
        a=x[col].values
        d[k2]=a[i]-a[j]
        assert (abs(d[k2])>1e-8).all()
    assert (d.省甲<d.省乙).all() and len(d)==3915
    for l,m in [('一般','清单'),('一般','等比'),('等比','清单'),('等比','代理'),('代理','清单'),('仅燃烧','清单'),('等比','仅燃烧')]:
        d[l+'至'+m]=(d[l]*d[m]<0)
    d['与等比相反且代理可复现']=d.等比至清单&d.等比至代理
    d['清单相对一般新增']=~d.一般至等比&d.一般至清单
    d['清单相对一般抵消']=d.一般至等比&~d.一般至清单
    d['过程新增']=d.等比至清单&~d.等比至仅燃烧
    d['过程抵消']=~d.等比至清单&d.等比至仅燃烧
    assert (d.过程新增|d.过程抵消).equals(d.仅燃烧至清单)
    return d
def rank_corr(a,b):
    if a.std()<1e-12 or b.std()<1e-12:return np.nan
    return np.corrcoef(pd.Series(a).rank(),pd.Series(b).rank())[0,1]
def observe(x,sc):
    g=r.combine(x,r.CACHE)
    ext=read('矿物过程核对',r.CACHE)
    g=g.merge(ext,on=K,validate='1:1')
    assert len(g)==270
    grids=['五类中心','五类交叠','含转化中心','含转化交叠']
    for a in list(grids):
        b=a+'加矿物'
        g[b]=g[a]+g['矿物'+a[-2:]]
        g['网格'+b+'碳生产率']=g.GDP_constant/g[b]
        grids.append(b)
    grids.extend(['矿物中心','矿物交叠'])
    obs=['网格'+a+'碳生产率' for a in grids[:-2]]+['清洁发电占比','可再生发电占比','发电低强度','消纳比重','非水消纳比重']
    k=x.能源.iloc[0]
    rows=[];reg=[];proc=[]
    for y,v in g.groupby('year'):
        for name in obs:
            t=v.dropna(subset=[name])
            if len(t)<10:continue
            i,j=r.tri(t)
            a,b,e,f=[r.diff(t,i,j,col) for col in ['不含过程得分','B','E','F']]
            u=t[name].to_numpy()
            ref=np.sign(u[i]-u[j])
            ok=ref!=0
            rec=dict(规模=sc,能源=k,year=y,参照=name,省数=len(t),可比对=ok.sum())
            for col in ['B','E','G','不含过程得分','F']:rec[col]=rank_corr(t[col],u)
            for lab,old in [('一般',b),('等比',e),('仅燃烧',a)]:
                rec[lab+'转一致']=sum((old*ref<0)&(f*ref>0))
                rec[lab+'转背离']=sum((old*ref>0)&(f*ref<0))
            rows.append(rec)
        for mode,plus in [('本组',['energy_total']),('同时控制',['全社会投入','燃烧投入']),('同时控制和燃烧排放',['全社会投入','燃烧投入','本地燃烧'])]:
            fields=['Population','Capital','GDP_constant']+plus
            X=np.log(v[fields].to_numpy())
            X=np.column_stack([np.ones(len(X)),(X-X.mean(0))/X.std(0)])
            assert np.linalg.matrix_rank(X)==X.shape[1]
            p=v[['B','E','G','不含过程得分','F']].to_numpy()
            # 上海2017过程排放原表为零。仅过程量直接对照用原量和秩相关，避免对零取对数。
            z=np.c_[-np.log(v[grids].to_numpy()),p,-v.过程]
            assert np.isfinite(z).all()
            res=z-X@np.linalg.lstsq(X,z,rcond=None)[0]
            b,e,h,a,f,m=res[:,len(grids):].T
            for j,name in enumerate(grids):
                w=res[:,j]
                def co(col,den=None):
                    den=col if den is None else den
                    norm=np.linalg.norm(w)*np.linalg.norm(den)
                    return np.dot(w,col)/norm if norm>1e-12 else np.nan
                row=dict(规模=sc,能源=k,year=y,控制=mode,参照=name,一般=co(b),等比=co(e),清单=co(f),
                    清单减等比=co(f-e),清单减一般=co(f-b),清单减代理=co(f-h),清单减仅燃烧=co(f-a),
                    代理减等比同分母=co(h-e,f-e),仅燃烧减代理同分母=co(a-h,f-e),过程同分母=co(f-a,f-e))
                assert abs(row['清单减等比']-sum(val for key,val in row.items() if key.endswith('同分母')))<1e-8
                reg.append(row)
                if k==TT and name.startswith('矿物'):
                    proc.append(dict(规模=sc,year=y,控制=mode,网格=name,直接对应=co(m),得分增量=co(f-a),
                        过程排放秩相关=rank_corr(v.过程,v[name]),过程强度秩相关=rank_corr(v.过程/v.GDP_constant,v[name]/v.GDP_constant)))
    return rows,reg,proc
def main():
    pair=[];st=[];external=[];reg=[];pro=[];deltas=[];bys=[];threshold=[]
    for sc in ['VRS','CRS']:
        a,b,c=data(sc)
        for x in [a,b,c]:
            k=x.能源.iloc[0]
            q=pairs(sc,x)
            pair.append(q)
            for meter,ref in [('等比','等比'),('代理','代理'),('仅燃烧','仅燃烧')]:
                for gate in [0,.001,.002,.005,.01]:
                    z=q[(abs(q[ref])>gate)&(abs(q.清单)>gate)]
                    threshold.append(dict(规模=sc,能源=k,起点=meter,两端最小分差=gate,省对=len(z),反转=z[ref+'至清单'].sum(),
                         反转率=z[ref+'至清单'].mean(),与代理同向=sum(z[ref+'至清单'] & (z.代理*z.清单>0))))
            for col in ['B','E','G','不含过程得分']:
                st.append(dict(规模=sc,能源=k,**compare(x,col,'F')))
            ext,ctrl,p=observe(x,sc)
            external.extend(ext);reg.extend(ctrl);pro.extend(p)
        v=a[K].copy()
        for n,q in zip('ABC',[a,b,c]):
            v[n]=q.F
            v[n+'排名']=q.F名次
        v['过程占比']=c.过程占比
        v['新增过程分差']=c.F-b.F
        v['新增过程排名上升']=b.F名次-c.F名次
        v['规模']=sc
        bys.append(v)
        for i,j in ['AB','BC','AC']:
            deltas.append(dict(规模=sc,**compare(v,i,j)))
    z=pd.concat(pair,ignore_index=True)
    put(z,'各规则逐对分差')
    ix=['规模','能源']
    cols=z.select_dtypes('bool').columns.tolist()
    for suffix,g in [('汇总',ix),('分年',ix+['year'])]:
        w=z.groupby(g)[cols].sum()
        w.insert(0,'同年省对',z.groupby(g).size())
        w['等比反转率']=w.等比至清单/w.同年省对
        assert (w.一般至清单==w.一般至等比+w.清单相对一般新增-w.清单相对一般抵消).all()
        assert (w.等比至清单==w.等比至仅燃烧+w.过程新增-w.过程抵消).all()
        put(w.reset_index(),'改序'+suffix)
    put(z[z.仅燃烧至清单],'过程改序清单')
    put(threshold,'剔除近似并列')
    put(st,'组内分差')
    put(deltas,'方案间分差')
    allpts=pd.concat(bys,ignore_index=True)
    put(allpts,'得分和名次')
    d=allpts.groupby(['规模','province'])[['A','B','C']].mean()
    for k in 'ABC':d[k+'排名']=d.groupby('规模')[k].rank(ascending=False)
    put(d.reset_index(),'九年均分与排名')
    y=pd.DataFrame(external);put(y,'外部排序逐年')
    gp=y.groupby(ix+['参照'])
    zz=gp[['B','E','G','不含过程得分','F']].mean()
    zz['年数']=gp.size()
    for v in ['可比对']+[v for v in y if v.endswith(('转一致','转背离'))]:zz[v]=gp[v].sum()
    for key1,key2 in [('一般','B'),('等比','E'),('仅燃烧','不含过程得分')]:
        zz['清单减'+key1]=zz.F-zz[key2]
        zz[key1+'净增一致']=zz[key1+'转一致']-zz[key1+'转背离']
    put(zz.reset_index(),'外部排序汇总')
    p=pd.DataFrame(reg);put(p,'控制后旁证逐年')
    gp=p.groupby(ix+['控制','参照'])
    a=gp.mean(numeric_only=True).drop(columns='year')
    a['清单减等比为正年数']=gp.清单减等比.agg(lambda c:sum(c>0))
    a['过程增量为正年数']=gp.清单减仅燃烧.agg(lambda c:sum(c>0)) .where(a.清单减仅燃烧.notna())
    put(a.reset_index(),'控制后旁证均值')
    q=pd.DataFrame(pro);put(q,'过程网格逐年')
    put(q.groupby(['规模','控制','网格']).mean(numeric_only=True).drop(columns='year').reset_index(),'过程网格均值')
    print('已核验',len(z),'条比较记录，',len(p),'条网格偏相关，',len(y),'条逐年外部顺序核对')
if __name__=='__main__':main()
