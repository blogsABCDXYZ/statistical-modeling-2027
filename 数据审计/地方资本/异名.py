from 抓取 import *
import pandas as pd,time
data=[]
for v,title,end in [('甘肃','甘肃发展年鉴',2023),('河北','河北经济年鉴',2021)]:
 for y in range(2018,end+1):
    url=links('全国'+str(y)+'.htm',title)[0][1]
    k=f'{v}{y}目录.htm'
    if not (src/k).exists():time.sleep(.6)
    if get(k,url).startswith('ERROR'):continue
    pairs=links(k,'支出法|资本形成|生产总值.{0,5}支出|存货增|资金流量|最终消费支出')
    data.append([v,y,url,' / '.join(x[0] for x in pairs),' / '.join(x[1] for x in pairs)])
    print(v,y,data[-1][3][:90])
pd.DataFrame(data,columns='province 年版 目录 相关索引 表链接'.split()).to_csv('异名目录.csv',index=False,encoding='utf-8-sig')
