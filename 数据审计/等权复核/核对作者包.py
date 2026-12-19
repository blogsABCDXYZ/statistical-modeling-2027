"""读取CRAN公开数据文件。运行另需rdata和xarray；不执行下载的R程序。"""
from pathlib import Path
import os,sys,tarfile,hashlib,pandas as pd,numpy as np
sys.path.append(os.path.join(os.environ['TEMP'],'Kdata_china_readonly'))
import rdata
b=Path(__file__).resolve().parent;d=b/'文献材料'
with tarfile.open(d/'CHNCapitalStock_0.1.1.tar.gz') as t:
 raw=t.extractfile('CHNCapitalStock/data/asset.rda').read()
 assert raw==(d/'asset.rda').read_bytes()
a=rdata.read_rda(d/'asset.rda')['asset']
pinyin='anhui beijing chongqing fujian gansu guangdong guangxi guizhou hainan hebei heilongjiang henan hubei hunan jiangsu jiangxi jilin liaoning neimenggu ningxia qinghai shaanxi shandong shanghai shanxi sichuan tianjin xinjiang xizang yunnan zhejiang'.split()
names='安徽 北京 重庆 福建 甘肃 广东 广西 贵州 海南 河北 黑龙江 河南 湖北 湖南 江苏 江西 吉林 辽宁 内蒙古 宁夏 青海 陕西 山东 上海 山西 四川 天津 新疆 西藏 云南 浙江'.split()
assert set(pinyin)==set(a.prv) and len(a)==2157 and a.yr.max()==2022
a['province']=a.prv.map(dict(zip(pinyin,names)))
a['year']=a.yr.astype(int)
a=a.query("province!='西藏' and year>=2013").copy()
a['R包隐含增速']=a.groupby('prv').invest.pct_change()*100
assert len(a)==300 and a[a.year>2017].depr.isna().all()
keys=['province','year']
g=pd.read_csv(b.parent/'源表追核/180项增速复录.csv')
k=pd.read_csv(b.parents[1]/'数据审计/D正式切换/B基准/核查/资本递推.csv')
out=a.merge(k,on=keys,validate='1:1').merge(g[keys+['年鉴表10_7增速']],on=keys,how='left',validate='1:1')
out['原始投资相对修订前差pct']=100*(out.invest/out.修订前名义投资-1)
out['增速差百分点']=out.R包隐含增速-out.年鉴表10_7增速
out['与年鉴来源重叠']=out.证据类别.isin(['年鉴原表','年鉴索引'])
out['R包相对本地年鉴差pct']=np.where(out.与年鉴来源重叠,100*(out.invest/out.名义投资-1),np.nan)
cols=keys+['invest','depr','修订前名义投资','原始投资相对修订前差pct','R包隐含增速','年鉴表10_7增速','增速差百分点','与年鉴来源重叠','R包相对本地年鉴差pct']
out[cols].to_csv(b/'R包投资核对.csv',index=False,encoding='utf-8-sig',float_format='%.12g')
w=out[out.year>=2018]
print('不超过0.11百分点',sum(w.增速差百分点.abs()<.11),'近乎全同',sum(w.增速差百分点.abs()<1e-6))
print('2013-17和2018-22与未修订值差异小于0.01亿元',out.assign(同=(out.invest-out.修订前名义投资).abs()<.01).groupby('year').同.sum().to_list())
print('年鉴重叠',w.R包相对本地年鉴差pct.count(),w.R包相对本地年鉴差pct.abs().mean())
print(w.loc[w.增速差百分点.abs().nlargest(4).index,cols[:2]+cols[6:9]].round(3).to_string(index=False))
