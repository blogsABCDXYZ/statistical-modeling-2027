"""本地获授权单表按省名读取，独立比对 EPS 可见序列。只对外保留目标事实、题录及原件哈希。"""
from 核读 import CN, SRC, ROOT, readxls, hashlib
import pandas as pd
import re
BOOKS={
    2013:(2014,'N2015110114000088','4-40','204-205'),
    2014:(2015,'N2016120537000062','4-14','90-91'),
    2015:(2019,'N2020120303000072','4-22','140-141'),
    2016:(2019,'N2020120303000073','4-23','142-143'),
    2017:(2019,'N2020120303000074','4-24','144-145'),
    2018:(2019,'N2020120303000075','4-25','146-147'),
    2019:(2020,'N2021050066000064','4-14','92-93'),
}
def main():
    ep=pd.read_csv(SRC/'EPS预览.txt',sep=' ',index_col='省份')
    assert ep.shape==(30,7) and ep.index.is_unique
    orig=readxls([CN/(e[1]+'.xls') for e in BOOKS.values()])
    rows=[]
    for year,(ed,id,no,page) in BOOKS.items():
        f=CN/(id+'.xls')
        lines=orig[f.name].split('>>CNKI')[0].splitlines()
        assert no in lines[1] and str(year) in lines[1] and '标准煤' in lines[3].replace('标煤','标准煤')
        assert '能源' in lines[3].split('\t')[3]
        for v in lines[4:]:
            cells=v.split('\t')
            if len(cells)<4:continue
            prov=re.sub(r'\s+','',cells[1])
            if prov not in ep.index:continue
            val=float(cells[3].replace(',',''))
            # 福建 2017 知网 Excel 存在负号。保留原始读数，阻止进入取值层。
            assert val>0 or (prov,year,val)==('福建',2017,-12555)
            w=ep.loc[prov,str(year)]
            rows.append([prov,year,val,w,val-w,ed,no,page,id,'C'+cells[0],hashlib.sha256(f.read_bytes()).hexdigest()])
    df=pd.DataFrame(rows,columns=['province','year','能源年鉴原表','EPS预览','原表减EPS','年鉴版','表号','印刷页','知网编号','单元格','SHA256'])
    assert len(df)==210 and not df.duplicated(['province','year']).any()
    df.to_csv(SRC/'全国原表与EPS.csv',encoding='utf-8-sig',index=False)
    print('原表已读',len(df),'原表与EPS差异',sum(df['原表减EPS']!=0))
    print(df[df['原表减EPS']!=0].iloc[:,:5].to_string(index=False)[:420])
if __name__=='__main__':main()
