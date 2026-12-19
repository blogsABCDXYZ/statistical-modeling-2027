from 基础 import *

def model(scale):
    df=frame()
    a=batch(df,scale,forms=FORMS+['KL','KLC'],ext=True)
    v=arr(df)
    for f in FORMS:
        m=mkr(v,f)
        r=[independent(np.delete(m,i,axis=0)/x,scale,f) for i,x in enumerate(m)]
        a[f+'分式另解'],a[f+'另解步数'],a[f+'另解超效率']=map(list,zip(*r))
        assert ((a[f+'首阶段']!='低于一')==a[f+'另解超效率']).all()
        assert abs(a[f]-a[f+'分式另解']).max()<TOL
    return a

def check(a):
    v=a[a.规模=='VRS'].set_index(KEY)
    c=a[a.规模=='CRS'].set_index(KEY)
    src=read('省年历史评分',HI).set_index(KEY).reindex(v.index)
    assert v.index.equals(c.index)
    for k in ['普通B','普通F','普通E','普通KL','普通KLC','R','单项最小排放比','F','E','B']:
        assert (c[k]-v[k]).max()<TOL,k
    for old,x,k in [('得分',v,'F'),('CRS',c,'F'),('无碳列',v,'B'),('统一碳能比',v,'E'),('普通VRS',v,'普通F'),('普通CRS',c,'普通F'),('方向分',v,'方向F'),('无能耗列',v,'KLC')]:
        err=(src[old]-x[k]).abs()
        print(old,'原报告最大差',err.max(),flush=True)
        assert err.notna().all() and err.max()<TOL
    z=v[['普通F','F','F名次']].add_prefix('VRS').join(c[['普通F','F','F名次']].add_prefix('CRS'))
    z['规模效率']=z.CRS普通F/z.VRS普通F
    z['名次变动']=z.CRSF名次-z.VRSF名次
    z['两种普通效率差']=z.VRS普通F-z.CRS普通F
    export(z.reset_index(),'规模效率逐省年')
    t=z.groupby(level=0).mean()
    for k in ['VRS','CRS']:t[k+'均分名次']=t[k+'F'].rank(ascending=False)
    t['九年均分名次改变']=t.CRS均分名次-t.VRS均分名次
    t['绝对值']=t.九年均分名次改变.abs()
    export(t.sort_values('绝对值',ascending=False).reset_index(),'规模效率九年对照')
    for sc,j in a.groupby('规模'):
        print(sc,'三种均分',j[FORMS].mean().values,'只约束改变',((j.R-j.普通B)>EPS).sum(),'单项有效',int((j.单项最小排放比>1-EPS).sum()))
        for f in FORMS:
            print(f,j[f+'首阶段'].value_counts().to_dict(),j[f+'原分母'].min(),(j[f]-j[f+'分式另解']).abs().max())
    print('主对照核验通过')
if __name__=='__main__':
    with Pool(2) as pool:aa=pd.concat(list(pool.map(model,SCALES)),ignore_index=True)
    check(aa)
    export(aa,'主对照逐省年')
