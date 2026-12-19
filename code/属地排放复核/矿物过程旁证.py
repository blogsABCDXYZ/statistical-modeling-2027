"""以非金属矿物过程部门补充原五类网格。只保留校验值和诊断统计，不在项目中转存网格或省级加总数据。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'效率有效性'))
import 网格来源 as src
import 网格汇总 as geo
import pandas as pd,numpy as np,h5py,zlib
OUT=Path(__file__).resolve().parents[2]/'数据审计/属地排放复核'
def main():
    src.SECTORS[:]=['NMM']
    src.download()
    geo.export=lambda df,name:df.to_csv(OUT/(name+'.csv'),encoding='utf-8-sig',index=False)
    with h5py.File(src.CACHE/'ENE_2014.nc') as f:
        lat,lon=f['lat'][:],f['lon'][:]
    b=geo.weights(lat,lon,geo.polygons())
    records=[];logs=[]
    for year in src.YEARS:
        file=src.CACHE/f'NMM_{year}.nc'
        with h5py.File(file) as f:
            assert f.attrs['source'].decode().endswith('dataset_ghg2025')
            assert (lat==f['lat'][:]).all() and (lon==f['lon'][:]).all()
            assert f['emissions'].attrs['units']==b'Tonnes'
            u=f['emissions'][:]
            assert u.shape==(1800,3600) and np.isfinite(u).all() and u.min()>=0
        logs.append([year,src.source('NMM'),zlib.crc32(file.read_bytes()),geo.digest(file)])
        for p,(i,j,center,w) in b.items():
            a=u[i,j].astype(float)/1e6
            records.append([p,year,center@a,w@a])
    z=pd.DataFrame(records,columns=['province','year','矿物中心','矿物交叠'])
    assert len(z)==270 and not z.duplicated(['province','year']).any()
    print('核验通过',len(z),z.矿物中心.min(),z.矿物交叠.min())
    z.to_csv(src.CACHE/'矿物过程核对.csv',encoding='utf-8-sig',index=False)
    pd.DataFrame(logs,columns=['年份','归档','CRC32','SHA256']).to_csv(OUT/'非金属矿物网格校验.csv',encoding='utf-8-sig',index=False)
if __name__=='__main__':main()
