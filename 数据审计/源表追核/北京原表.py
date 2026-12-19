"""从北京市统计局已下载的两张原表中读取 FU201，按部门和表底双核验。"""
from 能源追核 import *
rows=[]
for year,tail in [(2020,"202306/P020230630407269062364.xlsx"),(2023,"202606/P020260630604077928412.xlsx")]:
    url="https://tjj.beijing.gov.cn/ztzl/trccdc/dcsj/"+tail
    dst=p/'投入产出'/f'北京{year}.xlsx'
    w=xl.load_workbook(dst,read_only=True,data_only=True)
    v=list(w.active.values)
    assert str(year) in v[0][0] and '北京' in v[0][0] and '万元' in v[2][0]
    start=next(i+1 for i,r in enumerate(v) if r[51]=='FU201')
    assert v[start-1][52:54]==('FU202','GCF')
    s=np.array([r[51:54] for r in v[start:start+42]],float)
    assert np.isfinite(s).all() and np.allclose(s[:,0]+s[:,1],s[:,2],rtol=1e-8,atol=.01)
    total=v[start+42]
    assert total[2]=='TII' and np.allclose(s.sum(0),total[51:54],rtol=0,atol=.01)
    rows.append(['北京',year,url,sha(dst),f'AZ{start+1}:AZ{start+42}',*list(s.sum(0)/1e4)])
b=pd.DataFrame(rows,columns='province year 原表 SHA256 固定资本列 官方投入产出固定资本亿元 存货变动亿元 资本形成总额亿元'.split())
b=b.merge(pd.read_csv(log/'资本递推.csv')[['province','year','名义投资']],validate='1:1')
b=b.merge(pd.read_csv(p/'60个省年投资对照.csv')[['province','year','投入产出固定资本亿元']].rename(columns={'投入产出固定资本亿元':'多区域估算亿元'}),on=keys[:2],how='left',validate='1:1')
b['外推相对官方投入产出差_pct']=100*(b.名义投资/b.官方投入产出固定资本亿元-1)
assert len(b)==2
save(b,'北京官方投入产出核对')
print(b.iloc[:,4:].round(3).to_string(index=False))
