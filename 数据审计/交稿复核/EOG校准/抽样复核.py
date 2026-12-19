from 年图 import *
import json
out=p/'GEE';out.mkdir(exist_ok=True)
P=grid(ps,codes,'uint8')
freq=np.zeros_like(P)
with ExitStack() as stack:
    imgs=[stack.enter_context(rio.open(cache/f'{y}.tif')) for y in range(2018,2024)]
    pts=[]
    for r in range(0,P.shape[0],512):
        for c in range(0,P.shape[1],512):
            sl=np.s_[r:r+512,c:c+512]
            if not P[sl].any():continue
            win=Window(box.col_off+c,box.row_off+r,512,512)
            for f in imgs[:3]:freq[sl]+=(f.read(1,window=win)>0)
    ix=np.flatnonzero((freq>=2)&(P>0))
    ids=P.ravel()[ix]
    rng=np.random.default_rng(202212)
    for j,nm in enumerate(pnames[1:],1):
        allp=ix[ids==j]
        samp=rng.choice(allp,200,replace=False)
        row,col=np.divmod(samp,P.shape[1]);xs,ys=tr*(col+.5,row+.5)
        dt=pd.DataFrame(dict(province=nm,n=len(allp),x=xs,y=ys))
        for y,f in enumerate(imgs[2:],2020):dt[str(y)]=[v[0] for v in f.sample(zip(xs,ys))]
        pts.append(dt)
df=pd.concat(pts,ignore_index=True)
df.to_csv(out/'年图样点.csv',encoding='utf-8-sig',index=False)
assert df.groupby('province').n.first().sort_index().equals(pd.read_csv(p/'三年同像元.csv').groupby('province').历史亮点数.first().sort_index())
s="var xy="+json.dumps(df[['x','y']].round(6).values.tolist(),separators=(',',':'))+";\n"
(out/'提取.txt').write_text(s+(out/'月度.js').read_text(encoding='utf-8'),encoding='utf-8')
print(tr,df.shape)
