"""使用 Ember 的省级发电份额与估算强度，不用其重建能源清单。"""
from 基础 import *
from io import BytesIO
URL='https://files.ember-energy.org/public-downloads/generation/outputs/release_chn_subnational_generation_yearly.csv'
SITE='https://ember-energy.org/data/china-electricity-data/'
def build(path=None):
    if path:raw=Path(path).read_bytes()
    else:
        import requests
        r=requests.get(URL,timeout=60);r.raise_for_status();raw=r.content
    h=hashlib.sha256(raw).hexdigest()
    df=pd.read_csv(BytesIO(raw))
    code=dict(zip('AH BJ CQ FJ GS GD GX GZ HI HE HL HA HB HN NM JS JX JL LN NX QH SN SD SH SX SC TJ XJ YN ZJ'.split(),
                  '安徽 北京 重庆 福建 甘肃 广东 广西 贵州 海南 河北 黑龙江 河南 湖北 湖南 内蒙古 江苏 江西 吉林 辽宁 宁夏 青海 陕西 山东 上海 山西 四川 天津 新疆 云南 浙江'.split(),strict=True))
    assert set(code.values())==set(frame().province)
    d=df.loc[df.Year.between(2014,2022)&df['Province code'].isin(code)].copy()
    d['province']=d['Province code'].map(code);d['year']=d.Year
    assert (d.Province.eq('Shanxi')==d.province.eq('山西')).all() and (d.Province.eq('Shaanxi')==d.province.eq('陕西')).all()
    def sub(f):
        y=d[d['Electricity source']==f].set_index(KEY).sort_index()
        assert len(y)==270 and y.index.is_unique
        return y
    a=sub('Total generation')
    z=a[['Province','Province code','Generation (TWh)','Emissions (MtCO2e)','Emissions intensity (gCO2e/kWh)']].copy()
    z.columns=['英文','代码','发电TWh','发电MtCO2e','发电强度gCO2e每kWh']
    for k,label in [('Clean','清洁'),('Fossil','化石'),('Coal','煤'),('Renewables','可再生')]:
        t=sub(k)
        z[label+'发电占比百分数']=t['Share of generation (%)']
        z[label+'电量TWh']=t['Generation (TWh)']
    assert z.notna().all().all() and (z.发电TWh>0).all()
    assert abs(z.清洁电量TWh+z.化石电量TWh-z.发电TWh).max()<.01
    assert abs(z.清洁发电占比百分数+z.化石发电占比百分数-100).max()<.012
    assert abs(z.发电MtCO2e-z.发电强度gCO2e每kWh*z.发电TWh/1000).max()<.003
    print('Ember',h,'省年',len(z))
    dump(z.reset_index(),'发电对照逐省年',B)
    dump(pd.DataFrame([dict(出处=SITE,文件=URL,取数版本SHA256=h,窗口='2014—2022',记录数=len(z))]),'发电对照来源',B)
if __name__=='__main__':build(*sys.argv[1:])
