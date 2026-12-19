"""30地状态逐一列示。只有官网表体进核对，目录不用于取数。"""
from 年鉴取表 import F,local,meta,hashlib,M
from 经济指标 import P,QA,dump,url,pd,SRC
from pathlib import Path
from 年鉴取表 import json
catalog={'内蒙古':'2-1 2-3','黑龙江':'3-1 3-3、3-4','浙江':'1-5 1-8','安徽':'2-1 2-3、2-4',
'江西':'1-11 1-13、1-14','山东':'2-1 2-2','湖南':'2-1 2-4、2-6','广东':'2-2 2-3、2-4',
'广西':'3-1 3-3','四川':'2-1 2-2','贵州':'2-5 2-6','甘肃':'3-1 3-3','青海':'3-1 3-3、3-4','宁夏':'3-1 3-3'}
portals={'广东':'https://stats.gd.gov.cn/gdtjnj/content/post_4810393.html',
 '湖南':'https://tjj.hunan.gov.cn/hntj/tjfx/hntjnj/hntjnjwlb/202601/t20260119_33896874.html',
 '新疆':'https://tjj.xinjiang.gov.cn/tjj/gkzn/zfxxgk_xxgkzn.shtml'}
def run():
    z=pd.read_csv(QA/'地方统计年鉴与国家数据逐年核对.csv',dtype={'现价表':str,'指数表':str})
    m=pd.read_csv(SRC/'国家数据分省年度_五经普.csv')
    rows=[]
    for p in P:
        x=z[z.province.eq(p)]
        assert len(m[m.province.eq(p)])==11
        if len(x):
            assert x.year.tolist()==list(range(2013,2024)) and x[['地方现价GDP','地方指数']].notna().all().all()
            a=x.iloc[0]
            obs='现价与可比指数均核到官网原表'
            ta,tb,ua,ub,method=a.现价表,a.指数表,a.现价来源,a.指数来源,a.读取方式
            note='2021年地方6508.84，国家6508.9，保留国家值' if p=='海南' else '按国家库一位小数的半格容差核对'
            entry=ua;cat=''
        else:
            ua=ub=''
            obs='定位2025目录，未读到连续原表' if p!='新疆' else '未取得五经普后的连续本地表'
            ta,tb=catalog.get(p,'— —').split()
            cat=local(p+('2024' if p=='新疆' else '2025')+'目录.htm')[0]
            method='表号仅为检索线索'
            entry=portals.get(p,'')
            note='仅有2024年鉴目录，不能用作五经普核对' if p=='新疆' else '未用目录取数'
        rows.append([p,'2013—2023','国家统计局国家数据',11,11,11,url,obs,len(x),ta,tb,ua,ub,method,entry,cat,note])
    dump(pd.DataFrame(rows,columns=['province','区间','采用数据源','现价值数','二产值数','可比指数数','正式取数页面','2025年地方年鉴核验状态','官网核到双列年数','现价表','指数或增速表','现价表链接','指数表链接','方法','官网线索或原表','其他目录线索非数据来源','备注']),QA/'30省官方数据与年鉴核验状态.csv')
    cb=[]
    for f in sorted(F.glob('*.json')):
        fname=f.stem; path=F/fname
        if fname=='海南.pdf' and not path.exists():path=M/'琼25.pdf'
        inf=meta(fname)
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest==inf['sha256'],fname
        cb.append([fname,path.stat().st_size,inf['url'],digest,str(path.relative_to(SRC.parents[1]))])
    dump(pd.DataFrame(cb,columns=['名称','字节','来源','SHA256','项目内文件']),QA/'地方年鉴归档文件.csv')
    assert len(rows)==30
    print('已读表',z.province.nunique(),'核对省年',len(z),'归档文件',len(cb))
if __name__=='__main__':run()
