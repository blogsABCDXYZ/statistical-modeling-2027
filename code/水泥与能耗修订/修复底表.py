"""重读原件，生成原表优先、有条件衔接、宽衔接三版取值。此模块不读取效率、排序或预测结果。"""
from pathlib import Path
import re, hashlib, json, functools
import bs4
import 重算 as prev
from 重算 import ROOT,V,t,r,pd,np,K,BR,TO,TT,SCHEMES,read
N=V/'修复版'
SRC=N/'补充来源'
AQ=ROOT/'数据审计/能源原表重核'
OLD=V/'异常复核'
DEST=ROOT/'data/最终数据'
DIRECT='原表优先'
LINK='跨版衔接'
GUARD='有条件衔接'
def write(x,name,path=N):
    t.write(x,name,path)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def raw(name):
    f=SRC/name
    doc=json.loads((SRC/(name+'.json')).read_text('utf8'))
    assert sha(f)==doc['sha256']
    return f,doc
def html(name):
    return bs4.BeautifulSoup(raw(name)[0].read_bytes(),'html.parser')
def candidates():
    return read('1_全部候选值和取舍',AQ)
def grid():
    return prev.panel().sort_index().copy()
def sources_2015(q,v):
    # 国发〔2016〕74号附件1含四列。只抽第三列现状总量，绝不读取目标增量。
    tab=next(u for u in html('十三五能耗双控2015基期.html').find_all('table') if '8142' in u.text)
    rows=[[re.sub(r'\s+','',cell.text) for cell in tr.find_all('td')] for tr in tab.find_all('tr')]
    assert '2015年能源消费总量' in rows[0][2] and '万吨标准煤' in rows[0][2]
    base=pd.Series({row[0]:float(row[2]) for row in rows if len(row)==4 and row[2].isdigit()})
    assert len(base)==30 and base.index.is_unique
    z=q.query("来源=='中国能源统计年鉴' and 2013<=year<=2017")
    for path,rec in z.groupby('本地相对路径'):
        assert rec.SHA256.eq(sha(ROOT/path)).all()
    assert len(z)==150 and z.知网表号.nunique()==5
    nat=z.pivot(index='province',columns='year',values='值').sort_index()
    cur=v.原表优先能耗.unstack('year')
    assert nat.index.equals(cur.index) and set(nat.index)==set(base.index)
    d=pd.DataFrame(index=cur.index)
    for y in (2013,2014):
        d[f'全国旧{y}']=nat[y]
        d[f'在用{y}']=cur[y]
    d['旧2015整数']=base
    d['旧2015采用']=base
    d['旧基准依据']='国务院十三五节能减排综合工作方案附件1'
    d['新2015整数']=nat[2015]
    d['新2015采用']=cur[2015]
    assert (d.新2015整数-d.新2015采用).abs().max()<=.51
    # 优先核查跨版落差显著的四个地区。旧表同时覆盖旧基期及后两年，检验修订比例能否传递。
    jl={}
    for row in html('吉林2018全社会能耗.htm').find_all('tr'):
        parts=[''.join(z.stripped_strings) for z in row.find_all('td')]
        if parts and parts[0] in set(map(str,range(2013,2018))):jl[int(parts[0])]=float(parts[1])
    assert jl=={2013:8645.4,2014:8559.79,2015:8141.89,2016:8014.09,2017:8015.25}
    assert '等价值' in html('吉林2018全社会能耗.htm').text
    tests=[]
    for p in ('吉林','四川','贵州','重庆'):
        if p=='吉林':
            seq=[jl[y] for y in range(2015,2018)]
            source='吉林2018表7-4等价值'
        else:
            sel=q.query('province==@p and 2015<=year<=2017 and 版年<=2018').sort_values('year')
            assert sel.year.tolist()==[2015,2016,2017]
            for a in sel.itertuples():
                assert a.SHA256==sha(ROOT/a.本地相对路径)
            seq=sel.值.tolist()
            source={'重庆':'重庆2016、2018表5.8等价值','贵州':'贵州2018表7-2','四川':'四川2018表6-1等价值'}[p]
        assert abs(seq[0]-base.loc[p])<=.5
        d.loc[p,'旧2015采用']=seq[0]
        d.loc[p,'旧基准依据']=source
        for y,u in enumerate(seq,2015):
            ynew=cur.loc[p,y]
            est=u*cur.loc[p,2015]/seq[0]
            tests.append([p,source,y,u,ynew,ynew/u,est,100*(est/ynew-1),y>2015])
    tests=pd.DataFrame(tests,columns=['province','旧基准依据','year','旧版值','后发值','后发比旧版','按2015比例估算','偏差百分比','非锚点'])
    d['修订比例']=d.新2015采用/d.旧2015采用
    d['匹配旧基数']=pd.concat([(cur[y]-nat[y]).abs()<=.500001 for y in (2013,2014)],axis=1).all(axis=1)
    d['调整']=d.匹配旧基数 & d.新2015整数.ne(d.旧2015整数)
    assert set(d.index[~d.匹配旧基数])=={'上海','内蒙古','福建','宁夏'}
    assert set(d.index[d.匹配旧基数 & ~d.调整])=={'浙江'}
    d['处理依据']=np.select([~d.匹配旧基数,~d.调整,d.index.isin(tests.province)],
        ['早期地方值与全国旧表不同，不重复调整','2015两版整数相同，保留原值','重叠三年可比较，按2015衔接'],default='按2015单年重叠比例衔接')
    for y in (2013,2014):
        d[f'衔接{y}']=cur[y]*d.修订比例.where(d.调整,1)
        d[f'全国旧表推回{y}']=nat[y]*d.新2015整数/d.旧2015整数
        d[f'推回对在用偏差{y}百分比']=100*(d[f'全国旧表推回{y}']/cur[y]-1)
    d['原表优先2015同比']=100*(cur[2015]/cur[2014]-1)
    d['衔接2015同比']=100*(cur[2015]/d.衔接2014-1)
    ix=d.调整
    np.testing.assert_allclose(d.loc[ix,'衔接2015同比'],100*(d.loc[ix,'旧2015采用']/cur.loc[ix,2014]-1),atol=1e-10,rtol=0)
    np.testing.assert_allclose(d.衔接2014/d.衔接2013,cur[2014]/cur[2013],atol=1e-12,rtol=0)
    return d,tests
@functools.lru_cache(None)
def build():
    v=grid()
    q=candidates()
    pd.testing.assert_frame_equal(read('300省年修订账本',V).set_index(K).sort_index(),v,check_dtype=False)
    v['原表优先能耗']=v.全社会修订
    v['本次能源处理']='原值'
    v['本次原表依据']=v.能耗来源
    v['本次原表链接']=v.能耗网址
    v['本次原件']=v.能耗本地相对路径
    v['本次原表定位']=v.能耗表号.fillna('')+' '+v.能耗行列.fillna('')
    v['本次来源版年']=v.能耗版年
    v['本次知网表号']=v.能耗知网表号
    s=q.query("province=='陕西' and 版年==2024 and 表号=='7-1' and 2018<=year<=2022").set_index(K).sort_index()
    assert s.值.tolist()==[12900.38,13478.06,13512.26,14515.23,16099.28]
    assert s.折标口径.eq('等价值').all()
    assert s.SHA256.eq(sha(ROOT/s.本地相对路径.iloc[0])).all()
    assert v.loc[s.index[0],'原表优先能耗']==s.值.iloc[0]
    for dest,src in [('原表优先能耗','值'),('本次原表依据','来源'),('本次原表链接','网址'),('本次原件','本地相对路径'),('本次来源版年','版年'),('本次知网表号','知网表号')]:
        v.loc[s.index,dest]=s[src]
    v.loc[s.index,'本次原表定位']=s.表号+' '+s.行列
    v.loc[s.index,'本次能源处理']='陕西2024版7-1连续段，2018同值'
    h=('湖南',2019)
    file,meta=raw('湖南统计局能耗2019.html')
    content=re.sub(r'\s+','',html(file.name).text)
    actual=float(re.search(r'2019年，全省能源消费总量为([\d.]+)万吨标准煤',content)[1])
    assert actual==16001.36 and round(actual)==v.loc[h,'全社会修订']
    v.loc[h,['原表优先能耗','本次原表依据','本次原表链接','本次原件','本次原表定位','本次来源版年','本次知网表号','本次能源处理']]=[
       actual,'湖南省统计局',meta['url'],file.relative_to(ROOT).as_posix(),'助力新时代 节能绘蓝图，2019年全省能源消费总量',2021,np.nan,'原年鉴取整相符，补足两位小数']
    v['修复过程Mt']=v.过程修订Mt
    v['修复属地Mt']=v.属地修订Mt
    v['本次过程处理']=v.过程处置
    m=('内蒙古',2017)
    capacity,meta=raw('内蒙古2018年鉴13-04.jpg')
    assert meta['sha256']=='d2c787ef1a1e92232059d27cb613d02cecfee2b92336b9b9e771f36088aa6962'
    assert sha(V/'年鉴'/v.loc[m,'文件'])==v.loc[m,'SHA256']
    assert v.loc[m,'水泥万吨']==3073.86
    np.testing.assert_allclose(v.loc[m,'过程Mt'],8138.08*.2906/100,rtol=0,atol=1e-10)
    v.loc[m,'修复过程Mt']=v.loc[m,'按产量估算Mt']
    v.loc[m,'修复属地Mt']=v.loc[m,'燃烧Mt']+v.loc[m,'修复过程Mt']
    v.loc[m,'本次过程处理']='反推值吻合产能，按国家年鉴产量×0.2906重估（非官方更正）'
    assert v.修复过程Mt.ne(v.过程Mt).sum()==2 and v.修复属地Mt.ne(v.属地修订Mt).sum()==1
    assert v.原表优先能耗.ne(v.全社会修订).sum()==5
    np.testing.assert_allclose(v.修复属地Mt,v.燃烧Mt+v.修复过程Mt,atol=1e-7,rtol=0)
    d,tests=sources_2015(q,v)
    v['衔接能耗']=v.原表优先能耗
    for y in [2013,2014]:
        v.loc[(slice(None),y),'衔接能耗']=d[f'衔接{y}'].reindex(v.index.get_level_values(0).unique()).to_numpy()
    v['是否比例估算']=v.衔接能耗.ne(v.原表优先能耗)
    assert v.是否比例估算.sum()==50
    v['原表优先能源性质']=np.where(v.能耗原表,'年鉴或统计局直接披露','辅助值')
    for k,s in {('湖南',2020):'规划基数',('湖南',2021):'增速推算',('湖南',2022):'增速推算',('新疆',2021):'学位论文转录',('新疆',2022):'政府约数'}.items():
        v.loc[k,'原表优先能源性质']=s
    v['衔接能源性质']=np.where(v.是否比例估算,'按2015重叠比例估算',v.原表优先能源性质)
    for k in ['原表优先能耗','衔接能耗','修复属地Mt','全社会修订','属地修订Mt']:
        v[k+'同比百分比']=v.groupby(level='province')[k].pct_change(fill_method=None)*100
    from 能源三年对照 import tables
    both,d=tables(q,d)
    v['条件版估算']=v.是否比例估算 & v.index.get_level_values(0).isin(d.index[d.满足衔接条件])
    v['条件衔接能耗']=v.衔接能耗.where(v.条件版估算,v.原表优先能耗)
    v['条件版能源性质']=np.where(v.条件版估算,'按2015重叠比例估算',v.原表优先能源性质)
    v['条件衔接能耗同比百分比']=100*v.groupby(level=0).条件衔接能耗.pct_change(fill_method=None)
    assert v.条件版估算.sum()==40
    return v,d,tests,both
def prepare():
    v,d,tests,both=build()
    write(both,'全国新旧六版90格核读')
    write(v.reset_index(),'300省年修复账本')
    write(d.reset_index(),'2015重叠与衔接')
    write(tests,'跨版比例核验')
    x=v[v.原表优先能耗.ne(v.全社会修订)|v.修复属地Mt.ne(v.属地修订Mt)]
    write(x.reset_index()[K+['全社会修订','原表优先能耗','属地修订Mt','修复属地Mt','过程修订Mt','修复过程Mt','本次能源处理','本次过程处理','本次原表链接','网址']],'本次直接改动')
    proof=[]
    for f in sorted(SRC.glob('*.json')):
        path,data=raw(f.stem)
        proof.append([path.name,data['url'],data['sha256']])
    write(pd.DataFrame(proof,columns=['文件','网址','SHA256']),'补充原件索引')
    print('省年',len(v),'原表优先变动',len(x),'比例估算',v.是否比例估算.sum())
    print(x[['全社会修订','原表优先能耗','过程修订Mt','修复过程Mt']])
if __name__=='__main__':prepare()
