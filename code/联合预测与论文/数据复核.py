"""从修订输入和相应汇总资料逐式复算，含对 22 份原清单的本地可选校验。"""
from 公共 import *
import re
SRC=REPO/'来源';QC=REPO/'核验';OLD=ROOT/'论文正文/第三章/复核资料'
def validate_raw(p):
    import openpyxl
    files=read('清单文件清单',SRC).set_index(['年份','类别'])
    mapping=read('清单省年核对',QC).set_index(KEY)
    fuels=read('燃料参数',OLD)
    notes=read('清单47个部门行对应',QC)
    def norm(s):return re.sub('[^a-z]','',str(s).strip().lower().replace('&','and'))
    hh=fuels.每原单位PJ.values
    result=[]
    for t in range(2013,2024):
        bs=[]
        for cat in ['能源','排放']:
            w=files.loc[(t,cat)];f=TOP/w.相对路径
            assert digest(f)==w.SHA256
            bs.append(openpyxl.load_workbook(f,read_only=True,data_only=True))
        for name in p.xs(t,level=1).index:
            sheet=mapping.loc[(name,t),'sheet']
            cells=[list(b[sheet].values)for b in bs]
            e,c=cells
            assert [norm(k)for k in e[0][1:18]]==[norm(k)for k in c[0][1:18]]==list(fuels.ceads_field.map(norm))
            assert [l[0].strip() for l in e[3:50]]==notes.原能源部门名.tolist()
            assert [l[0].strip() for l in c[4:51]]==notes.原排放部门名.tolist()
            assert all(c[1][j].strip()=='Mt CO2' for j in range(1,18))
            assert [s.strip()for s in e[1][1:18]]==['10^4 ton' if j=='万吨'else '10^8 cu.m'for j in fuels.原单位]
            assert not any(any(r[10:14]) for r in e[68:70])
            v=np.array([l[1:18] for l in e[3:50]],float)
            z=np.array([l[1:18] for l in c[4:51]],float)
            ll=np.array(c[3][1:18],float)
            n=np.array(e[66][1:18],float)
            ah=np.array(e[53][1:18],float)+np.array(e[54][1:18],float)
            assert np.isfinite(v).all() and np.isfinite(z).all()
            assert np.max(abs(v.sum(0)-np.array(e[2][1:18],float)))<1e-7
            assert np.max(abs(ll-z.sum(0)))<1e-7
            assert abs(ll.sum()+c[3][21]-c[3][22])<1e-7
            # 原始部门行已排序，依据行名取得五行业及电热部门。
            b=notes.index[notes.能源表行.between(25,29)].values
            e0=notes.index[notes.能源表行==42][0]
            q=v.copy()
            for j in range(17):
                denom=v[b,j].sum()
                if denom>0:q[b,j]=v[b,j]-v[b,j]/denom*n[j]
                if j==15:q[:,j]=0
                q[e0,j]+=ah[j]
            q=q.clip(min=0)
            S=q.sum(0)*hh
            pt=p.loc[(name,t)]
            result.append([name,t,sheet,S.sum()/.292712-pt.energy_total,ll.sum()-pt.Carbon,S[:8].sum()/S.sum()-pt.es,
                 sum((q.sum(0)>1e-9)!=(ll>1e-9)),np.sum((q>1e-9)!=(z>1e-9)),np.max(abs(ll-z.sum(0))),abs(ll.sum()+c[3][21]-c[3][22])])
        for b in bs:b.close()
    a=pd.DataFrame(result,columns=KEY+['表','能耗差','燃烧排放差','煤比重差','省级燃料零正差','部门燃料零正差','按部门加总最大差','范围一扣过程差'])
    assert a[['能耗差','燃烧排放差','煤比重差']].abs().max().max()<1e-7
    assert a.query('year<2023').省级燃料零正差.sum()==1
    assert a.query('year==2023').省级燃料零正差.sum()==18
    dump(a,'原始工作簿复读',AUD)
    print('22 份原始工作簿复核通过',a.iloc[:,3:6].abs().max())
def run():
    x=read('修订面板_2013至2023_含用途',BASE)
    assert x[KEY].duplicated().sum()==0 and x.groupby('province').size().eq(11).all()
    p=x.set_index(KEY).sort_index()
    assert len(x)==330 and np.isfinite(p[core.fields+XS]).all().all()
    g=read('国家数据分省年度_五经普',SRC).set_index(KEY).sort_index()
    assert p.index.equals(g.index)
    ar=[]
    def add(col,a,b,tol=1e-7):
        f=np.asarray(a);q=np.asarray(b)
        assert f.shape==q.shape
        top=np.max(abs(f-q))
        assert top<tol,(col,top)
        ar.append([col,f.size,top,tol])
    y=p.GDP_constant.unstack()
    add('产出水平基准',y[2015],g.xs(2015,level=1).现价GDP亿元)
    add('300段增幅',y.values[:,1:]/y.values[:,:-1],g.GDP指数上年100.unstack().values[:,1:]/100)
    for k,r in [('ind',g.二产增加值亿元/g.现价GDP亿元),('rd',p.研发经费亿元/g.现价GDP亿元),('open',p.进出口亿元/g.现价GDP亿元),('lnKY',np.log(p.Capital/p.GDP_constant)),('lnEY',np.log(p.energy_total/p.GDP_constant)),('lnYP',np.log(p.GDP_constant/p.Population)),('碳能比',p.Carbon/p.energy_total),('碳强度',p.Carbon/p.GDP_constant)]:
        add(k,p[k],r)
    add('排放拆分',p.范围1合计Mt-p.过程Mt,p.Carbon)
    f=read('17类燃料逐项核验',QC).sort_values(KEY+['序号'])
    assert f.groupby(KEY).size().eq(17).all()
    cal=f.热值PJ每原单位*f.文献燃烧量/.292712
    add('折标',cal,f.文献量折标万吨)
    f['重算量']=cal
    add('燃烧能耗',f.groupby(KEY).重算量.sum(),p.energy_total)
    add('热量煤比重',f[f.序号<=8].groupby(KEY).重算量.sum()/p.energy_total,p.es)
    add('燃烧排放',f.groupby(KEY).原始燃烧Mt.sum(),p.Carbon)
    cap=read('资本递推底表',OLD).sort_values(KEY)
    n=read('全国价格与资本形成',OLD).set_index('year')
    def wt(y):
        r=n.loc[2001:y];a=r.PPI-r.CPI
        return (a@(r.投资价格-r.CPI))/(a@a)
    assert round(wt(2019),6)==.480067 and round(wt(2015),6)==.400433
    vv=cap[cap.year>=2020]
    add('资本价格代理',vv.投资价格,vv.year.map(n.PPI)*wt(2019)+vv.用于组合的省CPI*(1-wt(2019)))
    price=(cap.投资价格/100).groupby(cap.province).cumprod()
    add('不变价投资',cap.名义投资/price,cap.不变价投资)
    vals=cap.set_index(KEY).不变价投资.unstack()
    avg=(vals.values[:,1:6]/vals.values[:,:5]-1).mean(axis=1)
    init=vals[2001].values/(.1096+avg);stk=[init]
    for t in range(2001,2024):stk.append(.8904*stk[-1]+vals[t].values)
    add('资本递推',np.stack(stk,axis=1),cap.set_index(KEY).Capital.unstack().values)
    add('资本链接',p.Capital,np.stack(stk,axis=1)[:,13:].ravel())
    dump(pd.DataFrame(ar,columns=['复核项','核对数','最大绝对差','验收容差']),'数据公式核查',AUD)
    ab=read('预处理预测汇总',BASE);ab=ab[ab.训练起年==2015]
    ab0=read('非能源扣减_预测汇总',BASE).query('起点==2015')
    lines=[]
    for k in ['修订','仅省固投增速补缺','投资价格仅用省CPI','全省扣减超额','沿用旧经济比率','开放度封顶','取消标准化','加滞后均光','加滞后差分']:
        if k!='全省扣减超额':
            b=ab[ab.条件==k].set_index('时期')
            lines.append([k,b.at['2018—2022','MAE'],b.at['2018—2022','名次MAE'],b.at['2023','MAE']])
        else:
            b=ab0.set_index('时期');lines.append([k,b.at['2018—2022','替代误差'],b.at['2018—2022','替代名次误差'],b.at['2023','替代误差']])
    dump(pd.DataFrame(lines,columns=['条件','主期MAE','主期名次误差','压力期MAE']),'同窗预处理对照',AUD)
    results=read('2023能源处理分歧对评分的影响',BASE).set_index('province')
    hist=mainx();ref=peer(hist,2023).values
    o=read('效率逐项',PO)
    now=results[core.fields].copy()
    now['energy_total']=results.取消全扣E
    scores=pd.Series(core.frozen(now.values,ref),index=now.index)
    assert np.max(abs(scores-results.取消全扣核算))<1e-7
    arr=[]
    for k,s in o.groupby('方法'):
        b=s.set_index('province')
        arr.append(dict(方法=k,原MAE=b.绝对误差.mean(),替代MAE=abs(b.预测得分-scores).mean(),原名次MAE=b.名次误差.mean(),
            替代名次MAE=abs(b.预测得分名次-scores.rank(ascending=False)).mean(),核算名次改变数=sum(b.核算得分名次!=scores.rank(ascending=False).reindex(b.index))))
    dump(arr,'替换2023其他石油制品处理',AUD)
    if '--原表' in sys.argv:validate_raw(p)
    print('逐式复算通过',len(ar))
if __name__=='__main__':run()
