from pathlib import Path
import hashlib,pandas as pd,numpy as np,re,zipfile
b=Path(__file__).resolve().parent;r=b.parents[1];p=r/'同口径2013_2023'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def t(name):return pd.read_csv(b/(name+'.csv'))
for f,h in pd.read_csv(p/'核查/文件指纹.csv').values:assert sha(p/f)==h
assert len(pd.read_csv(p/'核查/核验结果.csv'))==50
for f in [b/'地方资本核查.md',p/'使用说明.md',p/'数据未决问题.md']:
 for ref in re.findall(r'\]\(([^)]+)\)',f.read_text('utf-8-sig')):
    if not ref.startswith(('https://','http://','#')):assert (f.parent/ref.split('#')[0]).exists(),ref
old=t('本轮基准')
a=pd.read_csv(p/'面板/省级面板_燃烧估计_2013_2023.csv')
assert a.drop(columns=['eff','Capital']).equals(old.drop(columns=['eff','Capital']))
assert len(a)==330 and a[a.Capital!=old.Capital].province.nunique()==15 and a.Capital.ne(old.Capital).sum()==128
z=t('逐省效率与排名')
v=z[z.规模=='VRS'].reset_index(drop=True)
assert v[['province','year']].equals(a[['province','year']])
assert np.allclose(v.新,a.eff,atol=1e-7,rtol=0) and np.allclose(v.原,old.eff,atol=1e-7,rtol=0)
v=v.query('year>=2014')
assert len(v)==300 and v.名次上升.ne(0).sum()==150 and (abs(v.变动)>1e-7).sum()==161
assert len(v.query("abs(存量变动百分数)<1e-7 and abs(变动)>1e-7"))==49
y=t('十年均值与排名').query("规模=='VRS'").set_index('province')
assert np.allclose(v.groupby('province').新.mean().loc[y.index],y.新,atol=1e-8)
assert np.isclose(y.原名次.corr(y.新名次,method='spearman'),.9924360400444937)
assert y.名次上升.ne(0).sum()==14 and y.名次上升.abs().max()==3
assert len(t('DEARun地方修订八期'))==240
k=pd.read_csv(p/'核查/资本递推.csv')
assert k.query("year>=2018").证据类别.value_counts().to_dict()=={'年鉴原表':25,'年鉴索引':23,'日均推算':1,'增速外推':131}
assert len(t('其余29省核查表'))==29 and len(t('逐版排查'))==235
assert len(t('逐省剔除参照'))==16 and len(t('敏感性'))==7
assert len(t('湖南前沿约束'))==20
assert sha(b/'北京修订后正式版.zip')=='4902e4529bd930fbb0ff5e81b2fbd71f6dd801c6d2fd11c04500607933c40fcb'
with zipfile.ZipFile(b/'北京修订后正式版.zip') as f:
 assert f.read('面板/省级面板_燃烧估计_2013_2023.csv')==(b/'本轮基准.csv').read_bytes()
 assert f.read('核查/资本递推.csv')==(b/'本轮基准资本.csv').read_bytes()
import json
urls=[]
for m in sorted((b/'原表').glob('*.json')):
 d=json.loads(m.read_text('utf-8'));f=m.with_suffix('')
 assert sha(f)==d['sha'],f
 urls.append([f.name,d['url'],d['sha']])
pd.DataFrame(urls,columns=['文件','网址','SHA256']).to_csv(b/'来源登记.csv',index=False,encoding='utf-8-sig')
files=[f for f in sorted(b.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ['.log','.txt'] and f.name!='文件指纹.csv']
files+=[b.parent/'资本补证'/name for name in ['知网摘录.txt','知网简写补查.txt','另录.csv','逐项采用依据.csv']]
pd.DataFrame([[str(f.relative_to(r)),sha(f)] for f in files],columns=['项目路径','SHA256']).to_csv(b/'文件指纹.csv',index=False,encoding='utf-8-sig')
print('50项正式核验、跨版输出、来源及复算结果一致',len(urls),len(files))
