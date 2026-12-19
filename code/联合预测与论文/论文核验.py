"""逐表核对正文显示值、单位精度与出处，检查标题、公式与引文。"""
from 公共 import *
from 编附录 import STEM
from urllib.parse import unquote
import re
S=(PAPER/(STEM+'.md')).read_text('utf-8-sig')
tbs={};parts=re.split(r'\n\s*\n',S.strip())
for i,c in enumerate(parts):
    if c.startswith('**表 '):
        id=c.split('　')[0][4:]
        assert id not in tbs
        rows=[[q.strip()for q in l.strip('|').split('|')]for l in parts[i+1].splitlines()]
        assert all(len(row)==len(rows[0])for row in rows),id
        tbs[id]=rows[2:]
logs=[]
def cell(id,i,j,x,origin=''):
    q=tbs[id][i][j]
    if isinstance(x,str):
        ok=q==x
    else:
        a=q.replace(',','').replace('−','-').replace('%','').strip()
        tol=0 if '.' not in a else .50000001*10**(-len(a.split('.')[1]))
        ok=abs(float(a)-x)<=tol+1e-12
    logs.append([id,i+1,j+1,q,x,origin,ok])
def row(id,i,values,origin,start=1):
    for j,v in enumerate(values,start):cell(id,i,j,v,origin)
def verify3():
    h=read('省年历史评分',HI)
    x=read('修订面板_2013至2023_含用途',BASE)
    for i,(l,r)in enumerate([(2013,2013),(2014,2022),(2015,2022),(2018,2022),(2023,2023)]):
        cell('3-1',i,2,int(x.year.between(l,r).sum()),'修订面板_2013至2023_含用途')
    for i,n in enumerate(core.fields):
        vals=h[n]
        cell('3-2',i,3,vals.mean(),'省年历史评分')
        cell('3-2',i,4,f'{vals.min():,.2f}—{vals.max():,.2f}','省年历史评分')
    a=read('清单年度核验汇总',REPO/'核验')
    for i,(l,r)in enumerate([(2013,2017),(2018,2022),(2023,2023)]):
        z=a[a.year.between(l,r)]
        for j,k in enumerate(['旧','文献']):
            ct=510*len(z);p=z[f'原清单为正而{k}量为零'].sum();b=z[f'原清单为零而{k}量为正'].sum()
            rows=read('17类燃料逐项核验',REPO/'核验')
            r0=rows[rows.year.between(l,r)]
            y=(r0['原始燃烧Mt']<=1e-9).sum()
            row('3-3',2*i+j,[ct,y-b,ct-y-p,p,b],'清单年度核验汇总及17类燃料逐项核验',2)
    a=mainx().loc[('湖南',2021)]
    xx=a[['ind','urb','rd','open','es']].tolist()+[np.log(a.Capital/a.GDP_constant),np.log(a.energy_total/a.GDP_constant),np.log(a.GDP_constant/a.Population)]
    for i,w in enumerate(xx):cell('3-4',i,2,w,'主分析底表_含2013起点')
    a=read('预处理历史汇总',BASE).set_index('条件')
    for tab,ks in [('3-5',['修订','首末人口均值','仅省固投增速补缺','投资价格仅用省CPI']),('3-6',['修订','旧基准新指数','新基准旧指数','改用现价GDP'])]:
        for i,n in enumerate(ks):row(tab,i,a.loc[n].iloc[:7],'预处理历史汇总')
    a=read('非能源扣减_汇总',BASE).iloc[0];row('3-5',4,[a[n]for n in ['平均绝对差','最大绝对差','名次变动数','平均名次差','最大名次差','同升替代','保留数']],'非能源扣减_汇总')
    for i,r in read('同窗预处理对照',AUD).iterrows():row('3-7',i,r.iloc[1:],'同窗预处理对照')
def verify4():
    g=read('九年均值与排序',HI)
    for i,r in g.head(3).iterrows():
        row('4-1',i,[r.province,r.得分,r.得分均值排序,r.CRS,r.CRS均值排序,r.普通VRS,r.普通CRS,r.规模效率],'九年均值与排序',0)
    for i,r in read('逐省移出汇总',HI).head(5).iterrows():row('4-2',i,[r.移出省份,r.计数,r.得分变动,r.平均变化,r.最大变化],'逐省移出汇总',0)
    for i,r in read('变化贡献汇总',HI).iterrows():
        row('4-3',i,[*r.iloc[1:4],r.iloc[6]if i<5 else '—',r.iloc[7]],'变化贡献汇总')
    q=read('升降交叉表',HI)
    for i,k in enumerate(['得分提高','得分下降','全部']):
        x=q[q.类别==k].数量
        row('4-4',i,[*x,x.sum()],'升降交叉表')
    a=read('九种参照与评分',HI).set_index('评分')
    for i,k in enumerate(['得分','CRS','序贯','方向分','序贯方向','同期']):
        r=a.loc[k];row('4-5',i,[r.平均名次差,r.年均秩相关,r.得分上升,r.三项同升,r.原例保留],'九种参照与评分')
    for i,(rate,r)in enumerate(read('边界同向压力',HI).groupby('比例')):
        row('4-6',i,[rate*100,r.跨界.sum(),(r.最大变动>.10).sum(),r.最大变动.max(),r.截顶最大变动.max(),r.方向最大变动.max()],'边界同向压力',0)
    for i,k in enumerate(['得分','统一碳能比','无碳列','无能耗列']):
        r=a.loc[k];row('4-7',i,[r.完全相同名次,r.平均名次差,r.最大名次差,r.年均秩相关,r.三项同升],'九种参照与评分')
def verify5():
    # 事后选例只用于解释两条路线，不用于拟合或挑选模型。
    d=read('效率逐项').query("方法 in ['D','R']").set_index(['province','year','方法'])
    err=d.绝对误差.unstack('方法')
    hit=d.方向命中.unstack('方法')
    gain=err.D-err.R
    subset=gain[(gain>0)&hit.R&~hit.D]
    assert len(gain)==150 and (gain>0).sum()==94 and len(subset)==16
    place,year=(subset-gain.mean()).abs().idxmin()
    assert f'**表 5-1　{place}省 {year} 年五项基础量及燃烧排放的还原**' in S
    v=read('基础量逐项').query('province==@place and year==@year and 方法=="R"').set_index('基础量')
    for i,k in enumerate(ALL):row('5-1',i,v.loc[k,['上期量','预测对数增长','预测量','核算量']],'基础量逐项')
    a=get('基础量误差').pivot(index='方法',columns='基础量',values='平均绝对对数误差')
    # 省级单项试验以 H 表示逐项择优，联合预测中的 H 则表示历史共同增速加地方项。
    rules=['M','L','T','R','MR','MRT','W','H']
    for i,k in enumerate(rules):
        row('5-2',i,a.loc[k,TARGETS],'基础量误差')
    local=get('四类表现汇总').set_index('方法')
    for i,k in enumerate(['直预',*rules]):
        row('5-3',i,local.loc[k,['MAE','RMSE']],'四类表现汇总')
    test=get('替回真实量_误差与下降识别').query("方法=='R'").set_index('替回真实量')
    row('5-4',0,[local.at['R','MAE'],'—'],'四类表现汇总')
    for i,k in enumerate(TARGETS,1):
        row('5-4',i,test.loc[k,['事后MAE','MAE减少']],'替回真实量_误差与下降识别')
    a=read('分项总表').query("基础量=='实际GDP'").set_index('方法')
    for i,k in enumerate(['R','H','N','G']):
        row('5-5',i,a.loc[k,['平均绝对对数误差','年度平均偏差绝对值','省际中心化绝对误差']],'分项总表')
    g=read('效率总表').set_index('方法')
    for i,k in enumerate(['R','N','G','Q']):
        score=g.at[k,'得分MAE']
        row('5-6',i,[score,100*(1-score/g.at['R','得分MAE']) if i else '—'],'效率总表')
    row('5-7',0,[local.at['沿分','MAE'],local.at['沿分','名次MAE'],'—','—'],'四类表现汇总')
    for i,k in enumerate(['R','N','Q'],1):
        e=g.loc[k]
        row('5-7',i,[e.得分MAE,e.名次MAE,f'{int(e.下降判对)} / {int(e.下降数)}',e.误报下降],'效率总表')
    a=read('重训与换资本')
    for i,r in enumerate([g]+[a[a.检查==k].set_index('方法')for k in ['逐省重训','仅省内增速补缺']]):
        row('5-8',i,r.loc[['D','M','R','N','G','Q'],'得分MAE'],'效率总表与重训与换资本')
    a=read('省年历史评分',HI).query('province=="广东"').set_index('year')
    for i,k in enumerate(['Carbon','GDP_constant','碳强度','得分','得分名次']):
        u=a.loc[2020,k];v=a.loc[2021,k]
        row('6-1',i,[u,v,(v/u-1)*100 if i<3 else v-u],'省年历史评分')


def verify_trace():
    lines=S.splitlines()
    marks=re.findall(r'\\tag\{([3-5]-\d+)\}',S)
    assert marks==[f'{n}-{j+1}'for n,c in [(3,13),(4,9),(5,12)]for j in range(c)]
    assert '​'not in S and '\ufeff' not in S and r'\[' not in S and r'\('not in S
    assert S.count('$$')==68
    assert len(tbs)==32
    pids=re.findall(r'^\*\*图 ([345]-\d+)　',S,re.M)
    assert len(pids)==len(set(pids))==13
    for n in pids:assert (ART/(n+'.png')).is_file()and (ART/(n+'.pdf')).is_file()and S.count(f'](图/{n}.png)')==1
    local=re.findall(r'\]\((?!https?://)([^)]+)\)',S)
    for item in local:assert (PAPER/unquote(item)).is_file(),item
    main,bib=S.split('# 参考文献\n',1)
    refs=re.findall(r'^\[(\d+)\] ',bib,re.M)
    rr=[]
    for r in re.findall(r'\[([0-9,\-]+)\]',main):
        for k in r.split(','):
            nums=list(map(int,k.split('-')))
            rr+=list(range(nums[0],nums[-1]+1))
    assert list(map(int,refs))==list(range(1,43))==list(dict.fromkeys(rr))
    for n in [3,4,5,6]:
        tb=[k for k in tbs if k.startswith(f'{n}-')]
        assert tb==[f'{n}-{i+1}' for i in range(len(tb))]
    assert set(j[0]for j in logs)=={k for k in tbs if k[0]in '3456'}
    assert len(logs)==468
    add=[]
    def req(a,b,c):
        assert b==c,(a,b,c)
        add.append([a,b,c,'通过'])
    g=read('省年历史评分',HI);q=read('变化精确分解',HI)
    req('历史测度',len(g),270);req('两种算法异值超过1e−10的省年',(g.两解绝对差>1e-10).sum(),0)
    req('相邻年度对',len(q),240);req('分解残差超1e−10的年度对',(q.加总残差.abs()>1e-10).sum(),0)
    a=read('增列同期比较',HI)
    for lab,col,total in [('主规则同升','得分分差',17),('五法保留','五法均升',9),('六法保留','六法均升',6),('六法及三个幅度要求','六法且三阈值',0)]:req(lab,int((a[col]>0).sum()),total)
    x=read('效率逐项')
    req('逐项稳健岭实际下降',len(x.query("方法=='R' and 实际方向<0")),55)
    req('R 有效跨界',len(x.query("方法=='R' and 跨界误判")),2)
    req('21项原表异常',len(read('实物量异常21项',ROOT/'论文正文/第三章/复核资料')),21)
    req('碳排放及能耗原工作表复查记录',len(read('原始工作簿复读',AUD)),330)
    d=read('省级实绩和后续宏观预测扰动',AUD)
    req('六轮评分总数',d.原始得分预测数.sum(),3420)
    req('六轮情景总数',d.情景评分数.sum(),48600)
    req('时序扰动最大变动',float(d[['五项差','得分差','区间差','情景差','九项文件最大差']].max().max()),0.)
    req('2023改扣减后名次发生变化',int(read('替换2023其他石油制品处理',AUD).核算名次改变数.min()),7)
    for n,ct in [('B-1',30),('C-1',17),('A-1',17),('A-2',9)]:
        req('附表'+n+'数据行数',len(tbs[n]),ct)
    req('引文条数',len(refs),42)
    req('编号公式',len(marks),34);req('图像对数',len(pids),13);req('表总数',len(tbs),32)
    req('正文对照项',len(logs),468)
    dump(pd.DataFrame(add,columns=['检查','实值','期望','结果']),'文稿结构与关键结论',AUD)
def main():
    checklock();verify3();verify4();verify5()
    record=pd.DataFrame(logs,columns=['表号','数据行','列号','显示值','核对值','来源表','精度内一致'])
    bad=record[~record.精度内一致]
    if len(bad):raise ValueError(bad.to_string(index=False))
    verify_trace()
    dump(record,'正文表格逐项核对',AUD)
    print('通过',len(record),'项。原始引文编号、图表文件、34式和文稿结构已核对。')
if __name__=='__main__':main()

