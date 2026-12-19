from 能源追核 import *
import re,json
out=p/'投入产出'
meta=json.loads((out/'29927291.json').read_bytes())
ag=pd.read_csv(log/'资本递推.csv')
t=[]
for file in meta['files']:
    path=out/file['name']
    assert hashlib.md5(path.read_bytes()).hexdigest()==file['computed_md5']
    y=int(path.stem.split()[-1])
    book=xl.load_workbook(path,read_only=True,data_only=True)
    names=[r[1].strip() for r in list(book['Province'].values)[1:]]
    assert len(names)==31
    tab=book['Table_'+str(y)]
    it=tab.iter_rows(max_row=1308,max_col=1461,values_only=True)
    _,provs,items,ids=[next(it) for j in range(4)]
    assert '万元' in items[1]
    ix=[j for j,v in enumerate(ids) if v=='FU201']
    assert len(ix)==31
    for name,i in zip(names,ix):
        assert name.startswith(provs[i-3].strip()) or provs[i-3].strip().startswith(name)
        assert items[i].strip()=='固定资本形成总额' and ids[i+1]=='FU202'
    mat=[]
    for row in it:
        mat.append(row[1306:1461])
        if len(mat)==1303:assert row[2]=='IM'
        if len(mat)==1304:assert row[2]=='TII'
    mat=np.array(mat,float)
    print(y,'空格',np.isnan(mat).sum(),'三行样例',mat[-3:,3:5],flush=True)
    assert np.isfinite(mat[:-1]).all()
    if np.isfinite(mat[-1]).all():assert np.allclose(mat[:-1].sum(0),mat[-1],atol=.1,rtol=1e-7)
    for i,name in enumerate(names):
        j=5*i+3
        t.append([name,y,tab.title,xl.utils.get_column_letter(j+1307),mat[:-2,j].sum()/1e4,mat[-2,j]/1e4,mat[:-1,j].sum()/1e4,mat[:-1,j+1].sum()/1e4])
    book.close()
v=pd.DataFrame(t,columns='province year 工作表 固定资本列 境内固定资本亿元 进口固定资本亿元 投入产出固定资本亿元 存货增加亿元'.split())
save(v,'投入产出原列合计')
v=v[v.province!='西藏'].merge(ag[['province','year','名义投资']],on=['province','year'],validate='1:1')
assert len(v)==60
v['现外推相对投入产出差_pct']=100*(v.名义投资/v.投入产出固定资本亿元-1)
save(v,'60个省年投资对照')
print(v.groupby('year').sum(numeric_only=True).round(3))
print(v.groupby('year').现外推相对投入产出差_pct.describe().round(3))
u=v.pivot(index='province',columns='year',values=['投入产出固定资本亿元','名义投资'])
g=pd.DataFrame({k+'两年增速_pct':(u[k][2020]/u[k][2018]-1)*100 for k in ['投入产出固定资本亿元','名义投资']})
g['增速差_百分点']=g.名义投资两年增速_pct-g.投入产出固定资本亿元两年增速_pct
save(g.reset_index(),'2018至2020增速核对')
print(g.增速差_百分点.abs().describe())

