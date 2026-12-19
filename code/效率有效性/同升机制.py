"""核对支配次序和最低排放比的变动机制。事后个案说明，不估计政策效应。"""
from 基础 import *
from 边界与参照 import alt

def dominance():
    q=tbl('主对照逐省年')
    rows=[]
    for sc,d in q.groupby('规模'):
        m=arr(d).copy();m[:,3]*=-1
        i,j=np.where((m[:,None,:]<=m[None,:,:]).all(2)&(m[:,None,:]<m[None,:,:]).any(2))
        a=d.year.to_numpy()
        for scope,mask in [('全期',np.ones(len(i),bool)),('同年',a[i]==a[j])]:
            for col in ['普通F','F','单项最小排放比','B','E']:
                z=d[col].to_numpy()
                w=(z[i]-z[j])[mask]
                rows.append(dict(规模=sc,范围=scope,列名=col,支配对数=len(w),逆序=(w<-EPS).sum(),并列=(abs(w)<=EPS).sum(),最小分差=w.min()))
    export(pd.DataFrame(rows),'支配关系核对')
def example():
    m=frame()
    cases=['全期原始','同期','序贯','资本B','资本C','年均资本','扣住户','三年原始','三年就业','三年就业扣住户']
    data=[];peers=[]
    for cond in cases:
        d=alt(m,cond)
        if cond=='全期原始':d=m
        for sc in SCALES:
            for p in ['浙江','广东']:
                for y in [2020,2021]:
                    other=d[d.year==y] if cond=='同期' else d[d.year<=y] if cond=='序贯' else d
                    idx=(other.year.eq(y)&other.province.eq(p)).to_numpy()
                    assert idx.sum()==1
                    x=arr(other)[idx][0];a=arr(other)/x
                    f=score(a[~idx],sc,'F')[0]
                    c=np.ones((1,len(a))) if sc=='VRS' else None
                    b=lp(a[:,4],(a[:,:4]*[1,1,1,-1]).T,np.array([1,1,1,-1]),c,[1.] if c is not None else None)
                    v=b.x@a
                    assert abs(v[4]-dependent(a,sc))<EPS
                    key=dict(条件=cond,规模=sc,province=p,year=y)
                    data.append(dict(**key,**dict(zip(KLE,x)),碳强度=100*x[4]/x[3],碳能比=100*x[4]/x[2],
                                     最低排放=v[4]*x[4],最低排放比=min(v[4],1.),联合得分=f,
                                     组合人数比=v[0],组合资本比=v[1],组合能耗比=v[2],组合GDP比=v[3],
                                     参照数量=len(other),本身权重=b.x[idx][0]))
                    for k in np.where(b.x>EPS)[0]:
                        peers.append(dict(**key,参照省=other.iloc[k].province,参照年=other.iloc[k].year,权重=b.x[k]))
    z=pd.DataFrame(data)
    for k in [*KLE,'碳强度','碳能比','最低排放','最低排放比','联合得分']:
        z[k+'增幅百分数']=100*z.groupby(['条件','规模','province'])[k].pct_change()
    p=z[z.year==2021]
    g=lambda k:np.log1p(p[k+'增幅百分数']/100)
    assert abs(g('最低排放比')-(g('最低排放')-g('Carbon'))).max()<EPS
    assert abs(g('碳强度')-(g('Carbon')-g('GDP_constant'))).max()<EPS
    initial=z[z.条件=='全期原始'].merge(tbl('主对照逐省年'),on=['规模',*KEY],validate='1:1')
    assert abs(initial.联合得分-initial.F).max()<EPS
    assert abs(initial.最低排放比-initial.单项最小排放比).max()<EPS
    export(z,'浙江广东排放边界')
    export(pd.DataFrame(peers),'浙江广东最低排放参照')
def all_pairs():
    base=tbl('主对照逐省年')
    aux=tbl('口径与参照变化逐省年')
    result=[]
    for sc in SCALES:
        for c in ['全期原始','同期','序贯']:
            q=base[base.规模==sc].copy() if c=='全期原始' else aux[(aux.条件==c)&(aux.规模==sc)].copy()
            q=q.sort_values(KEY).reset_index(drop=True)
            assert len(q)==270
            a=arr(q)
            if c=='全期原始':
                r=q.单项最小排放比.to_numpy()
            else:
                y=q.year.to_numpy()
                r=np.array([dependent(a[y==y[i] if c=='同期' else y<=y[i]]/x,sc) for i,x in enumerate(a)])
                r[np.abs(r-1)<EPS]=1.
            q['最低排放比']=r
            q['最低排放']=r*q.Carbon
            q['碳强度']=100*q.Carbon/q.GDP_constant
            q['口径']=c
            x=q[['规模','口径',*KEY,'F','最低排放比','最低排放','Carbon','GDP_constant','碳强度']].copy()
            for k in x.columns[4:]:x[k+'增幅']=x.groupby('province')[k].pct_change()
            for k in ['F','最低排放比']:
                x[k+'同升']=(x.groupby('province')[k].diff()>EPS)&(x.Carbon增幅>0)&(x.碳强度增幅>0)
            result.append(x[x.year>2014])
    d=pd.concat(result,ignore_index=True)
    assert len(d)==1440
    assert (d.最低排放比同升==((d.最低排放增幅>d.Carbon增幅+EPS)&(d.Carbon增幅>0)&(d.Carbon增幅>d.GDP_constant增幅))).all()
    d['两项均同升']=d.F同升&d.最低排放比同升
    export(d,'三种前沿两类指标升降')
    print(d.groupby(['规模','口径'])[['F同升','最低排放比同升','两项均同升']].sum().to_string())
    print('六个条件交集',d.groupby(KEY).两项均同升.all().sum())
if __name__=='__main__':
    dominance()
    example()
    all_pairs()
    print('支配关系和个案核对完成')
