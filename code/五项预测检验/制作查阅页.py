"""生成自含 HTML，无第三方脚本或网络请求。只读取已经计算好的结果。"""
from 共用 import *
def dataset():
    labels={m:LABEL[m]for m in SCORES}
    order=['R','M','MR','分均','S','MRT','W','H','T','L','Z','W18','H18','直预','沿分','旧分']
    data={'names':labels,'methods':order,'vars':TARGETS,'scores':{},'items':{},'summaries':{},'components':{}}
    p=panel().index.get_level_values(0).unique().tolist()
    data['provs']=p
    for f,years0 in [(OUT,list(MAIN)),(TEST,[2023])]:
        z=get('效率名次方向逐项',f).set_index(['year','方法','province']).sort_index()
        a=get('分项预测逐项',f).set_index(['year','方法','province','基础量']).sort_index()
        for y in years0:
            data['scores'][y]={}
            data['items'][y]={}
            for k in order:
                s=z.loc[(y,k)].loc[p]
                data['scores'][y][k]=s[['核算得分','预测得分','上年分','核算得分名次','预测得分名次','实际方向','预测方向','跨界误判']].astype(float).round(10).values.tolist()
                if k in METHODS:
                    d=a.loc[(y,k)].reindex(pd.MultiIndex.from_product([p,TARGETS],names=['province','基础量']))
                    assert len(d)==150 and d.绝对对数误差.notna().all()
                    data['items'][y][k]=d.绝对对数误差.to_numpy().reshape(30,5).round(8).tolist()
        for b,g,idx in [('四类表现汇总','逐年效率排名方向','summaries'),('基础量误差','逐年基础量误差','components')]:
            table=get(g,f);groups={y:v for y,v in table.groupby('预测年')}
            if f==OUT:groups[0]=get(b,f)
            for y,sub in groups.items():
                if idx=='summaries':
                    v=sub.set_index('方法').loc[order+['全升'],['MAE','名次MAE','方向准确率','下降判对','下降数','误报下降','样本','判对数','平衡准确率','上升数']]
                    for k in ['旧分','沿分']:v.loc[k,['方向准确率','下降判对','误报下降','判对数','平衡准确率']]=np.nan
                else:
                    v=sub.pivot(index='方法',columns='基础量',values='平均绝对对数误差')[TARGETS]
                data[idx][int(y)]={k:[None if pd.isna(c)else round(float(c),10)for c in row]for k,row in v.iterrows()}
    return data
def run():
    tmpl=(HERE/'查阅模板.html').read_text('utf-8-sig')
    js=json.dumps(dataset(),ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')
    assert tmpl.count('/*__数据__*/')==1
    (D/'省级预测查阅.html').write_text(tmpl.replace('/*__数据__*/',js),encoding='utf-8')
    print('查阅页已生成')
if __name__=='__main__':run()
