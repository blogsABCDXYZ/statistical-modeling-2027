"""三年同一日历月均为正的历史亮区，并按省月匹配率做敏感性检验。"""
from 月图 import *
def main():
    P=grid(ps,codes,'uint8')
    parts=[]
    for r in range(0,P.shape[0],512):
        for c in range(0,P.shape[1],512):
            a,b=np.nonzero(P[r:r+512,c:c+512])
            if len(a):parts.append((r,c,a.astype('int32')*512+b.astype('int32')))
    flat=np.concatenate([(r+v//512)*P.shape[1]+c+v%512 for r,c,v in parts])
    def annual(y):
        with rio.open(cache/f'{y}.tif') as src:
            return np.maximum(np.concatenate([src.read(1,window=Window(box.col_off+c,box.row_off+r,512,512)).ravel()[v] for r,c,v in parts]),0)
    freq=np.zeros(len(flat),'uint8')
    for y in [2018,2019,2020]:freq+=annual(y)>0
    flat=flat[freq>=2]
    idx=P.ravel()[flat]
    del P,freq
    tot=sums(idx)
    rows=[]
    with ExitStack() as stack:
        zs=[stack.enter_context(zipfile.ZipFile(data/f'{y}.zip')) for y in range(2021,2024)]
        for m in range(1,13):
            xs=[]
            for y,z in enumerate(zs,2021):
                with rio.MemoryFile(z.read(f'{y}/SVDNB_npp_{y}{m:02}.tif')) as fp,fp.open() as f:
                    assert f.window_transform(box)==tr
                    x=f.read(1,window=box).ravel()[flat]
                xs.append(x)
            keep=np.logical_and.reduce([x>0 for x in xs])
            n=sums(idx[keep])
            for y,x in enumerate(xs,2021):
                s=sums(idx[keep],x[keep])
                for j,nm in enumerate(pnames[1:],1):
                    rows.append(dict(province=nm,year=y,month=m,历史亮点数=tot[j],同月匹配数=n[j],匹配比例=n[j]/tot[j],匹配均值=s[j]/n[j] if n[j]>0 else np.nan))
            print(m,round(keep.mean(),4),flush=True)
    save(rows,'三年同像元')
if __name__=='__main__':main()
