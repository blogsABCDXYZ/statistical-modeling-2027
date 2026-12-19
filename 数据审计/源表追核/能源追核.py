"""按工作表标签复查燃料实物量，比较文献算法与项目定义，所有比较不回填原表。"""
from pathlib import Path
import pandas as pd,numpy as np,openpyxl as xl,hashlib
p=Path(__file__).resolve().parent
root=p.parents[1]; main=root/'同口径2013_2023'
log=main/'核查'
keys=['province','year','序号']
def save(x,name):x.to_csv(p/(name+'.csv'),encoding='utf-8-sig',index=False,float_format='%.14g')
def sha(fn):return hashlib.sha256(fn.read_bytes()).hexdigest()
def grab():
    j=pd.read_csv(root/'重建2013_2023/核查/清单来源.csv').set_index(['类别','年份'])
    fuel=pd.read_csv(log/'燃料逐项.csv')
    z=[]; refs=[]; detail=[];annual=[]
    for y,g in fuel.groupby('year'):
        books=[]
        for kind in ['能源','排放']:
            meta=j.loc[kind,y];path=root/meta.相对路径
            assert sha(path)==meta.SHA256
            books.append(xl.load_workbook(path,read_only=True,data_only=True))
            refs.append([y,kind,meta.相对路径,meta.SHA256])
        for name,rows in g.groupby('sheet'):
            v,c=[list(t[name].values) for t in books]
            assert all(v[r-1][0].strip()==n for r,n in [(3,'Total Final Consumption'),(54,'Thermal Power'),(55,'Heating Supply'),(67,'Non-Energy Use'),(25,'Raw Chemical Materials and Chemical Products'),(29,'Plastic Products'),(42,'Electric Power, Steam and Hot Water Production and Supply')])
            x=np.array([r[1:18] for r in v[3:50]],float)
            co=np.array([r[1:18] for r in c[4:51]],float)
            assert np.isfinite(x).all() and np.isfinite(co).all()
            assert not any(any(r[10:14]) for r in v[68:70])
            F,P,H,N=[np.array(v[r-1][1:18],float) for r in (3,54,55,67)]
            assert np.allclose(F,x.sum(0),atol=1e-7,rtol=0)
            base=x[21:26].sum(0)
            # Shan et al. 2020 的非能源用途配置与第16种特殊处理，仅用于还原公开算法。
            adjusted=x.copy()
            adjusted[21:26]-=x[21:26]*np.divide(N,base,out=np.zeros_like(N),where=base>0)
            adjusted[38]+=P+H
            special=adjusted.copy();special[:,15]=0;special[38,15]=P[15]+H[15]
            no_special=np.maximum(adjusted,0)
            old=np.maximum(special,0)
            for row in rows.itertuples():
                k=row.序号-1;L=row.列
                assert v[0][k+1].strip()==row.ceads_field and xl.utils.get_column_letter(k+2)==L
                assert np.allclose([F[k],P[k],H[k],N[k],co[:,k].sum()],[row.终端,row.发电,row.供热,row.非能源,row.原燃料排放Mt],rtol=1e-10,atol=1e-7)
                t=[float(v[r-1][k+1] or 0) for r in (53,56,57,58,59,60,61,63,65)]
                total,coal,coke,refine,gas,coki,briq,loss,net=t
                # 先检查第53行是否不含单列的第60行，再保留任何不符合之处。
                nettrans=total-(P[k]+H[k]+sum(t[1:5])+briq)
                residual=net-total-F[k] # 本工作簿第65行不加第63行损失
                typ=row.待核类型 if pd.notna(row.待核类型) else ('农村负值' if x[-1,k]<0 else '')
                cur=max(F[k]-N[k],0)+max(P[k]+H[k],0)
                assert np.isclose(cur,row.燃烧估计,rtol=1e-10)
                # 小于十亿分之一原单位的舍入差按零处理
                nz=lambda a:a>1e-9
                maskco=nz(co[:,k])
                z.append([row.province,y,k+1,name,L,row.品种,row.原单位,typ,F[k],x[:,k].sum(),P[k],H[k],N[k],base[k],x[38,k],x[-1,k],total,refine,coke,loss,net,nettrans,residual,cur,old[:,k].sum(),no_special[:,k].sum(),co[:,k].sum(),co[38,k],maskco.sum(),(nz(old[:,k])!=maskco).sum(),(nz(no_special[:,k])!=maskco).sum(),row.每原单位PJ,row.固定因子Mt每原单位])
                if typ:
                    for r in range(47):
                        detail.append([row.province,y,name,row.品种,L+str(r+4),L+str(r+5),v[r+3][0],c[r+4][0],x[r,k],old[r,k],no_special[r,k],co[r,k]])
        for w in books:w.close()
    save(pd.DataFrame(refs,columns=['year','类别','相对路径','SHA256']),'来源校验')
    save(pd.DataFrame(detail,columns='province year sheet 品种 能源格 排放格 能源部门 排放部门 部门终端 文献分配量 取消第16项特殊规则量 原清单排放Mt'.split()),'21项部门底稿')
    a=pd.DataFrame(z,columns='province year 序号 sheet 列 品种 单位 异常 终端 部门和 发电 供热 非能源 五行业终端 电热部门终端 农村 转换总计 炼油 炼焦 损失 消费总计 转换分项差 总计平衡差 正式燃烧量 文献分配量 取消第16项特殊规则量 原排放Mt 电热部门排放Mt 正排放部门数 文献零正不符数 取消特殊后零正不符数 每单位PJ 每单位Mt'.split())
    assert len(a)==5610 and not a.duplicated(keys).any()
    save(a,'全期燃料追核')
if __name__=='__main__':grab()

