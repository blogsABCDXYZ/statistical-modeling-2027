"""根据数值输出生成附录，补做情景边界标记与原始判别表的交叉。"""
from 公共 import *
import re
TIT='省级碳排放效率的测度、分解与预测'
SUB='基于超效率 SBM 和稳健岭回归'
STEM='省级碳排放效率_第三至六章'
def mdtable(head,rows,start=1):
    def line(q):return '| '+' | '.join(str(e) for e in q)+' |'
    return '\n'.join([line(head),'|'+'|'.join([':---']*start+['---:']*(len(head)-start))+'|']+[line(row)for row in rows])
def fx(x,k=6):
    return f'{x:.{k}f}'.replace('-','−')
def supplement():
    ev=read('效率逐项')
    u=read('情景全记录')
    u=u[u.方法=='U'].groupby(KEY).情景得分.agg(['min','max']).reset_index()
    u['情景异侧']=(u['min']<1-1e-7)&(u['max']>1+1e-7)
    v=read('预测端边界标记').query("方法=='R' and 比例==0.01")[KEY+['预测附近跨界']]
    z=ev[ev.方法=='R'][KEY+['预测得分','核算得分','跨界误判','绝对误差']].merge(u,on=KEY,validate='1:1').merge(v,on=KEY,validate='1:1')
    assert len(z)==150 and z['情景异侧'].sum()==17 and (z.跨界误判&z.情景异侧).sum()==2
    assert z.预测附近跨界.sum()==9 and not (z.预测附近跨界&z.跨界误判).any()
    dump(z,'历史情景与百分之一扰动对照',AN)
    out=[]
    for k,d in ev.groupby('方法'):
        y=d.merge(z[KEY+['跨界误判']].rename(columns={'跨界误判':'按R剔除'}),on=KEY,validate='1:1')
        out.append([k,len(y),y.绝对误差.mean(),y[~y.按R剔除].绝对误差.mean(),y[y.按R剔除].绝对误差.sum()/y.绝对误差.sum()])
    dump(pd.DataFrame(out,columns=['方法','全样本','全样本MAE','统一剔除R的两次跨界后MAE','两次绝对误差份额']),'两次跨界贡献',AN)
def appendix():
    supplement()
    ref=[]
    def add(s):ref.append(s.strip())
    add('# 附录 A　基础参数与外部预测版本')
    add('**表 A-1　燃烧能耗折算使用的 17 类燃料及单位热值**')
    fuel=read('燃料参数',ROOT/'论文正文/第三章/复核资料')
    add(mdtable(['次序','品种','能源表列','实物单位','每原单位热量（PJ）'],[[i+1,r.品种,chr(66+i),r.原单位,fx(r.每原单位PJ,2)]for i,r in fuel.iterrows()],2))
    add('注　次序和单位按 CEADs 能源表，固定热值依据文献[18]。前八项构成煤类热量。表内热值只用于式（3-9），排放直接取清单。')
    add('**表 A-2　上年 10 月发布的中国下一年实际 GDP 增速预测**')
    ef=read('历年十月对中国次年实际GDP预测',IMF)
    add(mdtable(['发布期','目标年','预测（%）','PDF 页序','原表'],[[f'{r.发布年} 年 10 月',r.目标年,fx(r.增速百分数,1),r.PDF页序,f'[表 1.1 中国行]({r.报告链接})']for _,r in ef.iterrows()]))
    add('注　2015—2017 年用于扩展模型的训练，2018—2022 年用于滚动检验，2023 年单列。页序按所链接的第一章或报告文件计，可能与印刷页码不同。')
    add('# 附录 B　30 省九年平均效率及年度名次')
    add('**表 B-1　2014—2022 年共同前沿下的得分与名次**')
    h=read('九年均值与排序',HI).sort_values('得分均值排序')
    add(mdtable(['省份','VRS 均分','排序','CRS 均分','排序','规模效率','首年名次','末年名次'],[
        [r.province,fx(r.得分,5),int(r.得分均值排序),fx(r.CRS,5),int(r.CRS均值排序),fx(r.规模效率,5),int(r['2014年名次']),int(r['2022年名次'])]for _,r in h.iterrows()]))
    add('注　前两组按各省九年未舍入平均得分分别排序。规模效率为每个省年普通 CRS 与普通 VRS 效率之比的九年均值。首末两列为 2014、2022 年各自的 VRS 年度名次。')
    add('# 附录 C　效率、总量与强度同升的逐例比较')
    add('**表 C-1　共同 VRS 前沿下的 17 对同升记录及替代评分**')
    a=read('增列同期比较',HI).sort_values(['year','province'])
    def tf(b):return '是' if b else '否'
    add(mdtable(['省份','末年','得分差','排放增幅','强度增幅','同期分差','五法','六法'],[
        [r.province,int(r.year),fx(r.得分分差),fx(r.Carbon增幅,2)+'%',fx(r.碳强度增幅,2)+'%',fx(r.同期分差,5),tf(r.五法均升),tf(r.六法均升)]for _,r in a.iterrows()]))
    add('注　每行表示所列年份与上年之差。五法为表 4-5 的前五种设定，六法再加入同期 VRS。“是”表示该组设定的得分全部上升。六法列不计变化幅度。')
    add('**表 C-2　逐步提高同升判定条件后的记录数**')
    k=a.五法均升;b=a.六法均升;m=(a.Carbon增幅>1)&(a.碳强度增幅>1);s=a.得分分差>.01
    add(mdtable(['条件','仅共同 VRS','五法均升','六法均升'],[[lab,int(w.sum()),int((k&w).sum()),int((b&w).sum())] for lab,w in [('三项严格上升',s|~s),('两项碳增幅均超过 1%',m),('再要求主得分升幅超过 0.01',m&s)]]))
    add('注　从上至下逐行追加条件。0.01 为得分的绝对变化量。')
    add('# 附录 D　年度预测误差与配对检查')
    g=read('效率逐年').pivot(index='年份',columns='方法',values='得分MAE');ks=['D','M','R','N','G','Q']
    add('**表 D-1　各年得分 MAE 与两个评价时段**')
    vals=[[int(t),*[fx(r[k])for k in ks]]for t,r in g.iterrows()]
    for lab,where in [('主期合计',AN),('2023',PO)]:
        a=read('效率总表',where).set_index('方法')
        vals.append([lab,*[fx(a.at[k,'得分MAE'])for k in ks]])
    add(mdtable(['年份',*ks],vals))
    add('注　主期合计只含 2018—2022 年。D 为直接法，M 为中位数法，R 为逐项使用稳健岭回归的分步法。全国预期法 N 只替换实际 GDP 增速，G 再加入地方偏离，联动法 Q 进一步调整其余四项。')
    add('**表 D-2　相同省年得分绝对误差的配对比较**')
    p=pd.concat([read('逐对检验'),read('补充配对')])
    pairs=[('R','D'),('R','M'),('H','R'),('G','H'),('N','R'),('Q','R'),('Q','G'),('Q','N')]
    rr=[]
    for l,r in pairs:
        v=p[(p.方案==l)&(p.对照==r)&(p.指标=='得分MAE')].iloc[0]
        rr.append([l+' 对 '+r,fx(v.改善),int(v.胜年),int(v.胜省),fx(v.留一年最小改善),fx(v.留一省最小改善),fx(v.按年翻号双侧比例,4)])
    add(mdtable(['方案与对照','平均改善','胜年','胜省','删年最小值','删省最小值','翻号比例'],rr))
    add('注　改善量为后者 MAE 减前者 MAE。逐次删除一整年或一整省的评价记录，计算余下记录的平均改善，最小值为负表示次序可能反转。删除评价记录不涉及重新拟合，与表 5-8 逐省重训的设计不同。重抽种子为 20261218。')

    add('# 附录 E　重点记录的来源及复核边界')
    add('## E.1　数据来源与口径核验')
    add('**表 E-1　数据完整性、估计成分和核验依据**')
    add(mdtable(['项目','范围或样本量','复核所得及仍需保留的限制'],[
        ['实际 GDP','30 省各 11 年','现价基准和可比价指数同批提取。地方年鉴交叉核至 15 省，余下省份未作同等范围的地方表验证。'],
        ['投资缺口','2018—2022 年 150 项','23 项核至年鉴原表，22 项来自索引，1 项按日均量换算，104 项以两种增速外推。'],
        ['投资价格','2020 年起','以全国 PPI 和分省 CPI 组合代理。2001—2019 年用历史指数，尾段不确定性仍会进入资本量。'],
        ['燃烧清单','11 年共 22 份工作簿','排放燃料合计、部门加总、范围一减过程项相互核对。表内恒等不能验证源头排放因子。'],
        ['异常实物量','14 个省年 21 项','13 项非能源超终端，4 项发电供热合计为负，3 项含负分量，1 项农村量为负。保留原格和处理顺序。'],
        ['公众号零值','5,400 个终端用量','544 个零中 446 个与清单一致，98 个冲突。另有 1 个空白。二次整理值不作为正式能耗。'],
        ['跨表配对','2013—2022 年 5,100 项','按部门匹配后仅广东 2022 年洗精煤仍量正碳零。该燃料的原始排放零值未作推算覆盖。'],
        ['跨批次配对','2023 年 510 项','18 项零正差异，改变其他石油制品扣减后仍有 4 项。保留两种核算结果并单列。']
    ],3))
    add('## E.2　基于历史残差的预测区间与跨界标记')
    coverage=read('情景覆盖').query('年份==0').set_index('方法')
    joint=coverage.loc['U']
    perm=coverage.loc['I']
    add('将分步法 R 的内层滚动预测残差逐列减去中位数，保留同一省年五项残差的对应关系。将每行残差加到目标省年的五项预测对数增量上，按式（5-6）还原投入产出并计算情景得分。')
    add(f'以情景得分的第 10 和第 90 百分位数为端点，名义覆盖率为 80% 的预测区间仅覆盖 {int(joint.记录)} 个核算分中的 {int(joint.覆盖数)} 个（{joint.覆盖率:.2%}）。将各列残差分别随机打乱后，覆盖率为 {perm.覆盖率:.2%}，仍低于 80%。')
    add('表 E-2 另用全部情景得分的最小值和最大值检查是否跨越评分边界 1。该标记只用于提示复核，不采用上述区间的两个端点。')
    add('**表 E-2　以分步基准 R 的封存预测考察边界标记**')
    v=read('历史情景与百分之一扰动对照')
    rr=[]
    for k,name in [('预测附近跨界','五项同向扰动 1%'),('情景异侧','全部历史情景分居两侧')]:
        flag=v[k];real=v.跨界误判
        rr.append([name,int(flag.sum()),int((flag&real).sum()),int((flag&~real).sum()),int((~flag&real).sum())])
    add(mdtable(['标记依据','总标记数','标记且跨界','标记未跨界','遗漏跨界'],rr))
    add('注　分母为 150 个省年。预测与核算分在界限 1 的两侧视为跨界，判别容差为 10⁻⁹。情景异侧要求最小情景分低于 1−10⁻⁷ 且最大情景分高于 1+10⁻⁷。两项标记为探索性诊断，均未用于修正预测。')
    (PAPER/'附录.md').write_text('\n\n'.join(ref)+'\n','utf-8')
def merge():
    fs=sorted(PAPER.glob('第?章_*.md'))+[PAPER/'参考文献.md',PAPER/'附录.md']
    assert len(fs)==6
    allmd='\n\n'.join(p.read_text('utf-8-sig').strip()for p in fs)+'\n'
    (PAPER/(STEM+'.md')).write_text(allmd,encoding='utf-8')
    print('合并正文',len(allmd),'字符',allmd.count('**表'),'表',allmd.count('!['),'图')
if __name__=='__main__':appendix();merge()

