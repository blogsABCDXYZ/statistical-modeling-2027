"""仅解出政府公开压缩包里的目标表，不运行光盘中的程序。"""
from 地方检索 import D,meta,ROOT,json,hashlib
from zipfile import ZipFile
from pathlib import Path
import xlrd,re,math,io
def keep(file,member,short):
    desc=json.loads(Path(str(file)+'.json').read_text('utf-8-sig'))
    with ZipFile(file) as z:
        found=[n for n in z.namelist() if member in n and n.lower().endswith(('.xls','.xlsx')) and not n.startswith('__MACOSX')]
        assert len(found)==1,found
        s=found[0];b=z.read(s)
    p=D/short
    if p.exists(): assert p.read_bytes()==b
    else:p.write_bytes(b)
    md=dict(url=desc['url'],final=desc.get('final',desc['url']),archive_sha256=desc['sha256'],member=s,
            archive=file.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(b).hexdigest())
    Path(str(p)+'.json').write_text(json.dumps(md,ensure_ascii=False),encoding='utf8')
    return p
def main():
    for y in (2015,2016,2018,2019,2020,2021,2022,2024,2025,2026):
        for t in (['03'] if y<2018 else ['04']+(['01','03','05'] if y in [2024,2025] else [])):
            p=keep(D/f'广东{y}.zip',f'/excel/07-{t}.xls',f'广东{y}年鉴07-{t}.xls')
            if t=='04' or (t=='03' and y<2018):
                s=next(s for s in xlrd.open_workbook(str(p)).sheets() if s.nrows and '平衡表' in str(s.row_values(0)))
                assert '消费量合计' in str(s.cell_value(48,0)).replace(' ','')
                print(p.name,[(int(a),round(b,2)) for a,b in zip(s.row_values(4)[2:],s.row_values(48)[2:]) if isinstance(a,(float,int)) and 2013<=int(a)<=2023])
                if y in (2024,2025):
                    c=7 if y==2024 else 5
                    assert s.cell_value(4,c)==2022
                    assert abs(s.cell_value(48,c)-s.cell_value(30,c)-s.cell_value(28,c)+s.cell_value(19,c))<0.02
    z=ROOT/'五经普与CEADs复核/来源/地方年鉴'
    keep(D/'湖北2020.zip','0604-全社会综合能源平衡表','湖北2020年鉴06-04.xls')
    keep(z/'湖北.zip','0604-全社会综合能源平衡表','湖北2025年鉴06-04.xls')
    keep(z/'云南.zip','工业和能源(1-34).xlsx','云南2025年鉴08.xlsx')
if __name__=='__main__':main()
