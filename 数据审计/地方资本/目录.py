from 抓取 import *
import time,pandas as pd
ps=list(pd.read_csv(p.parent/'北京核查/VRS十年排名.csv').province)[1:]
assert len(ps)==29
rows=[]
for y in [2025,2024,2022,2020,2019,2023,2021]:
 f=f'全国{y}.htm'
 u=dict(links('全国2025.htm','^20[12][0-9]$'))[str(y)]
 if get(f,u).startswith('ERROR'):continue
 for v in ps:
    found=[x for x in links(f,'统计年鉴') if re.sub('年|省|市|统计|鉴|自治区|[0-9]| ','',x[0])==v]
    if not found:continue
    url=found[0][1];k=f'{v}{y}目录.htm'
    if not (src/k).exists():time.sleep(.6)
    code=get(k,url)
    if code.startswith('ERROR'):
        print(k,code[:64]);continue
    pairs=links(k,'支出法|资本形成|生产总值.{0,4}支出|存货增|资金流量|最终消费支出')
    valid=links(k,'生产总值|生产总值指数|地区总产出')
    name=soup(k).title.text
    rows.append([v,y,url,name,len(valid),' / '.join(x[0] for x in pairs),' / '.join(x[1] for x in pairs)])
    if pairs:print(k,rows[-1][-2][:110],flush=True)
 pd.DataFrame(rows,columns='province 年版 目录 题名 含生产总值表数 相关索引 表链接'.split()).to_csv(p/'分省目录.csv',index=False,encoding='utf-8-sig')
 print(y,'累计',len(rows),flush=True)

