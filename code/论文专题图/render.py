"""先查实时画布再导出成品，成品检查不改写图片。"""
from inputs import jsonfile,fp,md
from canvas import *
from topics import TOPICS
from evidence import build,CHECKS
import plates
from pathlib import Path
import warnings,re
from html import escape
from PIL import Image
import xml.etree.ElementTree as ET
FUNCS=['guangdong','threshold','capital','sensitivity','ranks','leaveout','drivers','flows','reversals','routes','matrix','macro','alerts']

def filekey(n):return f'{n:02d}_'+TOPICS[n]['file']
def fname(n,mode,ext='png'):
    return Path(mode+('矢量' if ext=='svg' else '图'))/(filekey(n)+'.'+ext)
def warnings_only(q):return [v for v in q if v['status'] in ('WARN','FAIL')]
def save_plate(num,mode,tables,base,*,proofs=None,trial=False):
    preset=SPECS[mode]
    plate=Plate(num,mode,TOPICS[num],tables[num])
    try:
        getattr(plates,FUNCS[num-1])(plate)
        qa,bb=plate.proof()
        out={'canvas':qa,'formats':{},'min_pt':round(min(t.get_fontsize() for t in plate.labels),3),'texts':len(plate.labels)}
        if warnings_only(qa):
            print(num,mode,'画布',warnings_only(qa))
            if not trial:raise ArithmeticError('请先复核画布')
        for ext in ['png','svg']:
            path=base/fname(num,mode,ext)
            path.parent.mkdir(exist_ok=True,parents=True)
            if path.exists():raise FileExistsError(path)
            with warnings.catch_warnings(record=True) as errors:
                warnings.simplefilter('always')
                plate.fig.savefig(path,dpi=preset['dpi'],facecolor='white',transparent=False,bbox_inches=None,
                    metadata={'Description':plate.meta['alt'],'Date':None,'Title':plate.meta['caption'],'Creator':'CE30'} if ext=='svg' else
                             {'Title':'CE30 '+str(num),'Software':'Matplotlib'})
                if errors:raise ArithmeticError([str(note.message) for note in errors][:4])
            if ext=='svg':
                # 移除逐行尾空格，保持 SVG 可编辑。解决部分查看器的字体栈歧义。
                data=re.sub(r'<!DOCTYPE svg.*?>\s*','',md(path),flags=re.S)
                data=data.replace('<svg ','<svg xml:space="preserve" role="img" ',1)
                data=data.replace('</title>','</title>\n <desc>'+escape(plate.meta['alt'])+'</desc>',1)
                path.write_text('\n'.join(row.rstrip() for row in data.splitlines())+'\n',encoding='utf-8',newline='\n')
                xml=ET.parse(path)
                textnodes=xml.findall('.//{http://www.w3.org/2000/svg}text')
                if len(textnodes)!=len(plate.labels):raise ArithmeticError('文字节点数不符')
            report=quality.inspect_file(path,width_mm=preset['width'],min_pt=preset['min_pt'],dpi=300)
            if warnings_only(report):print(num,mode,ext,warnings_only(report))
            out['formats'][ext]={'path':path.relative_to(base).as_posix(),'sha256':fp(path),'qa':report}
            if ext=='png':
                with Image.open(path) as im:
                    im.load()
                    out['pixels']=list(im.size)
                    if proofs is not None:
                        proofs.mkdir(exist_ok=True,parents=True)
                        size=915 if mode=='论文' else 1152
                        im.thumbnail((size,10000),Image.Resampling.LANCZOS)
                        im.save(proofs/f'{mode}{num:02d}.png')
        if proofs is not None: jsonfile(proofs/f'{mode}{num:02d}.json',bb)
        return out
    finally:plate.close()

def produce(base,nums=tuple(TOPICS),modes=tuple(SPECS),proofs=None,trial=False):
    report={'palette':quality.audit_palette(PALETTE)}
    tables=build()
    report['data_checks']=list(CHECKS)
    rows={}
    with style():
        for i in nums:
            for m in modes:
                r=save_plate(i,m,tables,base,proofs=proofs,trial=trial)
                rows[f'{m}{i:02d}']=r
                print(f'{m}{i:02d}',r['pixels'],'文字',r['texts'],'最小字号',r['min_pt'],flush=True)
    report['figures']=rows
    return tables,report

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('ids',nargs='*',type=int)
    parser.add_argument('--trial',action='store_true')
    parser.add_argument('--mode',choices=list(SPECS))
    args=parser.parse_args()
    root=args.out.resolve()
    root.mkdir(exist_ok=False,parents=True)
    _,r=produce(root,args.ids or tuple(TOPICS),[args.mode] if args.mode else tuple(SPECS),root/'proofs',args.trial)
    jsonfile(root/'qa.json',r)
