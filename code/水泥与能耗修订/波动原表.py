"""独立读取能源原件，复算本轮三项大变动筛查使用的数值。不回写原表。"""
from pathlib import Path
import hashlib,re,sys
import pandas as pd,numpy as np
from bs4 import BeautifulSoup
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/能源原表重核'))
from 核读 import readxls
V=ROOT/'数据审计/水泥与能耗修订'
A=ROOT/'数据审计/能源原表重核'
S=V/'异常复核'
K=['province','year']
def load(n,base=V):return pd.read_csv(base/(n+'.csv'),float_precision='round_trip')
def save(d,n):
    S.mkdir(exist_ok=True,parents=True)
    d.to_csv(S/(n+'.csv'),encoding='utf-8-sig',index=False)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def accounting(d):
    manifests=load('清单来源',ROOT/'重建2013_2023/核查').query("类别=='排放' and 2013<=年份<=2022")
    assert set(manifests.年份)==set(range(2013,2023)) and len(manifests)==10
    sectors=[]
    for row in manifests.itertuples():
        file=ROOT/row.相对路径
        assert digest(file)==row.SHA256
        wb=load_workbook(file,read_only=True,data_only=True)
        sub=d[d.year==row.年份]
        assert set(wb.sheetnames)-{'NOTE'}==set(sub.页签)
        for r in sub.itertuples():
            cells=list(wb[r.页签].iter_rows(max_row=51,max_col=23,values_only=True))
            assert cells[0][-2:]==('Process','Scope_1_Total')
            assert all(str(u).strip()=='Mt CO2' for u in cells[1][1:])
            tot=np.array(cells[3][1:],float)
            cols=np.array([[u or 0. for u in z[1:]] for z in cells[4:]],float)
            assert cols.shape==(47,22) and np.isfinite(cols).all() and (cols[:,17:20]==0).all()
            assert np.max(np.abs(cols.sum(0)-tot))<1e-7
            assert np.max(np.abs(tot[:17].sum()+tot[-2]-tot[-1]))<1e-7
            assert np.max(np.abs(cols[:,:17].sum(1)+cols[:,-2]-cols[:,-1]))<1e-7
            np.testing.assert_allclose([tot[:17].sum(),tot[-2],tot[-1]],[r.燃烧Mt,r.过程Mt,r.属地Mt],atol=1e-7,rtol=0)
            for j,x in enumerate(cols):
                sectors.append([r.province,r.year,j+5,str(cells[j+4][0]).strip(),x[:17].sum(),x[-2],x[-1]])
        wb.close()
    s=pd.DataFrame(sectors,columns=K+['行','部门','燃烧Mt','过程Mt','合计Mt']).sort_values(['province','行','year'])
    assert len(s)==14100 and sum(s.过程Mt!=0)==299
    diff=s.groupby(['province','行']).燃烧Mt.diff()
    s['燃烧变化Mt']=diff
    # 仅给出重点省年对照所需的增减项。先核对两年行业顺序一致。
    loc=s[s.province.eq('河北')&s.year.isin([2017,2018])]
    assert loc.groupby('行').部门.nunique().max()==1
    save(loc[loc.year==2018].sort_values('燃烧变化Mt',key=abs,ascending=False),'河北2018燃烧变化分解')
    print('重新读取 CEADs 工作簿',len(s),'行，燃烧分项和过程列核平')
def energy(d):
    q=load('1_全部候选值和取舍',A).query('2013<=year<=2022')
    sd=(q.province=='山东')&q.year.between(2018,2022)
    old=q[q.在用].set_index(K).sort_index()
    sel=q[(q.在用&~sd)|(sd&q.版年.eq(2023)&q.表号.eq('7-9'))].set_index(K).sort_index()
    assert sel.index.is_unique and sel.index.equals(d.set_index(K).index)
    np.testing.assert_allclose(old.值,d.原全社会,rtol=0,atol=1e-7)
    np.testing.assert_allclose(sel.值,d.全社会修订,rtol=0,atol=1e-7)
    check=pd.concat([sel.reset_index(),old.reset_index()]).dropna(subset=['本地相对路径'])
    for f,g in check.groupby('本地相对路径'):
        assert g.SHA256.eq(digest(ROOT/f)).all(),f
    print('原版及修订版能源凭据校验',check.本地相对路径.nunique(),'份')
    val={}
    # 逐年核读图版总量列，单位均为万吨标准煤。陕西另比对跨版衔接。
    img={
      '内蒙古':[17544.17,18167.46,18783.71,19309.66,19763.44,23068.47,25356.62,27393.44,26951.39,28152.43],
      '宁夏':[4780.5,4962.7,5437.9,5591.3,6460.8,7100,7783.7,8085.4,8218.8,8830.2],
      '福建':[10898.51,11794.37,11862.79,12035.99,12554.74,13131.01,13906.69,14365.92,15843.37,16302.42],
      '北京':[6723.90,6831.23,6802.79,6916.72,7088.33,7269.76,7360.32,6762.10,7103.62,6896.89],
      '广西':[9100.37,9515.34,9805.66,10110.15,10456.02,10823.39,11454.85,12279.30,13452.90,13459.84],
      '河北':[29664.38,29320.21,31036.73,31458.05,32082.56,32185.24,32326.12,32579.55,32376.83,32245.47]}
    def add(p,start,data,label):
        for y,x in enumerate(data,start):
            val[p,y]=(x,label)
    for p,z in img.items():add(p,2013,z,'图版重读')
    add('陕西',2018,[12900.38,14436.63,14442.87,15260.07,16677.71],'图版重读')
    add('四川',2014,[19878.7,18306.4,18755.8,19229.0],'图版重读')
    add('重庆',2014,[8592.73],'地方年鉴PDF表5.8等价值列')
    add('上海',2013,[10890.39,10639.86,10930.53,11241.73,11381.85,11453.73,11696.46,11099.59,11683.02,10951.01],'统计局在线表重读')
    add('新疆',2013,[13631.79,14926.08],'统计局在线表重读')
    for p in ['吉林','青海','浙江']:
        z=ROOT/sel.loc[(p,2015),'本地相对路径']
        if p=='浙江':
            data={int(y):float(x) for y,x in re.findall(r'\["(20\d\d)","([\d.]+)"',z.read_text('utf-8-sig'))}
        else:
            soup=BeautifulSoup(z.read_bytes(),'html.parser')
            data={}
            for tr in soup.find_all('tr'):
                cells=[v.get_text('',strip=True) for v in tr.find_all('td')]
                if len(cells)>1 and re.fullmatch('20[0-2][0-9]',cells[0]):
                    data[int(cells[0])]=float(cells[1])
        add(p,2013,[data[y] for y in range(2013,2023)],'地方网页重读')
    ss=sel.reset_index()
    fs=ss[ss.本地相对路径.str.contains(r'\.xlsx?$',na=False)]
    cn=readxls([ROOT/f for f in check.本地相对路径.unique() if '知网原表/' in f])
    for book,year,expected in [('N2022010255000108',2019,41390.),('N2024030190000111',2020,43649.),('N2026030262000111',2020,47308.9)]:
        sd={line.split('\t')[0]:line.split('\t') for line in cn[book+'.xls'].split('>>CNKI')[0].splitlines()}
        assert '能源消费总量' in sd['13'][1].replace(' ','')
        assert abs(float(sd['13'][sd['5'].index(str(year))])-expected)<.001
    for f,g in fs.groupby('本地相对路径'):
        path=ROOT/f
        if path.name in cn:
            lines=cn[path.name].split('>>CNKI')[0].splitlines()
            rows={int(a[0]):a[1:] for a in [line.split('\t') for line in lines] if a[0].isdigit()}
            if g.范围.eq('全国').all():
                for it in g.itertuples():
                    rr=rows[int(it.行列[1:])]
                    assert re.sub(r'\s+','',rr[0])==it.province
                    val[it.province,it.year]=(float(rr[2].replace(',','')),'全国表重读')
                continue
            ln=next(i for i,z in rows.items() if z and z[0].replace(' ','')=='能源消费总量')
            head=next(z for i,z in rows.items() if i<ln and sum(bool(re.fullmatch('20[12][0-9]',y)) for y in z)>1)
            raw={int(y):float(rows[ln][i]) for i,y in enumerate(head) if re.fullmatch('20[12][0-9]',y)}
        else:
            p=g.province.iat[0]
            with pd.ExcelFile(path) as book:
                sheet=next(z for z in book.sheet_names if z.startswith('8-12')) if p=='云南' else next(z for z in book.sheet_names if '综合能源' in z) if p=='江苏' else book.sheet_names[0]
                a=book.parse(sheet,header=None)
            if p=='云南':
                raw={int(str(z[0])[:4]):float(z[4]) for z in a.values if str(z[0])[:4] in map(str,range(2013,2023))}
            else:
                ln={'湖北':16 if '2020' in f else 8,'四川':18,'江苏':13,'广东':49}[p]
                assert '消费' in str(a.iloc[ln-1,:2].values).replace(' ','')
                raw={int(str(y)[:4]):float(a.iat[ln-1,j]) for j,y in enumerate(a.iloc[4]) if str(y)[:4] in map(str,range(2013,2023))}
        for it in g.itertuples():val[it.province,it.year]=(raw[it.year],'地方工作簿重读')
    for key,(x,label) in val.items():
        row=sel.loc[key]
        assert abs(x-row.值)<=.5*10**(-int(row.小数位))+1e-7,(key,x,row.值)
    d['核对层次']=[val.get(key,(None,'候选表及本地原件哈希' if has and pd.notna(file) else '候选表及在线出处' if has else '无总量原表'))[1] for key,has,file in zip(sel.index,d.能耗原表,d.能耗本地相对路径)]
    d['本轮重读']=[val.get(key,(None,''))[0] for key in sel.index]
    print(d.核对层次.value_counts().to_dict())
    return d
def main():
    d=load('300省年修订账本').sort_values(K).reset_index(drop=True)
    assert len(d)==300 and not d.duplicated(K).any() and d.groupby('province').size().eq(10).all()
    assert d.year.min()==2013 and d.year.max()==2022
    accounting(d)
    d=energy(d)
    save(d[K+['原全社会','全社会修订','本轮重读','核对层次','能耗来源','能耗表号','能耗版年','能耗行列','能耗本地相对路径','能耗网址']],'能源取数层次')
if __name__=='__main__':main()
