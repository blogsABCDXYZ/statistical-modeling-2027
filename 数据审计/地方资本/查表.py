from 抓取 import *
import pandas as pd,time
df=pd.read_csv(p/'分省目录.csv')
rows=[]
for v,g in df.dropna(subset=['相关索引']).groupby('province'):
 for y in sorted(g.年版,reverse=True)[:1]:
    for i,(title,url) in enumerate(links(f'{v}{y}目录.htm','支出法|资本形成|资金流量')[:5]):
        k=f'{v}{y}表{i}.htm'
        if not (src/k).exists():time.sleep(.5)
        s=get(k,url)
        if s.startswith('ERROR'):print(k,s[:40]);continue
        a=soup(k).get_text(strip=True).split('核心指标速览')[-1].split('下载条目')[0][:500]
        rows.append([v,y,title,url,a])
        print(k,a[:90],flush=True)
pd.DataFrame(rows,columns='province 年版 名称 网址 标头摘录'.split()).to_csv('标头.csv',index=False,encoding='utf-8-sig')
