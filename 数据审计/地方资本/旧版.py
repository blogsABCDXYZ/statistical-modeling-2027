from 抓取 import *
import pandas as pd,time
base=pd.read_csv('分省目录.csv')
rows=[]
for y in [2018,2017]:
 f=f'全国{y}.htm'
 u=dict(links('全国2025.htm','^20[12][0-9]$'))[str(y)]
 if get(f,u).startswith('ERROR'):continue
 for v in base.province.unique():
    if y==2017 and v in [x[0] for x in rows if x[-1]]:continue
    found=[x for x in links(f,'统计年鉴') if re.sub('年|省|市|统计|鉴|自治区|[0-9]| ','',x[0])==v]
    if not found:continue
    url=found[0][1];k=f'{v}{y}目录.htm'
    if not (src/k).exists():time.sleep(.5)
    code=get(k,url)
    if code.startswith('ERROR'):continue
    pairs=links(k,'支出法|资本形成|生产总值.{0,5}支出|存货增|资金流量|最终消费支出')
    rows.append([v,y,url,' / '.join(x[0] for x in pairs),' / '.join(x[1] for x in pairs)])
    print(v,y,len(pairs),flush=True)
pd.DataFrame(rows,columns='province 年版 目录 相关索引 表链接'.split()).to_csv('旧版目录.csv',index=False,encoding='utf-8-sig')
