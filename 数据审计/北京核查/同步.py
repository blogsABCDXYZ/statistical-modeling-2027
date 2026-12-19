from pathlib import Path
import shutil,hashlib,pandas as pd,zipfile
b=Path(__file__).resolve().parent;r=b.parents[1];p=r/'同口径2013_2023';s=r/'北京修订暂存'
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
for path,h in pd.read_csv(p/'核查/文件指纹.csv').values:assert sha(p/path)==h
for path,h in pd.read_csv(s/'核查/文件指纹.csv').values:assert sha(s/path)==h
assert sha(p/'面板/省级面板_燃烧估计_2013_2023.csv')==sha(b/'修复前基准.csv')
with zipfile.ZipFile(b/'修复前正式版.zip') as z:
 assert z.testzip()==None
 for name in z.namelist():
    assert (r/name).read_bytes()==z.read(name)
for n in ['使用说明.md','数据未决问题.md']:
 f=s/n;t=f.read_text(encoding='utf-8-sig')
 t=t.replace('2018—2023 年名义投资仍为代理估计。','北京 2000—2023 年名义投资已换为同版年鉴金额，其他 29 省 2018—2023 年仍为代理估计。')
 intro="""
> **北京资本已更新。** [复核与影响](../数据审计/北京核查/北京核查结论.md)记录年鉴原值及替换前后排名。[北京固定资本形成总额](../数据审计/北京核查/北京投资原值.csv)来自《北京统计年鉴2026》表 2-10，已按 2025 年版复查。按 2000 年起完整序列重算北京存量，其他 29 省资本未变，所有省份的效率已同步复算。使用非期望超效率 SBM、VRS 和 2014—2021 年固定参照。energy_total 仅为所列 17 项本地燃烧折标估计，不含调入电力，也未另加单列的液化天然气。Carbon 对应该燃烧范围。
"""
 t=t.replace('\n', '\n'+intro,1)
 t=t.replace('2018 年起用固定资产投资增速','除北京外，2018 年起用固定资产投资增速').replace('约高 9.0%','约高 10.4%').replace('约 24.6%','约 24.8%').replace('2023 年资本存量相对前版','2023 年仅价格更新时的原结果，未含北京投资修订').replace('资本原始资料来自 DataSeed 数据库。','北京投资金额采用北京市统计局年鉴，其他资本底表含 DataSeed 数据库资料。')
 t=t.replace('现外推相对投入产出差_pct','修订前外推相对投入产出差_pct').replace('北京外推相对官方投入产出差_pct','北京原外推相对官方投入产出差_pct').replace('情景相对正式存量差_pct','情景相对修订前存量差_pct')
 t=t.replace('其中 2020 年起同时使用组合价格的部分占总存量 47.79%','2020 年起使用组合价格部分的中位数占总存量 48.64%').replace('后两项重叠','北京外推份额为零，组合价格仍用于北京。后两项在其他省份重叠')
 t=t.replace('另需保留数据审计/源表追核下的核查输入。','还需保留数据审计/源表追核和数据审计/北京核查的源表、修订前基准及独立复算程序。旧快照先与修订前基准核对，再限定改动并独立复算新效率。')
 f.write_text(t,encoding='utf8')
f=s/'重算.py'
t=f.read_text(encoding='utf8').replace("save(flag.reset_index()",f"""assert sha(bj/'北京能源对照.csv')=='{sha(b/'北京能源对照.csv')}'
local=pd.read_csv(bj/'北京能源对照.csv',index_col='year')
assert np.allclose(local[['折标万吨','估计Mt']],new.loc['北京',['energy_total','Carbon']])
flag['北京终端电差亿千瓦时']=pd.Series(local.终端电差.values,index=pd.MultiIndex.from_product([['北京'],local.index],names=keys))
flag['北京单列LNG未单加万吨']=pd.Series((local.LNG终端+local.LNG热电).values,index=pd.MultiIndex.from_product([['北京'],local.index],names=keys))
save(flag.reset_index()""")
f.write_text(t,encoding='utf8')
f=s/'核验.py'
t=f.read_text(encoding='utf8').replace("before=read(bj/'修复前基准.csv')",f"""assert hashlib.sha256((bj/'修复前基准.csv').read_bytes()).hexdigest()=='{sha(b/'修复前基准.csv')}'
before=read(bj/'修复前基准.csv')
verify('北京电力差异及单列LNG范围',11,f.北京终端电差亿千瓦时.count()==11 and f.北京单列LNG未单加万吨.count()==9 and f.北京终端电差亿千瓦时.abs().gt(1).sum()==3)""")
f.write_text(t,encoding='utf8')
for n in ['重算.py','核验.py','使用说明.md','数据未决问题.md']:shutil.copy2(s/n,p/n)

