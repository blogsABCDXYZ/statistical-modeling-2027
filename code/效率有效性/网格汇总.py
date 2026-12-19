"""2025 版 IEA-EDGAR CO₂ 年网格内部核对。省年排放汇总只作临时工作文件，不复制进论文或分享目录。"""
from 基础 import *
from 网格来源 import CACHE,SECTORS,YEARS,source
from shapely.geometry import shape
import shapely as sh
import h5py,zlib

MAP=TOP/'data/外部资料/中国_省.geojson'
def polygons():
    a=json.loads(MAP.read_text('utf-8-sig'))
    assert a['crs']['properties']['name'].endswith('4490')
    provinces=sorted(frame().province.unique())
    g={}
    for f in a['features']:
        name=f['properties']['name']
        matches=[p for p in provinces if name.startswith(p)]
        if not matches:continue
        assert len(matches)==1 and matches[0] not in g
        geom=shape(f['geometry'])
        assert geom.is_valid
        g[matches[0]]=geom
    assert set(g)==set(provinces)
    return g
def weights(lat,lon,g):
    # 网格坐标是中心。按经纬度矩形与多边形的交集比例作敏感性检验。
    data={};audit=[]
    counts=np.zeros((len(lat),len(lon)),int);sumw=np.zeros_like(counts,float)
    for prov,poly in g.items():
        a,b,c,d=poly.bounds
        js=np.where((lon>=a-.05)&(lon<=c+.05))[0]
        ii=np.where((lat>=b-.05)&(lat<=d+.05))[0]
        i,j=np.meshgrid(ii,js,indexing='ij');i=i.ravel();j=j.ravel()
        x,y=lon[j],lat[i]
        sh.prepare(poly)
        inside=sh.contains_xy(poly,x,y)
        k=sh.box(x-.05,y-.05,x+.05,y+.05)
        sub=sh.intersects(poly,k)
        full=sh.contains(poly,k)
        part=sub&~full
        w=full.astype(float);w[part]=sh.area(sh.intersection(poly,k[part]))/.01
        assert abs(w.sum()*.01/poly.area-1)<1e-7
        assert w.min()>=0 and w.max()<1+TOL and not np.any(inside&~sub)
        counts[i,j]+=inside
        sumw[i,j]+=w
        data[prov]=(i[sub],j[sub],inside[sub],w[sub])
        audit.append(dict(province=prov,中心落入=int(inside.sum()),交叠格数=int((w>0).sum()),折算格数=w.sum(),
                          多边形面积复算误差=abs(w.sum()*.01/poly.area-1),边界文件SHA256=digest(MAP)))
    assert counts.max()==1 and sumw.max()<1+1e-6,(counts.max(),sumw.max())
    export(pd.DataFrame(audit),'网格覆盖核对')
    return data
def build(wd=CACHE):
    wd=Path(wd)
    g=polygons()
    with h5py.File(wd/'ENE_2014.nc') as f:
        lat=f['lat'][:];lon=f['lon'][:]
    assert np.max(abs(lat-((np.arange(1800)+.5)/10-90)))<1e-8
    assert np.max(abs(lon-((np.arange(3600)+.5)/10-180)))<1e-8
    boxes=weights(lat,lon,g)
    names=['五类中心','五类交叠','含转化中心','含转化交叠']
    agg=[];manifest=[]
    for y in YEARS:
        summed={p:np.zeros(4) for p in g}
        for s in SECTORS:
            loc=wd/f'{s}_{y}.nc'
            with h5py.File(loc) as f:
                assert f.attrs['source'].decode().endswith('dataset_ghg2025')
                assert np.array_equal(lat,f['lat'][:]) and np.array_equal(lon,f['lon'][:])
                assert f['emissions'].attrs['units']==b'Tonnes'
                u=f['emissions'][:]
                assert u.shape==(1800,3600) and np.isfinite(u).all() and u.min()>=0
            manifest.append(dict(year=y,部门=s,来源=source(s),文件长度=loc.stat().st_size,
                                 CRC32=f'{zlib.crc32(loc.read_bytes()):08x}',SHA256=digest(loc)))
            for p,(i,j,ins,w) in boxes.items():
                vals=u[i,j].astype(float)/1e6
                both=np.array([ins@vals,w@vals])
                summed[p][2:]+=both
                if s!='REF_TRF':summed[p][:2]+=both
        for p,total in summed.items():
            assert total.min()>0
            agg.append([p,y,*total.tolist()])
    z=pd.DataFrame(agg,columns=KEY+names).sort_values(KEY)
    assert len(z)==270
    z.to_csv(wd/'内部核对.csv',encoding='utf-8-sig',float_format='%.17g',index=False)
    dump(pd.DataFrame(manifest),'网格文件校验',B)
    print('网格检查通过',len(manifest),'比值',((z.五类交叠/z.五类中心-1).abs()).quantile([.5,.95,1]).round(5).to_dict())
if __name__=='__main__':build(*sys.argv[1:])
