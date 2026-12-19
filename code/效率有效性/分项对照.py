"""将改变可行集、改变计分、真实碳能比差异和规模假设分开。所有相关均同年等省权。"""
from 基础 import *
from itertools import combinations
def tri(d):
    yrs=d.year.to_numpy()
    i,j=np.triu_indices(len(d),1);ok=yrs[i]==yrs[j]
    return i[ok],j[ok]
def diff(d,i,j,k):
    a=d[k].to_numpy()
    return sign(a[i]-a[j])
def ranks(d,x):
    # 普通模型已把紧邻一的数统一为一。其余按原精度。
    return d.groupby('year')[x].rank(method='average',ascending=False)
def compare(d,x,y):
    a,b=d[x],d[y];v=b-a;delta=v.abs();ra,rb=ranks(d,x),ranks(d,y)
    mov=abs(ra-rb)
    i,j=tri(d)
    u,t=diff(d,i,j,x),diff(d,i,j,y)
    return dict(起点=x,终点=y,省年=len(d),起点均分=a.mean(),终点均分=b.mean(),净均差=v.mean(),均绝对差=delta.mean(),
                中位绝对差=delta.median(),最大绝对差=delta.max(),变化超一亿分之一=int((delta>EPS).sum()),
                变化超百万分之一=int((delta>1e-6).sum()),变化超千分之一=int((delta>.001).sum()),变化超百分之一=int((delta>.01).sum()),
                名次改变=int((mov>0).sum()),平均位差=mov.mean(),最大位差=mov.max(),位差至少五=int((mov>=5).sum()),
                年均秩相关=np.mean([rho(q[x],q[y]) for _,q in d.groupby('year')]),
                前五重合数=int(((ra<=5)&(rb<=5)).sum()),总对数=len(i),顺序相反=int((u*t==-1).sum()),
                至少一端并列=int(((u*t)==0).sum()),单端并列=int(((u==0)^(t==0)).sum()))
def paths(d,detail=False):
    i,j=tri(d)
    b,e,f=(diff(d,i,j,k) for k in FORMS)
    ok=(b*e*f)!=0
    seen=(b!=f)&(e==f)&ok
    new=(b!=f)&(b==e)&ok
    cancel=(b==f)&(b!=e)&ok
    assert np.all((seen|new)==((b!=f)&ok)) and np.all((new|cancel)==((e!=f)&ok))
    if not detail:
        return dict(比较对=len(b),并列数=int((~ok).sum()),一般转实际=int(((b!=f)&ok).sum()),
                    一般转等比=int(((b!=e)&ok).sum()),等比转实际=int(((e!=f)&ok).sum()),
                    等比也会反转=int(seen.sum()),实际新增=int(new.sum()),实际抵消=int(cancel.sum()),
                    等比变实际反转率=((e!=f)&ok).sum()/ok.sum())
    z=pd.DataFrame({'年份':d.year.to_numpy()[i],'甲省':d.province.to_numpy()[i],'乙省':d.province.to_numpy()[j],
                    '一般甲减乙符号':b,'等比甲减乙符号':e,'实际甲减乙符号':f,
                    '路径':np.select([~ok,seen,new,cancel],['有并列','等比也反转','实际新增','实际抵消'],default='顺序不变')})
    for f in FORMS:z[f+'甲减乙']=d[f].to_numpy()[i]-d[f].to_numpy()[j]
    return z
def level(z,cols=FORMS):
    a=z.sort_values(KEY).copy()
    a['强度']=a.Carbon/a.GDP_constant
    a['碳能比']=a.Carbon/a.energy_total
    for k in [*cols,'强度','碳能比','Carbon']:
        a[k+'差']=a.groupby('province')[k].diff()
    return a[a.Carbon差.notna()].copy()
def rise(z,cols):
    a=level(z,cols)
    co=(a.Carbon差>0)&(a.强度差>0)
    i=(a.F差>EPS)&co
    result=[]
    for k in cols:
        v=sign(a[k+'差'])
        g=v>0
        result.append(dict(模型=k,变化段=len(v),提高=int(g.sum()),持平=int((v==0).sum()),
                           提高且排放升=int((g&(a.Carbon差>0)).sum()),提高且强度升=int((g&(a.强度差>0)).sum()),
                           提高且碳能比升=int((g&(a.碳能比差>0)).sum()),三项同升=int((g&co).sum()),
                           本规模实际同升保留=int((g&i).sum()),相对实际方向反转=int((v*sign(a.F差)<0).sum()),
                           一般转此项方向反转=int((v*sign(a.B差)<0).sum()),与强度改善同向=int((v*sign(a.强度差)<0).sum())))
    return result
def calc():
    df=tbl('主对照逐省年')
    lst=[];pr=[];pairs=[];rises=[];ids=[]
    for sc,d in df.groupby('规模',sort=False):
        d=d.reset_index(drop=True)
        rel=[('B','F'),('B','E'),('E','F'),('普通B','R'),('R','普通F'),('普通B','普通F'),('普通E','普通F'),
             ('方向B','方向F'),('KL','B'),('KL','KLC'),('KL','F'),('KLC','F'),('F','单项最小排放比'),('普通F','F'),('方向F','F')]
        for a,b in rel:lst.append({'规模':sc,**compare(d,a,b)})
        assert (d.R-d.普通B>=-TOL).all()
        sub=d[d.R-d.普通B>EPS].copy();sub['约束引起的分差']=sub.R-sub.普通B
        assert abs(sub.R组合排放比-1).max()<TOL
        ids.append(sub[['规模',*KEY,'普通B','R','普通F','B组合排放比','R组合排放比','约束引起的分差']])
        p=paths(d,True);p.insert(0,'规模',sc);pairs.append(p)
        pr.append(dict(规模=sc,年份='全期',**paths(d)))
        assert pr[-1]['并列数']==0
        for yr,t in d.groupby('year'):pr.append(dict(规模=sc,年份=str(yr),**paths(t)))
        for q in rise(d,FORMS+['普通B','R','普通F','方向B','方向F','单项最小排放比','KL','KLC']):
            rises.append({'规模':sc,**q})
    z=df[df.规模=='VRS'].merge(df[df.规模=='CRS'],on=KEY,suffixes=['V','C'],validate='1:1')
    for k in FORMS+['普通F','单项最小排放比']:lst.append({'规模':'跨规模',**compare(z,k+'V',k+'C')})
    export(pd.DataFrame(lst),'评分与排序增量')
    export(pd.concat(pairs),'省际成对反转明细')
    export(pd.concat(ids),'纯约束改变的省年')
    export(pd.DataFrame(pr),'成对反转路径')
    export(pd.DataFrame(rises),'升降与碳表现')
    g=pd.concat([level(q) for _,q in df.groupby('规模')]).sort_values(['规模',*KEY])
    for f in FORMS:
        g[f+'同升']=(g[f+'差']>EPS)&(g.Carbon差>0)&(g.强度差>0)
    export(g[['规模',*KEY,'Carbon差','强度差','碳能比差','B差','E差','F差','B同升','E同升','F同升']],'同省变化对照')
    v=g[g.规模=='VRS'].set_index(KEY);c=g[g.规模=='CRS'].set_index(KEY)
    assert len(v)==len(c)==240 and v.index.equals(c.index)
    for scale, frame_ in [('VRS',v),('CRS',c)]:
        check=next(row['三项同升'] for row in rises if row['规模']==scale and row['模型']=='F')
        assert int(frame_.F同升.sum())==check
    if V==DOCUMENTED:
        assert v.F同升.sum()==17
    print('三项同升 V/C/重叠',v.F同升.sum(),c.F同升.sum(),(v.F同升&c.F同升).sum())
    print('主对照反转',[(x['规模'],x['一般转实际'],x['等比转实际']) for x in pr if x['年份']=='全期'])


def paired(d,base):
    t=d.merge(base[KEY+['F','Carbon','GDP_constant']],on=KEY,validate='1:1',suffixes=['','原'])
    assert len(t)==len(d)
    rep=compare(t,'F原','F')
    v=level(d).set_index(KEY);u=level(base).set_index(KEY).loc[v.index]
    def same(q):return (q.Carbon差>0)&(q.强度差>0)&(q.F差>EPS)
    sub=same(v);raw=same(u)
    pe=compare(t,'E','F')
    return dict(**rep,同升数=int(sub.sum()),参照同升=int(raw.sum()),同升交集=int((raw&sub).sum()),
                反向段=int((sign(v.F差)*sign(u.F差)<0).sum()),变化段=len(v),
                实际相对等比位差=pe['平均位差'],实际相对等比换位数=pe['名次改变'],**paths(t))
def more():
    a=tbl('主对照逐省年')
    b=tbl('口径与参照变化逐省年')
    j=tbl('逐省移出三种评分')
    comp=[];jk=[];h=[]
    for sc in SCALES:
        d=a[a.规模==sc]
        z=b[b.规模==sc]
        for k,x in z.groupby('条件'):
            t=z[z.条件=='三年原始'] if k.startswith('三年') else d
            comp.append(dict(规模=sc,比较条件=k,基准='三年原始' if k.startswith('三年') else '全期原始',**paired(x,t)))
        for drop,x in j[j.规模==sc].groupby('移出省份'):
            q=d[d.province!=drop].copy()
            t=x.merge(q[KEY+KLE],on=KEY,validate='1:1')
            # 两端年度都只在剩余 29 省重新排序，排除名次自然递补。
            prev=level(q).set_index(KEY);now=level(t).set_index(KEY)
            keep=(prev.F差>EPS)&(prev.Carbon差>0)&(prev.强度差>0)
            zz=(now.F差>EPS)&keep
            h.extend([[sc,drop,p,yr,int(zz.loc[p,yr])] for p,yr in keep[keep].index])
            orig=paths(q)
            r=paired(t,q)
            jk.append(dict(规模=sc,移出省份=drop,原一般转实际=orig['一般转实际'],原等比转实际=orig['等比转实际'],**r))
    jz=pd.DataFrame(jk)
    export(pd.DataFrame(comp),'投入边界与参照敏感性')
    export(jz,'逐省移出对增量及同升的影响')
    count=pd.DataFrame(h,columns=['规模','移出省份',*KEY,'保留']).groupby(['规模',*KEY]).保留.agg(['sum','count']).reset_index()
    assert count['count'].eq(29).all()
    export(count.rename(columns={'sum':'同升保留次数','count':'其他省移出次数'}),'同升逐省留出稳定性')
    for sc,t in jz.groupby('规模'):
        print(sc,'移出后反转对范围',t.等比转实际.min(),t.等比转实际.max(),'总比较对数',t.比较对.unique())
    print('口径检验完成')
if __name__=='__main__':
    calc()
    more()
