"""从两份合订稿反读新增表格，对照计算表核验每个展示数字和行列顺序。"""
from 基础 import *
import re
def table(text,label):
    m=re.search(r'^\*\*表 '+re.escape(label)+r'　[^\n]+\*\*\n\n((?:\|.*\|\n)+)',text,re.M)
    assert m,label
    a=m[1].strip().split('\n')
    return [[x.strip() for x in l[1:-1].split('|')] for l in a[2:]]
def checknum(row,vals,label):
    assert len(row)==len(vals),(label,row,vals)
    for raw,y in zip(row,vals):
        num=raw.replace('−','-').replace(',','').removesuffix('%')
        n=len(num.split('.')[1]) if '.' in num else 0
        assert abs(float(num)-y)<=.50001*10**-n,(label,row,raw,y)
def checkbook(text):
    def check(label,rows):
        actual=table(text,label)
        assert len(rows)==len(actual),(label,len(rows),len(actual))
        for (offset,v),row in zip(rows,actual,strict=True):checknum(row[offset:],v,label)
    qq=tbl('评分与排序增量').set_index(['规模','起点','终点'])
    rows=[]
    for sc in SCALES:
        for s,f in [('B','F'),('B','E'),('E','F')]:
            a=qq.loc[(sc,s,f)]
            rows.append((2,[a.均绝对差,a.名次改变,a.平均位差,a.顺序相反,a.年均秩相关]))
    check('4-7',rows)
    q=tbl('内部和外部效度').set_index(['规模','参照'])
    def ext(names,offset,forms):
        return [(offset,[q.loc[(sc,n),f+'相关'] for sc in SCALES for f in forms]) for n in names]
    check('4-8',ext(['每吨CO2实际GDP','反向碳能比','网格五类中心碳生产率','发电低强度','低电力因子','消纳比重'],2,FORMS))
    check('F-3',ext(['网格五类中心碳生产率','网格五类交叠碳生产率','网格含转化中心碳生产率','网格含转化交叠碳生产率'],1,FORMS))
    names=['宁等名次正向','Fu等名次正向','绿色发展正向','资源利用正向']
    check('F-4',[(2,[q.loc[('VRS',n),'省年'],*r])for n,(_,r)in zip(names,ext(names,3,['B','F']))])
    p=tbl('不同评分预测复查')
    p=p[p.年份=='全期'].set_index(['规模','评分','方法'])
    rows=[]
    for sc in SCALES:
        for f in FORMS:
            d=p.loc[(sc,f,'D'),'得分MAE']
            r=p.loc[(sc,f,'R'),'得分MAE']
            rows.append((2,[d,r,100*(1-r/d),p.loc[(sc,f,'R'),'名次MAE']]))
    check('5-9',rows)
    d=read('省年历史评分',HI)
    g=d[(d.province=='广东')&d.year.isin([2020,2021])].sort_values('year')
    rows=[]
    for k in ['Carbon','GDP_constant','碳强度','energy_total','碳能比','得分','同期','得分名次']:
        a,b=g[k].to_numpy()*(100 if k=='碳能比' else 1)
        rows.append((1,[a,b,b-a if k in ['得分','同期','得分名次'] else 100*(b/a-1)]))
    check('6-1',rows)
    d=tbl('投入边界与参照敏感性').set_index(['规模','比较条件'])
    rows=[]
    for k in ['年均人口','年均资本','两项年均','扣住户','三年就业','三年扣住户','三年就业扣住户']:
        rows.append((1,[d.loc[('VRS',k),'省年']]+[d.loc[(s,k),x]for s in SCALES for x in ['名次改变','平均位差','最大位差']]))
    check('F-1',rows)
    d=tbl('方向和弱可处置对照').set_index(['规模','方向','处置','起点'])
    rows=[]
    for sc in SCALES:
        for m in ['排放上限','弱等式']:
            for k in ['同缩','投入固定']:
                x=d.loc[(sc,k,m,'E')]
                rows.append((3,[d.loc[(sc,k,m,'B'),'改变数'],x.改变数,x.顺序相反,x.至少一端并列]))
    check('F-2',rows)
    g=tbl('三种前沿两类指标升降').groupby(['规模','口径'])[['F同升','最低排放比同升','两项均同升']].sum()
    check('F-5',[(2,g.loc[(sc,c)].to_list())for sc in SCALES for c in ['全期原始','序贯','同期']])
    d=tbl('同一反转的口径稳定性').set_index(['规模','条件'])
    check('F-6',[(1,[d.loc[(s,k),x]for s in SCALES for x in ['本次反转','原方向保留']])for k in
                ['基准','非能源用途超额时全省扣减','年均人口','年均资本','扣住户','同期','序贯']])
if __name__=='__main__':
    for file in (DOCUMENTED/'论文修订稿').glob('*_第三至六章.md'):
        checkbook(file.read_text(encoding='utf-8'))
        print('新增表格与计算一致',file.name)
