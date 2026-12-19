"""在原 PDF 内按标题、行坐标及年份列定位。可选重新获取公开报告，数值复算本身不需要联网。"""
from 公共 import *
import pymupdf as mf
from urllib.request import urlopen
import re
mf.TOOLS.mupdf_display_errors(False)
def cell(p,y):
    w=p.get_text("words")
    c=next(t for t in w if t[4]=='China')
    heads=sorted([t for t in w if t[4]==str(y+1) and t[1]<c[1]],key=lambda t:t[0])
    head=heads[0]
    row=sorted([t for t in w if abs(t[1]-c[1])<2.8 and re.fullmatch(r'\d+\.\d',t[4])],key=lambda t:t[0])
    z=min(row,key=lambda t:abs(t[2]-head[2]))
    assert abs(z[2]-head[2])<10 and len(heads)>=2 and z[0]<heads[1][0]-15
    return float(z[4]),head,c,z
def parse(f,y):
    with mf.open(f) as pdf:
        for p in pdf:
            s=' '.join(p.get_text().split())
            if all(t in s for t in ['October '+str(y),'World Output','China','Table 1.1.','Projections']):
                val,h,c,z=cell(p,y)
                part=s.split('China ',1)[1].split('India',1)[0]
                assert float(part.split()[3 if y==2014 else 2])==val
                return p.number+1,val,round(h[2],2),round(z[2],2),round(c[1],2)
    raise ValueError(f)
def run():
    base=ROOT/'data/IMF_WEO历年预测_2014至2022'
    urls=json.loads((HOME/'IMF原表网址.json').read_text('utf8'))
    rows=[]
    for year,u in urls.items():
        y=int(year)
        f=base/(year+'.pdf')
        if not f.exists() and '--重新下载' in sys.argv:
            base.mkdir(parents=True,exist_ok=True)
            content=urlopen(u,timeout=90).read()
            assert content.startswith(b'%PDF')
            f.write_bytes(content)
        page,val,co,dco,cy=parse(f,y)
        rows.append(dict(发布年=y,发布月=10,目标年=y+1,表='Table 1.1',经济体='China',指标='Real GDP growth',增速百分数=val,
            PDF页序=page,表头右端横坐标=co,取值右端横坐标=dco,行纵坐标=cy,报告链接=u+'#page='+str(page),原文件SHA256=digest(f)))
    frame=pd.DataFrame(rows).sort_values('发布年')
    if (IMF/'历年十月对中国次年实际GDP预测.csv').exists():
        hist=read('历年十月对中国次年实际GDP预测',IMF)
        np.testing.assert_allclose(frame.增速百分数,hist.增速百分数)
        print('九期报告均与存档数值吻合，保留原始指纹。')
    else:dump(frame,'历年十月对中国次年实际GDP预测',IMF)
    print(frame[['发布年','目标年','增速百分数','PDF页序']].to_string(index=False))
if __name__=='__main__':run()
