"""分项、效率、名次、方向、边界与跨年配对。配对正值均表示左侧候选更好。"""
from 共用 import *
from itertools import product
from scipy.stats import spearmanr
def div(n,d):return n/d if d else np.nan
def perf(y,alt=False):
    x='同前沿' if alt else ''
    n=len(y)
    t=y[x+'实际方向'].values;p=y[x+'预测方向'].values
    tp=int(sum((t<0)&(p<0)));pos=int(sum((t>0)&(p>0)))
    nu=int(sum(t>0));nd=int(sum(t<0));pred=int(sum(p<0))
    no=bool((p==0).all())
    return dict(样本=n,上升数=nu,下降数=nd,实际持平=n-nu-nd,预测持平=int(sum(p==0)),预报下降=pred,
         上升判对=pos,下降判对=tp,漏报下降=nd-tp,误报下降=pred-tp,判对数=int(sum(t==p)),
         方向准确率=np.nan if no else np.mean(p==t),上升召回率=np.nan if no else div(pos,nu),下降召回率=np.nan if no else div(tp,nd),
         下降精确率=div(tp,pred),下降F1=np.nan if no else div(2*tp,pred+nd),
         平衡准确率=np.nan if no else (div(tp,nd)+div(pos,nu))/2)
def stats(df,alt=False):
    a=[]
    for m in SCORES+['全升']:
        z=df[df.方法==('R' if m=='全升'else m)].copy()
        if m=='全升':
            z['预测方向']=1;z['同前沿预测方向']=1
            a.append({**names(m),**perf(z,alt)})
            continue
        rho=[spearmanr(v.预测得分名次,v.核算得分名次).statistic for _,v in z.groupby('year')]
        year=z.groupby('year').绝对误差.mean()
        a.append({**names(m),**perf(z,alt),**dict(MAE=z.绝对误差.mean(),RMSE=np.sqrt((z.误差**2).mean()),平均偏差=z.误差.mean(),中位绝对误差=z.绝对误差.median(),
        最大绝对误差=z.绝对误差.max(),最差年=year.idxmax(),最差年MAE=year.max(),名次MAE=z.名次误差.mean(),名次全对=sum(z.名次误差==0),
        名次差不超一位=sum(z.名次误差<=1),最大名次差=z.名次误差.max(),年均Spearman=np.mean(rho),前五重合=z.前五命中.sum(),前五总数=len(rho)*5,
        名次升降持平三分类命中=(z.名次升降实际==z.名次升降预测).mean(),跨界误判=z.跨界误判.sum())})
    return pd.DataFrame(a)
def component(a):
    g=a.groupby(['基础量','方法','名称'])
    z=g.agg(样本=('核算量','size'),平均绝对对数误差=('绝对对数误差','mean'),MAPE百分数=('绝对百分误差','mean'),平均有符号对数误差=('带符号对数误差','mean'),
         中位绝对对数误差=('绝对对数误差','median'),最大绝对对数误差=('绝对对数误差','max')).reset_index()
    z['平均绝对对数误差排序']=z.groupby('基础量').平均绝对对数误差.rank(method='min')
    return z
def group_detail(df):
    # 事后分组只用于误差诊断，不向模型传入下降或跨界标志。
    diag=[]
    for m,u in df.groupby('方法'):
        if m=='沿分':continue
        for reason,x in [('全部',u),('上年得分大于1',u[u.上年超效率]),('上年得分不大于1',u[~u.上年超效率]),('核算跨界',u[u.真实两期跨界]),
            ('核算不跨界',u[~u.真实两期跨界]),('预测核算异侧',u[u.跨界误判]),('预测核算同侧',u[~u.跨界误判]),
            ('实际下降',u[u.实际方向<0]),('实际上升',u[u.实际方向>0]),('上年分距1不超过0.05',u[abs(u.上年分-1)<=.05]),
            ('上年分距1超过0.05',u[abs(u.上年分-1)>.05]),('实际变动至多0.01',u[abs(u.核算得分-u.上年分)<=.01]),('实际变动大于0.01',u[abs(u.核算得分-u.上年分)>.01])]:
            if len(x):
                diag.append(dict(分组=reason,**names(m),**perf(x),MAE=x.绝对误差.mean(),名次MAE=x.名次误差.mean(),绝对误差占比=x.绝对误差.sum()/u.绝对误差.sum()))
    return pd.DataFrame(diag)
def report(dst):
    a=get('分项预测逐项',dst);z=get('效率名次方向逐项',dst)
    out=stats(z);alt=stats(z,True)
    save(out,'四类表现汇总',dst);save(alt,'上年同前沿重评_方向检验',dst)
    save(component(a),'基础量误差',dst)
    save(group_detail(z),'评分边界与下降分组',dst)
    save(z[z.实际方向<0],'实际下降与漏报记录',dst)
    save(z[z.跨界误判],'预测与核算分居边界两侧',dst)
    save(pd.concat([stats(w).assign(预测年=t)for t,w in z.groupby('year')]),'逐年效率排名方向',dst)
    c=pd.concat([component(w).assign(预测年=t) for t,w in a.groupby('year')])
    save(c,'逐年基础量误差',dst)
    if dst==OUT:
        save(pd.concat([stats(z[z.year<=2020]).assign(时段='2018—2020'),stats(z[z.year>=2021]).assign(时段='2021—2022')]),'早晚期分段',dst)
        save(pd.concat([component(a[a.year<=2020]).assign(时段='2018—2020'),component(a[a.year>=2021]).assign(时段='2021—2022')]),'分项早晚期',dst)
        p=[]
        for (m,n),g in z.groupby(['方法','province']):
            p.append(dict(province=n,**names(m),MAE=g.绝对误差.mean(),名次MAE=g.名次误差.mean(),**perf(g)))
        save(pd.DataFrame(p),'按省汇总',dst)
        compare(z,a)
    return out
# 重抽权重在所有配对间一致，不将每个省年视为独立抽样单位。
def draw():
    rg=np.random.default_rng(20261218)
    return {n:rg.multinomial(n,np.ones(n)/n,size=19999)/n for n in [30,5]}
B=draw()
flips=np.array(list(product([-1,1],repeat=5)))
def paired(g,col,left,right,metric,base='效率',wider=False):
    wide=g.pivot(index=KEY,columns='方法',values=col)
    red,blue=wide[left],wide[right]
    d=((red-blue) if wider else (blue-red)).unstack()
    assert d.shape==(30,5) and d.notna().all().all()
    byp=d.mean(axis=1).to_numpy();byy=d.mean(axis=0).to_numpy()
    y=byy.mean()
    drop1=(byy.sum()-byy)/4;drop2=(byp.sum()-byp)/29
    signp=(abs(flips@byy/5)>=abs(y)-1e-12).mean()
    return dict(类别=base,指标=metric,方案=left,对照=right,方案均值=red.mean(),对照均值=blue.mean(),改善=y,
        相对改善百分数=100*div(y,blue.mean()) if not wider else np.nan,胜年=sum(byy>1e-12),负年=sum(byy< -1e-12),胜省=sum(byp>1e-12),负省=sum(byp< -1e-12),
        胜省年=(d.values>1e-12).sum(),负省年=(d.values< -1e-12).sum(),
        **{f'{i}年改善':v for i,v in zip(MAIN,byy)},
        留一年最小改善=drop1.min(),留一年最大改善=drop1.max(),留一省最小改善=drop2.min(),留一省最大改善=drop2.max(),
        省重抽下限=np.quantile(B[30]@byp,.025),省重抽上限=np.quantile(B[30]@byp,.975),
        年重抽下限=np.quantile(B[5]@byy,.025),年重抽上限=np.quantile(B[5]@byy,.975),按年翻号双侧比例=signp)
def compare(z,a):
    z=z.copy()
    z['命中']=z.方向命中.astype(float);z.loc[z.方法=='沿分','命中']=np.nan
    v=z[z.方法=='M'].copy();v['方法']='全升';v['命中']=(v.实际方向==1).astype(float)
    b=pd.concat([z,v])
    p=[]
    for k in SCORES:
        for n in ['M','R','直预','沿分','旧分','全升']:
            if k==n:continue
            if n!='全升':
                p.append(paired(z,'绝对误差',k,n,'得分MAE'))
                p.append(paired(z,'名次误差',k,n,'名次MAE'))
            if n!='沿分' and k!='沿分':p.append(paired(b,'命中',k,n,'方向准确率','效率',True))
    for left,right in [('W','W18'),('H','H18'),('分均','MR')]:
        for key,score in [('绝对误差','得分MAE'),('名次误差','名次MAE'),('命中','方向准确率')]:
            p.append(paired(b,key,left,right,score,'效率',key=='命中'))
    save(pd.DataFrame(p),'效率名次方向配对与稳定性')
    comps=[]
    for tg,g in a.groupby('基础量'):
        for m in METHODS:
            for b0 in ['M','R','L','T','Z']:
                if m!=b0:comps.append(paired(g,'绝对对数误差',m,b0,'平均绝对对数误差',tg))
    save(pd.DataFrame(comps),'基础量配对与稳定性')
    k=pd.read_csv(ROOT/'论文正文/第三章/复核资料/资本递推底表.csv')
    t=a[a.基础量=='资本存量'].merge(k[KEY+['证据类别','外推流量留存占比','Capital']],on=KEY,validate='m:1')
    assert len(t)==150*len(METHODS) and np.allclose(t.核算量,t.Capital)
    u=t.assign(本年组别=np.where(t.证据类别=='增速外推','当年外推','当年有金额'))
    save(pd.concat([u.groupby(['本年组别','方法']).agg(样本=('核算量','size'),绝对对数误差=('绝对对数误差','mean'),MAPE百分数=('绝对百分误差','mean')).reset_index(),
           t.groupby(['证据类别','方法']).agg(样本=('核算量','size'),绝对对数误差=('绝对对数误差','mean'),MAPE百分数=('绝对百分误差','mean')).reset_index().rename(columns={'证据类别':'本年组别'})]),'资本按金额来源分组')
def run():
    tab=report(OUT);report(TEST)
    print(tab[['方法','MAE','名次MAE','方向准确率','下降判对','误报下降','下降召回率','平衡准确率']].round(6).to_string(index=False))
if __name__=='__main__':run()
