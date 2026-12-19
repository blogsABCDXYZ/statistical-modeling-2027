"""只读取交付文件，校验键、原表、公式及参比期，生成可查的检查结果。"""
from pathlib import Path
import hashlib,pandas as pd,numpy as np,sys
from 标签复算 import calc
r=Path(__file__).resolve().parent
q=r/'核查';m=r/'面板';u=r/'补充源';base=r.parent/'数据审计'
keys=['province','year']
tests=[]
def verify(title,n,ok):
    assert ok,title
    tests.append([title,n,'通过'])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def panel(f):
    a=pd.read_csv(f).set_index(keys).sort_index()
    assert a.index.is_unique
    return a
files=pd.read_csv(base/'输入文件指纹.csv')
verify('原始目录文件未修改',len(files),all(sha(r.parent/'data'/p)==h for p,_,h in files.values))
files=pd.read_csv(q/'清单来源.csv')
verify('清单文件与读取时指纹一致',len(files),len(files)==32 and all(sha(r.parent/p)==h and n==30 for _,_,p,n,h in files.values))
a=panel(m/'省级面板_2013_2023.csv')
train=panel(m/'建模.csv');val=panel(m/'验证.csv')
verify('省年不重不漏',len(a),len(a)==330 and a.index.get_level_values(0).nunique()==30 and (a.groupby(level=1).size().reindex(range(2013,2024))==30).all())
verify('按年切分且均无缺失',300,len(train)==240 and len(val)==60 and train.index.get_level_values(1).isin(range(2014,2022)).all() and val.index.get_level_values(1).isin([2022,2023]).all() and not pd.concat([train,val]).isna().any().any())
verify('滞后仅2013年留空，按省逐年平移',330,np.allclose(a.lntl_1,a.lntl.groupby(level=0).shift(),equal_nan=True) and a.isna().sum().sum()==30)
for s in ['第一阶段_基础','第二阶段_基础','第二阶段_滞后一期','建模','验证']:
    x=panel(m/(s+'.csv'))
    pd.testing.assert_frame_equal(x,a.loc[x.index,x.columns],check_dtype=False)
    verify(s+'与总表一致',len(x),True)
orig=panel(base/'省年逐项复核.csv')
verify('已通过的原始字段不变',240,all(np.allclose(orig[k],a.loc[orig.index,k],rtol=1e-13,atol=1e-12) for k in ['GDP_constant','Population','rd','urb','open']))
def raw(file):
    lines=(u/file).read_text(encoding='utf-8-sig').splitlines()
    return {''.join(row[0].split()):row for row in (line.split('\t') for line in lines) if row}
gg,tt,ii=map(raw,['Z0316C.xls1.txt','Z1109C.xls1.txt','2015年各省GDP原始数据.xls1.txt'])
ctrl=panel(q/'控制变量与资本.csv')
for p,s in ctrl.xs(2013,level=1).iterrows():
    assert np.allclose([s.现价GDP,s.二产增加值,s.进出口亿元,s.GDP_constant],[float(gg[p][1]),float(gg[p][3]),float(tt[p][1])*6.1932/10000,ctrl.loc[(p,2014),'GDP_constant']*100/float(ii[p][10])])
verify('2013年GDP、二产、贸易、链式倒推对原始表',30,True)
c=panel(q/'排放.csv')
verify('范围一双向加总',len(c),len(c)==330 and all(abs(c[k]-a.Carbon).max()<1e-7 for k in ['分燃料加过程','部门合计']))
v=pd.read_csv(q/'能源逐格.csv')
verify('实物量与47部门加总',len(v),len(v)==12600 and v.部门缺失.sum()==0 and (v.清单实物量-v.部门和).abs().max()<1e-7)
z=v[v.公众号实物量==0]
verify('全部公众号零值有清单对照',len(z),len(z)==1015 and z.清单实物量.notna().all() and len(v[v.公众号格.notna()&v.公众号实物量.isna()])==1)
energy=v[v.year>=2013].pivot(index=keys,columns='j',values='折标万吨').sort_index()
verify('终端20项、煤相关前七项',330,np.allclose(energy.sum(axis=1),a.energy_total) and np.allclose(energy.iloc[:,:7].sum(axis=1)/a.energy_total,a.es))
light=panel(q/'灯光新旧与敏感性.csv')
verify('灯光像元、对数及市省合计',330,np.allclose(light.辐亮度和/light.像元数,a.ntl) and np.allclose(np.log1p(a.ntl),a.lntl) and np.allclose(light.市界合计与省界之比,1))
def scores(b):
    return calc(b.reset_index(),b.index.get_level_values('year').isin(range(2014,2022))).set_index(keys).eff
verify('单独用建模期生成的标签与全表建模段相同',240,np.allclose(scores(train),train.eff,atol=1e-7,rtol=0))
alt=a.copy()
e=panel(q/'能源.csv').loc[a.index]
alt['energy_total']=e.旧系数终端
report=pd.DataFrame({'主口径eff':a.eff,'仅改折算系数eff':scores(alt),'原系数energy':alt.energy_total,'原系数es':e.旧系数es,'前八品种es':e.es8})
alt=a.copy()
alt.loc[('浙江',2015),'energy_total']+=1.4286
report['浙江负数归零情景eff']=scores(alt)
report.to_csv(q/'口径敏感性.csv',encoding='utf-8-sig')
print((report.iloc[:,1]-a.eff).abs().describe(),(report.iloc[:,-1]-a.eff).abs().max())
for f in m.glob('省际*.csv'):
    mat=pd.read_csv(f,index_col=0)
    assert mat.shape==(30,30) and list(mat.columns)==list(mat.index) and np.allclose(mat,mat.T) and np.all(np.diag(mat)==0)
    if '邻接' in f.name:assert mat.loc['北京','内蒙古']==0
verify('空间矩阵顺序、对称性及对角线',5,len(list(m.glob('省际*.csv')))==5)
pd.DataFrame(tests,columns=['检查','数量','状态']).to_csv(q/'验收结果.csv',index=False,encoding='utf-8-sig')
paths=[p for p in sorted(r.rglob('*')) if p.is_file() and p.name!='文件指纹.csv' and '__pycache__' not in p.parts]
pd.DataFrame([[str(p.relative_to(r)),sha(p)] for p in paths],columns=['路径','SHA256']).to_csv(q/'文件指纹.csv',index=False,encoding='utf-8-sig')
print(len(tests),'项通过')
