"""从现有工作簿重新读取 2013—2022 年。只写本轮派生量，既有缓存、表格和 Excel 不写回。"""
from 基础 import *
def combustion():
    import openpyxl
    path=REPO/'来源'
    sheets=read('原始燃烧与过程拆分',path).set_index(KEY)
    files=read('清单文件清单',path).set_index(['年份','类别'])
    par=read('燃料参数',ROOT/'同口径2013_2023/来源')
    h=par.每原单位PJ.to_numpy()/0.292712
    x=mainx()
    res=[]
    labels=read('清单47个部门行对应',REPO/'核验')
    for yr in range(2013,2023):
        books=[]
        for kind in ['能源','排放']:
            a=files.loc[yr,kind];f=TOP/a.相对路径
            assert digest(f)==a.SHA256
            books.append(openpyxl.load_workbook(f,read_only=True,data_only=True))
        for prov in x.index.unique('province'):
            sid=sheets.loc[prov,yr].sheet
            e,c=[list(b[sid].values) for b in books]
            assert [str(t[0]).strip() for t in e[3:50]]==labels.原能源部门名.tolist()
            assert [str(t[0]).strip() for t in c[4:51]]==labels.原排放部门名.tolist()
            assert e[48][0].strip()==c[49][0].strip()=='Urban' and e[49][0].strip()==c[50][0].strip()=='Rural'
            z=np.array([t[1:18] for t in e[3:50]],float)
            raw=np.array([t[1:18] for t in c[4:51]],float)
            assert raw.shape==z.shape==(47,17) and np.isfinite(z).all() and np.isfinite(raw).all()
            assert abs(raw.sum()-(float(c[3][22])-float(c[3][21])))<1e-7
            # 按部门重建净燃烧。比例扣减只作用于五个化工部门，发电、供热加入电热部门。
            q=z.copy()
            chem=q[21:26].sum(0);non=np.array(e[66][1:18],float)
            q[21:26]*=1-np.divide(non,chem,out=np.zeros(17),where=chem>0)
            heat=np.array(e[53][1:18],float)+np.array(e[54][1:18],float)
            q[:,15]=0
            q[38]+=heat
            q=q.clip(min=0)
            heatby=q*h
            source=x.loc[prov,yr]
            assert abs(heatby.sum()-source.energy_total)<1e-7 and abs(raw.sum()-source.Carbon)<1e-7
            assert abs(heatby[:,:8].sum()/heatby.sum()-source.es)<1e-10
            data=dict(province=prov,year=yr,核对E=heatby.sum(),核对C=raw.sum(),
                      城镇直接E=heatby[-2].sum(),乡村直接E=heatby[-1].sum(),
                      城镇直接C=raw[-2].sum(),乡村直接C=raw[-1].sum(),
                      扣住户E=heatby[:-2].sum(),扣住户C=raw[:-2].sum(),
                      住户E占比=heatby[-2:].sum()/heatby.sum(),住户C占比=raw[-2:].sum()/raw.sum(),
                      电热行业E=heatby[38].sum(),电热行业C=raw[38].sum(),
                      扣住户煤占比=heatby[:-2,:8].sum()/heatby[:-2].sum(),
                      煤类E=heatby[:,:8].sum(),煤类C=raw[:,:8].sum())
            assert abs(data['乡村直接C']+data['城镇直接C']+data['扣住户C']-source.Carbon)<1e-7
            assert abs(data['乡村直接E']+data['城镇直接E']+data['扣住户E']-source.energy_total)<1e-7
            res.append(data)
        for b in books:b.close()
    return pd.DataFrame(res).set_index(KEY).sort_index()
def build():
    base=mainx()
    v=combustion().reindex(base.index)
    k=read('逐年资本对照',TOP/'数据审计/等权复核').set_index(KEY).loc[base.index]
    assert abs(k.等权存量/base.Capital-1).max()<1e-10
    v[['资本B','资本C']]=k[['B存量','C存量']]
    v['年均资本']=(base.Capital+base.Capital.groupby(level=0).shift())/2
    v['年均人口']=(base.Population+base.Population.groupby(level=0).shift())/2
    for f in ['仅省固投增速补缺','投资价格仅用省CPI']:
        a=read('预处理历史逐项',BASE)
        v[f]=a[a.条件==f].set_index(KEY).Capital
    assert v.loc[pd.IndexSlice[:,2014:],:].notna().all().all()
    emp=read('就业覆盖_2013_2023',TOP/'数据审计/投入敏感性').set_index(KEY).reindex(base.index)
    v[['就业万人','国家统计局表']]=emp[['就业万人','国家统计局表']]
    assert v.就业万人.notna().sum()==90 and (v.就业万人.notna()==(v.index.get_level_values('year')>=2020)).all()
    print('人口版本差异',abs(emp.Population-base.Population).max())
    v['就业占人口']=v.就业万人/base.Population
    print(v.loc[pd.IndexSlice[:,2014:],['住户E占比','住户C占比','就业占人口']].describe())
    dump(v.reset_index(),'投入与排放边界',B)
if __name__=='__main__':build()
