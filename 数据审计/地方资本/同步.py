from pathlib import Path
import hashlib,shutil,pandas as pd,zipfile,subprocess,sys
b=Path(__file__).resolve().parent;r=b.parents[1];s=r/'省级资本暂存';p=r/'同口径2013_2023'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def verify(q):
 for name,h in pd.read_csv(q/'核查/文件指纹.csv').values:assert sha(q/name)==h,name
verify(p);verify(s)
assert sha(p/'面板/省级面板_燃烧估计_2013_2023.csv')==sha(b/'本轮基准.csv')
with zipfile.ZipFile(b/'北京修订后正式版.zip') as z:
 assert z.testzip()==None
 for f in z.namelist():
    if not f.endswith('/') and '__pycache__' not in f:assert z.read(f)==(p/f).read_bytes()
for name in ('使用说明.md','数据未决问题.md'):
 t=(p/name).read_text('utf-8-sig')
 out=[]
 for line in t.splitlines():
    if line.startswith('> **北京资本已更新'):
        line='> **地方资本已修订。** 在[北京年鉴修订](../数据审计/北京核查/北京核查结论.md)基础上，继续[核查其余29省](../数据审计/地方资本/地方资本核查.md)。本轮变更15省的资本存量，重新估计30省效率。固定2014—2021年共同参照，采用非期望超效率 SBM 和可变规模报酬。能源和碳仍按17种本地燃烧燃料估计，未加调入电力和单列液化天然气。'
    line=line.replace('北京 2000—2023 年名义投资已换为同版年鉴金额，其他 29 省 2018—2023 年仍为代理估计。','全国30省2018—2023年共48项直接年度金额、1项日均推算、131项增速外推。北京和河北取得2000—2023年同版历史表。')
    if line.startswith('**名义投资还依赖估计'):
        line='**名义投资分来源处理。** [地方输入](../数据审计/地方资本/地方投资输入.csv)优先用同版固定资本形成总额。青海2019年从日均值推算。缺失尾年从最近可用金额按本省固定资产投资增速逐年续接。[两者统计范围有别](https://www.stats.gov.cn/zs/tjws/tjzb/202301/t20230101_1903719.html)。保留历史底表中尚未获得新版金额的年份，跨版接续处单列。2023年30省之和高出[全国现价固定资本形成序列](https://data.worldbank.org/indicator/NE.GDI.FTOT.CN?locations=CN)约7.74%，2017年高22.50%。覆盖和修订有别，不强制分摊。[逐年对照](核查/投资与全国序列对照_不强制缩放.csv)。资本递推表的“本轮前存量”指已修订北京的版本，“前版存量”指最初重建版。'
    if line.startswith('- **资本存量。'):
        line='- **资本存量。** 2000年初值用2001—2005年实际投资平均增速估算，折旧率10.96%。[2023年存量来源](核查/2023资本来源留存占比.csv)逐省中位数中，初值留存占0.41%，2018年起增速外推投资留存占56.40%，2020年起组合价格平减的投资留存占49.02%。后两项有重叠，均不代表误差率。北京、河北、广东2018年起外推份额为零。宁夏、青海存在较大跨版差异。[价格代理回测](核查/资本价格代理回测.csv)平均绝对差为1.609个指数点，无法确认2020年以后的实际投资价格。'
    line=line.replace('还需保留数据审计/源表追核和数据审计/北京核查','还需保留数据审计/地方资本、数据审计/源表追核和数据审计/北京核查').replace('北京投资金额采用北京市统计局年鉴，其他资本底表含 DataSeed 数据库资料。','投资金额使用地方统计年鉴及其知网索引，部分历史底表含 DataSeed 数据库资料。')
    line=line.replace('未含北京投资修订','未含北京与其他地方投资修订')
    out.append(line)
 (s/name).write_text('\n'.join(out)+'\n',encoding='utf-8-sig')
for name in ['重算.py','核验.py','使用说明.md','数据未决问题.md']:shutil.copy2(s/name,p/name)
for f in [p/'重算.py',p/'核验.py']:
 subprocess.run([sys.executable,str(f)],cwd=r,check=True)
verify(p)
for sub in ['面板','核查']:
 for f in (s/sub).glob('*.csv'):
    if f.name not in ['文件指纹.csv','核验结果.csv']:assert sha(f)==sha(p/sub/f.name),f.name
print('正式版与暂存结果一致')

