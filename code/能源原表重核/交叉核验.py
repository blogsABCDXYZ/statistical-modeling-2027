"""按原工作簿年份标题再次定位单元格。独立枚举同年省对，验证计分、版本和回测摘要。"""
from 拼表 import *
from 核读 import readxls
from itertools import combinations
from pathlib import Path
DST=OUT/'复算明细'; VAL=OUT/'核对'
VAL.mkdir(exist_ok=True)
BR,TO='燃烧能耗','全社会'
def read(name,folder=DST):return pd.read_csv(folder/(name+'.csv'),float_precision='round_trip')
def put(x,name):save(x,name,VAL)
def local(w):
    raw=w[w.范围.eq('地方')&w.证据.eq('A')&w.本地相对路径.str.contains(r'\.xlsx?$',na=False)]
    paths=[R/p for p in raw.本地相对路径.unique() if Path(p).stem.startswith('N') and (R/p).exists()]
    books=readxls(paths) if paths else {}
    checked=[]
    for path,g in raw.groupby('本地相对路径'):
        f=R/path
        p=g.province.iat[0]
        if not f.exists():continue
        if f.name in books:
            items=[s.split('\t') for s in books[f.name].split('>>CNKI')[0].splitlines() if s.split('\t')[0].isdigit()]
            rows={int(l[0]):l[1:] for l in items}
            rid=next(i for i,l in rows.items() if l and l[0].replace(' ','')=='能源消费总量')
            header=next(l for i,l in rows.items() if sum(bool(re.fullmatch(r'20[12]\d',a)) for a in l)>=2 and i<rid)
            df={int(yy):(chr(65+i)+str(rid),float(rows[rid][i])) for i,yy in enumerate(header) if re.fullmatch(r'20[12]\d',yy)}
        else:
            with pd.ExcelFile(f) as fh:
                tabs=fh.sheet_names
                if p=='云南':
                    d={}
                    for tb in ['8-8','8-12']:
                        v=pd.read_excel(fh,sheet_name=next(l for l in tabs if l.startswith(tb)),header=None)
                        d[tb]={int(r.iloc[0]):('E'+str(i+1),r.iloc[4]) for i,r in v.iterrows() if str(r.iloc[0])[:4].isnumeric() and str(r.iloc[0])[:4] in map(str,range(2013,2024))}
                    for y in range(2013,2024):
                        assert abs(d['8-8'][y][1]-d['8-12'][y][1])<.005
                    df=d['8-12']
                else:
                    tb=next(t for t in tabs if '综合能源' in t) if p=='江苏' else tabs[0]
                    v=pd.read_excel(fh,sheet_name=tb,header=None)
                    line={'广东':49,'江苏':13,'湖北':16 if '2020' in f.name else 8,'四川':18}[p]
                    if p=='广东' and not f.stem.endswith(('04','2016年鉴07-03')):continue
                    assert '消费' in ''.join(str(el) for el in v.iloc[line-1,:2]).replace(' ',''),f
                    df={int(val):(chr(65+i)+str(line),float(v.iat[line-1,i])) for i,val in enumerate(v.iloc[4]) if str(val)[:4] in map(str,range(2013,2024))}
        for _,r in g.iterrows():
            cell,val=df[int(r.year)]
            diff=abs(val-r.值)
            assert diff<=.5*10.**-r.小数位+1e-7,(f,r.year,val,r.值)
            checked.append([p,int(r.year),int(r.版年),r.表号,cell,val,r.值,diff,r.在用,path])
    z=pd.DataFrame(checked,columns=['省份','年份','版年','表号','单元格','表内浮点值','按刊载精度摘录','绝对尾差','在用','文件'])
    if len(z):put(z,'地方工作簿逐格复读')
    return len(z),int(z.在用.sum()) if len(z) else 0
def pairs():
    case=[];facts=[];tol=[]
    allscore=read('共同前沿明细')
    for (en,sc,yr),z in allscore.groupby(['能源','规模','year']):
        assert len(z)==30 and z.province.nunique()==30
        z=z.set_index('province').sort_index()
        cnt=[]
        for i,k in combinations(z.index,2):
            u=z.loc[i];v=z.loc[k]
            b,e,g,f=(u[c]-v[c] for c in 'BEGF')
            assert min(abs(b),abs(e),abs(g),abs(f))>1e-8
            tag=('燃烧可复现' if f*g>0 else '清单新增') if f*e<0 else ('清单抵消' if g*e<0 else '均未反转')
            if tag!='均未反转' or b*f<0:
                case.append(dict(能源=en,规模=sc,year=yr,甲=i,乙=k,一般分差=b,等比分差=e,燃烧对照分差=g,清单分差=f,等比到清单分类=tag,一般到清单反转=b*f<0,
                    甲等比=u.E,乙等比=v.E,甲燃烧对照=u.G,乙燃烧对照=v.G,甲清单=u.F,乙清单=v.F))
            cnt.append([b,e,g,f])
        b,e,g,f=np.asarray(cnt).T
        assert len(f)==435
        facts.append([en,sc,yr,len(f),sum(b*f<0),sum(b*e<0),sum(e*f<0),sum(e*g<0),sum(g*f<0),
                      sum((e*f<0)&(g*f>0)),sum((e*f<0)&(g*f<0)),sum((e*f>0)&(e*g<0))])
        for cutoff in [0,.0001,.001,.005,.01]:
            for tag,m,n in [('一般到清单',b,f),('等比到清单',e,f),('燃烧到清单',g,f),('等比到燃烧',e,g)]:
                keep=(abs(m)>cutoff)&(abs(n)>cutoff)
                tol.append((en,sc,yr,cutoff,tag,len(n),sum(keep),sum((m*n<0)&keep),sum((m*n<0)&keep&(g*f>0)) if tag=='等比到清单' else None))
    oq=pd.DataFrame(facts,columns=['能源','规模','年份','总对数','一般至清单','一般至等比','等比至清单','等比至燃烧','燃烧至清单','其中燃烧量即可复现','清单新增','清单抵消'])
    for _,r in read('低碳信息分步拆分').iterrows():
        y=oq[(oq.能源==r.能源)&(oq.规模==r.规模)]
        assert len(y)==9
        for c in oq.columns[3:]:
            if c in r.index:assert y[c].sum()==r[c],c
    put(oq,'年度省对反转计数');put(pd.DataFrame(case),'反转对照逐对')
    d=pd.DataFrame(tol,columns=['能源','规模','年度','最小绝对分差','路径','全部省对','筛后省对','筛后反转','其中燃烧可复现'])
    d=d.groupby(['能源','规模','最小绝对分差','路径'])[['全部省对','筛后省对','筛后反转','其中燃烧可复现']].sum(min_count=1).reset_index()
    put(d,'剔除近似并列')
def compare():
    s=read('330省年能源底表',OUT)
    z=read('1_全部候选值和取舍',SRC)
    assert s.取数层级.isin(['A','B','C','D']).all() and (s.取数层级.eq('A')<=s.原表可核).all()
    assert len(s)==330 and not s.duplicated(KEY).any() and (s.groupby('province').size()==11).all()
    assert z[z.在用].set_index(KEY).值.sort_index().equals(s.set_index(KEY).全社会.sort_index())
    assert (z[z.在用].用途=='采用').all() and not z[z.在用].原始读数.isna().any()
    assert not z[z.在用].折标口径.isin(['当量','一次能源']).any()
    assert s.全社会.gt(0).all() and s.燃烧能耗.gt(0).all()
    assert s.网址.notna().all()
    for v in z[z.本地相对路径.notna()].itertuples():
        p=R/v.本地相对路径
        if p.exists():assert sha(p)==v.SHA256,p
    w=s.merge(read('实际输入',DST/BR)[KEY+['Carbon','GDP_constant','energy_total']],on=KEY,validate='1:1')
    np.testing.assert_allclose(w.燃烧能耗,w.energy_total,atol=1e-8,rtol=1e-12)
    p=s.merge(read('实际输入',DST/TO)[KEY+['energy_total']],on=KEY,validate='1:1')
    np.testing.assert_allclose(p.全社会,p.energy_total,atol=1e-8,rtol=1e-12)
    ln=np.log(w.Carbon/w.全社会);l1=np.log(w.Carbon/w.燃烧能耗);l2=np.log(w.燃烧能耗/w.全社会)
    np.testing.assert_allclose(ln,l1+l2,atol=1e-12)
    w['燃烧除以全社会']=w.燃烧能耗/w.全社会
    w['能耗口径差异百分比']=(w.燃烧除以全社会-1)*100
    w['燃烧量更大']=w.燃烧能耗>w.全社会
    w['燃烧碳能比']=w.Carbon/w.燃烧能耗
    w['全社会碳能比']=w.Carbon/w.全社会
    w['能源与排放核算边界']='全社会总量与本地燃烧排放分属不同边界'
    put(w[KEY+['燃烧能耗','全社会','Carbon','燃烧除以全社会','能耗口径差异百分比','燃烧量更大','燃烧碳能比','全社会碳能比','能源与排放核算边界']],'能源边界比值')
    e=read('标准量平衡复算',SRC)
    assert len(e)==30 and e.消费侧尾差.abs().max()<=.02 and e.供给侧尾差.eq(0).all() and e.知网减EPS.eq(0).all()
    j=read('全国原表与EPS',SRC)
    assert len(j)==210 and j.能源年鉴原表.ne(j.EPS预览).sum()==1
    assert j.能源年鉴原表.abs().eq(j.EPS预览).all()
    q=read('同样本预测逐项')
    assert q.预测分.notna().all() and q.实绩分.notna().all() and q.训练截至.lt(q.year).all()
    assert not q.duplicated(['能源','规模','评分','方法',*KEY]).any()
    summary=read('预测比较')
    for key,b in q.groupby(['能源','规模','评分','方法','时期']):
        en,sc,f,m,yr=key
        t=summary[(summary.能源==en)&(summary.规模==sc)&(summary.评分==f)&(summary.方法==m)&(summary.时期==yr)]
        assert len(t)==1 and len(b)==(150 if yr=='2018至2022' else 30)
        diff=(b.预测分-b.实绩分).abs().mean()
        assert abs(diff-t.得分MAE.item())<1e-12
        r1=b.groupby('year').预测分.rank(ascending=False);r2=b.groupby('year').实绩分.rank(ascending=False)
        assert abs((r1-r2).abs().mean()-t.名次MAE.item())<1e-12
    nr,nsel=local(z)
    pairs()
    print('校验通过',len(s),'省年底表，地方表复读',nr,'其中采用',nsel,'，预测逐条',len(q),'，反转重枚举',4*3915)
if __name__=='__main__':compare()
