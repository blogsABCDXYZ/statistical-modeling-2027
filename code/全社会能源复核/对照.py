from 数据 import *
from 分项对照 import compare,paths,rise,tri,diff
from 效度旁证 import combine,check,specific
from 网格来源 import CACHE
def corrs(d):
    rows=[]
    def one(z,year,kind,x,y):
        v=z[x].notna()&z[y].notna()
        a=z.loc[v,x];b=z.loc[v,y]
        rows.append(dict(年份=year,类型=kind,样本=len(a),Pearson=a.corr(b),Spearman=rho(a,b)))
    d=d.sort_values(KEY).copy()
    for k in ['energy_total','Carbon']:
        d['增'+k]=np.log(d[k]).groupby(d.province).diff()
        v=np.log(d[k]);d['净'+k]=v-v.groupby(d.province).transform('mean')-v.groupby(d.year).transform('mean')+v.mean()
        d[k+'强度']=d[k]/d.GDP_constant
    for year,g in [('合并',d),*list(d.groupby('year'))]:
        one(g,year,'总量','energy_total','Carbon')
        one(g,year,'单位实际GDP','energy_total强度','Carbon强度')
        if year!=2014:one(g,year,'对数增量','增energy_total','增Carbon')
    one(d,'合并','对数双向去均值','净energy_total','净Carbon')
    for kind,df in pd.DataFrame(rows).query("年份!='合并'").groupby('类型'):
        rows.append(dict(年份='年均',类型=kind,样本=df.样本.sum(),Pearson=df.Pearson.mean(),Spearman=df.Spearman.mean()))
    return pd.DataFrame(rows)
def varlog(q):
    a=[]
    for t,g in q.groupby('year'):
        x=np.log(g.Carbon/g.燃烧能耗);y=np.log(g.燃烧能耗/g.energy_total);z=x+y
        assert np.max(abs(z-np.log(g.Carbon/g.energy_total)))<1e-12
        a.append(dict(year=t,全社会碳能比对数方差=z.var(),燃烧碳能比对数方差=x.var(),口径比对数方差=y.var(),
                      交叉项=2*x.cov(y),燃烧碳能比协方差份额=x.cov(z)/z.var(),口径比协方差份额=y.cov(z)/z.var()))
    return pd.DataFrame(a)
def join(a,b):
    j=a[KEY+['F','F名次','energy_total','B','E']].merge(b[KEY+['F','F名次','energy_total','B','E','G','Carbon']],on=KEY,validate='1:1',suffixes=('原','新'))
    j=j.rename(columns={'energy_total原':'燃烧能耗','energy_total新':'energy_total'})
    j['分差']=j.F新-j.F原;j['名次提升']=j.F名次原-j.F名次新
    return j
def pairdetail(d):
    i,j=tri(d)
    s=[diff(d,i,j,k) for k in ['B','E','G','F']]
    return pd.DataFrame(dict(year=d.year.to_numpy()[i],省甲=d.province.to_numpy()[i],省乙=d.province.to_numpy()[j],
        B=s[0],E=s[1],G=s[2],F=s[3],一般至实际=s[0]!=s[3],等比至实际=s[1]!=s[3],等比至燃烧=s[1]!=s[2],燃烧至实际=s[2]!=s[3]))
def run():
    q=geto('共同前沿明细')
    out={}
    def add(name,data,**keys):
        p=pd.DataFrame(data) if isinstance(data,list) else data if isinstance(data,pd.DataFrame) else pd.DataFrame([data])
        out.setdefault(name,[]).append(p.assign(**keys))
    for sc,g in q.groupby('规模'):
        d=join(g[g.能源==BR],g[g.能源==TO])
        add('两口径逐省年',d,规模=sc)
        add('两口径差别',compare(d,'F原','F新'),规模=sc)
        if sc=='VRS':add('碳能比拆分',varlog(d))
        avg=d.groupby('province')[['F原','F新','分差','F名次原','F名次新','名次提升']].mean()
        for k in '原新':avg['均分排名'+k]=avg['F'+k].rank(ascending=False)
        avg['排名提升']=avg.均分排名原-avg.均分排名新
        avg['最大年度位差']=d.名次提升.abs().groupby(d.province).max()
        add('九年均值与排名',avg.sort_values('均分排名新').reset_index(),规模=sc)
        for k,a in g.groupby('能源'):
            a=a.reset_index(drop=True)
            tag=dict(能源=k,规模=sc)
            if sc=='VRS':add('能碳相关',corrs(a),能源=k)
            add('反转路径',paths(a),**tag)
            p=pairdetail(a)
            assert not p[['B','E','F','G']].eq(0).any().any()
            add('反转逐对',p[p.一般至实际|p.等比至实际|p.等比至燃烧|p.燃烧至实际],**tag)
            add('方向对照',rise(a,['B','E','G','F']),**tag)
            transitions=[('B','F'),('B','E'),('E','G'),('G','F'),('E','F'),('普通B','R'),('方向B','方向F')]
            add('分项变化',[compare(a,x,y) for x,y in transitions],**tag)
            add('分年变化',[dict(year=t,**compare(h,x,y)) for t,h in a.groupby('year') for x,y in transitions],**tag)
            b=combine(a,CACHE if (CACHE/'内部核对.csv').exists() else None)
            raw,summary=check(b,sc)
            add('效度年表',raw,**tag)
            add('效度汇总',summary,**tag)
            add('条件排放',specific(b,sc),**tag)
    for n,dfs in out.items():put(pd.concat(dfs,ignore_index=True),n)
if __name__=='__main__':run()
