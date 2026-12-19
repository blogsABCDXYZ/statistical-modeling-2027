"""保留候选原数、来源及冲突。两套口径共用已有封存面板的其余列。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'效率有效性'))
from 基础 import *
from 原表取证 import raw,j,github,tables,cq
from 公共 import PO,cut,peer,vyear,external,oldalgo,PCOL,FLAG
OUT=PAPER/'全社会能源复核'
OUT.mkdir(parents=True,exist_ok=True)
def put(q,f):dump(q,f,OUT)
def geto(f):return read(f,OUT)
BR='燃烧能耗';TO='全社会';FORMS2=['B','E','F','KL','KLC']
def full():
    m=mainx()
    x=read('修订面板_2013至2023_含用途',BASE).set_index(KEY)[m.columns].sort_index()
    assert len(x)==330 and abs((m-x.loc[m.index])).max().max()<1e-12
    x.loc[m.index,:]=m
    return x
def source():
    p=TOP/'data/原始数据/全国能源产量与消费量_网络整理'
    f=next(p.rglob('*能源消费总量2000-2022.xlsx'))
    k=next(p.rglob('*能源消费1995-2022.xlsx'))
    a=pd.read_excel(f,nrows=23).set_index('年份').loc[2013:2022,sorted(frame().province.unique())].T
    c=pd.read_excel(k).query('年份>=2013')
    du=c.duplicated(['年份','地区'],keep=False)
    put(c[du].iloc[:,:4],'整理表重复键')
    b=c[~du].pivot(index='地区',columns='年份',values='能源消费总量_万吨标准煤').reindex_like(a)
    gh=pd.read_csv(raw/'raw_data.csv')
    gh['省']=gh.Province.str.replace('[省市]$','',regex=True)
    gh=gh.pivot(index='省',columns='Year',values='Total energy consumption')
    x=full()
    z=pd.DataFrame(index=x.index)
    for name,s in zip(['省年鉴整理','能源年鉴整理排除重键','公开面板原值'],[a,b,gh]):
        z[name]=s.stack().rename_axis(KEY).reindex(x.index)
    assert z.省年鉴整理.notna().sum()==297
    z['燃烧能耗']=x.energy_total
    z['全社会']=z.省年鉴整理
    z['类别']='省年鉴二手整理'
    z['依据']=str(f.relative_to(TOP))+' 原始数据、数据来源'
    z['说明']='未逐格回到地方原表'
    z.loc[z.全社会.isna(),['类别','依据','说明']]=['缺失','','未检得可用数']
    def setv(p,y0,v,typ,src,note=''):
        for k0,value in enumerate(v):
            assert np.isfinite(value) and value>0
            z.loc[(p,y0+k0),['全社会','类别','依据','说明']]=[float(value),typ,src,note]
    def seq(p,start,end,field):
        return [z.at[(p,y),field] for y in range(start,end+1)]
    def official(name,start,values,note=''):
        setv(name[:2],start,values,'地方原表',tables()[name],note)
    official('北京C0702.jpg',2013,[6723.90,6831.23,6802.79,6916.72,7088.33,7269.76,7360.32,6762.10,7103.62,6896.89,7571.35])
    official('天津09-03.jpg',2017,[7831.72,7973.29,8345.44,8029.11,8555.05,8373.53,8544.79],'等价值')
    official('河北0802.jpg',2013,[29664.38,29320.21,31036.73,31458.05,32082.56,32185.24,32326.12,32579.55,32376.83,32245.47,33028.42],'年鉴注2019年起五经普修订，另有煤炭核算调整')
    official('辽宁07-02.jpg',2013,[20499.6,20585.7,21362.5,20847.1,21365.4,22321.4,23749.5,25064.7,25448.5,24971.6,25494.1],'2015年后按发电煤耗，2020至2022五经普调整，注意煤炭核算变化')
    official('福建05-02.jpg',2013,[10898.51,11794.37,11862.79,12035.99,12554.74,13131.01,13906.69,14365.92,15843.37,16302.42,17215.77],'2019至2023五经普调整')
    official('河南0702.jpg',2013,[21909,22890,22343,22323,22162,22659,22275,22767,23521,24402,24911])
    official('陕西0701.jpg',2019,[14436.63,14442.87,15260.07,16677.71,17654.79],'等价值，未扣除原料用能')
    official('吉林7-2.html',2013,[8645.4,8559.8,7020.1,6885.7,6881.4,7000.4,7132.2,7185.7,7287.6,7027.8,7434.0],'表注2013年以后等价值，2015年显著下降，另做排除')
    def localmeta(p):return j.json.loads((j.SRC/'地方年鉴'/(p+'.json')).read_text(encoding='utf-8-sig'))['url']
    setv('云南',2013,[10072.09,10454.83,10424.69,10725.95,11163.57,11590.02,12067.69,12909.92,13328.4,14060.92,14351.67],'地方原表',localmeta('云南.zip'),'表8-12消费列，等价热值，含历次普查修订')
    for p,start,end in [('山西',2013,2017),('黑龙江',2013,2018),('山东',2013,2018),('湖北',2013,2015),('湖南',2013,2019)]:
        setv(p,start,seq(p,start,end,'能源年鉴整理排除重键'),'能源年鉴二手整理',str(k.relative_to(TOP))+' 2013-2019_原始','与另一公开面板交叉核对，来源可能相关')
    for y,v,file in [(2018,20199.04,'晋20-06-15-0.jpg'),(2019,20858.82,'晋20-06-16-0.jpg'),(2020,20980.55,'晋21-06-14.jpg'),(2021,21643.94,'晋22-06-14.jpg'),(2022,21918.50,'晋24-06-14.jpg'),(2023,21325.84,'山西06-16.jpg')]:
        setv('山西',y,[v],'地方原表',j.meta(file)['url'],'分行业合计，跨版。2023与新版增速不可直连，单列敏感性')
    for p,start,end in [('黑龙江',2019,2023),('上海',2019,2023),('浙江',2019,2023),('广东',2019,2023),('贵州',2019,2023),('山东',2023,2023),('甘肃',2023,2023),('江西',2023,2023),('海南',2023,2023),('青海',2023,2023),('内蒙古',2022,2022)]:
        setv(p,start,seq(p,start,end,'公开面板原值'),'公开面板二手',github+'raw_data.csv','Total energy consumption，原始列，有其他省错格，待地方原表核查')
    setv('湖南',2020,16001*np.cumprod([1.0171,1.039,1.007]),'增速推算',str(f.relative_to(TOP)),'按能源年鉴整理2019年16001重接省年鉴整理增速，2022与省政府约1.7亿一致')
    setv('湖南',2023,[17027],'地方报告转述','https://hunan.voc.com.cn/news/202410/21982747.html','湖南省能源发展报告2023，未采用网络表21342.05')
    setv('新疆',2022,[21000],'政府约数','https://www.xjpcsc.gov.cn/uploads/20230816/1692156564397096670.pdf#page=63','2.1亿吨，政府报告注明未经国家统计局审定')
    setv('广西',2023,[14757.37],'网络表待核','https://lecondata.com/ML19/Sheet15_2023年能源消费量(万吨标准煤)_lecondata.html','仅压力测试，零值全部排除')

    setv('重庆',2013,seq('重庆',2013,2017,'能源年鉴整理排除重键'),'能源年鉴二手整理',str(k.relative_to(TOP)),'采用全国年鉴整理列，地方早版跨普查差异显著，排除当量值列')
    for y,vs,url in [(2018,[8556.55,8889.44],cq['2020渝.pdf']),(2020,[8874.54],j.meta('2021渝.pdf')['url']),(2021,[9271.36,9252.32],j.local('渝23.pdf')[0]),(2023,[9515.15],j.local('渝25.pdf')[0])]:
        setv('重庆',y,vs,'地方原表',url,'综合能源平衡表5.8，能源消费总量等价值列')
    z['省表差百分比']=100*(z.全社会/z.省年鉴整理-1)
    z['较前一年百分比']=100*z.groupby(level=0).全社会.pct_change(fill_method=None)
    z['大变动待查']=z.较前一年百分比.abs()>10
    z['年度用途']=np.select([z.index.get_level_values(1)==2013,z.index.get_level_values(1)==2023],['保留基期','压力测试'],'历史测度')
    assert z.全社会.dropna().min()>0 and z.全社会.loc[(slice(None),slice(None,2022))].notna().all()
    put(z.reset_index(),'省年来源及候选原值')
    print(pd.crosstab(z.index.get_level_values(1),z.类别).to_string())
    print(z[z.全社会.isna()].index)
    print(z[z.大变动待查].较前一年百分比.round(1).to_dict())
    return z
def inputs(k):
    x=full()
    if k!=BR:
        s=geto('省年来源及候选原值').set_index(KEY)
        x['energy_total']=s.全社会
        if k=='省表旧版':
            x['energy_total']=s.省年鉴整理.fillna(s.全社会)
    return x
if __name__=='__main__':source()
