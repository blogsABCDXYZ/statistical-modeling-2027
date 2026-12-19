"""25个省年匹配比较。保留 Zenodo 的 NoData，三套同比使用全期有效交集。"""
from 取样 import *
from 匹配 import ns
import pandas as pd
import numpy as np
ref=np.load(p/'同位置参考样本.npz')
r,c=ref['r'],ref['c']
E=np.stack([ref[f'E{y}'][4] for y in years])
N=np.stack([ref[f'N{y}'] for y in years])
logs={}
for line in (p/'下载日志.tsv').read_text(encoding='utf-8').splitlines():
    y,i,a,b,h,*other=line.split('\t')
    logs[int(y),i]=[int(a),int(b),h]
def verify(y,i,a,b):
    buf=getname(y,i).read_bytes()
    assert b-a+1==len(buf) and logs[y,str(i)]==[a,b,hashlib.sha256(buf).hexdigest()]
    return buf
def image(y):
    table=tags(verify(y,'head',0,57185))
    lines=[]
    for i in rows:
        a=int(table[273][i])+4*first
        lines.append(np.frombuffer(verify(y,i,a,a+4*(last-first)-1),dtype='<f4'))
    return np.array(lines)[r,c]
Z=np.stack([image(y) for y in years])
Z[Z<-1e30]=np.nan
assert not (Z<0).any()
code=ref['code']
fixed=np.all(np.isfinite(E)&np.isfinite(N)&np.isfinite(Z),axis=0)
np.savez_compressed(p/'三源匹配.npz',province=code,province_names=ns,year=years,lon=ref['lon'],lat=ref['lat'],grid_row=np.asarray(rows)[r],grid_col=c+first,all_valid=fixed,EOG=E,NASA=N,Zenodo=Z)
full=pd.read_csv(p.parent/'NASA试查/省年对照.csv').set_index(['province','year'])
def mean(a):return a.mean(dtype='f8')
def total(a):return a.sum(dtype='f8')
def pct(a):return 100*mean(a)
def yoy(a,b):return 100*(mean(b)/mean(a)-1)
def save(data,name):
    df=pd.DataFrame(data);df.to_csv(p/(name+'.csv'),encoding='utf-8-sig',index=False,float_format='%.10g')
    return df
def compare(e,z,n):
    both=(e>0)&(z>0);only=(e==0)&(z>0);gone=(e>0)&(z==0)
    return dict(匹配数=e.size,EOG正值数=(e>0).sum(),两者均正数=both.sum(),正且相同数=(both&(e==z)).sum(),
        EOG正值一致率_pct=pct(z[e>0]==e[e>0]),双方正值一致率_pct=pct(z[both]==e[both]),
        EOG零而Zenodo正数=only.sum(),EOG正而Zenodo零数=gone.sum(),
        新增正值中位数=np.median(z[only]) if only.any() else np.nan,
        新增低于1比例_pct=pct(z[only]<1) if only.any() else np.nan,
        新增亮度占Zenodo_pct=100*total(z[only])/total(z),
        两者均正但不同数=np.sum(both&(z!=e)),
        Zenodo最大值=z.max(),最大值重复数=(z==z.max()).sum(),EOG最大值=e.max(),
        EOG高于Zenodo最大数=(e>z.max()).sum(),超过后等于上限数=((e>z.max())&(z==z.max())).sum(),
        与EOG相关=np.corrcoef(e,z)[0,1],与NASA相关=np.corrcoef(n,z)[0,1])
a=[];b=[];s=[]
for j,y in enumerate(years):
    s.append(dict(year=y,**compare(E[j,fixed],Z[j,fixed],N[j,fixed])))
    for k,name in enumerate(ns,1):
        m=fixed&(code==k)
        e=E[j,m];n=N[j,m];z=Z[j,m]
        src=full.loc[name,y]
        a.append(dict(province=name,year=y,候选点数=int((code==k).sum()),Zenodo缺失数=int(np.isnan(Z[j,code==k]).sum()),
            有效样带数=len(np.unique(r[m])),EOG全省=src.EOG,NASA全省=src.NASA,
            EOG样本=mean(e),NASA样本=mean(n),Zenodo样本=mean(z),
            Zenodo与EOG亮度差_pct=100*(mean(z)/mean(e)-1),
            EOG样本零_pct=pct(e==0),NASA样本零_pct=pct(n==0),Zenodo样本零_pct=pct(z==0),
            **compare(e,z,n)))
        if y not in [2017,2022,2023]:continue
        pre=full.loc[name,y-1]
        E0=E[j-1,m];N0=N[j-1,m];Z0=Z[j-1,m]
        b.append(dict(province=name,year=y,
            EOG全省同比=yoy(pre.EOG,src.EOG),NASA全省同比=yoy(pre.NASA,src.NASA),
            EOG同比=yoy(E0,e),NASA同比=yoy(N0,n),Zenodo同比=yoy(Z0,z),
            Zenodo与EOG同比差=yoy(Z0,z)-yoy(E0,e),
            EOG抽样差=yoy(E0,e)-yoy(pre.EOG,src.EOG),NASA抽样差=yoy(N0,n)-yoy(pre.NASA,src.NASA),
            Zenodo零值占比变化=pct(z==0)-pct(Z0==0),EOG零值占比变化=pct(e==0)-pct(E0==0),
            NASA零值占比变化=pct(n==0)-pct(N0==0)))
aa=save(a,'五省同点对照')
bb=save(b,'五省相邻年增速')
ss=save(s,'像元一致性')
save(bb.groupby('year').median(numeric_only=True).reset_index(),'五省中位数')
print(ss.round(4).T)
print(bb.iloc[:,:10].round(3).to_string(index=False))
print(bb.groupby('year').median(numeric_only=True).round(3).T)
print(aa.groupby('province')[['候选点数','匹配数','有效样带数']].first())
print('全样本',compare(E[:,fixed].ravel(),Z[:,fixed].ravel(),N[:,fixed].ravel()))
print('抽样差绝对值',bb[['EOG抽样差','NASA抽样差']].abs().agg(['median','max']))

details=[]
for j,y in enumerate(years):
    cap=Z[j,fixed].max()
    for k,name in enumerate(['五省合并']+ns):
        m=fixed if not k else fixed&(code==k)
        e=E[j,m];z=Z[j,m]
        both=(z>0)&(e>0)
        other=both&(z!=e)
        keep=both&(z==e)
        up=(z>0)&(e==0)
        down=(e>0)&(z==0)
        bright=(e>cap)&(z==cap)
        gain=100*total(z[up])/total(e)
        loss=-100*total(e[down])/total(e)
        changed=100*(total(z[other])-total(e[other]))/total(e)
        delta=100*(total(z)/total(e)-1)
        assert abs(delta-gain-loss-changed)<1e-7
        details.append(dict(province=name,year=y,五省样本年度最高亮度=cap,双正数=int(both.sum()),双正完全一致数=int(keep.sum()),
            双正相异数=int(other.sum()),高于最高值且被压到最高值数=int(bright.sum()),双正其他变化数=int((other&~bright).sum()),
            EOG正而Zenodo零的EOG最大值=e[down].max() if down.any() else np.nan,
            双正的EOG最小值=e[both].min(),EOG零而Zenodo正的贡献百分点=gain,
            EOG正而Zenodo零的贡献百分点=loss,双正亮度改变贡献百分点=changed,相对EOG均值差_pct=delta))
detail=save(details,'亮度差异来源')
print(detail.query('province=="五省合并"').round(5).to_string(index=False))
# 分开奇偶纬度层，不将覆盖同一行的像元当成独立观测
halves=[]
for partno in [0,1]:
    for k,name in enumerate(ns,1):
        m=fixed&(code==k)&(r%2==partno)
        for j in [1,3,4]:
            d=dict(province=name,year=years[j],层组=partno,样带数=len(np.unique(r[m])))
            for label,v in [('EOG',E),('NASA',N),('Zenodo',Z)]:
                d[label]=yoy(v[j-1,m],v[j,m])
            halves.append(d)
save(halves,'分层复查')

