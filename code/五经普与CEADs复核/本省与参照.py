"""两个因素的替换次序平均。第一组按省份分块替换全部9年，第二组按单个被评观测和其余269行分开。"""
from 全流程 import *
def parts(old,new,own,others):
    a=(own-old+new-others)/2
    b=(others-old+new-own)/2
    assert abs(a+b-(new-old))<1e-9
    return [own,others,a,b]
def run():
    z=pd.read_csv(out/'各方案历史测度.csv').set_index(['方案']+keys).sort_index()
    t=z.loc[names['000']];u=z.loc[names['111']]
    assert t.index.equals(u.index)
    x=t[fields].values;y=u[fields].values
    prov=t.index.get_level_values(0).to_numpy()
    rows=[]
    for i,(p,yr) in enumerate(t.index):
        old=t.得分.iloc[i];new=u.得分.iloc[i]
        j=np.arange(len(x))!=i
        own=(prov==p)
        ownfirst=np.where(own[:,None],y,x)
        restfirst=np.where(own[:,None],x,y)
        byprov=parts(old,new,sb(y[i],ownfirst[j]),sb(x[i],restfirst[j]))
        byrow=parts(old,new,sb(y[i],x[j]),sb(x[i],y[j]))
        rows.append([p,yr,old,new,new-old,*byprov,*byrow])
    df=pd.DataFrame(rows,columns=keys+['原版','修订版','总变化','只更新本省九年','只更新外省九年','本省九年贡献','外省九年贡献','只更新被评行','只更新其余269行','被评行贡献','参照集贡献'])
    put(df,'版本差异_本省与参照分解')
    a=df.groupby('province')[['原版','修订版','总变化','本省九年贡献','外省九年贡献','被评行贡献','参照集贡献']].mean()
    put(a.reset_index(),'版本差异_本省与参照均分')
    # 湖南例子分成不重叠的四组。省份组的选择依据是两版2022年正参照。
    cats=['湖南','北京','广东','其余27省']
    labels=np.array([cats.index(p) if p in cats[:3] else 3 for p in prov])
    checks=[];contri=[]
    for i in np.where(prov=='湖南')[0]:
        p,yr=t.index[i];vals=[]
        for mask in range(16):
            mat=np.where(((1<<labels)&mask).astype(bool)[:,None],y,x)
            v=sb(mat[i],np.delete(mat,i,axis=0))
            vals.append(v)
            checks.append([p,yr,*[int(bool(mask&(1<<k)))for k in range(4)],v])
        phi=[sum((vals[b|(1<<k)]-vals[b])/(4*comb(3,b.bit_count())) for b in range(16) if not b&(1<<k)) for k in range(4)]
        assert abs(sum(phi)+vals[0]-vals[-1])<1e-8
        contri.append([p,yr,vals[0],vals[-1],vals[-1]-vals[0],*phi])
    put(pd.DataFrame(checks,columns=keys+['修订'+v for v in cats]+['得分']),'湖南案例_分组替换组合')
    result=pd.DataFrame(contri,columns=keys+['原版','修订版','总变化']+[v+'贡献' for v in cats])
    put(result,'湖南案例_四组替换贡献')
    print(result.tail(1).round(7).to_string(index=False))
    print(df[(df.year==2022)&df.province.isin(['湖南','天津','辽宁','广东'])].round(6).to_string(index=False))
if __name__=='__main__':run()
