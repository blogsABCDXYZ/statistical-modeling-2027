"""完全离线的单文件放映。所有讲解图使用已验收 PNG 的原字节。"""
import base64,json
from inputs import HERE,md
from evidence import CHANGES,FACT,MEAS
from topics import TOPICS
from render import fname
from editions import writefile

def tabledata(T):
    out={}
    def put(i,name,header,rows,scope):
        out[i]=dict(table=name,cols=header.split('|'),items=[list(map(str,row)) for row in rows],source=scope)
    z=T[1]['广东年度指标'].iloc[1:]
    put(1,'广东相对上年的变化','年份|实际 GDP|排放总量|碳强度|效率分差|当年名次',
        [[int(r.year),f'{r.GDP_constant同比百分数:+.2f}%',f'{r.Carbon同比百分数:+.2f}%',f'{r.碳强度_吨每万元同比百分数:+.2f}%',f'{r.分差:+.6f}',int(r.同年名次)] for _,r in z.iterrows()],
        '正式面板、年度得分与能源排放来源索引')
    z=T[2]['上海边界解']
    put(2,'上海 2022 年的两组模拟结果','参照范围|临界 GDP（亿元）|临界增幅|左侧得分|右侧得分|两侧分差',
        [[{'滚动240':'滚动 240 条','共同269':'共同 269 条'}[r.口径],f'{r.临界实际GDP:,.2f}',f'{r.临界增幅百分数:.4f}%',f'{r.左侧:.6f}',f'{r.右侧:.6f}',f'{r.两侧差:.6f}'] for _,r in z.iterrows()],
        '式（2-7）、上海边界曲线与边界解')
    z=T[3]['资本形成与折旧留存']
    m=z.pivot(index='province',columns='year',values='证据类别')
    share=z[z.year==2022].set_index('province').外推流量留存占比.sort_values(ascending=False,kind='stable')
    put(3,'各省固定资本形成额的来源与外推留存','省份|2018|2019|2020|2021|2022|期末留存占比',
        [[pr,*m.loc[pr].values,f'{v:.2%}'] for pr,v in share.items()],'资本递推底表与资本估计占比')
    z=T[4]['九种处理的绝对位差分布']
    put(4,'绝对位差的频数与幅度','处理|不变|1 位|2—4 位|至少 5 位|变动数|平均位差|最大位差',
        [[CHANGES[r.条件],*[int(r[k]) for k in ['不变','一位','二至四位','五位以上','变动数']],f'{r.平均位差:.3f}',int(r.最大位差)] for _,r in z.iterrows()],
        '预处理测度逐项与汇总')
    z=T[5]['九年均分名次']
    put(5,'30 省九年均值与名次','省份|VRS 均分|VRS 名次|CRS 均分|CRS 名次|绝对位差|规模效率',
        [[r.province,f'{r.得分:.6f}',r.得分均值排序,f'{r.CRS:.6f}',r.CRS均值排序,r.绝对位差,f'{r.规模效率:.5f}'] for _,r in z.iterrows()],
        '正式测度与九年均值排序')
    z=T[6]['移出后影响'].query('得分变动>0')
    put(6,'移出单省后其余 261 个省年的变化','移出省份|增分次数|平均增加|最大增加|最大增加所在省年',
        [[r.移出省份,r.得分变动,f'{r.平均变化:.8f}',f'{r.最大变化:.6f}',r.最大增量省份+' '+str(int(r.最大增量年份))] for _,r in z.iterrows()],
        '逐省移出全解与逐省移出汇总，均值包括未变化项')
    z=T[7]['广东五项分解'].iloc[0]
    m=T[7]['各项绝对贡献居首次数'].set_index('最大绝对项').次数
    put(7,'广东五项贡献与替换顺序','基础量|最小贡献|平均贡献|最大贡献|全样本绝对贡献居首',
        [[k,f'{z["最小"+k]:+.6f}',f'{z[k]:+.6f}',f'{z["最大"+k]:+.6f}',str(m[k])+' 次'] for k in ['实际GDP','能耗','资本','碳能比','人口']],
        '相邻年度变化精确分解')
    z=T[8]['相邻年度联合判别']
    y=z[z.得分上升&z.排放上升&z.强度上升].sort_values(['year','province'])
    assert len(y)==18
    put(8,'得分、总量与强度同升的全部 18 对','省份|相邻年份|得分增加|排放增加（百万吨）|强度增加（吨／万元）',
        [[r.province,f'{r.year-1}—{r.year}',f'{r.效率差:.6f}',f'{r.排放差:.3f}',f'{r.强度差:.6f}'] for _,r in y.iterrows()],
        '正式测度与全部相邻年度，增加量按原始精度计算')
    z=T[9]['逐年反转集合'].query("规模=='VRS'").sort_values(['范围','年份'])
    put(9,'每年各 435 对同年省际比较','口径与年份|等比|抵消|共有|新增|清单|互换次序',
        [[r.范围+' '+str(r.年份),r.一般转等比,r.实际抵消,r.等比也会反转,r.实际新增,r.一般转实际,r.等比转实际] for _,r in z.iterrows()],
        '两套共同 VRS 前沿得分，按同年无序省对重算')
    z=T[10]['历史信息窗口']
    put(10,'按轮次检查可用年份和记录数','目标年|省级截至|参照记录|训练记录|内层误差|目标与此后实绩扰动后的预测变化数',
        [[r.预测年,r.省级截至,r.历史参照,r.增长训练,r.内层误差,r.预测变化] for _,r in z.iterrows()],
        '滚动信息隔离检验、滚动预测逐省年与基础量预测逐省年')
    z=T[11]['五项误差和得分误差']
    put(11,'五个基础量的预测与效率还原','方法|人口|资本|实际 GDP|能耗|碳能比|得分 MAE',
        [[r.方法,*[f'{r[k]:.4f}' for k in FACT],f'{r.得分MAE:.6f}'] for _,r in z.iterrows()],
        '五年滚动预测逐省年复算，五项基础量均为平均绝对对数误差乘 100')
    z=T[12]['实际GDP年度误差'].set_index(['方法','year'])
    m=T[12]['得分年度误差'].set_index('方法')
    put(12,'实际 GDP 误差与效率得分误差','年度|GDP 总误差 H|GDP 总误差 G|省际误差 H 和 G|得分 R|得分 N|得分 Q',
        [[y,*[f'{z.loc[(k,y),"总误差"]:.4f}' for k in ['H','G']],f'{z.loc[("G",y),"省际差异误差"]:.4f}',*[f'{m.loc[k,y]*1000:.3f}' for k in ['R','N','Q']]] for y in range(2018,2023)],
        'GDP 为平均绝对对数误差乘 100，得分为 MAE 乘 1,000。Q 为联动法。全国预期取自上年 10 月 IMF 预测')
    z=T[13]['预测误差与效率下降'].set_index('方法')
    put(13,'已展示方法的得分、名次和判降表现','方法|得分 MAE|名次 MAE|报降|命中|漏报|误报|正确排除',
        [[k,f'{r.得分MAE:.6f}',f'{r.名次MAE:.3f}',int(r.降命中+r.误报),int(r.降命中),int(r.漏报),int(r.误报),int(r.正确非降)] for k,r in z.loc[['D','M','R','G','N','Q']].iterrows()],
        '滚动预测逐省年，核算分下降 54 次、上升 96 次')
    for i,t in out.items():
        assert all(len(z)==len(t['cols']) for z in t['items'])
        assert all(str(k).lower() not in ('nan','none') for z in t['items'] for k in z)
    return out

def make_deck(base,tables):
    details=tabledata(tables)
    cards=[]
    for i,topic in TOPICS.items():
        name=fname(i,'讲解')
        packed=base64.b64encode((base/name).read_bytes()).decode('ascii')
        cards.append(dict(**topic,**details[i],img='data:image/png;base64,'+packed,download=name.name))
    text=json.dumps(cards,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('</','<\\/')
    template=md(HERE/'放映模板.html.in')
    assert template.count('__DECK__')==1
    writefile(base/'组会放映.html',template.replace('__DECK__',text))
