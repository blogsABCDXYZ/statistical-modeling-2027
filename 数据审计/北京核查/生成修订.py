"""保存旧版，构造独立的重算与核验目录。"""
from pathlib import Path
import pandas as pd,hashlib,shutil,zipfile
b=Path(__file__).resolve().parent;r=b.parents[1];p=r/'同口径2013_2023';s=r/'北京修订暂存'
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
if not (b/'修复前正式版.zip').exists():
 for path,h in pd.read_csv(p/'核查/文件指纹.csv').values:assert sha(p/path)==h
 with zipfile.ZipFile(b/'修复前正式版.zip','x',zipfile.ZIP_DEFLATED) as z:
    for x in list(p.rglob('*'))+list((b.parent/'交稿复核').glob('验证_20*csv'))+list((b.parent/'交稿复核').glob('留出期负项处理差异.csv')):
        if x.is_file() and '__pycache__' not in x.parts:z.write(x,str(x.relative_to(r)))
 shutil.copy2(p/'面板/省级面板_燃烧估计_2013_2023.csv',b/'修复前基准.csv')
 shutil.copy2(p/'核查/资本递推.csv',b/'修复前资本.csv')
with zipfile.ZipFile(b/'修复前正式版.zip') as z:
 assert z.testzip()==None
 for a in z.namelist():
    if a.startswith(p.name+'/'):
        dst=s/Path(a).relative_to(p.name);dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(z.read(a))
def edit(file,changes):
 path=s/file
 t=path.read_text(encoding='utf-8-sig')
 for x,y in changes:
    assert x in t,x
    t=t.replace(x,y)
 path.write_text(t,encoding='utf8')
edit('重算.py',[
('px=cap.前版价格.unstack()',"""# 旧额仍按旧年鉴和增速逐行验证，北京全序列改用同版地方年鉴。
bj=root/'数据审计/北京核查'
assert sha(bj/'北京投资原值.csv')=='eb2f7b5f01ecdcd7c9d45fe7219fe8ef3318f3df3434b7204f6e7cdee0e26741'
assert sha(bj/'年鉴/2026_C02-10.jpg')=='71c5cdceedab35aa720cee7122cfcbd011a3f7db1cb773fd118a81b8457e1422'
assert sha(bj/'年鉴/2025_C0210.jpg')=='2c095311cac704342b03f0897a2bafdb0ae705c45bf0d40ec3a1e33d38a3c742'
correct=pd.read_csv(bj/'北京投资原值.csv',index_col='year').年鉴固定资本亿元
assert correct.index.equals(cf.columns) and correct.gt(0).all()
cap['修订前名义投资']=cap.名义投资
cf.loc['北京']=correct
cap.loc[('北京',slice(None)),'名义投资']=correct.to_numpy()
px=cap.前版价格.unstack()"""),
("assert cap.loc[cap.index.get_level_values(1)<2020,", """cap.loc[('北京',slice(None)),'投资来源']='北京统计年鉴2026表2-10，2025版交叉核对'
assert cap.loc[(cap.index.get_level_values(1)<2020)&(cap.index.get_level_values(0)!='北京'),"""),
("flag['投资增速外推']=flag.index.get_level_values('year')>=2018","""flag['投资增速外推']=(flag.index.get_level_values('year')>=2018)&(flag.index.get_level_values(0)!='北京')
flag['名义投资来源']=cap.投资来源
flag['北京年鉴修订']=flag.index.get_level_values(0)=='北京'"""),
("save(flag.reset_index()", """flag=flag.rename(columns={'北京外推相对官方投入产出差_pct':'北京原外推相对官方投入产出差_pct','现外推相对投入产出差_pct':'修订前外推相对投入产出差_pct','情景相对正式存量差_pct':'情景相对修订前存量差_pct'})
flag['北京年鉴相对官方投入产出差_pct']=100*(cap.名义投资/read(trace/'北京官方投入产出核对.csv').官方投入产出固定资本亿元-1)
save(flag.reset_index()"""),
("run_path(str(audit.parent/", "if p.name=='同口径2013_2023':run_path(str(audit.parent/")])
edit('核验.py',[
("verify('2013至2017年固定资本形成额历史复核'", "verify('修订前2013至2017年固定资本形成额历史复核'"),
("k.loc[base.index,'名义投资']","k.loc[base.index,'修订前名义投资']"),
("verify('2018至2023年投资增速及名义额复核'", "verify('修订前2018至2023年投资增速及名义额复核'"),
("k.名义投资.groupby(level=0)","k.修订前名义投资.groupby(level=0)"),
('f.北京外推相对官方投入产出差_pct','f.北京原外推相对官方投入产出差_pct'),
('f.现外推相对投入产出差_pct','f.修订前外推相对投入产出差_pct'),
("io.index,'现外推相对投入产出差_pct'","io.index,'修订前外推相对投入产出差_pct'"),
("k.loc[io.index,'名义投资']","k.loc[io.index,'修订前名义投资']"),
("verify('非灯光字段与未校准版完全相同',330,a.drop(columns=lit).equals(raw.drop(columns=lit)))","""bj=root/'数据审计/北京核查'
before=read(bj/'修复前基准.csv')
verify('修订前非灯光字段与未校准版完全相同',330,before.drop(columns=lit).equals(raw.drop(columns=lit)))
verify('仅北京资本及各省效率可变',330,a.drop(columns=['eff','Capital']).equals(before.drop(columns=['eff','Capital'])) and (a.Capital.ne(before.Capital)==(a.index.get_level_values(0)=='北京')).all())
verify('仅北京名义投资有变化',720,(k.名义投资.ne(k.修订前名义投资)==(k.index.get_level_values(0)=='北京')).all() and f.投资增速外推.sum()==174)
bk=k.loc['北京']
tab=pd.read_csv(bj/'北京投资原值.csv',index_col='year')
real=tab.年鉴固定资本亿元/(bk.投资价格/100).cumprod()
verify('北京地方两版与同版投资构成、平减和初值',24,np.allclose(bk.名义投资,tab.年鉴固定资本亿元) and (tab.资本形成总额亿元-tab.存货增加亿元-bk.名义投资).abs().max()<.101 and np.allclose(real,bk.不变价投资,rtol=1e-11) and abs(bk.Capital[2000]-real[2001]/(.1096+real.pct_change().loc[2001:2005].mean()))<1e-7)
verify('北京年鉴与原EPS及两份投入产出交叉检查',9,np.allclose(tab.同版地方参照.tail(7),bk.名义投资.tail(7)) and f.北京年鉴相对官方投入产出差_pct.count()==2 and abs(f.loc[('北京',2023),'北京年鉴相对官方投入产出差_pct'])<.001)
import sys
sys.path.insert(0,str(bj))
from 独立复算 import calc as independent
data=a.reset_index()[['year','province','Population','Capital','energy_total','GDP_constant','Carbon']]
verify('独立线性规划复算VRS共同前沿',330,np.allclose(independent(data,True),a.eff,atol=1e-7,rtol=0))"""),
("for yr in (2022,2023):","for yr in ((2022,2023) if p.name=='同口径2013_2023' else ()):"),
("verify(name+'与批准版本逐字段一致',count,read(m/(name+'.csv')).equals(","verify(name+'修订前与原批准版本逐字段一致',count,before.loc[read(m/(name+'.csv')).index].equals("),
("    shares[label]=contribution/stock","    if start==2018:contribution.loc['北京']=0.\n    shares[label]=contribution/stock")])

