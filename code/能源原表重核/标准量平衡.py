"""按表头识别 2024 版《中国能源统计年鉴》分地区标准量表。各省用消费量合计，保留平衡差额。"""
from 核读 import CN,SRC,readxls,hashlib
import re,pandas as pd,numpy as np
def main():
    raw=readxls(sorted(CN.glob('N2026030239*.xls')))
    rec=[]
    for fn,lines in raw.items():
        seq=lines.split('>>CNKI')[0].splitlines()
        found=re.search(r'(6-(\d+))\s*([\u4e00-\u9fff]+?)能源平衡表[（(]标准量[)）]-2023',seq[1])
        if not found:continue
        table,i,prov=found.groups()
        rows={int(r.split('\t')[0]):r.split('\t')[1:] for r in seq if '\t' in r and r.split('\t')[0].isdigit()}
        assert '万吨标准煤' in rows[3][0] and '发电煤耗' in rows[5][2],fn
        v={}; index={6:'可供',11:'加工转换',15:'回收能',16:'损失量',17:'终端消费',20:'原料',28:'平衡差额',29:'消费量合计'}
        for n,col in index.items():
            assert col in rows[n][0].replace(' ',''),(prov,n,col,rows[n][0])
            cell=rows[n][2].strip().replace(',','')
            v[col]=float(cell) if cell else np.nan
        assert v['消费量合计']>0 and v['终端消费']>0 and np.isfinite(v['加工转换']),prov
        # 空白不写回零。只在复算时按表中列示项目合计，同时保留原空栏。
        supply=v['可供']-np.nansum([v['平衡差额']])
        cons=v['终端消费']+v['损失量']-v['加工转换']-np.nansum([v['回收能']])
        rec.append(dict(province=prov,year=2023,表号=table,印刷页=224+int(i),知网编号=fn[:-4],单元格='C29',
                        **v,消费侧复算=cons,供给侧复算=supply,消费侧尾差=cons-v['消费量合计'],供给侧尾差=supply-v['消费量合计'],
                        SHA256=hashlib.sha256((CN/fn).read_bytes()).hexdigest()))
    frame=pd.DataFrame(rec).sort_values('印刷页')
    frame['核读方式']='知网年鉴Excel'
    web=pd.read_csv(SRC/'标准量在线核读.txt',sep=' ')
    web['year']=2023
    web['表号']='6-'+(web.印刷页-224).astype(str)
    web['核读方式']='知网年鉴指标逐行'
    web['单元格']='七.消费量合计/发电煤耗计算法'
    web['消费侧复算']=web.终端消费+web.损失量.fillna(0)-web.加工转换-web.回收能
    web['供给侧复算']=web.可供-web.平衡差额.fillna(0)
    for k in ['消费侧','供给侧']:
        web[k+'尾差']=web[k+'复算']-web.消费量合计
    for _,z in web[web.province.isin(frame.province)].iterrows():
        row=frame[frame.province.eq(z.province)].iloc[0]
        for k in ['印刷页','可供','加工转换','回收能','损失量','终端消费','原料','平衡差额','消费量合计']:
            assert pd.isna(z[k]) or z[k]==row[k], (z.province,k,z[k],row[k])
    frame=pd.concat([frame,web[~web.province.isin(frame.province)]]).sort_values('印刷页')
    assert sorted(frame.印刷页)==list(range(225,255))
    eps=pd.read_csv(SRC/'EPS2023预览.txt',sep=' ')
    frame=frame.merge(eps,on='province',how='left',validate='1:1')
    frame['知网减EPS']=frame.消费量合计-frame.EPS标准量
    assert len(frame)==len(eps)==30 and frame.知网减EPS.eq(0).all()
    assert frame.供给侧尾差.abs().max()<1e-7 and frame.消费侧尾差.abs().max()<.020001
    assert frame.消费侧尾差.notna().all() and frame.供给侧尾差.notna().all()
    frame['复核说明']=np.select([frame.损失量.isna(),frame.平衡差额.isna()],
                                 ['未见单列损失量，按列示项复算，不向数据库填零','未列平衡差额，供给与消费直接核对'],'两侧核对')
    frame.to_csv(SRC/'标准量平衡复算.csv',encoding='utf-8-sig',index=False,float_format='%.2f')
    print('取得',len(frame),'个省，最大绝对差',frame[['消费侧尾差','供给侧尾差']].abs().max().round(3).to_dict())
    print(frame.loc[frame[['消费侧尾差','供给侧尾差']].abs().max(axis=1)>.025,['province','消费量合计','消费侧尾差','供给侧尾差']].to_string(index=False))
    assert not frame.province.duplicated().any()
if __name__=='__main__':main()
