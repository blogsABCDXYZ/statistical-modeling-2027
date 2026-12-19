"""验收本轮数据及论文。用显式松弛量的另一种线性规划独立复核历史 SBM。"""
from 全流程 import *
import json,re,hashlib
from datetime import datetime
from scipy.optimize import linprog
from pathlib import Path

def equality_sbm(p,mat):
    """以缩放后的同业权重、尺度量、五项显式松弛量为未知数。普通阶段用 5 个等式。"""
    n=len(mat)
    A=mat.T/p[:,None]
    sens=np.array([1.,1.,1.,-1.,1.])
    common=[np.r_[np.ones(n),-1.,np.zeros(5)],np.r_[np.zeros(n),1.,0.,0.,0.,.5,.5]]
    obj=np.r_[np.zeros(n),1.,-np.ones(3)/3,0.,0.]
    rows=np.c_[A,-np.ones(5),np.diag(sens)]
    opts2=dict(primal_feasibility_tolerance=1e-9,dual_feasibility_tolerance=1e-9,ipm_optimality_tolerance=1e-10)
    ans=linprog(obj,A_eq=np.vstack([*common,rows]),b_eq=np.r_[0.,1.,np.zeros(5)],method='highs-ipm',options=opts2)
    if ans.success and ans.fun<1-1e-8:return ans.fun
    assert ans.success or ans.status==2
    obj[n+1:n+4]=1/3
    common[1][-2:]=-.5
    rows=np.c_[A*sens[:,None],-sens,-np.eye(5)]
    ans=linprog(obj,A_eq=np.vstack(common),b_eq=[0,1],A_ub=rows,b_ub=np.zeros(5),method='highs-ipm',options=opts2)
    assert ans.success
    return ans.fun

def read0(k):return pd.read_csv(out/(k+'.csv'))
def audit():
    logs=[]
    def check(label,result,rule,value=''):
        assert bool(result),(label,rule,value)
        logs.append([label,'通过',rule,str(value)])
    x=read(out/'修订面板_2013至2023_含用途.csv')
    check('省年键',len(x)==330 and x.groupby(level=0).size().eq(11).all() and set(x.index.get_level_values(1))==set(range(2013,2024)),'30省各11年且不重复',len(x))
    res0=read(SRC/'国家数据分省年度_五经普.csv')
    for col in list(res0):np.testing.assert_allclose(res0[col],x[col],rtol=1e-12)
    check('国家三表',len(res0)==330 and res0.shape[1]==3 and not res0.isna().any().any(),'GDP、二产、指数无缺失且与面板逐格相同',res0.size)
    ind=x.GDP指数上年100/100
    rel=ind.groupby(level=0).cumprod()
    def rep(s):return s.loc[(slice(None),2015)].reindex(x.index,level=0)
    exp0=rel/rep(rel)*rep(x.现价GDP亿元)
    a=abs(exp0-x.GDP_constant).max()
    check('独立链接',a<1e-7,'用全期指数累乘后除以基年累计指数复算，最大绝对差小于1e-7亿元',a)
    for n1,v1 in {'ind':x.二产增加值亿元/x.现价GDP亿元,'rd':x.研发经费亿元/x.现价GDP亿元,'open':x.进出口亿元/x.现价GDP亿元,'lnKY':np.log(x.Capital/x.GDP_constant),'lnEY':np.log(x.energy_total/x.GDP_constant),'lnYP':np.log(x.GDP_constant/x.Population),'碳能比':x.Carbon/x.energy_total,'碳强度':x.Carbon/x.GDP_constant}.items():
        np.testing.assert_allclose(x[n1],v1,atol=1e-12,rtol=1e-12)
    check('经济比率及强度',np.isfinite(x[features]).all().all(),'检查产业、研发、贸易、对数比及碳强度，八项输入无空白')
    k=read(QA/'经济口径逐省年对照.csv')
    u=read(QA/'地方统计年鉴与国家数据逐年核对.csv')
    check('地方表',len(u)==165 and u.指数差点.abs().max()<=.05000001 and u.超显示精度.sum()==1 and u.loc[('海南',2021),'超显示精度'],'15地165项指数相容，现价164项相容，1项如实保留')
    check('修订研发强度',k.xs(2023,level=1).考虑公报两次舍入后相容.eq('是').all(),'2023年30省与次年公报相容')
    b=pd.read_csv(QA/'17类燃料逐项核验.csv')
    d=b.groupby(keys).agg(e=('文献量折标万吨','sum'),c=('原始燃烧Mt','sum'),n=('序号','nunique'))
    assert x.index.equals(d.index) and len(b)==5610
    check('独立加总',d.n.eq(17).all() and np.allclose(x.energy_total,d.e,atol=1e-7,rtol=0) and np.allclose(x.Carbon,d.c,atol=1e-7,rtol=0),'5610行按品种分别复算能源及原始排放')
    np.testing.assert_allclose(x.es,b[b.序号<=8].groupby(keys).文献量折标万吨.sum()/d.e)
    check('燃烧边界',abs(x.Carbon-x.范围1合计Mt+x.过程Mt).max()<1e-7,'排放未纳入工业过程',abs(x.Carbon-x.范围1合计Mt+x.过程Mt).max())
    check('年度用途',len(read0('主分析底表_含2013起点'))==300 and period(x,2023,2023).用途.eq('跨版本压力测试').all(),'排除2023进入主线')
    h=read0('各方案历史测度')
    for tag,o in h.groupby('方案'):
        assert len(o)==270 and not o.duplicated(keys).any()
        assert np.array_equal(o.groupby('year').得分.rank(ascending=False),o.得分名次)
    check('八个版本',h.方案.nunique()==8,'2160行，逐年重排一致',len(h))
    j=read(out/'修订后历史效率与名次.csv')
    m=j[fields].to_numpy()
    scores=[equality_sbm(p,np.delete(m,i,axis=0)) for i,p in enumerate(m)]
    a=np.max(abs(np.asarray(scores)-j.得分))
    check('另一种线性规划',a<1e-7,'显式松弛量等式及内点法重算270个得分，最大偏差小于1e-7',a)
    w=read0('五经普与配套清单_参照权重')
    check('共同前沿',not ((w.province==w.参照省)&(w.year==w.参照年)).any() and abs(w.groupby(keys).权重.sum()-1).max()<1e-6,'无自参照且有效权重和为1')
    a=read0('原版所有路线复现偏差').iloc[:,2:]
    check('旧版复现',len(a)==27 and a.max().max()<1e-7,'27组上年分、当年分、预测与归档一致',a.max().max())
    for q in ['历史变化五项分解','预测及误差五项分解']:
        d=read0(q);u=d[growth].sum(axis=1)
        diff=(u+d.参照净贡献-d.正式得分变动) if '参照净贡献'in d else (u+d.上年自身入参照-d.总变化或预测偏差)
        check(q,diff.abs().max()<1e-7,'贡献逐项加总可还原',diff.abs().max())
    su=read0('三项修订分解_总体')
    check('修订贡献',np.max(abs(su.iloc[:,4:].sum(axis=1)-(su.新值-su.旧值)))<1e-7,'替换次序平均后还原差值')
    y=read0('各方案滚动预测')
    assert (y.groupby(['方案','评分','方法','year']).size()==30).all()
    u=read0('五经普与配套清单_训练权重')
    check('训练标签年份',(u.year<u.预测年).all() and len(y)==18000,'各折训练目标年份早于预测年份，8个版本共18000行',len(y))
    a=read0('五经普与配套清单_稳健岭系数').两解最大增速偏差.max()
    check('稳健岭',a<1e-7,'直接最优化与迭代加权解小于1e-7',a)
    z=read(out/'五经普与配套清单_预测特征及增长.csv')
    exp=x[features].groupby(level=0).shift().reindex(z.index)
    np.testing.assert_allclose(z[features],exp,atol=1e-11)
    check('特征年份',len(z)==180,'180组预测逐项还原至上年8项数据')
    dt=pd.read_csv(QA/'目标年及未来数据扰动检查.csv')
    check('未来信息测试',len(dt)==6 and dt.核对预测数.sum()==5220 and dt.预测最大变化.max()<1e-7 and dt.事后核算最大变化.min()>.001,'改变目标年及其后面板不影响当轮预测',dt.预测最大变化.max())
    for k,pred in [('分步原八项',.01467806637),('分步同窗八项',.01439984893),('直接同窗八项',.01847911575)]:
        tab=y[(y.方案==names['111'])&(y.评分=='原SBM')&(y.方法==k)&(y.year<2023)]
        a=abs(tab.预测-tab.核算).mean()
        check(k,len(tab)==150 and abs(a-pred)<1e-8,'逐项重算MAE',a)
    t=read0('版本差异_本省与参照分解')
    check('版本替换与参照',len(t)==270 and abs(t.本省九年贡献+t.外省九年贡献-t.总变化).max()<1e-8 and abs(t.被评行贡献+t.参照集贡献-t.总变化).max()<1e-8,'本省与其他省、当前观测与其余参照两种分组均还原270个差额')
    u=read0('GDP显示精度_两项各半个末位')
    check('显示精度',len(u)==270 and (u.共同向下名次!=u.得分名次).sum()==2 and (u.共同向上名次!=u.得分名次).sum()==6,'重新建立较高、较低两套前沿并复核名次')
    v=read0('非能源扣减_历史测度')
    check('非能源处理',len(v)==270 and v.超额.sum()==816 and v.绝对名次差.max()==1 and v.绝对名次差.gt(0).sum()==16,'仅改变无法在五行业内全额分摊的项目')
    return logs

def excel():
    import openpyxl
    book=R/'outputs/五经普复核_20261218/省级碳排放效率_修订对照.xlsx'
    a=openpyxl.load_workbook(book,data_only=True)
    f=openpyxl.load_workbook(book,data_only=False)
    assert len(a.worksheets)==7
    x=pd.read_csv(out/'修订面板_2013至2023_含用途.csv').sort_values(['year','province'])
    q=pd.read_csv(QA/'清单省年核对.csv').sort_values(['year','province'])
    q['偏差']=q.旧文献相对差百分比/100
    q['核对标志']=np.select([q.year==2023,q.旧文献部门超差格>0],['2023 跨版本','部门差异'],'未超阈值')
    z=pd.read_csv(out/'修订前后逐年效率排名.csv')
    for s0 in ['旧三项同升','新三项同升']:z[s0]=z[s0].map({True:'是',False:'否'}).fillna('不适用')
    p=pd.read_csv(out/'六种方法修订前后逐项.csv').sort_values(['方法','year','province'])
    p['时期']=np.where(p.year==2023,'跨版压力','滚动回测')
    p['方法']=p.方法.map(dict(分步原八项='分步扩展',分步同窗八项='分步同窗',直接同窗八项='直接同窗',沿用上年='沿用上年',同窗五项中位数='增长中位数',三年趋势='三年趋势'))
    ranks=pd.read_csv(out/'30省九年均分与名次.csv')
    g0=pd.read_csv(QA/'经济口径逐省年对照.csv').sort_values(['year','province'])
    def rows(d,cols):
     t=d[cols.split()]
     return json.loads(t.to_json(orient='values',double_precision=15,force_ascii=False))
    tab={'历史测度':rows(z,'province year 旧分 新分 分差 旧名次 新名次 名次提升 旧三项同升 新三项同升'),'九年排名':rows(ranks,'province 旧均分 新均分 旧均分名次 新均分名次 均分名次提升 年均绝对位移 最大绝对位移 2022旧名次 2022新名次'),
    '滚动预测':rows(p,'province year 时期 方法 原核算 原预测 原绝对误差 新核算 新预测 新绝对误差 原核算名次 原预测名次 原名次误差 新核算名次 新预测名次 新名次误差'),
    '修订面板':rows(x,'province year 用途 Population Capital energy_total GDP_constant Carbon 现价GDP亿元 GDP指数上年100 二产增加值亿元 研发经费亿元 进出口亿元 ind urb rd open es lnKY lnEY lnYP'),
    '清单核对':rows(q,'province year 核对标志 匹配E 范围1合计Mt 过程Mt 原始燃烧Mt 旧文献排放差Mt 偏差 旧文献部门超差格 旧文献部门绝对差之和Mt 旧文献品种绝对差之和Mt'),
    '经济修订':rows(g0,'province year 旧现价GDP 现价GDP亿元 旧GDP指数 GDP指数上年100 旧实际GDP GDP_constant 实际GDP调整百分比 旧rd rd')}
    for a0 in tab['经济修订']:a0[8]/=100
    for a0 in tab['历史测度']:a0.append(abs(a0[7]))
    count=0
    for nm,body in tab.items():
        sh=a[nm]
        assert sh.freeze_panes=='C2' and len(sh.tables)==1 and sh.max_row==1+len(body)
        for i,line in enumerate(body,2):
            for j,expected in enumerate(line,1):
                actual=sh.cell(i,j).value
                if isinstance(expected,(float,int)):
                    assert np.isclose(actual,expected,rtol=1e-9,atol=1e-9),(nm,i,j,actual,expected)
                else:
                    assert actual==expected,(nm,i,j,actual,expected)
                count+=1
    nf=0
    for sh in f:
        for row in sh:
            for c in row:
                if c.data_type=='f':
                    k=a[sh.title][c.coordinate]
                    assert k.value is not None and k.data_type!='e',(sh.title,c.coordinate,k.value)
                    nf+=1
    assert abs(a['修订结果']['C7'].value-.50147097865)<1e-8 and a['修订结果']['E7'].value==194
    a.close();f.close()
    return ['Excel 回读','通过','六张明细表逐格相符、六组表格可筛选且冻结窗格、公式缓存无错误',f'{count}个明细值，{nf}个公式']

def docs():
    p=D/'第三章/第3章_数据来源、预处理与口径验证.md'
    t=p.read_text('utf-8-sig')
    assert t.count('$$')==26 and t.count('**图 3-')==5 and t.count('**表 3-')==7
    assert set(map(int,re.findall(r'\\tag\{3-(\d+)\}',t)))==set(range(1,14))
    assert len(re.findall(r'^\[\d+\] ',t,flags=re.M))==28
    import pymupdf as pm
    for f in (p.parent/'图').glob('*.pdf'):
        assert f.with_suffix('.png').exists()
        with pm.open(f)as pdf:
            assert len(pdf)==1
            font=' '.join(r[3] for r in pdf[0].get_fonts())
            assert 'SimSun' in font and 'TimesNewRoman' in font,(f,font)
    count=0
    for q in list(D.rglob('*.md'))+list(Path(__file__).parent.glob('*.md')):
        for link in re.findall(r'\]\(([^)]+)\)',q.read_text('utf-8-sig')):
            if link.startswith(('http://','https://','#')):continue
            k=q.parent/link.split('#')[0].strip('<>')
            assert k.exists(),(q,k)
            count+=1
    return ['修订稿和链接','通过','13式、5图、7表、28条参考资料，PDF内嵌两种所需字体，检查相对链接',count]
def run():
    rows=audit()+[excel(),docs()]
    file=QA/'复算验收.csv'
    dump(pd.DataFrame(rows,columns=['项目','状态','判断标准','核对值']),file)
    print('通过',len(rows),'项')
    for v in rows:
        if v[0] in ('另一种线性规划','Excel 回读','修订稿和链接'): print(v)
if __name__=='__main__':run()
