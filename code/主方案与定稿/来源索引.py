"""随文索引。保留年鉴版次、表号、网页地址、表内核算数与研究调整的区别。"""
from 基准 import *
def save_attach(df,nm):
    (PAPER/'附录').mkdir(parents=True,exist_ok=True)
    df.to_csv(PAPER/'附录'/(nm+'.csv'),encoding='utf-8-sig',index=False)
def indices():
    w=get('正式面板逐格来源',OUT)
    x=w[['province','year','原表优先能耗','原表优先能源性质','本次原表依据','本次来源版年','本次原表定位','本次知网表号','本次原表链接',
         '燃烧Mt','过程Mt','修复过程Mt','属地Mt','修复属地Mt','本次过程处理','页签','燃烧估计万吨标煤','年份用途']].copy()
    assert x.本次原表链接.str.startswith(('http://','https://')).all()
    assert not x.duplicated(KEY).any() and len(x)==300
    x['能源取数说明']=np.where(w.本次能源处理=='原值','按原表刊载值',w.本次能源处理)
    x.loc[w.能耗处置!='沿用原底表','能源取数说明']=w.能耗处置
    x['过程复核依据']=''
    x.loc[(x.province=='内蒙古')&(x.year==2017),'过程复核依据']='《中国统计年鉴 2018》表 13-13，产量 3073.86 万吨。《内蒙古统计年鉴 2018》表 13-4，产能 8138.08 万吨。'
    x.loc[(x.province=='江西')&(x.year==2022),'过程复核依据']='《中国统计年鉴 2023》表 13-13，产量 8997.25 万吨。'
    for (p,t),note in {('湖南',2020):'规划基数，16275 万吨标准煤',('湖南',2021):'推算，按规划基数与年鉴增速 3.9% 链接',('湖南',2022):'推算，在上年推算值上继续按年鉴增速 0.7% 链接',
            ('新疆',2021):'石河子大学李黎 2025 年博士论文表 4-11 转录，资料版年按论文年份列示',('新疆',2022):'自治区报告约数，按 2.1 亿吨标准煤折算，报告注明未经国家统计局审定'}.items():
        x.loc[(x.province==p)&(x.year==t),'能源取数说明']=note
    assert ((x.过程复核依据!='')==(abs(x.过程Mt-x.修复过程Mt)>1e-7)).all()
    x=x.rename(columns={'province':'地区','year':'数据年','原表优先能耗':'主口径能耗_万吨标准煤','原表优先能源性质':'能耗依据性质',
        '本次原表依据':'能耗资料名称','本次来源版年':'资料版年','本次原表定位':'表号或位置','本次知网表号':'知网表号','本次原表链接':'能耗原表或目录链接',
        '燃烧Mt':'清单燃烧排放_Mt','过程Mt':'清单过程项_Mt','修复过程Mt':'采用过程项_Mt','属地Mt':'清单原属地总量_Mt','修复属地Mt':'主口径属地排放_Mt','本次过程处理':'过程项处理',
        '页签':'CEADs排放清单页签','燃烧估计万吨标煤':'稳健性燃烧能耗_万吨标准煤'})
    save_attach(x,'能源与排放来源索引')
    for name,col,m in [('地方统计年鉴与国家数据逐年核对','year',150),('年鉴与公报来源索引','数据年',None)]:
        z=get(name,OLD/'附录')
        z=z[z[col].astype(str)!='2023'].copy()
        if not m:
            z[col]=z[col].str.replace('—2023','—2022',regex=False)
        else:assert len(z)==m
        save_attach(z,name)
    x=get('能源与排放来源索引',PAPER/'附录').set_index(['地区','数据年']).sort_index()
    base=panel()
    assert x.index.equals(base.index)
    check(x.主口径能耗_万吨标准煤,base.energy_total)
    check(x.主口径属地排放_Mt,base.Carbon)
    check(x.稳健性燃烧能耗_万吨标准煤,keyed(TEST,FINAL).energy_total)
    check(x.清单燃烧排放_Mt,keyed(TEST,FINAL).Carbon)
    print('能源与排放逐省年 300 行，地方 GDP 交叉检查 150 行，原资料索引保留真实出版版次。')
if __name__=='__main__':indices()
