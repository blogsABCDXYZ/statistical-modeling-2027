"""从原有22份CEADs清单核对全期工作簿，不使用公众号表，也不修改原表。"""
from 经济指标 import R,D,SRC,QA,keys,ref,P,dump,pd,np
import hashlib,re,openpyxl
def norm(z):return re.sub('[^a-z]','',str(z).lower().replace('&','and'))
def extract():
    j=pd.read_csv(R/'重建2013_2023/核查/清单来源.csv').set_index(['类别','年份'])
    m=pd.read_csv(R/'同口径2013_2023/核查/燃料逐项.csv')
    mapping=m[keys+['sheet']].drop_duplicates().set_index(keys).sheet
    pars=pd.read_csv(ref/'燃料参数.csv')
    fields=[norm(v) for v in pars.ceads_field]
    X=[]; C=[]; N=[]; Dp=[]; H=[]; IDX=[]; SHA=[];labels=None
    for y in range(2013,2024):
        books=[]
        for kind in ['能源','排放']:
            file=R/j.loc[(kind,y),'相对路径'];h=hashlib.sha256(file.read_bytes()).hexdigest()
            assert h==j.loc[(kind,y),'SHA256']
            b=openpyxl.load_workbook(file,read_only=True,data_only=True)
            assert set(b.sheetnames)==set(mapping.xs(y,level=1))|{'NOTE'}
            books.append(b);SHA.append([kind,y,str(file.relative_to(R)),h,b.properties.modified])
        for p in P:
            k=mapping[p,y]
            v,c=[list(b[k].values) for b in books]
            assert [norm(s) for s in v[0][1:18]]==[norm(s) for s in c[0][1:18]]==fields
            assert c[0][21:23]==('Process','Scope_1_Total') and c[3][0]=='TotalEmissions'
            assert [str(z).strip() for z in v[1][1:18]]==['10^4 ton' if u=='万吨' else '10^8 cu.m' for u in pars.原单位],(p,y,v[1])
            assert all(str(z).strip()=='Mt CO2' for z in c[1][1:23])
            assert all(v[r-1][0].strip()==n for r,n in [(3,'Total Final Consumption'),(54,'Thermal Power'),(55,'Heating Supply'),(67,'Non-Energy Use'),(25,'Raw Chemical Materials and Chemical Products'),(29,'Plastic Products'),(42,'Electric Power, Steam and Hot Water Production and Supply')])
            notes=[(i+4,i+5,r[0].strip(),s[0].strip()) for i,(r,s) in enumerate(zip(v[3:50],c[4:51]))]
            if labels is None:labels=notes
            assert labels==notes,(p,y,[(a,b) for a,b in zip(labels,notes) if a!=b][:2])
            F,A,B,M=[np.array(v[r-1][1:18],float) for r in (3,54,55,67)]
            x=np.array([r[1:18] for r in v[3:50]],float)
            z=np.array([r[1:23] for r in c[3:51]],float)
            assert x.shape==(47,17) and z.shape==(48,22)
            assert np.isfinite(x).all() and np.isfinite(z).all() and z[:,:17].min()>-1e-9
            assert not any(any(r[10:14]) for r in v[68:70])
            assert np.isfinite(np.array([F,A,B,M])).all()
            assert np.allclose(F,x.sum(0),atol=1e-7,rtol=0)
            assert np.max(abs(z[0,:17]-z[1:,:17].sum(0)))<1e-7
            assert np.max(abs(z[:,21]-z[:,20]-z[:,:17].sum(1)))<1e-7
            IDX.append([p,y,k,z[0,:17].sum(),z[0,20],z[0,21],z[0,17],z[0,18],z[0,19]])
            X.append(x);C.append(z[1:,:17]);N.append(M);Dp.append(A);H.append(B)
        for b in books:b.close()
    dump(pd.DataFrame(labels,columns=['能源表行','排放表行','原能源部门名','原排放部门名']),QA/'清单47个部门行对应.csv')
    dump(pd.DataFrame(SHA,columns=['类别','年份','相对路径','SHA256','工作簿内修改时间非发布日期']),SRC/'清单文件清单.csv')
    d=pd.DataFrame(IDX,columns=keys+['sheet','原始燃烧Mt','过程Mt','范围1合计Mt','范围2热力Mt','范围2电力Mt','其他能源列Mt'])
    dump(d,SRC/'原始燃烧与过程拆分.csv')
    assert len(d)==330 and not d.duplicated(keys).any()
    np.savez_compressed(QA/'工作簿核验缓存.npz',X=X,C=C,N=N,A=Dp,H=H)
    print('文件',len(SHA),'省年',len(d),'部门品种',np.size(X))
if __name__=='__main__':extract()
