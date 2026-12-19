"""从 EOG VNL 掩膜年均辐亮度按本地固定省、市界逐像元提取，保留暗像元。"""
from 提取灯光 import *
import pandas as pd,rasterio as rio,hashlib
from rasterio.features import rasterize
from rasterio.windows import Window
out=root/'核查'
def geo(s):
    return json.loads(next((root.parent/'data').rglob('中国_'+s+'.geojson')).read_text(encoding='utf-8-sig'))['features']
ps={a['properties']['gb'][3:5]:a for a in geo('省') if a['properties']['gb'][3:5] not in ('','54','71','81','82')}
cs={a['properties']['gb']:a for a in geo('市') if a['properties']['gb'][3:5] in ps}
names=pd.read_csv(root/'补充源/2013年鉴汇总.csv').province.tolist()
codes=['']+sorted(ps)
city=['']+sorted(cs)
pnames=['']+[next(p for p in names if ps[k]['properties']['name'].startswith(p)) for k in codes[1:]]
assert len(set(pnames))==31
def label(shapes,ids,dtype):
    return rasterize([(shapes[k]['geometry'],j) for j,k in enumerate(ids) if j],out_shape=(h,w),transform=tr,dtype=dtype)
box=Window(118*512,9*512,31*512,26*512)
h,w=int(box.height),int(box.width)
with rio.open(cache/'2013.tif') as src:
    tr=src.window_transform(box)
    print(src.window_bounds(box))
    assert (73>src.window_bounds(box)[0] and 136<src.window_bounds(box)[2] and src.window_bounds(box)[1]<3 and src.window_bounds(box)[3]>54)
P=label(ps,codes,'uint8')
C=label(cs,city,'uint16')
def count(k,v=None,n=31):
    return np.bincount(k,weights=v,minlength=n)
def year(y):
    path=cache/f'{y}.tif'
    if not path.exists():raise FileNotFoundError(path)
    with path.open('rb') as f:t=tags(f.read(1048576))
    ncols=math.ceil(int(t[256][0])/512)
    end=math.ceil((t[33922][4]-16)/t[33550][1]/512)+1
    # 下载南侧岛屿实际相交的额外瓦片，避免将稀疏文件中的未下载段作为零。
    for i in range(end,35):
        tiles=[]
        for j in range(118,149):
            k=i*ncols+j
            if t[325][k] and P[(i-9)*512:(i-8)*512,(j-118)*512:(j-117)*512].any():tiles.append(k)
        if not tiles:continue
        a=min(int(t[324][k]) for k in tiles); b=max(int(t[324][k]+t[325][k]) for k in tiles)-1
        block=cache/f'{y}_island_{a}_{b}.bin'
        if not block.exists():block.write_bytes(fetch(y,a,b))
        assert block.stat().st_size==b-a+1
        with path.open('r+b') as f:f.seek(a);f.write(block.read_bytes())
    total=np.zeros((6,31))
    csum=np.zeros(len(city))
    digest=hashlib.sha256()
    with rio.open(path) as src:
        assert src.window_transform(box)==tr and src.block_shapes==[(512,512)] and src.nodata is None
        for row in range(0,h,512):
            for col in range(0,w,512):
                sl=np.s_[row:row+512,col:col+512]
                mask=P[sl]>0
                if not mask.any():continue
                u=src.read(1,window=Window(box.col_off+col,box.row_off+row,512,512))[mask]
                digest.update(u.tobytes())
                assert np.isfinite(u).all() and u.min()>-100
                raw=u;u=np.maximum(u,0)
                p=P[sl][mask]
                c=C[sl][mask]
                total+=np.array([count(p),count(p,u),count(p,raw==0),count(p,raw<0),count(p,np.maximum(u-(.2 if y>=2017 else 0),0)),count(p,raw)])
                csum+=count(c,u,len(city))
    result=[]
    for j,p in enumerate(pnames[1:],1):
        n,s,zero,neg,diag,rawsum=total[:,j]
        shares=np.array([csum[k] for k,g in enumerate(city) if g[3:5]==codes[j]])
        assert n>0 and s>0 and shares.sum()>0
        result.append([p,y,int(n),s,int(zero),int(neg),s/n,np.log1p(s/n),diag/n,rawsum/n,(shares**2).sum()/shares.sum()**2,shares.sum()/s,url(y),digest.hexdigest()])
    print(y,total[:,1:].sum(),flush=True)
    pd.DataFrame(result,columns='province year 像元数 辐亮度和 零像元数 负像元数 ntl lntl 逐像元扣背景敏感性 未截负均值 HHI 市界合计与省界之比 url 全样区像元SHA256'.split()).to_csv(out/f'VNL_{y}.csv',index=False,encoding='utf-8-sig')
if __name__=='__main__':
    for y in range(2013,2024):
        year(y)
