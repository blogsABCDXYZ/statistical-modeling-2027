"""2017 年起采用暗区估计的加性校准。保留其他字段和正式文件。"""
from 暗区 import p,root,save
import numpy as np,pandas as pd
a=pd.read_csv(p/'年度全省候选.csv')
n=pd.read_csv(p.parent/'NASA试查/相邻年变化.csv')
v=a.merge(n[['province','year','NASA同比_pct','NASA优质同比_pct','EOG同比_pct']],on=['province','year'],validate='1:1')
assert len(v)==15 and np.allclose(v.原均值同比,v.EOG同比_pct,atol=1e-6)
v['原差']=v.原均值同比-v.NASA同比_pct
v['候选差']=v.候选均值同比-v.NASA同比_pct
v['绝对差改善']=v.原差.abs()-v.候选差.abs()
save(v,'NASA五省对照')
d=pd.read_csv(p/'暗区逐点复核.csv').query("组别=='空间留出' and year>=2017")
s=a.query("year==2017")
u=v.query("year==2017")
rows=[]
for b,k in [(0,'原均值'),(.15,'扣015均值'),(float((p/'偏移量.txt').read_text()),'候选均值'),(.20,'扣020均值')]:
    gap=(d.同月相对基准-b).abs()
    diff=(u[k+'同比']-u.NASA同比_pct).abs()
    rows.append(dict(偏移=b,暗区2017平均绝对差=gap[d.year==2017].mean(),暗区2017至2019平均绝对差=gap.mean(),
        省级2017同比中位数=s[k+'同比'].median(),与NASA五省2017同比平均绝对差=diff.mean(),
        与NASA优质五省2017同比平均绝对差=(u[k+'同比']-u.NASA优质同比_pct).abs().mean(),改善省数=(diff<u.原差.abs()).sum()))
save(rows,'暗区参数对比')
print(pd.DataFrame(rows).round(5).to_string(index=False))
idx=['province','year']
src=p/'正式更新前_未校准基准.csv'
original=pd.read_csv(src,dtype=str,keep_default_na=False)
original.year=original.year.astype(int)
original=original.set_index(idx,verify_integrity=True)
z=a.set_index(idx,verify_integrity=True).loc[original.index]
assert len(original)==len(a)==330
out=original.copy()
for name,key in [('ntl','均值'),('lntl','lntl'),('lntl_1','lntl_1'),('HHI','HHI')]:
    assert np.allclose(pd.to_numeric(original[name]),z['原'+key],rtol=1e-8,atol=1e-10,equal_nan=True)
    mask=z.index.get_level_values('year')>=(2018 if name=='lntl_1' else 2017)
    out.loc[mask,name]=z.loc[mask,'候选'+key].map(lambda x:format(x,'.13g'))
folder=p/'候选面板'
folder.mkdir(exist_ok=True)
for key,label,count in [('全部','2013_2023',330),('建模','2014_2021',240),('验证','2022_2023',60)]:
    temp=(out if key=='全部' else out[out.用途==key]).reset_index()
    assert len(temp)==count
    fn=folder/f'仅校准2017起灯光_{label}.csv'
    temp.to_csv(fn,index=False,encoding='utf-8-sig')
    back=pd.read_csv(fn,keep_default_na=False,dtype=str)
    assert back.equals(temp.astype(str))
    if key=='全部':
        data=pd.read_csv(fn)
        assert data.isna().sum().sum()==30 and data.query("year==2013").lntl_1.isna().all()
        assert np.allclose(data.lntl_1,data.groupby('province').lntl.shift(),equal_nan=True,atol=1e-10,rtol=1e-9)
        assert np.allclose(data.lntl,np.log1p(data.ntl),rtol=1e-9)
        assert data.HHI.between(0,1).all()
    else:assert (back!='').all().all()
    print(fn.name,count)
print(v[['province','year','原均值同比','候选均值同比','NASA同比_pct','绝对差改善']].round(3).to_string(index=False))
