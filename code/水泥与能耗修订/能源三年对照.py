"""逐版读 2015—2017 年能源合计，对比同一观察年。按 2015 年的比例预测后两年新版数，不看 SBM。"""
from 修复底表 import AQ,K,ROOT,sha,pd,np,re
from 核读 import readxls,CN
IDS={
    2015:('N2017110016000064','b69455724829ecffc72e5d6942c35f7a008739a06b43fda9093238110b02ce62'),
    2016:('N2018070147000064','4ae66b2c3faabc695cf60ac0822b510e1aee7476365135851f6b9689b5fb053d'),
    2017:('N2019080025000064','987fe7ec2ed30602ab3a799f4a841104b3c91113d2b5df5bfd9114ec80967af3')
}
def tables(q,d):
    latest=q.query("来源=='中国能源统计年鉴' and 2015<=year<=2017").set_index(K).sort_index()
    assert latest.版年.eq(2019).all() and latest.index.is_unique
    paths=[CN/(id+'.xls') for id,h in IDS.values()]+[ROOT/u for u in latest.本地相对路径.unique()]
    raw=readxls(paths)
    def parse(path,y,tno):
        z=raw[path.name].split('>>CNKI')[0].splitlines()
        assert tno in z[1] and str(y) in z[1] and '能源' in z[3].split('\t')[3]
        assert '万吨标准煤' in z[3].replace('标煤','标准煤').replace(' ','')
        obs={}
        for line in z[4:]:
            f=line.split('\t')
            if len(f)<4:continue
            p=re.sub(r'\s+','',f[1])
            if p in d.index:
                assert p not in obs
                obs[p]=(float(f[3].replace(',','')),'C'+f[0])
        assert set(obs)==set(d.index)
        return obs
    records=[]
    for y,(code,digest) in IDS.items():
        path=CN/(code+'.xls')
        assert sha(path)==digest
        earlier=parse(path,y,'4-14')
        m=latest.xs(y,level='year')
        path2=ROOT/m.本地相对路径.iloc[0]
        assert m.SHA256.eq(sha(path2)).all()
        later=parse(path2,y,m.表号.iloc[0])
        for p in d.index:
            old,loc=earlier[p]
            new,loc2=later[p]
            src=m.loc[p]
            assert new==src.值 and old>0
            if y==2015:assert old==d.at[p,'旧2015整数']
            used=new
            note='原始正值'
            if new<=0:
                assert (p,y,new)==('福建',2017,-12555)
                local=q.query("province=='福建' and year==2017 and 来源=='福建统计年鉴'")
                assert local.值.eq(12554.74).all() and set(local.版年)=={2025,2026}
                assert q.query("province=='福建' and year==2017 and 来源=='EPS 双碳研究数据库'").值.tolist()==[12555]
                used=round(local.值.iloc[0])
                note='全国后发表负号，按两版地方年鉴12554.74及EPS整数，沿用既有处理'
            ratio=d.at[p,'修订比例']
            est=old*ratio
            records.append([p,y,old,y+1,'4-14','92—93',code,loc,digest,new,used,2019,src.表号,src.知网表号,loc2,src.SHA256,note,used/old,ratio,est,
                100*(est/used-1),100*(old/used-1),y>2015])
    z=pd.DataFrame(records,columns=K+['旧表整数','旧版年','旧表号','旧页码','旧表ID','旧单元格','旧表SHA256','后发表原数','后发表核对值','后发表版年','后发表表号','后发表ID','后发表单元格','后发表SHA256','符号处理','后发与早版比','2015固定比例','按固定比例换算','换算偏差百分比','不换算偏差百分比','检验年'])
    assert len(z)==90 and not z.duplicated(K).any()
    # 2016、2017 年仅作规则有效性筛查，没有利用任何目标年得分、排名或预测结果。
    # 这两年参与了估算规则的筛查，不能再当作独立检验样本。
    a=z[z.检验年].copy()
    a['换算绝对偏差']=a.换算偏差百分比.abs()
    a['早版绝对偏差']=a.不换算偏差百分比.abs()
    a['两版方向一致']=(a.后发与早版比-1)*(a['2015固定比例']-1)>0
    a['换算较好']=a.换算绝对偏差<a.早版绝对偏差
    df=a.groupby('province').agg(两年最大偏差=('换算绝对偏差','max'),两年平均绝对偏差=('换算绝对偏差','mean'),不换算平均绝对偏差=('早版绝对偏差','mean'),两年均降低偏差=('换算较好','all'),连续同向=('两版方向一致','all'))
    u=d.join(df,validate='1:1')
    u['满足衔接条件']=u.调整 & u.连续同向 & u.两年均降低偏差 & u.两年最大偏差.le(1.)
    u['条件版理由']=np.select([~u.调整,~u.连续同向,~u.两年均降低偏差,u.两年最大偏差.gt(1.)],
        [u.处理依据,'三年修订方向不一致','未能连续两年降低偏差','至少一年绝对偏差超过1%'],default='两年均通过，研究估算')
    assert u.满足衔接条件.sum()==20
    return z,u
