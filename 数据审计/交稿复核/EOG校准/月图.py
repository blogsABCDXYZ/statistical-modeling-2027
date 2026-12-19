"""HKU MVNL v2 月度文件逐月复核。允许在分段下载期间校验完整成员并预处理，须另做整包 MD5 核对。"""
from 年图 import *
import json,zlib,struct,zipfile,time
info={d['name']:d for d in json.loads((p/'HKU元数据.json').read_bytes())['files']}
data=p/'月图'
years=[2020] if '--placebo' in sys.argv else [2021,2022,2023]
out=p/('对照分月' if '--placebo' in sys.argv else '分月')
out.mkdir(exist_ok=True)
def unpack(y):
    fn=data/f'{y}.zip'
    if not fn.exists():return
    size=info[fn.name]['size']
    step=8388608
    full=fn.stat().st_size==size and not list(data.glob(f'{y}_*.ok'))
    with fn.open('rb') as h:
        at=0
        for i in range(13):
            if not full and not (data/f'{y}_{at//step*step}.ok').exists():return
            h.seek(at)
            header=h.read(30)
            if len(header)<30:return
            tag,ver,flags,method,_,_,crc,n,k,nlen,xlen=struct.unpack('<I5H3I2H',header)
            assert tag==0x04034b50 and flags==0
            name=h.read(nlen).decode()
            h.read(xlen)
            at=h.tell()+n
            if not n:continue
            assert name.startswith(f'{y}/SVDNB_npp_{y}') and method==8
            m=int(name[-6:-4])
            if (out/f'{y}{m:02}.csv').exists():continue
            if not full and any(not (data/f'{y}_{off}.ok').exists() for off in range(h.tell()//step*step,at,step)):return
            buf=zlib.decompress(h.read(n),-15)
            assert len(buf)==k and zlib.crc32(buf)==crc
            yield m,buf
def check():
    files=[]
    for y in years:
        fn=data/f'{y}.zip'
        with fn.open('rb') as f: md=hashlib.file_digest(f,'md5').hexdigest()
        assert md==info[fn.name]['computed_md5']
        with zipfile.ZipFile(fn) as z:
            for m in range(1,13):
                key=f'{y}/SVDNB_npp_{y}{m:02}.tif'
                f=z.getinfo(key)
                files.append(dict(year=y,month=m,文件名=key,字节=f.file_size,CRC32=f'{f.CRC:08x}',整包MD5=md,下载地址=info[fn.name]['download_url']))
    save(files,'换版前校验' if '--placebo' in sys.argv else '月图校验')
def make():
    P=grid(ps,codes,'uint8')
    parts=[]
    for r in range(0,P.shape[0],512):
        for c in range(0,P.shape[1],512):
            a,b=np.nonzero(P[r:r+512,c:c+512])
            if len(a):parts.append((r,c,a.astype('int32')*512+b.astype('int32')))
    flat=np.concatenate([(r+v//512)*P.shape[1]+c+v%512 for r,c,v in parts])
    row=flat//P.shape[1]
    idx=P.ravel()[flat]
    del P
    lat=tr.f+tr.e*(row+.5)
    def annual(y):
        with rio.open(cache/f'{y}.tif') as src:
            assert src.window_transform(box)==tr
            return np.maximum(np.concatenate([src.read(1,window=Window(box.col_off+c,box.row_off+r,512,512)).ravel()[v] for r,c,v in parts]),0)
    freq=np.zeros(len(idx),'uint8')
    for y in [2018,2019,2020]:freq+=annual(y)>0
    hist=freq>=2
    fixed=annual(2021)>0
    del freq
    # 每个分区组合通过一次统计得到，纬度分界为 33°N
    group=idx+31*(hist.astype('uint8')+2*fixed.astype('uint8')+4*(lat<=33).astype('uint8'))
    del lat,idx
    
    del row
    def summ(x,y,m):
        assert np.isfinite(x).all() and x.min()>=0
        s=np.bincount(group,weights=x,minlength=248).reshape(8,31)
        n=np.bincount(group,minlength=248).reshape(8,31)
        nz=np.bincount(group,weights=x>0,minlength=248).reshape(8,31)
        values=[]
        for g in range(8):
            for j,nm in enumerate(pnames[1:],1):
                values.append([nm,y,m,int(g&1),int((g>>1)&1),int(g>>2),int(n[g,j]),int(nz[g,j]),s[g,j]])
        df=pd.DataFrame(values,columns='province year month 历史常亮 亮于2021 低纬 像元数 正值数 辐亮度和'.split())
        df.to_csv(out/f'{y}{m:02}.csv',index=False,encoding='utf-8-sig')
        print(y,m,round(x.mean(dtype=float),4),float(x.max()),flush=True)
    for y in years:
        summ(annual(y),y,0)
    for retry in range(160):
        for y in years:
            for m,b in unpack(y):
                with rio.MemoryFile(b) as fp,fp.open() as f:
                    assert f.window_transform(box)==tr and f.crs.to_epsg()==4326 and f.scales==(1.,) and f.offsets==(0.,)
                    x=f.read(1,window=box).ravel()[flat]
                summ(x,y,m)
                del x,b
        if len(list(out.glob('*.csv')))==13*len(years):break
        if '--wait' not in sys.argv:return
        time.sleep(6)
    assert len(list(out.glob('*.csv')))==13*len(years)
    check()
if __name__=='__main__':make()




