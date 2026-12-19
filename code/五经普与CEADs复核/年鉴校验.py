"""地方年鉴仅作交叉核验，不拼接进国家数据序列。图像数值另存为转录文本。"""
from 年鉴取表 import *
from 经济指标 import dump,nbs,P,QA,pd,np
import zipfile,io,pymupdf,openpyxl
def records():
    rec=[]
    def add(p,a,b,x,y,u,v,method):
        assert len(x)==len(y)==11
        for i,(xx,yy) in enumerate(zip(x,y)):
            if xx is not None or yy is not None:rec.append([p,i+2013,a,b,xx,yy,u,v,method])
    lines=[s.strip() for s in (SRC/'地方年鉴图表转录.txt').read_text('utf-8-sig').splitlines() if s.strip()]
    for kk in range(0,len(lines),3):
        p,a,b=lines[kk].split()
        x,y=[[float(s) if s!='-' else None for s in text.split()] for text in lines[kk+1:kk+3]]
        def link(a):
            if p=='上海':return 'https://tjj.sh.gov.cn/tjnj/nj25.htm?d1=2025tjnj/C030'+a[-1]+'.htm'
            if p=='江苏':return 'https://tj.jiangsu.gov.cn/2025/nj02/nj020'+a[-1]+'.htm'
            return meta('海南.pdf')['url'] if p=='海南' else meta(p+a+'.jpg')['url']
        add(p,a,b,x,y,link(a),link(b),'PDF第63和65页转录' if p=='海南' else '官网网页转录，增长率加100' if p=='上海' else '官网网页转录' if p=='江苏' else '官网原图转录')
    def jl(k):
        rows=[[''.join(e.text.split()) for e in row.select('td')] for row in html(k).select('tr')]
        return [float(next(r[1] for r in rows if r and r[0]==str(y))) for y in range(2013,2024)]
    ss=['吉林2-1.html','吉林2-2.html']
    add('吉林','2-1','2-2',*[jl(f) for f in ss],*[meta(f)['url'] for f in ss],'HTML逐行')
    with zipfile.ZipFile(F/'云南.zip')as z:
        path=next(a for a in z.namelist() if '1-8' in a and a.endswith('.xlsx') and ('国民经济核算' in a or '国民经济核算' in a.encode('cp437','replace').decode('gbk','replace')))
        wb=openpyxl.load_workbook(io.BytesIO(z.read(path)),read_only=True,data_only=True)
        def yn(no):
            rows=[[x for x in row if x!=None]for row in wb.worksheets[no].values]
            return [float(next(r[1]for r in rows if r and str(r[0]).strip()==str(y))) for y in range(2013,2024)]
        add('云南','2-2','2-5',yn(1),yn(4),*[meta('云南.zip')['url']]*2,'官网压缩包国民经济核算工作簿')
        wb.close()
    with pymupdf.open(F/'重庆.pdf')as doc:
        def cq(k):
            a=[s.strip() for s in doc[k-1].get_text().splitlines()]
            return [float(a[a.index(str(y))+1]) for y in range(2013,2024)]
        add('重庆','2-5','2-7',cq(58),cq(62),*[meta('重庆.pdf')['url']]*2,'PDF第58和62页文本层')
    import xlrd
    with zipfile.ZipFile(F/'湖北.zip') as z:
        def hb(k):
            sn=next(a for a in z.namelist() if a.endswith('.xls') and ('/'+k+'-') in a)
            sh=xlrd.open_workbook(file_contents=z.read(sn)).sheet_by_index(0)
            vals=[sh.row_values(i) for i in range(sh.nrows)]
            return [float(next(r[1] for r in vals if r[0]==y)) for y in range(2013,2024)]
        add('湖北','0109','0110',hb('0109'),hb('0110'),*[meta('湖北.zip')['url']]*2,'官网年鉴综合篇原始单元格')
    return rec
def run():
    z=pd.DataFrame(records(),columns=['province','year','现价表','指数表','地方现价GDP','地方指数','现价来源','指数来源','读取方式'])
    z=z.merge(nbs(),on=['province','year'],how='left',validate='1:1')
    z['现价差亿元']=z.地方现价GDP-z.现价GDP亿元
    z['指数差点']=z.地方指数-z.GDP指数上年100
    z['超显示精度']=(z.现价差亿元.abs()>.05000001)|(z.指数差点.abs()>.05000001)
    dump(z,QA/'地方统计年鉴与国家数据逐年核对.csv')
    print('查得省份',z.province.nunique(),'省年',len(z),'超过一位小数半格',z.超显示精度.sum())
    print(z.loc[z.超显示精度,['province','year','地方现价GDP','现价GDP亿元','地方指数','GDP指数上年100']].to_string(index=False)[:600])
    return z
if __name__=='__main__':run()
