"""从省年明细独立核对关键数值、名次、升降、参照年份、外部核对统计和稿件。"""
from 基础 import *
from 修订正文 import CITE,nums
from 对读表格 import checkbook
from pathlib import Path
from itertools import combinations
from urllib.parse import unquote
import re,ast
from PIL import Image
if not __debug__:raise RuntimeError('不能关闭 assert 校验')
checks=[]
def ok(name,cond,why):
    if not cond:raise AssertionError((name,why))
    checks.append(dict(项目=name,状态='通过',核查对象或结果=why))
def close(x,y,tol=1.e-8):
    return np.allclose(x,y,rtol=0,atol=tol)
def scores():
    z=frame()
    a=tbl('主对照逐省年')
    d=input_table('投入与排放边界')
    q=z.merge(d,on=KEY,validate='1:1')
    ok('样本及来源',len(q)==270 and (q.year.between(2014,2022)).all() and len(a)==540 and (a.参照数==269).all()
       and not a.duplicated(['规模',*KEY]).any() and close(q.核对E,q.energy_total,1e-7) and close(q.核对C,q.Carbon,1e-7),'2014—2022 年 30 省，2013 年仅作起点')
    ok('居民部门匹配',close(q.城镇直接C+q.乡村直接C+q.扣住户C,q.Carbon) and close(q.城镇直接E+q.乡村直接E+q.扣住户E,q.energy_total,1.e-7) and q.就业万人.notna().sum()==90,'燃烧能耗及排放分开加回，三年就业配对 90 例')
    v=a[a.规模=='VRS'].sort_values(KEY);c=a[a.规模=='CRS'].sort_values(KEY)
    last=read('省年历史评分',HI).sort_values(KEY)
    ok('原有计分结果',v[KEY].reset_index(drop=True).equals(last[KEY].reset_index(drop=True)) and close(v.F,last.得分) and close(c.F,last.CRS) and close(v.B,last.无碳列) and close(v.E,last.统一碳能比),'两种规模及既有对照均与旧稿一致')
    e=max((a[k]-a[k+'分式另解']).abs().max() for k in FORMS)
    ok('原分式与线性化',e<3e-14 and all(((a[k+'首阶段']!='低于一')==a[k+'另解超效率']).all() and (a[k+'原分母']>0).all() for k in FORMS),f'1620 个阶段相同，最大分差 {e:.5g}')
    ok('普通和超效率分开',all(close(a['普通'+k],a[k].clip(upper=1)) for k in FORMS) and (v.普通F==1).sum()==26 and (c.普通F==1).sum()==10,'普通有效 VRS 26，CRS 10')
    se=c.普通F.to_numpy()/v.普通F.to_numpy()
    ok('规模效率',se.min()>0 and se.max()<1+EPS and close(se.mean(),.78979515849) and close(se,tbl('规模效率逐省年').sort_values(KEY).规模效率),'逐项求普通 CRS 与 VRS 之比，均值 0.78980')
    o=tbl('最优参照规模范围')
    p=o[o.province=='青海']
    ok('青海九年参照',len(p)==9 and close(p.最小和,p.最大和) and close(p.最大和,p.北京2021最小权重)
       and p.最小和.between(.0506,.0795).all(),'北京 2021 年权重与最优权重和上下界逐年相同')
    ok('纯约束增量',(a.R-a.普通B).min()>-EPS and [(x.R-x.普通B>EPS).sum() for x in [v,c]]==[5,2]
       and all(x.loc[(x.R==1)&(x.普通B<1-EPS),KEY].values.tolist()==[['北京',2018]] for x in [v,c]),'5 和 2 个最优值改变，均仅北京 2018 年加入普通前沿')
    for x,sc,expect in [(v,'VRS',[208,209,13,167,25,17,1]),(c,'CRS',[43,45,20,70,38,28,3])]:
        counts=[]
        for lhs,rhs in [('B','F'),('B','E'),('E','F')]:
            count=0
            for _,t in x.groupby('year'):
                for pair in combinations(t[[lhs,rhs]].values,2):
                    i,j=pair[0]-pair[1]
                    assert abs(i)>EPS and abs(j)>EPS
                    count+=int(i*j<0)
            counts.append(count)
        r=x.groupby('year')[FORMS].rank(ascending=False)
        dy=x.groupby('province')[['Carbon','E','F','B']].diff()
        up=(dy.Carbon>0)&((x.Carbon/x.GDP_constant).groupby(x.province).diff()>0)
        trip=up&(dy.F>EPS)
        counts.extend([(r.F!=r.B).sum(),(r.F!=r.E).sum(),trip.sum(),(dy.F*dy.E<0).sum()])
        ok(sc+' 省际反转及同省变化',counts==expect,'一般至清单、一般至等比、等比至清单反转和两组名次改变、三项同升、等比至清单升降相反 '+str(list(map(int,counts))))
        if sc=='VRS':
            ok('同升案例的解释力',(dy.B[trip]>EPS).all() and (dy.E[trip]>EPS).all() and (up&(dy.B>EPS)).sum()==23
               and (up&(dy.E>EPS)).sum()==17,'三项同升的 17 段在去掉排放与固定碳能比后全部保留')
    w=tbl('投影与不同目标逐项')
    z=tbl('六种单点扰动明细')
    ok('局部方向和单位不变性',w.单位换算差.max()<2e-15 and len(z)==3240 and (z.分差>-EPS).all()
       and (z[(z.规模=='VRS')&(z.条件=='单改排放')].分差>EPS).sum()==263,'3240 个局部变化，均无方向违例')
    ok('投影恒等式',close(w.对称能耗项+w.对称碳能比项,1-w.组合排放比) and w.后碳能比区间宽度.max()<1.e-12,'最优面上能耗比和排放比之差的范围小于 1e-12')
    h=tbl('支配关系核对')
    ok('支配次序',h.逆序.sum()==0 and set(h.支配对数)=={1139,141},'全期 1139 对，同期 141 对')
    k=tbl('三种前沿两类指标升降')
    ok('两类得分的同升',len(k)==1440 and k.groupby(['规模','口径']).两项均同升.sum().min()>0 and not k.groupby(KEY).两项均同升.all().any(),'六种组合均有同升，六组交集为零')
    j=tbl('逐省移出三种评分')
    ok('逐省移除',len(j)==15660 and not (j.移出省份==j.province).any() and j.参照数.eq(260).all(),'每种规模独立重建 30 次 261 行样本')
    for s,n in [('VRS',26),('CRS',10)]:
        t=tbl('单项排放与省均比逐省年').query('规模==@s')
        ok('最低排放比 '+s,(t.单项清单==1).sum()==n and close(t.单项降碳后,np.minimum(1,t.单项清单/.99)),'单独下降 1% 的显式解与重新规划相同')
    ok('两向分解',close(tbl('碳能比离差分解').比重,[.957965,.009083,.032951],1.e-6),'长期省际差异约占 95.8%')

    w=tbl('逐对反转稳定性明细')
    ok('具体反转留存',len(w)==33 and w.groupby('规模')['年均资本仍反转'].sum().to_dict()=={'VRS':3,'CRS':7}
       and (w.其余28省移出时保留次数==28).sum()==3,'改用年均资本时原方向保留 3 对和 7 对')
def external_and_predictions():
    grid=input_table('网格文件校验')
    ok('外部资料期数',len(grid)==54 and grid.groupby('year').size().eq(6).all() and grid.SHA256.nunique()==54 and
       len(input_table('发电对照逐省年'))==270 and len(input_table('电力对照逐省年'))==240 and
       input_table('电力对照逐省年').平均电力因子kgCO2每kWh.notna().sum()==60,'网格 54 份，发电 270 例，消纳 240 例，电力因子 60 例')
    q=tbl('内部和外部效度逐年')
    d=q[q.参照=='网格五类中心碳生产率']
    v=d[d.规模=='VRS']
    ok('外部一致性',len(d)==18 and close(v[['B相关','E相关','F相关']].mean(),[.637128,.649537,.642467],1e-6)
        and v[['B一致对','E一致对','F一致对']].sum().tolist()==[2898,2943,2934],'VRS 3915 对中与外部碳生产率同序 2898、2943、2934 对')
    z=tbl('不同评分预测复查逐项')
    ok('滚动信息边界',len(z)==7800 and z.year.between(2018,2022).all() and ((z.year-1)==z.历史末年).all()
       and (z.参照行数==30*(z.year-2014)).all() and (z.训练行数==30*(z.year-2015)).all(),'2018—2022 每轮均止于目标年前一年')
    s=z[(z.规模=='VRS')&(z.评分=='F')].merge(read('效率逐项',AN),on=['方法',*KEY],validate='1:1')
    ok('原主结果重放',len(s)==1050 and close(s.实绩分,s.核算得分) and close(s.预测分,s.预测得分),'7 种方法各 150 例得分一致')
    r=z[(z.评分=='F')&(z.规模=='VRS')&(z.方法=='R')]
    w=tbl('碳指标预测复查逐项')
    t=w[(w.指标=='燃烧排放')&(w.方法=='R')]
    ok('下降命中',[(r.实绩分<r.上年分).sum(),((r.实绩分<r.上年分)&(r.预测分<r.上年分)).sum(),
         (t.实绩<t.上年).sum(),((t.实绩<t.上年)&(t.预测<t.上年)).sum()]==[55,17,51,3],'效率 17/55，燃烧排放 3/51')
def doccheck():
    root=DOCUMENTED/'论文修订稿'
    for f in root.glob('*_第三至六章.md'):
        a=f.read_text('utf-8')
        checkbook(a)
        ok(f.stem+' 数表反读',True,'表 4-7、4-8、5-9、6-1、F-1 至 F-6 按表格展示位数逐项核实')
        q,r=a.split('# 参考文献')
        r,t=r.split('# 附录 A')
        body=q+'\n'+t
        ids=list(dict.fromkeys(i for x in CITE.findall(body) for i in nums(x)))
        ok(f.stem+' 引用',ids==list(range(1,68))==list(map(int,re.findall(r'(?m)^\[(\d+)\] ',r))),'67 条按首次出现次序编号')
        inline=re.findall(r'(?m)^\$\$$',a)
        labels=re.findall(r'\\tag\{(\w-\d+)\}',a)
        num=41 if f.name.startswith('课程') else 42
        ok(f.stem+' 公式',len(inline)==num*2 and len(set(labels))==len(labels)==num and not any(s in body for s in (r'\[',r'\(')),'编号公式 '+str(num))
        for typ,n in [('图',18),('表',num-2)]:
            h=re.findall(r'(?m)^\*\*'+typ+r' (\w-\d+)　',body)
            assert len(h)==len(set(h))==n,(f.name,h,n)
            for chapter in {x[0] for x in h}:
                z=[int(x.split('-')[-1])for x in h if x[0]==chapter]
                assert z==list(range(1,len(z)+1)),z
            if typ=='图':assert h==re.findall(r'(?m)^!\[.*?\]\(.*?/(\w-\d+)\.png\)',body)
        ok(f.stem+' 图表',True,f'18 幅图、{num-2} 张表，按章连续')
        for k in re.findall(r'式（([345F]-\d+)）',body):assert k in labels,k
        assert len(re.findall(r'^# 附录 ',a,re.M))==6
        table=None
        for row in a.splitlines():
            if row.startswith('|'):
                if table is None:table=row.count('|')
                assert row.endswith('|') and row.count('|')==table,row
            else:table=None
    links=0
    for f in DOCUMENTED.rglob('*.md'):
        a=f.read_text(encoding='utf-8-sig')
        for l in re.findall(r'\]\((?!https?://|#|mailto:)([^)]+)\)',a):
            target=(f.parent/unquote(l.split('#')[0])).resolve()
            may_write='--记录' in sys.argv and target in {T/'验收结果.csv',DOCUMENTED/'文件指纹.csv'}
            assert target.exists() or may_write,(f,str(target))
            links+=1
    ok('本地链接',links>=44,'已解析的图和文档链接 '+str(links))
    for f in (DOCUMENTED/'图').glob('*.png'):
        with Image.open(f) as pic:
            assert pic.width>2900 and pic.height>1300 and pic.info['dpi'][0]>350
            pic.verify()
        assert f.with_suffix('.svg').stat().st_size>4096
    ok('出稿边界',not any(p.suffix.lower() in ['.pdf','.docx','.doc'] for p in DOCUMENTED.rglob('*')) and len(list((DOCUMENTED/'图').glob('*.png')))==5,'新增 5 幅 360 dpi PNG 和配套 SVG，未导出办公文稿')
def main():
    scores();external_and_predictions();doccheck()
    for f in LOC.glob('*.py'):ast.parse(f.read_text('utf-8-sig'))
    print('验收通过',len(checks),'项')
    if '--记录' in sys.argv:export(pd.DataFrame(checks),'验收结果')
if __name__=='__main__':main()
