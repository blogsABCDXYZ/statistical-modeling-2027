from pathlib import Path
import pandas as pd,numpy as np,openpyxl as xl,re,hashlib
from openpyxl.utils import get_column_letter as letter
root=Path(__file__).resolve().parent
d=root.parent/'data'
out=root/'核查'
one=lambda name:next(d.rglob(name))
def save(a,name):a.to_csv(out/(name+'.csv'),index=False,encoding='utf-8-sig')
pr='上海 云南 内蒙古 北京 吉林 四川 天津 宁夏 安徽 山东 山西 广东 广西 新疆 江苏 江西 河北 河南 浙江 海南 湖北 湖南 甘肃 福建 贵州 辽宁 重庆 陕西 青海 黑龙江'.split()
en='Shanghai Yunnan InnerMongolia Beijing Jilin Sichuan Tianjin Ningxia Anhui Shandong Shanxi Guangdong Guangxi Xinjiang Jiangsu Jiangxi Hebei Henan Zhejiang Hainan Hubei Hunan Gansu Fujian Guizhou Liaoning Chongqing Shaanxi Qinghai Heilongjiang'.split()
mapping=dict(zip(en,pr))
fac=pd.read_csv(one('省级能源折*.csv'))
old=pd.read_excel(one('各省能源结构*.xlsx'),header=None)
base=old.iloc[2,2:22].to_numpy(float);base[-1]=1
fac['公众号列']=old.iloc[0,2:22].to_list()
fac['公众号折算']=base
fac['修正量纲折算']=fac.factor_to_tce.astype(float)
fac.loc[[5,6,16,18],'修正量纲折算']*=10
factor=fac.修正量纲折算.to_numpy()
save(fac.rename(columns={'factor_to_tce':'备用表旧数值','factor_unit':'备用表原单位说明'}),'折标系数对照')
files=list(d.rglob('省级能源清单_*.xlsx'))+list(d.rglob('*年30个省份排放清单.xlsx'))+list((root/'补充源').glob('*.xlsx'))
carbon=[];energy=[];vol=[];manifest=[]
for f in sorted(files):
    book=xl.load_workbook(f,read_only=True,data_only=True)
    seen=set()
    for s in book:
        if s.title.strip().upper()=='NOTE':continue
        p=mapping[s.title[:-4]];y=int(s.title[-4:])
        assert p not in seen and (str(y) in f.name or not re.search('20[0-9]{2}',f.name))
        seen.add(p)
        rows=list(s.values)
        h=[str(col).strip() for col in rows[0]]
        unit=[str(col).strip().lower().replace('1010 kj','10^10 kj') for col in rows[1]]
        if 'Scope_1_Total' in h:
            kind='排放'
            assert h[1]=='Raw_Coal' and h[22]=='Scope_1_Total' and h[21]=='Process' and rows[3][0].strip()=='TotalEmissions'
            assert all(v=='mt co2' for v in unit[1:23])
            vals=np.array([r[1:23] for r in rows[3:51]],float)
            r=vals[0]; assert np.isfinite(r).all()
            carbon.append([p,y,f.name,s.title,r[0],r[21],r[:17].sum()+r[20],vals[1:,21].sum(),r[:8].sum()/r[21]])
        else:
            kind='能源'
            assert h[1:21]==fac.ceads_field.tolist() and rows[2][0].strip()=='Total Final Consumption',(s.title,h)
            assert unit[1:21]==fac.input_unit.str.lower().tolist(),(s.title,unit)
            assert rows[64][0].strip()=='Total Consumption'
            vals=np.array([r[1:21] for r in rows[2:50]],float)
            r=vals[0];parts=vals[1:]
            alluse=np.array(rows[64][1:21],float)
            check=r+np.array(rows[52][1:21],float)
            alt=r*base; z=r*factor
            energy.append([p,y,f.name,s.title,z.sum(),z[:7].sum()/z.sum(),z[:8].sum()/z.sum(),alt.sum(),alt[:7].sum()/alt.sum(),alluse@factor,np.max(abs(r-np.nansum(parts,axis=0))),np.nanmax(abs(alluse-check)),np.isnan(parts).sum(),(parts<0).sum()])
            for j,v in enumerate(r):
                a=parts[:,j]
                nz=' | '.join(str(rows[i+3][0])+'='+format(x,'.8g') for i,x in enumerate(a) if np.isfinite(x) and x!=0)
                vol.append([p,y,j,s.title,letter(j+2)+'3',v,np.nansum(a),np.isnan(a).sum(),(a>0).sum(),(a<0).sum(),v*factor[j],nz])
    assert seen==set(pr)
    manifest.append([kind,y,str(f.relative_to(root.parent)),len(seen),hashlib.sha256(f.read_bytes()).hexdigest()])
    book.close()
keys=['province','year']
save(pd.DataFrame(manifest,columns='类别 年份 相对路径 省份数 SHA256'.split()),'清单来源')
def table(data,fields,name):
    a=pd.DataFrame(data,columns=keys+fields.split()).sort_values(keys)
    assert not a.duplicated(keys).any()
    save(a,name)
    return a
c=table(carbon,'清单 sheet B4原煤 Carbon 分燃料加过程 部门合计 前八项排放占比','排放')
e=table(energy,'清单 sheet energy_total es es8 旧系数终端 旧系数es 第65行折算 部门最大差 第65行减终端及加工净投入最大差 部门空数 部门负数','能源')
print('排放',len(c),abs(c.Carbon-c.分燃料加过程).max(),abs(c.Carbon-c.部门合计).max())
print('能源',len(e),e.iloc[:,-4:].max().to_dict())
v=pd.DataFrame(vol,columns='province year j sheet 清单格 清单实物量 部门和 部门缺失 部门正数 部门负数 折标万吨 非零部门及实物量'.split())
long=[]
for i,line in old.iloc[3:].iterrows():
    for j,q in enumerate(line.iloc[2:22]):
        long.append([line.iloc[0],int(line.iloc[1]),j,letter(j+3)+str(i+1),q])
a=pd.DataFrame(long,columns='province year j 公众号格 公众号实物量'.split())
assert len(a)==12000
b=a.merge(v,how='outer',on=keys+['j'],validate='1:1').merge(fac[['ceads_field','公众号列','chinese_name','input_unit']],left_on='j',right_index=True,validate='m:1')
b['判定']=np.select([b.公众号格.isna(),b.公众号实物量.isna(),b.清单实物量.isna(),(b.公众号实物量==0)&(b.清单实物量>0),(b.公众号实物量==0)&(b.清单实物量==0)&(b.部门缺失+b.部门正数+b.部门负数==0),(b.公众号实物量==0),np.isclose(b.公众号实物量,b.清单实物量,rtol=0,atol=.00500001)],['无公众号年','公众号空白','无对照','零与正值冲突','两表及47部门均记零','零待核','相符至0.01'],default='非零有差')
b['口径提示']=np.where(b.j.isin([3,6,15]),'型煤或残余分类可能不等宽','同名仍需考虑版本')
save(b,'能源逐格')
zero=b[b.公众号格.notna() & (b.公众号实物量.eq(0)|b.公众号实物量.isna())]
save(zero,'公众号零值与空白')
for year in [2003,2013,2015]:
    t=zero[zero.year>=year]
    print(year,t.判定.value_counts().to_dict(),t[t.判定=='零与正值冲突'].公众号列.value_counts().to_dict())
assert len(c)==330 and len(e)==630 and len(v)==12600 and len(zero)==1016 and np.isfinite(v.清单实物量).all() and v.清单实物量.min()>=0
assert e.部门最大差.max()<1e-5 and np.isfinite(c.部门合计).all() and np.allclose(c.部门合计,c.Carbon) and np.allclose(c.分燃料加过程,c.Carbon)
