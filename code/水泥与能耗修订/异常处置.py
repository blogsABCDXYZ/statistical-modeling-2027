"""复核原 55 个预警及新阈值变化，拆分 18 个排放变动的燃料和部门来源。"""
from 修复底表 import *
from openpyxl import load_workbook
ABBR='农林牧渔水利 煤炭采选 油气开采 黑色金属矿采选 有色金属矿采选 非金属矿采选 其他采选 木竹采运 食品加工 食品制造 饮料 烟草 纺织 服装 皮革 木材加工 家具 造纸 印刷 文教体育 石油加工和炼焦 化工 医药 化纤 橡胶 塑料 非金属矿物制品 黑色金属冶炼压延 有色金属冶炼压延 金属制品 通用机械 专用设备 交通设备 电气机械 电子设备 仪器仪表 其他制造 废弃资源 电力热力生产供应 燃气供应 自来水供应 建筑 交通运输邮电 批零餐饮 其他行业 城镇居民 农村居民'.split()
SOURCES={
    DIRECT:('原表优先能耗','原表优先能源性质'),
    GUARD:('条件衔接能耗','条件版能源性质'),
    LINK:('衔接能耗','衔接能源性质')
}
def sectors(v):
    assert len(ABBR)==47
    check=ROOT/'五经普与CEADs复核/核验'
    fuel=read('17类燃料逐项核验',check).query('year<=2022').sort_values(K+['序号'])
    assert len(fuel)==5100 and not fuel.duplicated(K+['序号']).any()
    fuelnames=fuel.drop_duplicates('序号').sort_values('序号').品种.tolist()
    assert fuel.groupby('序号').品种.nunique().max()==1
    ff=fuel.pivot(index=K,columns='序号',values='原始燃烧Mt').sort_index()
    np.testing.assert_allclose(ff.sum(axis=1),v.燃烧Mt,rtol=0,atol=1e-7)
    man=read('清单来源',ROOT/'重建2013_2023/核查').query("类别=='排放' and 2013<=年份<=2022")
    mapping=read('清单47个部门行对应',check).sort_values('排放表行')
    assert mapping.排放表行.tolist()==list(range(5,52))
    def norm(x):return re.sub(r'[^a-z]+','',str(x).lower().replace('&','and'))
    cols={}
    changes=[]
    for m in man.itertuples():
        p=ROOT/m.相对路径
        assert sha(p)==m.SHA256
        w=load_workbook(p,data_only=True,read_only=True)
        for (prov,y),rec in v.loc[v.index.get_level_values('year')==m.年份].iterrows():
            vals=list(w[rec.页签].iter_rows(max_row=51,max_col=23,values_only=True))
            for j in range(47):
                diff=(norm(vals[j+4][0]),norm(mapping.iloc[j]['原排放部门名']))
                assert diff[0]==diff[1],(prov,y,j,diff)
            part=np.array([[a or 0. for a in row[1:]] for row in vals[4:]],float)
            assert np.isfinite(part).all() and part.shape==(47,22)
            assert (part[:,17:20]==0).all()
            np.testing.assert_allclose(part[:,:17].sum(axis=0),ff.loc[prov,y],atol=1e-7,rtol=0)
            np.testing.assert_allclose(part[:,:17].sum(axis=1)+part[:,-2],part[:,-1],atol=1e-7,rtol=0)
            np.testing.assert_allclose(part[:,-2:].sum(axis=0),[rec.过程Mt,rec.属地Mt],atol=1e-7,rtol=0)
            assert np.delete(part[:,-2],26).max()==0 and np.delete(part[:,-2],26).min()==0
            cols[prov,y]=part[:,:17].sum(axis=1)
        w.close()
    ss=pd.DataFrame.from_dict(cols,orient='index',columns=ABBR).sort_index()
    ss.index=pd.MultiIndex.from_tuples(ss.index,names=K)
    assert len(ss)==300 and ss.index.equals(v.index)
    fs=ff.copy();fs.columns=fuelnames
    ds=ss.groupby(level=0).diff()
    df=fs.groupby(level=0).diff()
    change=v[['燃烧Mt','修复过程Mt','修复属地Mt']].groupby(level=0).diff()
    for x in [ds,df]:np.testing.assert_allclose(x.sum(axis=1,min_count=1),change.燃烧Mt,rtol=0,atol=1e-7,equal_nan=True)
    for key,z in v[v.修复属地Mt同比百分比.abs().ge(10)].iterrows():
        m=change.loc[key]
        dep=ds.loc[key].sort_values(key=abs,ascending=False)
        fuel0=df.loc[key].sort_values(key=abs,ascending=False)
        a=dict(province=key[0],year=key[1],原表优先能耗同比=z.原表优先能耗同比百分比,条件版能耗同比=z.条件衔接能耗同比百分比,
           属地排放同比=z.修复属地Mt同比百分比,属地增减Mt=m.修复属地Mt,燃烧增减Mt=m.燃烧Mt,过程增减Mt=m.修复过程Mt)
        for label,series in [('部门',dep),('燃料',fuel0)]:
            for idx in range(3):
                nm=f'{label}{idx+1}'
                a[nm]=series.index[idx];a[nm+'增减Mt']=series.iloc[idx]
        changes.append(a)
    deltas=pd.DataFrame(changes)
    assert len(deltas)==18 and deltas.province.nunique()==13
    np.testing.assert_allclose(deltas.燃烧增减Mt+deltas.过程增减Mt,deltas.属地增减Mt,atol=1e-7,rtol=0)
    write(deltas,'18次属地排放波动分解')
    return deltas.set_index(K)
def zscore(x):
    return .67448975*(x-x.median())/(x-x.median()).abs().median()
def classify(v,name):
    q=v.copy()
    old=name=='上轮'
    q['能耗']=q.全社会修订 if old else q[SOURCES[name][0]]
    q['碳']=q.属地修订Mt if old else q.修复属地Mt
    q['水泥']=q.过程修订Mt if old else q.修复过程Mt
    q['碳能比']=100*q.碳/q.能耗
    for nm in ['能耗','碳','碳能比']:
        q[nm+'同比']=100*(q[nm]/q.groupby(level=0)[nm].shift()-1)
        assert q[nm+'同比'].notna().sum()==270
    q['过程偏差']=100*(q.水泥/q.按产量估算Mt-1)
    q['能源波动']=q.能耗同比.abs()>=10
    q['排放波动']=q.碳同比.abs()>=10
    q['过程差异']=q.过程偏差.abs()>10
    q['缺总量原表']=~q.能耗原表
    q['四项并集']=q[['能源波动','排放波动','过程差异','缺总量原表']].any(axis=1)
    q['能耗偏离分']=zscore(q.能耗同比-q.groupby(level='year').能耗同比.transform('median'))
    q['碳能比偏离分']=zscore(q.碳能比同比)
    q['能耗相对偏离']=q.能耗偏离分.abs()>3.5
    q['碳能比偏离']=q.碳能比偏离分.abs()>3.5
    return q
def evidence(p,y,z):
    k=p,y
    remarks=[]
    if k==('内蒙古',2017):remarks+=['反推数等于年鉴产能，改按实际产量重估']
    if k==('江西',2022):remarks+=['沿用上轮十倍错位修订']
    if k==('湖南',2019):remarks+=['统计局原文补两位小数']
    if p=='陕西' and 2019<=y<=2022:remarks+=['改用2024版连续段']
    if p=='山东' and 2020<=y<=2022:remarks+=['沿用上轮2023版连续段']
    if z.条件版估算:remarks+=['仅条件版及宽衔接版调整早期基数']
    elif z.是否比例估算:remarks+=['仅宽衔接版调整早期基数']
    if k==('吉林',2015):remarks+=['四经普前后跨版，条件版衔接2014基数']
    if k==('陕西',2022):remarks+=['同表增长超过10%，保留']
    if z.能源波动 and p not in ['陕西','吉林']:
        remarks+=[{'青海':'同表均不含洗损','内蒙古':'同表且在2019年五经普调整段之前','宁夏':'同表发电煤耗列，均不含长庆油田宁夏分部','福建':'同表同一修订段','湖北':'同表，2020年下降后回升'}.get(p,'同表重核，无改值依据')]
    if z.缺总量原表:remarks+=[z.原表优先能源性质+'，仍缺年鉴总量原表']
    if z.排放波动:remarks+=['部门和分燃料加总相符，保留燃烧量']
    if z.过程差异:
        if k==('上海',2017):remarks+=['熟料资料支持零值，保留']
        elif p=='吉林' and y in (2017,2019,2020):remarks+=['反推产量与吉林公报或年鉴吻合']
        elif k==('河北',2022):remarks+=['反推产量与河北公报转载值相符']
        elif k==('湖北',2019):remarks+=['反推产量乘0.9后与湖北年鉴规上产量精确吻合，调整原因待核']
        elif k==('天津',2018):remarks+=['天津两版年鉴均为653.84万吨，与国家年鉴、反推量有差异，保留清单']
        elif k==('广东',2022):remarks+=['广东两版年鉴均为15131.17万吨，与国家年鉴、反推量有差异，保留清单']
        elif abs(.9*z.反推水泥万吨/z.水泥万吨-1)<=.01:remarks+=['反推产量乘0.9后与年鉴差不超过1%，换算依据待核']
        else:remarks+=['水泥统计范围或版次待核，未强制替换']
    if k==('河北',2018):remarks+=['冶炼、电热两部门贡献大，原因未证实']
    return '。'.join(remarks) if remarks else '保留原值'
def run():
    v=read('300省年修复账本',N).set_index(K).sort_index()
    from 核读 import readxls,CN
    books=[raw(n)[0] for n in ['湖北2020表13-9.xls','广东2024表12-05-1.xls','广东2025表12-05-1.xls']]
    hn=[CN/(n+'.xls') for n in ['N2024030121000021','N2024030121000379']]
    vals=readxls(books+hn)
    assert '116228445.25' in vals[books[0].name]
    np.testing.assert_allclose(v.at[('湖北',2019),'反推水泥万吨']*.9,116228445.25/10000,atol=1e-8,rtol=0)
    assert all(any('水泥' in l.replace(' ','') and '15131.17' in l for l in vals[f.name].splitlines()) for f in books[1:])
    assert '湖南的一天' in vals[hn[0].name] and '能源消费总量' not in vals[hn[0].name]
    assert '能源消费总量增速' in vals[hn[1].name] and '0.7' in vals[hn[1].name].splitlines()[4]
    write(pd.DataFrame([[p.stem,sha(p),n] for p,n in zip(hn,['湖南2023年鉴第13页，无能耗总量','湖南2023年鉴表21-64，2022年全省能源消费增长0.7%，无总量'])],columns=['知网表号','SHA256','结论']),'湖南替代来源复核')
    for yr,qty in zip([2017,2019,2020],[3312.26,2057.26,1991.14]):
        g='吉林2017统计公报.html' if yr==2017 else '吉林2021主要产品.htm'
        assert str(qty) in html(g).text and abs(v.at[('吉林',yr),'反推水泥万吨']-qty)<.0051
    assert '无熟料产能' in html('上海2022熟料行业材料.html').text
    v0=read('省年标记明细',OLD).set_index(K).sort_index()
    assert len(v)==300 and v.index.equals(v0.index)
    change=sectors(v)
    levels={};counts=[]
    for name in ['上轮',*SOURCES]:
        u=classify(v,name);levels[name]=u
        for nm in ['能源波动','排放波动','过程差异','缺总量原表','四项并集','能耗相对偏离','碳能比偏离']:
            keys=u[u[nm]].index
            counts.append([name,nm,keys.get_level_values(0).nunique(),len(keys),'、'.join(f'{p}{y}' for p,y in keys)])
    before=levels['上轮'];q=levels[DIRECT];c=levels[GUARD]
    for a,b in [('四项并集','四项并集'),('能源波动','现能耗10'),('排放波动','排放10'),('过程差异','现过程10'),('能耗相对偏离','能耗偏离'),('碳能比偏离','碳能比偏离')]:
        assert (before[a]==v0[b]).all(),a
    assert sum(before.四项并集)==55
    out=pd.DataFrame(index=q.index)
    for name,z in levels.items():
        out[name+'筛查']=z.apply(lambda r:'、'.join(txt for t,txt in [('能源波动','能耗'),('排放波动','排放'),('过程差异','过程'),('缺总量原表','缺表')] if r[t]) or '无',axis=1)
        out[name+'能耗同比']=z.能耗同比
        out[name+'碳能比同比']=z.碳能比同比
        out[name+'碳能比偏离分']=z.碳能比偏离分
    out['原表优先动作']=np.select([q.修复过程Mt.ne(q.过程修订Mt),q.全社会修订.ne(q.原表优先能耗)&(q.index.get_level_values(0)=='陕西'),q.全社会修订.ne(q.原表优先能耗),q.缺总量原表],['过程重估','统一版次','补足精度','保留辅助值'],default='保留')
    out['依据与限制']=[evidence(p,y,z) for (p,y),z in q.iterrows()]
    out['上轮排放同比']=before.碳同比;out['修复后排放同比']=q.碳同比
    out['上轮过程偏差']=before.过程偏差;out['修复后过程偏差']=q.过程偏差
    out['修复后反推产量万吨']=q.修复过程Mt/.002906
    out['反推量乘0.9与产量偏差百分比']=100*(out.修复后反推产量万吨*.9/q.水泥万吨-1)
    out=out.join(v[['全社会修订','原表优先能耗','条件衔接能耗','过程修订Mt','修复过程Mt','属地修订Mt','修复属地Mt','水泥万吨','原表优先能源性质','条件版能源性质','本次原表依据','本次原表定位','本次原表链接','网址']])
    out=out.join(change[['部门1','部门1增减Mt','燃料1','燃料1增减Mt']])
    write(out.reset_index(),'300省年处置与标记')
    write(out[before.四项并集].reset_index(),'上轮55格逐项处理')
    write(out[q.四项并集 & ~before.四项并集].reset_index(),'本次新增预警')
    write(pd.DataFrame(counts,columns=['版本','条件','省数','省年数','省年']),'预警分项计数')
    print(pd.DataFrame(counts).iloc[:,:4].pivot(index=1,columns=0,values=3))
    print('上轮55格',out[before.四项并集].原表优先动作.value_counts().to_dict())
    print('本轮原表优先版新增标记',out[q.四项并集 & ~before.四项并集].index.tolist())
if __name__=='__main__':run()
