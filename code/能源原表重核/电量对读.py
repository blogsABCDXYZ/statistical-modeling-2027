"""将两口径之比与本地火力发电量／终端用电量对照。分母取自能耗表电力列，不把它误称为全社会用电。"""
from 交叉核验 import *
DOC=R/'论文正文/第三至六章/有效性复核/核对输入'
def main():
    emb=read('发电对照逐省年',DOC)
    names={str(k).replace(' ',''):v for k,v in zip(emb.英文,emb.province)}
    assert names['Shaanxi']=='陕西' and names['Shanxi']=='山西'
    rows=[]
    for y in range(2014,2023):
        path=R/f'data/原始数据/各省能源清单CEADS/省级能源清单_{y}.xlsx'
        with pd.ExcelFile(path) as pdf:
            for nm in pdf.sheet_names:
                if not nm.strip().endswith(str(y)):continue
                tag=nm.strip()[:-4].replace(' ','')
                if tag not in names:continue
                data=pd.read_excel(pdf,sheet_name=nm,header=None,usecols=[0,19])
                v=lambda i:str(data.iat[i,0]).lower().strip()
                assert str(data.iat[0,1]).lower().strip()=='electricity' and 'kwh' in str(data.iat[1,1]).lower(),(y,nm,data.iloc[:2,:])
                assert 'total final consumption' in v(2) and 'thermal power' in v(53),(y,nm,v(2),v(53))
                a,b=float(data.iat[2,1]),-float(data.iat[53,1])
                assert min(a,b)>0,(y,nm,a,b)
                rows.append([names[tag],y,a,b,rel(path),nm,sha(path)])
    x=pd.DataFrame(rows,columns=KEY+['终端电量亿千瓦时','火电亿千瓦时','原件','页签','SHA256'])
    assert len(x)==270 and not x.duplicated(KEY).any()
    m=read('能源边界比值',VAL).merge(x,on=KEY,validate='1:1').merge(emb[KEY+['发电TWh','清洁发电占比百分数','化石电量TWh','煤电量TWh']],on=KEY,validate='1:1')
    assert len(m)==270
    m['火电除以终端用电']=m.火电亿千瓦时/m.终端电量亿千瓦时
    m['Ember化石发电除以终端用电']=10*m.化石电量TWh/m.终端电量亿千瓦时
    m['Ember发电除以终端用电']=10*m.发电TWh/m.终端电量亿千瓦时
    put(m,'电量与能源边界逐省年')
    records=[]
    for name in ('火电除以终端用电','Ember化石发电除以终端用电','Ember发电除以终端用电','清洁发电占比百分数'):
        for tag,d in [('合并',m),*list(m.groupby('year')),('去掉湖南新疆',m[~m.province.isin(['湖南','新疆'])]),('去掉内蒙古',m[m.province!='内蒙古'])]:
            records.append([name,tag,len(d),d[name].corr(d.燃烧除以全社会),d[name].corr(d.燃烧除以全社会,method='spearman')])
    res=pd.DataFrame(records,columns=['电力指标','窗口','省年','Pearson','Spearman'])
    put(res,'电量与能源边界相关')
    print(res[res.窗口=='合并'].round(4).to_string(index=False))
    print(m.sort_values('燃烧除以全社会').iloc[[0,-1]][KEY+['燃烧除以全社会','火电除以终端用电']].to_string(index=False))
if __name__=='__main__':main()
