from 计算 import *
for k in 'AB':
 for rule in ['CRS','VRS']:
    v=pd.read_csv(p/f'分数_{rule}_固定.csv')
    f=data(k)
    output=[]
    for i,row in v[(v.year>=2014)&(v[k]<1-1e-8)].iterrows():
        h=f[f.year.between(2014,2021)&(f.index!=i)]
        x=f.loc[i,fields].values.astype(float)
        z=h[fields].values.T/x[:,None]
        ub=np.c_[z,-np.ones(len(z))]*np.array([1,1,1,-1,1])[:,None]
        eq=np.r_[.5*(z[3]-z[4]),1][None,:]
        if rule=='VRS':eq=np.vstack([eq,np.r_[np.ones(len(h)),-1]])
        sol=linprog(np.r_[z[:3].mean(axis=0),0.],A_ub=ub,b_ub=np.zeros(5),A_eq=eq,b_eq=([1,0] if rule=="VRS" else [1]),method='highs')
        assert sol.success and abs(sol.fun-row[k])<1e-7
        l=sol.x[:-1]/sol.x[-1]
        for j in np.flatnonzero(l>1e-8):
            output.append([row.province,row.year,row[k],h.iloc[j].province,h.iloc[j].year,l[j],l.sum(),(z@l)[3],(z@l)[4]])
    a=pd.DataFrame(output,columns='province year 效率 参照省 参照年 权重 权重合计 参照GDP比 参照排放比'.split())
    a.to_csv(p/f'{k}_{rule}低于1参照明细.csv',index=False,encoding='utf-8-sig')
    print(k,rule,a.groupby(keys).ngroups,a.groupby(['参照省','参照年']).size().nlargest(5))
    print('BJ alone',sum(a.groupby(keys).参照省.agg(lambda x:set(x)=={'北京'})))

for rule in ['VRS','CRS']:
    v=pd.read_csv(p/f'分数_{rule}_固定.csv')
    t=v[(v.province!='北京')&(v.year>=2014)][keys+['A','B']].copy()
    for k in 'AB':
        g=data(k).loc[t.index].reset_index(drop=True)
        t[k+'剔京']=calc(g,rule=='VRS')
        assert t[k+'剔京'].notna().all()
        for col in [k,k+'剔京']:
            t[col+'秩']=t.groupby('year')[col].rank(ascending=False)
        print(rule,k,t[k].mean(),t[k+'剔京'].mean(),abs(t[k]-t[k+'剔京']).mean(),abs(t[k+'秩']-t[k+'剔京秩']).mean(),t[k+'秩'].corr(t[k+'剔京秩']))
    print('noBJ B-A',abs(t.A剔京-t.B剔京).mean(),abs(t.A剔京秩-t.B剔京秩).mean())
    t.to_csv(p/f'{rule}剔除北京29省.csv',encoding='utf-8-sig',index=False)

