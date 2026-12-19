from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'code/五经普与CEADs复核'))
import 年鉴取表 as j
from urllib.parse import urljoin
raw=root/'数据审计/全社会能源/原表'
raw.mkdir(exist_ok=True,parents=True)
j.F=raw
def tables():
    x={}
    for name,num in [('陕西','0701'),('北京','C0702'),('福建','05-02'),('河北','0802'),('山西','06-16'),('山西','06-12'),('河南','0702'),('辽宁','07-02'),('吉林','7-2'),('天津','09-03'),('天津','09-07')]:
        url=j.json.loads((j.SRC/'地方年鉴'/(name+'.htm.json')).read_text('utf8'))['url']
        suffix=('../html/'+num+'.html') if name=='吉林' else (('zk/' if name=='辽宁' else '')+'html/'+num+'.jpg')
        x[name+suffix.split('/')[-1]]=urljoin(url,suffix)
    return x
if __name__=='__main__':j.batch(tables())
github='https://raw.githubusercontent.com/WangMeng0734/china-provincial-energy-consumption-panel/b55589e1e406719d98d8a91fd3166a3139901e95/energy-consumption-forecasting-china/02_Data/csv/'
extra={n+'.csv':github+n+'.csv' for n in ['raw_data','sources_and_methods','variable_dictionary','imputation_flags']}
extra.update({'iGDP.pdf':'https://www.igdp.cn/wp-content/uploads/2024/06/China-Energy-Data-2023.pdf',
 '山西202406-16.jpg':tables()['山西06-16.jpg'].replace('nj2025/','nj2024/')})
if __name__=='__main__':j.batch(extra)
extra2={'苏25.htm':'https://tj.jiangsu.gov.cn/2025/nj09/nj0907.htm','苏24.htm':'https://tj.jiangsu.gov.cn/2024/nj09/nj0907.htm','沪25.htm':'https://tjj.sh.gov.cn/tjnj/2025tjnj/C05/C0503A.htm','沪25b.htm':'https://tjj.sh.gov.cn/tjnj/2025tjnj/C0503.htm','晋24.htm':'https://tjj.shanxi.gov.cn/tjsj/tjnj/nj2024/zk/left.htm','皖25.htm':'https://tjj.ah.gov.cn/ssah/qwfbjd/tjnj/','粤25.htm':'https://stats.gd.gov.cn/gdtjnj/content/post_4810393.html','川25.htm':'https://tjj.sc.gov.cn/scstjj/c105855/nj.shtml','浙25.htm':'https://tjj.zj.gov.cn/col/col1525563/index.html','渝24.htm':'https://tjj.cq.gov.cn/zwgk_233/tjnj/2024/indexch.htm'}
if __name__=='__main__':j.batch(extra2)
jin={f'晋{year%100}.htm':extra2['晋24.htm'].replace('nj2024',f'nj{year}') for year in range(2014,2025)}
def getjin():
    j.batch(jin)
    d={}
    for k in jin:
        if not j.file(k).exists():continue
        for n,u in j.links(k,'分行业能源消费总量'):
            d[k[:3]+'-'+u.split('/')[-1]]=u
    j.batch(d)
if __name__=='__main__':getjin()
cq={v.get_text(strip=True)[0:4]+'渝.pdf':v['redit'] for v in j.bs4.BeautifulSoup(j.dec((j.M/'渝.htm').read_bytes()),'html.parser').select('a[redit]') if v.get_text(strip=True)[:4] in ['2020','2022','2018','2016','2014'] and v['redit'].endswith('pdf')}
if __name__=='__main__':j.batch(cq)
