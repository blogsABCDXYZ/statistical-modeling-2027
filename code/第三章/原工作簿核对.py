"""从原工作簿读取主窗口的公众号格与重建期的能源、排放值。运行前应保留原项目的清单目录和数据。"""
import numpy as np
import pandas as pd
import hashlib
import openpyxl
import math
from pathlib import Path
root=Path(__file__).resolve().parents[2]
r=root/'重建2013_2023/核查'
z=root/'同口径2013_2023/核查'
out=root/'论文正文/第三章/复核资料'
a=pd.read_csv(r/'能源逐格.csv').query('2014<=year<=2022').copy()
b=pd.read_csv(z/'燃料逐项.csv')
mf=pd.read_csv(r/'清单来源.csv')
assert len(a)==5400 and len(b)==5610 and not a.duplicated(['year','province','j']).any()
p=list((root/'data').rglob('各省能源结构2003-2022.xlsx')); assert len(p)==1
bk=openpyxl.load_workbook(p[0],data_only=True,read_only=True)
src={c.coordinate:c.value for row in bk.worksheets[0].iter_rows() for c in row if c.value is not None}
bk.close()
def equals(x,y):
    if pd.isna(y):return x is None
    return x is not None and math.isclose(float(x),float(y),abs_tol=1e-8,rel_tol=1e-11)
assert all(equals(src.get(row.公众号格),row.公众号实物量) for row in a.itertuples())
print('公众号核对',len(a),'条')
az=a[(a.公众号实物量==0)|a.公众号实物量.isna()].copy()
assert len(az)==545
az['原格核对']=True
for yy in range(2013,2024):
    for kind in ['能源','排放']:
        meta=mf[(mf.类别==kind)&(mf.年份==yy)].iloc[0]
        p=root/meta.相对路径
        assert hashlib.sha256(p.read_bytes()).hexdigest()==meta.SHA256
        book=openpyxl.load_workbook(p,read_only=True,data_only=True)
        for sh,g in b[b.year==yy].groupby('sheet'):
            sheet=book[sh]
            assert len(g)==17
            values=list(sheet.iter_rows(min_row=1,max_row=67 if kind=='能源' else 51,min_col=1,max_col=21 if kind=='能源' else 18,values_only=True))
            for row in g.itertuples():
                j=int(row.序号)
                assert str(values[0][j]).strip().replace('_','')==row.ceads_field.replace('_','')
                if kind=='能源':
                    assert all(equals(values[k][j],val) for k,val in ((2,row.终端),(53,row.发电),(54,row.供热),(66,row.非能源)))
                    assert math.isclose(sum(t[j] for t in values[3:50]),row.终端,rel_tol=1e-8,abs_tol=1e-6)
                else:
                    assert equals(values[3][j],row.原燃料排放Mt)
                    assert math.isclose(sum(t[j] for t in values[4:51]),row.原燃料排放Mt,rel_tol=1e-8,abs_tol=1e-6)
            if kind=='能源' and 2014<=yy<=2022:
                for row in a[(a.year==yy)&(a.sheet==sh)].itertuples():
                    j=int(row.j)+1
                    assert equals(values[2][j],row.清单实物量)
                    if row.公众号实物量==0:
                        if row.清单实物量==0:assert all(abs(t[j])<1e-9 for t in values[3:50])
                        else:assert row.清单实物量>0
        book.close()
    print('能源与排放',yy,flush=True)
assert (az.判定=='两表及47部门均记零').sum()==446
assert (az.判定=='零与正值冲突').sum()==98
assert len(az[az.公众号实物量.isna()])==1
assert ((az.公众号列=='其他煤气')&(az.判定=='零与正值冲突')).sum()==78
az[['province','year','公众号列','公众号格','公众号实物量','sheet','清单格','清单实物量','部门正数','部门负数','判定','口径提示']].sort_values(['year','province','公众号格']).to_csv(out/'公众号零与空白定位.csv',encoding='utf-8-sig',index=False)
print('全部工作簿通过取值复查')


print('核对来源清单字段',mf.columns.to_list())
