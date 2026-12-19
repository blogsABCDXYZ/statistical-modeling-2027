"""从 29 张冻结表生成最终图、讲解和图文版，不写回旧文件。"""
import os,platform,json,shutil,re,base64,argparse
from pathlib import Path
import pandas as pd
import numpy as np
from PIL import Image, __version__ as pillow_version
import matplotlib,seaborn
from inputs import ROOT,HERE,PAPER,SKILL,FILES,fp,md,rel,jsonfile,profiles,check_inputs,manifest
from canvas import FONTS,SPECS,PALETTE,quality
from topics import TOPICS
from evidence import SOURCES,CHECKS,build
from render import fname,filekey,produce,warnings_only
from editions import NEW_SHORT,NEW_GROUP,writefile,write_editions
from deck import make_deck,tabledata
from verify_vectors import check_all
STYLE=['增速散点与跨年对照','分段函数与局部扰动','来源符号阵列与对齐柱图','名次位移分段条形图',
       '配对名次散点与对角线','覆盖条形与增量短线分布','贡献范围与均值点','按频数分流',
       '反转集合瀑布图','扩展时间窗与分差图','列内排序矩阵与误差点图','年度配对点图','按省年对齐的判降点阵']

def go(base,proof=None,profile_cache=None):
    check_inputs()
    base.mkdir(parents=True,exist_ok=False)
    audit=base/'核对'
    audit.mkdir()
    cache=audit/'输入表画像.json'
    if profile_cache and profile_cache.exists():shutil.copyfile(profile_cache,cache)
    snapshots=profiles(cache)
    tables,r=produce(base,proofs=proof)
    jsonfile(audit/'图形数值回读.json',check_all(base))
    r['documents']=write_editions(base)
    make_deck(base,tables)
    writefile(base/'.gitignore','!组会放映.html')
    files={}
    for i,meta in TOPICS.items():
        folder=base/'图表数据'/filekey(i)
        folder.mkdir(parents=True)
        csvs=[]
        for nm,df in tables[i].items():
            csv=folder/(nm+'.csv')
            df.to_csv(csv,encoding='utf-8-sig',index=False,lineterminator='\n',float_format='%.17g')
            csvs.append(dict(file=csv.relative_to(base).as_posix(),rows=len(df),sha256=fp(csv)))
        files[i]={'figure':meta['no'],'title':meta['caption'],'type':STYLE[i-1],
                  'inputs':{k:rel(FILES[k]) for k in SOURCES[i]},'chart_data':csvs,
                  'formats':[fname(i,m,ext).as_posix() for m in SPECS for ext in ['png','svg']]}
    if base.parent.resolve()!=PAPER.resolve():
        prefix=Path(os.path.relpath(PAPER,base)).as_posix()+'/'
        for name in [NEW_SHORT,NEW_GROUP]:
            p=base/name
            p.write_text(md(p).replace('](../',']('+prefix),encoding='utf8',newline='\n')
    for p in [base/NEW_SHORT,base/NEW_GROUP]:
        links=re.findall(r'\]\((?!https?:|#)([^)]+)\)',md(p))
        failures=[x for x in links if not (p.parent/x).is_file()]
        if failures:raise FileNotFoundError(failures)
        r['documents'][p.name]['本地链接']=len(links)
    r['n_sources']=len(snapshots)
    r['n_subtables']=sum(len(x['chart_data']) for x in files.values())
    ver={'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,
         'matplotlib':matplotlib.__version__,'seaborn':seaborn.__version__,'Pillow':pillow_version}
    origins={'input_git':'37ce399','inputs_sha256':manifest(),'runtime':ver,
        'academic_plot_scripts':{q:fp(SKILL/'scripts'/q) for q in ['quality.py','stylekit.py','tables.py']},
        'figures':files,'presentation':{'组会放映.html':fp(base/'组会放映.html')}}
    jsonfile(audit/'数据来源.json',origins)
    jsonfile(audit/'绘制配置.json',dict(fonts=FONTS,palette=PALETTE,versions=SPECS,context='talk',
      topic=TOPICS,coordinate='480 单位画布，自上而下，图内纵区 200 单位，文字在各版本换算为实际字号'))
    jsonfile(audit/'图片检查.json',r)
    writefile(base/'README.md',indexmd(base))
    writefile(base/'图注与讲解.md',captions())
    return r

def captions():
    lines=['# 逐图图注与讲解提示','图号对应两份图文版。图集序号对应文件名前两位。']
    for i,v in TOPICS.items():
        lines+=['## '+f'{i:02d}　图 '+v['no']+'　'+v['caption'],
            '![%s](%s)'%(v['alt'],fname(i,'论文').as_posix()),'注　'+v['note'],
            '**组会怎么讲**　'+v['lead'],
            '[讲解版 PNG]('+fname(i,'讲解').as_posix()+')　[可编辑 SVG]('+fname(i,'论文','svg').as_posix()+')　[本图数据](图表数据/'+filekey(i)+'/)']
    return '\n\n'.join(lines)
def indexmd(base):
    code=Path(os.path.relpath(HERE,base)).as_posix()
    lines=['# 省域碳排放效率的测度、分解与预测',
      '','[课程精简稿图文版]('+NEW_SHORT+')　·　[小组讲解图文版]('+NEW_GROUP+')　·　[组会放映](组会放映.html)　·　[逐图预览、图注和讲解](图注与讲解.md)',
      '','13 个主题包括 12 个实证问题和 1 个评分方法示例。两份图文版共用图号，重新选图后独立于原稿。图号对照以本目录为准。',
      '','## 组会使用',
      '','逐章阅读可使用六章单文件讲解网页。生成与核验方法见[讲解网页说明]('+code+'/README.md#生成单文件小组讲解)。放映版单独用于投屏。',
      '','只需发送 `组会放映.html` 一个文件。下载到本地后用 Edge 或 Chrome 打开，图片与查数表均已嵌入。支持方向键、触屏左右滑动和页面按钮。按 `M` 看目录，`N` 展开讲解，`T` 查数，`F` 进入或退出全屏。全屏时隐藏讲解侧栏。可用“保存图”导出当前页原图。',
      '','时间有限时，可按 **01 → 07 → 08 → 09 → 10 → 13** 串讲。先提广东的疑问，再解释分差，回到全部年度对，接着看排放指标的增量信息，最后说明预测和判降的区别。',
      '','## 全部主题','','| 序号 | 图号 | 读图主题 | 表达方式 | 论文 | 讲解 | 明细 |','|---:|:---:|---|---|---|---|---|']
    for i,t in TOPICS.items():
        items=['[PNG]('+fname(i,v).as_posix()+') · [SVG]('+fname(i,v,'svg').as_posix()+')' for v in SPECS]
        lines.append(f'| {i:02d} | {t["no"]} | {t["topic"]} | {STYLE[i-1]} | {items[0]} | {items[1]} | [数据](图表数据/{filekey(i)}/) |')
    lines+=['','## 核算和使用范围','',
        '- 论文图按宽 160 mm、600 dpi 生成。讲解图为 3,200 × 1,800 像素，按宽 254 mm、320 dpi 生成。SVG 保留可编辑文字，终端需安装 Times New Roman 与 SimSun。跨设备分享优先使用 PNG 或放映文件。',
        '- 主口径采用全社会能源消费总量和属地燃烧加水泥过程二氧化碳，燃烧口径用于对照。水泥过程项含两处研究修订。能源与排放未按跨省电力流统一转成消费地核算，碳能比差异不能单独解释为清洁能源份额。',
        '- 历史共同前沿使用 2014—2022 年 270 个省年，分解采用同一省份相邻年份的 240 对记录。预测在 2018—2022 年分五轮进行，各轮按可用历史前沿重新计分。回测用整理后的统计版本，不能直接等同于当时的实时预测。',
        '- 原论文和原组员讲解保持原样。新图文版分别将原有 20、10 个配图位置重排为 13 个专题。原表、公式及引文保留，读图提示和图号随新版调整。图文版应保留本目录的相对路径及上级目录的资料索引。',
        '','[图片检查](核对/图片检查.json)　·　[图表数据](图表数据/)　·　[来源和输入摘要](核对/数据来源.json)　·　[绘图与复核代码]('+code+'/README.md)']
    return '\n'.join(lines)

def verify_assets(base):
    check_inputs()
    record=json.loads(md(base/'核对'/'图片检查.json'))
    origins=json.loads(md(base/'核对'/'数据来源.json'))
    assert origins['inputs_sha256']==manifest()
    assert record['palette']==quality.audit_palette(PALETTE)
    assert json.loads(md(base/'核对'/'图形数值回读.json'))==check_all(base)
    raw=md(base/'组会放映.html')
    db=json.loads(raw.split('id="bundle">',1)[1].split('</script>',1)[0])
    assert len(db)==13
    t=build()
    table=tabledata(t)
    assert record['data_checks']==CHECKS
    for i in TOPICS:
        npng=base/fname(i,'讲解')
        item=db[i-1]
        assert item['alt']==TOPICS[i]['alt'] and item['items']==table[i]['items']
        assert base64.b64decode(item['img'].split(',',1)[1])==npng.read_bytes()
        for sub in origins['figures'][str(i)]['chart_data']:
            src=base/sub['file']
            assert fp(src)==sub['sha256']
            assert len(pd.read_csv(src))==sub['rows']
        for mode,spec in SPECS.items():
            f=record['figures'][mode+f'{i:02d}']
            assert not warnings_only(f['canvas']) and f['min_pt']>=spec['min_pt']
            for ext,data in f['formats'].items():
                path=base/data['path']
                assert fp(path)==data['sha256'] and path==base/fname(i,mode,ext)
                q=quality.inspect_file(path,width_mm=spec['width'],min_pt=spec['min_pt'],dpi=300)
                assert q==data['qa'] and not warnings_only(q)
                if ext=='png':
                    with Image.open(path) as png:
                        assert list(png.size)==f['pixels']
                        assert mode!='讲解' or png.size==(3200,1800)
                else:
                    z=md(path)
                    assert z.count('<text ')==f['texts'] and z.count('SimSun')==f['texts'] and z.count('Times New Roman')==f['texts']
                    assert '<image ' not in z and '<script' not in z and '<!DOCTYPE' not in z
    assert fp(base/'组会放映.html')==origins['presentation']['组会放映.html']
    print('已复检 52 个输出文件、逐图 CSV 和 13 个内嵌数据表。')
    return record
if __name__=='__main__':
    q=argparse.ArgumentParser()
    q.add_argument('out',type=Path)
    q.add_argument('--proofs',type=Path)
    q.add_argument('--cache',type=Path)
    q.add_argument('--check',action='store_true')
    cmd=q.parse_args()
    if cmd.check:verify_assets(cmd.out.resolve())
    else:go(cmd.out.resolve(),cmd.proofs,cmd.cache)
