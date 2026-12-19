"""平行给出同源、独立编制、跨口径指标。主要指标按年逐省与同年省际顺序核对，不跨年直接混排。"""
from 基础 import *
from 分项对照 import tri,diff
from 网格来源 import CACHE
NAMES={'评分内部':['每吨CO2实际GDP','反向碳能比','非煤份额','能源生产率','省域规模GDP','人口规模','单项最小排放比'],
       '独立编制的排放网格':['网格五类中心碳生产率','网格五类交叠碳生产率','网格含转化中心碳生产率','网格含转化交叠碳生产率'],
       '发电侧':['发电低强度','清洁发电占比','可再生发电占比','非煤发电占比'],
       '用电侧':['低电力因子','消纳比重','消纳比重前五年','消纳比重后三年','消纳比重不含星注','非水消纳比重'],
       '已发表比较':['宁等名次正向','Fu等名次正向','绿色发展正向','资源利用正向']}
def combine(g,wd):
    d=g.copy()
    for f in [input_table('电力对照逐省年'),input_table('发电对照逐省年'),
              read('已发表结果转换名次',TOP/'outputs/当期信息与效率口径核对'),
              read('Fu表3省年效率2010_2022',TOP/'数据审计/等权复核')]:
        d=d.merge(f,on=KEY,how='left',validate='1:1')
    d['每吨CO2实际GDP']=100*d.GDP_constant/d.Carbon
    d['反向碳能比']=d.energy_total/d.Carbon
    d['非煤份额']=1-d.es
    d['能源生产率']=d.GDP_constant/d.energy_total
    d['省域规模GDP']=d.GDP_constant
    d['人口规模']=d.Population
    d['发电低强度']=-d.发电强度gCO2e每kWh
    d['清洁发电占比']=d.清洁发电占比百分数
    d['非煤发电占比']=100-d.煤发电占比百分数
    d['可再生发电占比']=d.可再生发电占比百分数
    d['低电力因子']=-d.平均电力因子kgCO2每kWh
    d['消纳比重']=d.可再生比重百分数
    d['消纳比重前五年']=d.消纳比重.where(d.year<=2019)
    d['消纳比重后三年']=d.消纳比重.where(d.year>=2020)
    d['消纳比重不含星注']=d.消纳比重.where(d.可再生星注.eq(0))
    d['非水消纳比重']=d.非水可再生比重百分数
    d['宁等名次正向']=-d.同题论文名次
    d['Fu等名次正向']=-d.文献排名
    d['绿色发展正向']=-d.绿色发展名次
    d['资源利用正向']=-d.资源利用名次
    assert len(d)==270 and d.文献排名.notna().all()
    assert d.同题论文名次.notna().sum()==90 and d.绿色发展名次.notna().sum()==30
    # 新的碳生产率仅在内存中对照。原网格与省级汇总均不导出。
    if wd:
        q=pd.read_csv(Path(wd)/'内部核对.csv',float_precision='round_trip')
        d=d.merge(q,on=KEY,validate='1:1')
        assert len(d)==270
        for k in ['五类中心','五类交叠','含转化中心','含转化交叠']:d['网格'+k+'碳生产率']=d.GDP_constant/d[k]
    return d

def corr(x,y):
    x=np.asarray(x);y=np.asarray(y)
    return np.corrcoef(x,y)[0,1] if x.std()>1e-12 and y.std()>1e-12 else np.nan

def mat(t,k,sc):
    p=t[k].to_numpy()
    i,j=tri(t)
    u=diff(t,i,j,k)
    ret=dict(规模=sc,参照=k,省年=len(t),总对数=len(i),排除旁证并列=int((u==0).sum()),有效对数=int((u!=0).sum()))
    for f in FORMS+['KL','KLC','单项最小排放比','普通B','普通F','方向B','方向F']:
        ret[f+'相关']=rho(t[f],p)
        if f in FORMS:
            a=diff(t,i,j,f)
            assert (a!=0).all()
            ret[f+'一致对']=int((a*u>0).sum())
    for a,b in [('B','F'),('E','F')]:
        f=diff(t,i,j,a)
        y=diff(t,i,j,b)
        ret[a+b+'改正']=int(((f*u<0)&(y*u>0)).sum())
        ret[a+b+'改错']=int(((f*u>0)&(y*u<0)).sum())
        assert ret[a+b+'改正']-ret[a+b+'改错']==ret[b+'一致对']-ret[a+'一致对']
    ret['实际减等比分差相关']=rho(t.F-t.E,p)
    ret['实际减一般分差相关']=rho(t.F-t.B,p)
    return ret

def demean(t,k):
    # 完整平衡子样本的省份、年份双向去均值。按年度排名再计算，只描述同省相对位置的共同变化。
    f=t[['province','year',k]].copy()
    a=f.groupby('year')[k].rank()
    return a-a.groupby(f.province).transform('mean')-a.groupby(f.year).transform('mean')+a.mean()

def check(d,sc):
    rows=[];allrows=[]
    for src,cols in NAMES.items():
        for k in cols:
            if k not in d:continue
            v=d.dropna(subset=[k]).copy()
            tmp=[]
            for year,t in v.groupby('year'):
                r=mat(t,k,sc)
                rows.append({'类别':src,'年份':year,**r})
                tmp.append(r)
            a=pd.DataFrame(tmp);r=dict(类别=src,规模=sc,参照=k,起年=v.year.min(),止年=v.year.max(),年数=len(a))
            for u in a.columns[2:]:r[u]=a[u].mean() if u.endswith('相关') else int(a[u].sum())
            for f in FORMS:
                r[f+'一致率']=r[f+'一致对']/r['有效对数']
                r[f+'双向去均值相关']=corr(demean(v,f),demean(v,k)) if len(a)>1 and len(v)==len(a)*30 else np.nan
            for f in ('B','E'):
                r['F减'+f+'相关']=r['F相关']-r[f+'相关']
                r['F减'+f+'一致百分点']=100*(r['F一致率']-r[f+'一致率'])
                z=a.F相关-a[f+'相关']
                r['F超'+f+'年数']=int((z>0).sum())
                r['F减'+f+'最小年差']=z.min()
                r['F减'+f+'最大年差']=z.max()
            allrows.append(r)
    return rows,allrows

def residual(y,X):
    A=np.column_stack([np.ones(len(y)),X])
    return y-A@np.linalg.lstsq(A,y,rcond=None)[0]
def specific(d,sc):
    # 不以对数 GDP 除同一排放作为唯一证据。以对数投入和产出为控制量，考察绝对排放反向残差。
    out=[]
    for yr,z in d.groupby('year'):
        X=np.log(z[KLE[:4]].to_numpy())
        for nm in ['Carbon','五类中心','五类交叠','含转化中心','含转化交叠']:
            if nm not in z:continue
            y=-np.log(z[nm].to_numpy())
            yy=residual(y,X)
            t=dict(规模=sc,排放口径=nm,year=yr,样本=len(z),
                   排放与CEADs秩相关=rho(z[nm],z.Carbon),条件排放与CEADs相关=corr(yy,residual(-np.log(z.Carbon),X)))
            for field,seq in zip(['B','E','F','实际减等比分差','实际减一般分差'],[z.B,z.E,z.F,z.F-z.E,z.F-z.B]):
                t[field+'偏相关']=corr(yy,residual(np.asarray(seq),X))
            out.append(t)
    return out
def run(wd=CACHE):
    a=tbl('主对照逐省年');raw=[];summ=[];res=[]
    for sc in SCALES:
        d=combine(a[a.规模==sc],wd)
        r,s=check(d,sc)
        raw.extend(r);summ.extend(s);res.extend(specific(d,sc))
    q=pd.DataFrame(summ)
    print(q[['规模','参照','B相关','E相关','F相关','F减B一致百分点','F减E一致百分点']].round(4).to_string(index=False))
    export(q,'内部和外部效度')
    export(pd.DataFrame(raw),'内部和外部效度逐年')
    export(pd.DataFrame(res),'相同投入产出条件下的排放核对')
if __name__=='__main__':
    if WITH_GRID:run(*sys.argv[1:])
    else:run(None)
