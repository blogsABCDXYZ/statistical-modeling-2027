"""10 版中国统计年鉴，数据期 2013—2022 年。水泥列以原表刊载的 0.01 万吨为读数单位。"""
from 下载年鉴 import *
import numpy as np
def save(t,n):t.to_csv(V/(n+'.csv'),encoding='utf-8-sig',index=False)
K=['province','year']
def audit():
    meta=pd.read_csv(V/'水泥原表索引.csv')
    rows=[s.split() for s in (V/'水泥列核读.txt').read_text(encoding='utf-8-sig').splitlines()]
    provinces=rows[0];records={int(r[0]):list(map(float,r[1:])) for r in rows[1:]}
    assert len(set(provinces))==31 and len(records)==8
    data=[];sums=[]
    for r in meta.itertuples():
        p=N/r.文件
        assert hashlib.sha256(p.read_bytes()).hexdigest()==r.SHA256
        if p.suffix=='.xls':
            a=pd.read_excel(p,header=None)
            assert ''.join(a.iloc[2,18].split())=='水泥' and a.iloc[3,18]=='(万吨)'
            labels=a.iloc[:,0].astype(str).str.replace(r'\s+','',regex=True)
            g=a[labels.isin(provinces)][18].astype(float)
            assert labels.loc[g.index].tolist()==provinces
            vals=g.round(2).to_list()
            total=float(a.loc[labels==str(r.year),18].iloc[-1])
        else:
            total,*vals=records[r.year]
        total=round(total,2);d=round(sum(vals)-total,2)
        print(r.year,total,d)
        assert len(vals)==31 and min(vals)>0 and abs(d)<=.16
        sums.append([r.year,total,round(sum(vals),2),d,vals[25]])
        data.extend([[p,r.year,v] for p,v in zip(provinces,vals) if p!='西藏'])
    save(pd.DataFrame(sums,columns=['year','全国万吨','含藏31省合计','尾差','西藏万吨']),'水泥列加总复核')
    z=pd.read_csv(V.parent/'属地排放复核/排放逐格核对.csv',float_precision='round_trip')
    d=z.merge(pd.DataFrame(data,columns=K+['水泥万吨']),on=K,validate='1:1').merge(meta,on='year',validate='m:1')
    assert len(d)==300 and d.groupby('year').size().eq(30).all()
    d['反推水泥万吨']=d.过程Mt/.2906*100
    d['按产量估算Mt']=d.水泥万吨*.2906/100
    d['清单减估算Mt']=d.过程Mt-d.按产量估算Mt
    d['隐含系数']=d.过程Mt/d.水泥万吨*100
    d['相对估算偏差']=d.过程Mt/d.按产量估算Mt-1
    d['吻合原表精度']=abs(d.反推水泥万吨-d.水泥万吨)<=.00500001
    d['偏差等级']=np.select([d.吻合原表精度,d.相对估算偏差.abs()<=.01,d.相对估算偏差.abs()<=.05,d.相对估算偏差.abs()<=.10],['读数相符','1%以内','1%至5%','5%至10%'],'超过10%')
    save(d,'水泥过程排放核对')
    save(d.groupby(['year','偏差等级']).size().unstack(fill_value=0).reset_index(),'水泥分年偏差')
    return d
if __name__=='__main__':audit()
