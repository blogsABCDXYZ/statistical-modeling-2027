"""所有情景仅作证据核对，不把排放反推为独立的实际消耗量。"""
from 能源追核 import *
a=pd.read_csv(p/'全期燃料追核.csv')
idx=keys[:2]
assert len(a)==5610 and (a.终端-a.部门和).abs().max()<1e-7
assert a[['总计平衡差','转换分项差']].abs().max().max()<1e-7
panel=pd.read_csv(main/'面板/省级面板_燃烧估计_2013_2023.csv')
raw=pd.read_csv(root/'重建2013_2023/核查/能源逐格.csv')
assert raw.query('year==2015 and province=="浙江" and 公众号格=="J374"').公众号实物量.iloc[0]==7.69
a['扣减后零且原排放正']=(a.正式燃烧量<=1e-9)&(a.原排放Mt>1e-9)
a['正终端被全部扣减']=(a.终端>1e-9)&(a.非能源>=a.终端-1e-9)
a['估计零原因']=np.select([a.正式燃烧量>1e-9,a.正终端被全部扣减,a.非能源>1e-9],['有燃烧估计','终端被全扣且无正净热电','无终端但记有非能源量'],default='无终端且无正净热电')
a['旧规则对照差Mt']=(a.文献分配量-a.正式燃烧量)*a.每单位Mt
a['旧规则对照差万吨标准煤']=(a.文献分配量-a.正式燃烧量)*a.每单位PJ/.292712
b=a[a.异常.notna()].copy()
notes={
'河南2013':'供热为负，净热电仍正。文献部门法另受化工五行业扣除上限影响。2013年只用于灯光滞后。',
'吉林2013':'火电为负，净热电为0.80亿立方米。两法一致，2013年只用于灯光滞后。',
'浙江2015':'I50为−1万吨，7项正值合计7.69，与公众号J374相同。I3为6.69。原排放农村为零，未能确定原负数属于调整还是误报。',
'安徽2015':'终端及热电均零，非能源9.25无可扣终端。两法均得零，不证明不存在实物使用。',
'新疆2015':'旧文献对第16项终端全扣。项目因非能源超过终端得零，结果相同但依据不同。',
'福建2019':'省统计年鉴规上工业消费173.3344万吨，与终端加热电吻合。用途拆分仍不明，不能把全部消费认定为燃烧。',
'陕西2022':'终端为零，供热1.96。非能源10.57不冲减供热，原表电热部门有排放。',
'新疆2023':'非能源大于终端。部门法保留五行业以外用量。煤制品有两个部门的零正模式不符。',
'山东2023':'火电、供热两项均为负，不能取绝对值。旧规则在电热部门内抵减，第16项另全扣终端，2023年不再吻合。',
'山西2023':'第16项终端全部被扣。原清单却有正排放。取消旧规则也不能完全匹配。',
'重庆2023':'第16项终端全部被扣。原清单却有正排放。取消旧规则也不能完全匹配。',
'宁夏2023':'非能源超终端，五行业以外仍有部门排放。保留扣减冲突标记。',
'辽宁2023':'非能源超终端，五行业以外仍有部门排放。保留扣减冲突标记。',
'陕西2023':'液化石油气终端全扣，炼厂干气保留热电净投入。五行业以外原排放仍为正。'}
b['核实结论']=[notes[x.province+str(x.year)] for x in b.itertuples()]
b['核对单元格']=[','.join(x.列+str(n) for n in (3,25,26,27,28,29,42,50,53,54,55,65,67)) for x in b.itertuples()]
b['原表处理']='保留原始有符号实物量，按统一项目规则计算'
assert len(b)==21 and len(b.groupby(idx))==14 and len(pd.read_csv(p/'21项部门底稿.csv'))==987
save(b,'21项原值核实与处置')
save(a[a.扣减后零且原排放正],'全期估计零与原排放正值交叉')
save(a.groupby(['year','品种'])[['正排放部门数','文献零正不符数','取消特殊后零正不符数']].sum().reset_index(),'分年部门零值检验')
save(a.loc[a.文献零正不符数>0,idx+['品种','正排放部门数','文献零正不符数','取消特殊后零正不符数']],'部门模式不符记录')
risk=b.groupby(idx).agg(核对品种数=('列','size'),涉及燃料=('品种','、'.join),原表异常=('异常',lambda z:'、'.join(z.unique())),核实结论=('核实结论','first'),仅改异常项旧规则对照差Mt=('旧规则对照差Mt','sum'),仅改异常项旧规则对照差万吨标准煤=('旧规则对照差万吨标准煤','sum')).reset_index().merge(panel[idx+['用途','Carbon','energy_total']],validate='1:1')
risk['仅改异常项旧规则对照排放变化_pct']=100*risk.仅改异常项旧规则对照差Mt/risk.Carbon
save(risk,'14省年复核结论')
print(risk[['province','year','仅改异常项旧规则对照差Mt','仅改异常项旧规则对照排放变化_pct']].round(4).to_string(index=False))
# 对全部燃料按同一规则重算。以固定氧化率1隔离实物量扣减方式的影响。
allrows=panel[idx+['用途','energy_total','Carbon','es']].set_index(idx)
for key,label in [('正式燃烧量','正式'),('文献分配量','公开旧法'),('取消第16项特殊规则量','五行业法')]:
    pj=a[key]*a.每单位PJ
    r=a[idx].assign(PJ=pj,煤=pj.where(a.序号<=8,0),排放=a[key]*a.每单位Mt).groupby(idx).sum()
    for var,v in [('energy_total',r.PJ/.292712),('Carbon',r.排放),('es',r.煤/r.PJ)]:
        if key=='正式燃烧量':assert np.allclose(v,allrows[var].sort_index(),rtol=1e-10)
        else:allrows[label+'_'+var]=v
save(allrows.reset_index(),'全期统一扣减规则对照_不入面板')
f=a.groupby(idx).agg(全扣终端品种数=('正终端被全部扣减','sum'),估计零原排放正项数=('扣减后零且原排放正','sum'),与公开旧法零正不符部门品种数=('文献零正不符数','sum')).reset_index()
g=pd.read_csv(p/'60个省年投资对照.csv')
f=f.merge(g[idx+['现外推相对投入产出差_pct']],how='left',validate='1:1')
f=f.merge(pd.read_csv(p/'资本存量替换情景_不入面板.csv')[idx+['情景相对正式存量差_pct']],how='left',validate='1:1')
f=f.merge(risk[idx+['核对品种数','核实结论']],how='left',validate='1:1')
f['核对品种数']=f.核对品种数.fillna(0).astype(int)
assert len(f)==330
save(f,'追加风险标记')
print('估计零原排放正',a.扣减后零且原排放正.sum(),'涉及省年',(f.估计零原排放正项数>0).sum(),'原异常内',b.扣减后零且原排放正.sum())
print('文献差异',(a.正式燃烧量-a.文献分配量).abs().gt(1e-7).sum(),(b.文献零正不符数==0).sum(),len(b[b.文献零正不符数>0]))
print(allrows.groupby(level=1)[['Carbon','公开旧法_Carbon','五行业法_Carbon']].sum().tail(3))
