"""只读核对报告中 11 张数值表。报告文字或表格结构如有编辑，应相应更新校验定位。"""
from 共用 import *
import re
s=(D/'五项检验结论.md').read_text('utf-8-sig').replace('**','').replace('−','-')
g=[[ [p.strip() for p in l[1:-1].split('|')]for l in a.splitlines() if l.startswith('|')][2:] for a in s.split('\n\n') if '|' in a]
checks=[];errors=[]
def judge(v,e,l):
    if isinstance(e,(int,np.integer)):expect=str(e)
    elif isinstance(e,str):expect=e
    elif np.isnan(e): expect='—'
    else:
        sz=len(v.split('.')[1].replace('%',''))if '.' in v else 0
        expect=format(e,'.'+str(sz)+('%' if v.endswith('%') else 'f'))
    if v!=expect:errors.append((l,v,expect))
    checks.append(1)
def line(values,keys,n):
    assert len(values)==len(keys),(values,keys)
    for val,key in zip(values,keys):judge(val,key,n)
vs=get('基础量误差').set_index(['基础量','方法'])
ps=get('基础量配对与稳定性').set_index(['类别','方案','对照'])
for a,t,k in zip(g[1],TARGETS,['W','L','W','MRT','MRT']):
 b=ps.loc[(t,k,'R')];line(a[2:7],[b.方案均值,b.对照均值,b.相对改善百分数/100,str(b.胜年)+'/5',str(b.胜省)+'/30'],a[0])
gs=get('资本按金额来源分组').set_index(['本年组别','方法'])
for a,n in zip(g[2],['年鉴原表','当年有金额','当年外推','全部']):
    t=vs if n=='全部' else gs;it='资本存量' if n=='全部' else n
    line(a[1:],[t.loc[(it,'R'),'样本']]+[t.loc[(it,i),'MAPE百分数']/100 for i in ['L','R']],n)
t1=get('四类表现汇总').set_index('方法')
t2=get('上年同前沿重评_方向检验').set_index('方法')
for a,k in zip(g[3],['直预','旧分','沿分','全升','M','R','MR','分均','MRT','T','S','W','H']):
 b=t1.loc[k];line(a[1:],[b.MAE,b.名次MAE]+(['—']*4 if k in ['旧分','沿分']else [b.方向准确率,b.下降判对,b.误报下降,b.平衡准确率]),k)
h=get('逐项选法与权重').pivot(index='预测年',columns='基础量',values='择优')
for a in g[4]:line(a[1:],h.loc[int(a[0]),TARGETS].tolist(),a[0])
t0=get('误差抵消与绝对贡献').set_index('方法')
for a in g[5]:line(a[1:],t0.loc[a[0],['绝对贡献总和均值','抵消量均值','得分MAE','总抵消比例']].tolist(),a[0])
u=get('单项更换预测方法_仅诊断').set_index(['基础量','替代方法'])
for a,k in zip(g[6],zip(['人口']+TARGETS,['R','W','L','W','MRT','MRT'])):line(a[1:],u.loc[k,['得分MAE','名次MAE','判对数','下降判对','误报下降']].tolist(),k)
t=get('效率名次方向逐项').query("方法=='R' and 实际方向==-1");small=(t.核算得分-t.上年分).abs()<=.01
for a,l in zip(g[7],[t[small],t[~small],t]):line(a[1:],[len(l),l.方向命中.sum(),(~l.方向命中).sum(),l.方向命中.mean()],a[0])
for a,p in zip(g[8],[t1,t2]):line(a[1:],[p.loc['R','下降数'],p.loc['全升','方向准确率'],p.loc['R','方向准确率'],p.loc['R','下降判对'],p.loc['S','方向准确率'],p.loc['S','下降判对']],a[0])
yr=get('逐年效率排名方向').set_index(['预测年','方法'])
for a in g[9]:
    y=int(a[0]);r=yr.loc[(y,'R')];b=yr.loc[(y,'S')]
    line(a[1:],[r.MAE,yr.loc[(y,'直预'),'MAE'],yr.loc[(y,'分均'),'MAE'],b.MAE,r.判对数,b.判对数,f'{r.下降判对}、{b.下降判对} / {r.下降数}'],y)
t=get('效率名次方向配对与稳定性').query("指标=='得分MAE'").set_index(['方案','对照'])
for a,pair in zip(g[10],[('R','直预'),('R','M'),('MR','R'),('分均','R'),('W','R')]):
    b=t.loc[pair];q=re.findall(r'-?\d+\.\d+',' '.join(a[1:]))
    line(q,b[['改善','留一年最小改善','留一年最大改善','年重抽下限','年重抽上限','省重抽下限','省重抽上限']].to_list(),pair)
t=get('四类表现汇总',TEST).set_index('方法')
for a,k in zip(g[11],['R','M','MR','分均','S','W','直预','全升']):line(a[1:],t.loc[k,['MAE','名次MAE','方向准确率','下降判对']].tolist(),k)
if errors or len(checks)!=304:raise ValueError((len(checks),errors))
print('11 张报告表格共 304 格与底表一致。')

