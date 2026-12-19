"""从冻结原稿生成两份独立的图文版。原稿不写回，图号与图注在新版本内成对维护。"""
import re
from pathlib import Path
from inputs import SHORT,GROUP,md,check_inputs
from topics import TOPICS
from render import fname

NEW_SHORT='课程精简稿_图文版.md'
NEW_GROUP='小组讲解_图文版.md'
# 以冻结输入的原稿行号为锚点。输入摘要变动会在写出前终止，不沿用旧行号。
AFTER={
    '论文':{17:1,189:2,393:3,625:4,730:5,754:6,807:7,841:8,945:9,1050:10,1214:11,1288:12,1369:13},
    '讲解':{36:1,93:2,175:3,210:4,233:5,235:6,241:7,269:8,302:9,325:10,389:11,429:12,463:13}
}
def writefile(target,source):
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x',encoding='utf8',newline='\n') as w:w.write(source.strip()+'\n')
def block(i,mode):
    t=TOPICS[i]
    alt=t['alt']
    path=fname(i,mode).as_posix()
    b=f'![{alt}]({path})\n\n**图 {t["no"]}　{t["caption"]}**'
    if mode=='论文':b+='\n\n注　'+t['note']
    return '\n'+b+'\n'
def adapt(row,i,mode):
    if mode=='论文':
        if i==645:row=row.replace('图 3-5 只表示在其余输入给定下的预测变化','由此引起的误差变化仅反映保留其余输入时的预测表现')
        if i==1296:row=row.replace('图 5-2 显示，这一改善来自年度共同偏差的缩小，扣除共同偏差后，G 和 H 的省际差异预测误差相同，','图 5-3 左侧显示，改进来自年度共同偏差的缩小，扣除该偏差后，G 和 H 的省际差异预测误差相同，')
        if i==1346:row=row.replace('图 5-3 显示，N 在前两年的误差高于 R，在后三年均低于 R。','图 5-3 右侧显示，N 的得分误差在前两年高于 R，在后三年均低于 R。')
        if i==899:row=row.replace('紧邻临界值两侧，滚动参照和共同参照下分别相差 0.143556 和 0.131429，','紧邻临界值两侧，图 2-1（b）所示的滚动参照分差为 0.143556，共同参照分差为 0.131429，')
        row=re.sub(r'\]\((附录/|核对资料/)',r'](../\1',row)
    else:
        if i==3:row=f'小组讲解稿 · 对应[课程精简稿图文版]({NEW_SHORT})。原[完整稿](../省域碳排放效率_第一至六章.md)保留原图号。组会可直接打开[离线放映](组会放映.html)。'
        if i==13:row=row.replace('表 6-1 的广东案例','图 1-1、表 6-1')
        if i==15:row=row.replace('图 3-2、表 3-3、表 3-6','图 3-1、图 3-2、表 3-3')
        if i==16:row=row.replace('图 4-2、表 4-4、表 4-7','图 4-3、图 4-4、图 4-5')
        if i==17:row=row.replace('表 5-1、表 5-3、表 5-7、表 5-9','图 5-1 至图 5-4、表 5-9')
        if i==20:row=row.replace('图表编号沿用论文精简稿。','本稿的图表编号与课程精简稿图文版一致。')
        if i==28:row='表 6-1 列出了广东 2020、2021 年的主要指标。先看其中五项。'
        if i==58:row='**分清两套参照。** 解释过去时，可以使用九年的共同前沿。模拟预测时，参照记录必须止于目标年的上一年。两者混用就会把未来信息带进预测。'
        if i==97:row=row.replace('看图时盯住横轴的零点。左侧还在','先看图 2-1（a）横轴的零点。零点和它的左侧还在').replace('右侧开始','零点右侧开始')
        if i==187:
            row=row.replace('看图的上排，广东能源消费总量','以广东 2021 年为例，能源消费总量').replace('再看下排，若','若').replace('我们用下排重算','我们用燃烧口径重算')
        if i==273:row='从左边的 129 次得分上升出发，沿最上方的带看向右边。这里的 18 次变化都和广东一样，得分、排放总量和碳强度同时上升，涉及 13 省。再加上总量升而强度降的 57 次，共有 75 次涨分伴随排放增长。'
        if i==329:row=row.replace('图中还有一类数据是“以前预测错了多少”。','左图每行最下面的短条表示过去几轮模拟预测留下的误差。')
        if i==433:row=row.replace('图（b）中两者完全重合','图 5-3 中间一列给出的省际差异误差，H 和 G 每年都相等')
        if i==531:row=row.replace('图 4-2 找分差来源','图 4-3 找分差来源')
    return row

def edition(source,mode):
    old=md(source).splitlines()
    removed=set()
    removed_images=0
    for idx,row in enumerate(old):
        if not row.startswith('!['):continue
        if '](图/' not in row:raise ValueError('原稿出现新图，须复查')
        removed_images+=1
        if mode=='论文':
            assert old[idx+2].startswith('**图 ') and old[idx+4].startswith('注　')
            removed.update(range(idx+1,idx+6))
        else:removed.add(idx+1)
    assert removed_images=={'论文':20,'讲解':10}[mode]
    out=[]
    for pos,line in enumerate(old,1):
        if mode=='论文' and pos==502:
            out.append('以广东 2021 年为例，全社会能源消费总量为 36,821.42 万吨标准煤，属地排放为 629.737 百万吨，其中燃烧排放 578.076 百万吨，水泥过程排放 51.661 百万吨。将两项指标都限定到燃烧范围，能耗为 26,218.27 万吨标准煤。两项能耗之差还受统计范围和折标方法影响。')
        if mode=='论文' and pos==1861:
            out.append('对 270 个省年分别检验人口、资本、能耗或排放单项减少 1%，实际 GDP 增加 1%，以及能耗和排放同时减少 1% 的情形。最后一项保持原碳能比。')
        if pos in removed:continue
        out.append(adapt(line,pos,mode))
        if pos in AFTER[mode]:
            assert line and not line.startswith('!['),(mode,pos)
            out.append(block(AFTER[mode][pos],mode))
    txt=re.sub(r'\n{3,}','\n\n','\n'.join(out)).strip()+'\n'
    return txt,removed_images

def validate(source,text,mode):
    old=md(source)
    figures=re.findall(r'^\*\*图 ([0-9]+-[0-9]+)　',text,re.M)
    expect=[v['no'] for v in TOPICS.values()]
    assert figures==expect and len(re.findall(r'^!\[',text,re.M))==13
    assert re.findall(r'!\[.+?\]\((.+?)\)',text)==[fname(i,mode).as_posix() for i in TOPICS]
    refs=set(re.findall(r'图\s*([A-Z0-9]+-[0-9]+)',text))
    assert not refs-set(expect),refs-set(expect)
    normalized=re.sub(r'\]\(\.\./(附录/|核对资料/)',r'](\1',text)
    for pat in [r'^#+ .+$',r'^\$\$\n[\s\S]+?^\$\$',r'^\*\*表 .+$',r'^\[\d+\].+$']:
        orig=re.findall(pat,old,flags=re.M)
        assert re.findall(pat,normalized,flags=re.M)==orig,pat
    if mode=='论文':
        assert re.findall(r'^\|.*$',old,re.M)==re.findall(r'^\|.*$',normalized,re.M)
    assert '](图/' not in text and text.count('$$')%2==0
    assert '图（b）' not in text and '右上方的菱形' not in text
    return {'插图':len(figures),'图号':figures,'标题':len(re.findall(r'^#+ ',text,re.M)),
            '公式块':text.count('$$')//2,'表题':len(re.findall(r'^\*\*表 ',text,re.M)),
            '文献条目':len(re.findall(r'^\[\d+\]',text,re.M)),'原表格内容核对':'完全一致' if mode=='论文' else '更新导读和文末提问中的图号'}
def write_editions(base):
    check_inputs()
    results={}
    for mode,source,out in [('论文',SHORT,NEW_SHORT),('讲解',GROUP,NEW_GROUP)]:
        body,removed=edition(source,mode)
        result=validate(source,body,mode)
        writefile(base/out,body)
        results[out]={**result,'原稿图数':removed}
    return results
