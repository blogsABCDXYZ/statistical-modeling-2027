from pathlib import Path
import hashlib, pandas as pd,numpy as np,openpyxl as xl,bs4
from urllib.parse import urljoin
b=Path(__file__).resolve().parent
r=b.parents[1];p=r/'同口径2013_2023';book=b/'年鉴'
def save(d,n):d.to_csv(b/(n+'.csv'),encoding='utf-8-sig',index=False,float_format='%.14g')
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
links=[]
for f in book.glob('*.htm'):
 y=int(f.stem)
 u=f'https://nj.tjj.beijing.gov.cn/nj/main/{y}-tjnj/zk/'+('e/' if y<=2022 else '')+'left.htm'
 for a in bs4.BeautifulSoup(f.read_bytes(),'html.parser').select('a[href]'):
    link=urljoin(u,a['href']);file=book/(str(y)+'_'+link.split('/')[-1])
    if file.exists():links.append([file.name,a.text.strip(),link,sha(file)])
links=pd.DataFrame(links,columns=['本地文件','表题','来源','指纹']).drop_duplicates().sort_values('本地文件')
save(links,'年鉴来源')
# 北京统计年鉴2026表2-10，分列独立录入，按同表恒等式与2025年版复查。
cf=pd.DataFrame({'year':range(2000,2024),'年鉴固定资本亿元':[1534.8,1755.8,2153.9,2684.6,3148.8,3570.9,3970.9,4538.1,4578.3,5045.9,6068.6,6771.2,7956.5,8753.7,9082.6,9467.3,10330.2,11079.8,11959.3,13231.9,14138.7,16153.1,17270.2,18425.5],
'资本形成总额亿元':[1862.1,2128.6,2585.3,3045.4,3547.9,4040.4,4465.9,5118.5,5473.3,5836.4,6999.7,7744.1,8601.7,9332.5,9766.8,10164.9,11090.7,12120.6,13034,14027.2,14846.8,17009.1,18033.3,18691],
'存货增加亿元':[327.4,372.8,431.4,360.7,399.1,469.5,494.9,580.4,895,790.5,931.1,972.9,645.3,578.8,684.2,697.6,760.5,1040.8,1074.7,795.3,708,855.9,763.1,265.5]})
cf['舍入差']=cf.资本形成总额亿元-cf.存货增加亿元-cf.年鉴固定资本亿元
assert cf.舍入差.abs().max()<.101
eps=pd.read_csv(b.parent/'资本补证/分层候选_不入面板.csv').query("province=='北京'")
assert np.allclose(eps.同版地方参照,cf.年鉴固定资本亿元.tail(7))
io=pd.read_csv(b.parent/'源表追核/北京官方投入产出核对.csv')
for row in io.itertuples():
 f=b.parent/f'源表追核/投入产出/北京{row.year}.xlsx'
 assert sha(f)==row.SHA256
 wb=xl.load_workbook(f,read_only=True,data_only=True);v=list(wb.active.values);wb.close()
 i=next(i for i,z in enumerate(v) if z[51]=='FU201')+1
 assert abs(sum(z[51] for z in v[i:i+42])/1e4-row.官方投入产出固定资本亿元)<1e-6
cf=cf.merge(io[['year','官方投入产出固定资本亿元']],how='left').merge(eps[['year','同版地方参照']],how='left')
save(cf,'北京投资原值')
print('hash',sha(b/'北京投资原值.csv'))
# 各期当地实物平衡表的终端及热电，天然气为亿立方米，其余燃料万吨。未单列LNG的年份为缺失。
v=pd.DataFrame({'year':range(2013,2024),'原煤':[853.16,772.67,645.72,510.95,314.12,75.20,60.61,47.17,36.43,27.87,18.98],
'汽油':[423.61,440.62,462.75,470.37,489.85,493.60,500.90,423.06,480.02,374.82,410.36],
'煤油':[477.06,507.58,544.38,594.27,644,691.03,697.80,457.88,496.28,330.32,639.05],
'柴油':[193.19,195.72,180.87,171.96,174.71,178.28,161.41,112.14,130.31,125.39,121.88],
'天然气':[50.82,52.42,55.42,55.32,57.67,64.72,64.10,61.83,63.04,63.98,64.55],
'天然气发电':[29.46,37.89,60.52,64.39,np.nan,67.11,69.36,66.89,69.01,68.75,70],
'天然气供热':[14.71,18.60,25.73,32.20,39.42,46.35,47.51,51.74,53.02,59.49,59.19],
'LNG终端':[np.nan,np.nan,10.91,14.43,16.14,20.56,21.09,18.33,19.78,16.77,17.74],
'LNG热电':[np.nan,np.nan,0,.17,.68,1.40,.90,.67,.64,.37,.40],
'电力终端亿千瓦时':[848.84,873.46,889.96,956.61,999.43,1072.97,1100.12,1095.82,1188.11,1234.14,1319.88],
'年鉴总能耗万吨标煤':[6723.90,6831.23,6802.79,6916.72,7088.33,7269.76,7360.32,6762.10,7103.62,6896.89,7571.35],
'电力净调入占总能耗百分数':[24.99,24.03,21.71,23.37,26.15,25.68,25.79,26.96,28.70,31.73,31.29],
'第三产业百分数':[80.1,80.5,82.5,83.1,83.5,84.1,84.3,84.4,82.3,84.4,85.2]})
v['净调入折标估算']=v.年鉴总能耗万吨标煤*v.电力净调入占总能耗百分数/100
v['实物表文件']=[links[links.表题.str.contains('能源平衡表.*实物.*'+str(y))].本地文件.iloc[-1] for y in v.year]
mf=pd.read_csv(r/'重建2013_2023/核查/清单来源.csv')
fac=pd.read_csv(p/'来源/燃料参数.csv')
allfuel=[];power=[]
for y in v.year:
 def read(ty):
    row=mf[(mf.年份==y)&(mf.类别==ty)].iloc[0];f=r/row.相对路径
    assert sha(f)==row.SHA256
    w=xl.load_workbook(f,read_only=True,data_only=True)
    sht=next(x for x in w.sheetnames if x.lower().startswith('beij'))
    data=list(w[sht].values);w.close();return data
 e=read('能源');c=read('排放')
 assert abs(sum(c[3][1:18])+c[3][21]-c[3][22])<1e-7
 power.append([y,e[2][19],e[53][19],e[54][19],e[62][19],sum(a[19] for a in e[4:44])])
 for j,a in enumerate(fac.itertuples(),1):
    assert e[0][j].strip()==a.ceads_field
    end=sum(row[j] for row in e[3:50]);raw=sum(row[j] for row in c[4:51])
    assert abs(end-e[2][j])<1e-7 and abs(raw-c[3][j])<1e-7
    quantity=end+e[53][j]+e[54][j]-e[66][j]
    assert quantity>=-1e-8 and end>=e[66][j]-1e-8
    pj=quantity*a.每原单位PJ
    allfuel.append([y,a.品种,end,e[53][j],e[54][j],e[66][j],quantity,pj/.292712,pj*a.吨碳每TJ*44/12000,raw])
f=pd.DataFrame(allfuel,columns='year 品种 终端 发电 供热 非能源 燃烧 折标万吨 估计Mt 原清单燃料Mt'.split())
f['差额Mt']=f.估计Mt-f.原清单燃料Mt
save(f,'北京逐燃料复算')
pw=pd.DataFrame(power,columns='year CEADs电力终端 CEADs火电 CEADs供热用电 CEADs电损 CEADs工业终端电'.split())
v=v.merge(pw).merge(f.groupby('year')[['折标万吨','估计Mt','原清单燃料Mt']].sum().reset_index())
for col in ['原煤','汽油','煤油','柴油','天然气','天然气发电','天然气供热']:
 z=f[f.品种==col[:2] if not col.startswith('天然气') else f.品种=='天然气']
 v[col+'差']=z[col[3:] or '终端'].values-v[col]
v['终端电差']=v.CEADs电力终端-v.电力终端亿千瓦时
v['地方工业终端电']=v.year.map({2015:228.89,2021:236.37,2022:232.82})
v['工业终端电差']=v.CEADs工业终端电-v.地方工业终端电
v['电力差额扣工业']=v.终端电差-v.工业终端电差
v['净调入占总量差额比例']=v.净调入折标估算/(v.年鉴总能耗万吨标煤-v.折标万吨)
v['LNG增量标煤情景']=(v.LNG终端+v.LNG热电)*.51434/.292712
v['LNG增量Mt情景']=(v.LNG终端+v.LNG热电)*.51434*15.3*44/12000
assert v.电力差额扣工业.abs().max()<.011
save(v,'北京能源对照')
print(v.filter(regex='year|差$|实物表文件').round(4).to_string(index=False))
print(f[f.year==2021].nlargest(6,'估计Mt').round(4).to_string(index=False))


