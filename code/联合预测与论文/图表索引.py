"""为定稿的每一张表和图生成可点击的来源索引，检查所有本地链接。"""
from 公共 import *
from 编附录 import STEM
from 编课程稿 import SHORT
import re,os
def relative(f):
    assert f.is_file(),str(f)
    return Path(os.path.relpath(f,TAB)).as_posix()
def link(f,text=None):
    return '['+(text or f.stem)+']('+relative(f)+')'
def main():
    tbl=read('正文表格逐项核对',AUD)
    full=(PAPER/(STEM+'.md')).read_text('utf-8-sig')
    brief=(PAPER/SHORT).read_text('utf-8-sig')
    catalog={'H':HI,'J':AN,'A':AUD,'P':PO,'R':BASE,'O':OUT,'Q':REPO/'核验','T':ROOT/'论文正文/第三章/复核资料','I':IMF}
    sources={}
    def seq(kind,chap,items):
        for k,rule in enumerate(items,1):sources[f'{kind} {chap}-{k}']=rule
    seq('表','3',[
        'R修订面板_2013至2023_含用途 H省年历史评分 J效率逐项',
        'H省年历史评分 R修订面板_2013至2023_含用途',
        'Q清单年度核验汇总 Q17类燃料逐项核验',
        'R主分析底表_含2013起点',
        'R预处理历史汇总 R非能源扣减_汇总',
        'R预处理历史汇总 R修订前后逐年效率排名',
        'A同窗预处理对照 R预处理预测汇总'])
    seq('图','3',['T资本证据年度计数 T资本形成来源与留存占比','Q17类燃料逐项核验 Q清单省年核对',
        'Q分品种年度清单核对 Q清单年度核验汇总','R30省九年均分与名次 R修订前后逐年效率排名','R预处理预测汇总'])
    seq('表','4',['H九年均值与排序','H逐省移出汇总 H逐省移出全解','H变化贡献汇总 H变化精确分解',
        'H升降交叉表 H全部相邻年度','H九种参照与评分 H增列同期比较','H边界同向压力','H九种参照与评分'])
    seq('图','4',['H省年历史评分 H年度分布','H变化精确分解','H全部相邻年度','H上海边界曲线 H上海边界解'])
    seq('表','5',['J基础量逐项 J封存五项','O基础量误差 O逐项选法与权重','O四类表现汇总 O效率名次方向逐项',
        'O替回真实量_误差与下降识别','J分项总表 J分项逐年','J效率总表 J效率逐年',
        'O四类表现汇总 J效率总表 J效率逐项','J效率总表 J重训与换资本 A重训与换资本逐省年'])
    seq('图','5',['J训练时间核对 P训练时间核对 A省级实绩和后续宏观预测扰动','J分项逐年','J效率逐年','J效率总表 J效率逐项'])
    seq('表','6',['H省年历史评分 H全部相邻年度'])
    seq('表','A',['T燃料参数','I历年十月对中国次年实际GDP预测'])
    seq('表','B',['H九年均值与排序 H省年历史评分'])
    seq('表','C',['H增列同期比较 H三项同升清单','H增列同期比较'])
    seq('表','D',['J效率逐年 J效率总表 P效率总表','J逐对检验 J补充配对'])
    seq('表','E',['A数据公式核查 A原始工作簿复读 T实物量异常21项 T公众号零与空白定位 T资本证据年度计数 Q清单年度核验汇总',
        'J历史情景与百分之一扰动对照 J预测端边界标记 J情景覆盖'])
    caps=dict(re.findall(r'^\*\*([图表] [3-6A-E]-\d+)　(.+?)\*\*$',full,re.M))
    assert set(caps)==set(sources) and len(caps)==45
    lines=['# 图表与数值出处','',f'按{link(PAPER/(STEM+".md"),"详稿")}的出现顺序列出 13 幅图和 32 张表。带“仅详稿”的表未收入{link(PAPER/SHORT,"精简稿")}。图可打开原始 PDF，表可打开相应数据。','',
           f'正文 23 张表共核对 {len(tbl)} 个显示值，见{link(AUD/"正文表格逐项核对.csv","显示精度核验表")}。另有 9 张附表。表 5-2、5-3 的底表中 H 指逐项择优，表 5-5 与附录 D 的 H 指历史共同增速加地方偏离。','',
           '同名结果分属不同目录。主期为 2018—2022 年，压力期为 2023 年。下表将压力期文件单独标出。','']
    data=[];section=''
    for item,caption in caps.items():
        chart=item[0]=='图'
        num=item[2:]
        chap=num[0]
        sec='第 '+chap+' 章' if chap.isnumeric()else '附录'
        if section!=sec:
            lines+=['## '+sec,'','| 编号 | 名称 | 数据与核对记录 |','|:---|:---|:---|']
            section=sec
        shared=('**'+item+'　') in brief
        paths=[];urls=[]
        for x in sources[item].split():
            f=catalog[x[0]]/(x[1:]+'.csv')
            paths.append(relative(f))
            urls.append(link(f,('压力期' if x[0]=='P'else '')+f.stem))
        ident=link(ART/(num+'.pdf'),item) if chart else item
        if not shared:ident+='（仅详稿）'
        lines.append('| '+ident+' | '+caption+' | '+'、'.join(urls)+' |')
        data.append([item,caption,'两版' if shared else '仅详稿',relative(ART/(num+'.pdf')) if chart else '',*paths])
        if item in ['图 3-5','表 4-7','表 5-8','表 6-1']:lines.append('')
    length=max(map(len,data))
    labels=['编号','名称','所在版本','矢量图']+[f'数据源{k+1}' for k in range(length-4)]
    dump(pd.DataFrame(data,columns=labels),'图表核对索引',TAB)
    (TAB/'图表核对索引.md').write_text('\n'.join(lines)+'\n','utf-8')
    print('已定位',len(data),'个图表及对应文件。')
if __name__=='__main__':main()
