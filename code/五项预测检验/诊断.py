"""事后误差解释专用。真实分项替换和组合子集只在主预测封存后计算，不参与模型选择。"""
from 共用 import *
import itertools
from math import comb
COLS=['预测'+f for f in TARGETS]
OBS=['核算'+f for f in TARGETS]
SELECT=DETAIL+['H','S']
def phi(arr):
    assert arr.shape==(32,)
    result=np.array([sum((arr[m+(1<<j)]-arr[m])/(5*comb(4,m.bit_count())) for m in range(32) if not m&(1<<j)) for j in range(5)])
    assert abs(result.sum()-arr[31]+arr[0])<1e-7
    return result
def one(yr):
    x=panel()
    ref=algo.peer(algo.cut(x,yr),yr).to_numpy()
    z=get('封存_预测量');z=z[z.year==yr].set_index(['province','方法']).sort_index()
    a=get('核算值与上期值');a=a[a.year==yr].set_index('province').sort_index()
    s=get('效率名次方向逐项');s=s[s.year==yr].set_index(['province','方法']).sort_index()
    rows=[];sh=[];parts=[]
    for p,r in a.iterrows():
        truth=r[OBS].to_numpy(float)
        actual=r.核算得分
        prior=s.loc[(p,'R'),'上年分']
        dr=sign(actual-prior).item()
        seq={m:z.loc[(p,m),COLS].to_numpy(float)for m in SELECT}
        lookup={}
        def evaluate(start,end):
            # 计算 32 个子集。仅输出边际分解和事后诊断，不对这些子集做最优组合筛选。
            vec=np.where(core.mask,end,start)
            raw=sbminput(vec);v=[]
            for u in raw:
                k=tuple(u)
                if k not in lookup:lookup[k]=core.sb(u,ref)
                v.append(lookup[k])
            return np.array(v)
        for m in SELECT:
            one=seq[m]
            vals=evaluate(truth,one)
            assert abs(vals[0]-actual)<1e-7 and abs(vals[31]-s.loc[(p,m),'预测得分'])<1e-7
            contrib=phi(vals)
            sh.append([p,yr,m,prior,actual,vals[31],dr,sign(vals[31]-prior).item(),vals[31]-actual,abs(vals[31]-actual),np.abs(contrib).sum(),np.abs(contrib).sum()-abs(vals[31]-actual),*contrib])
            for j,tg in enumerate(TARGETS):
                v=vals[31-(1<<j)];pred=vals[31];f=abs(pred-actual);b=abs(v-actual)
                dp=sign(pred-prior).item();dn=sign(v-prior).item()
                rows.append([p,yr,m,tg,dr,dp,dn,actual,pred,v,f,b,f-b,int(dr==dp),int(dr==dn),int((pred>1+EPS)!=(actual>1+EPS)),int((v>1+EPS)!=(actual>1+EPS))])
        for m in ['W','H','S','MR']:
            vals=evaluate(seq['R'],seq[m])
            err=abs(vals-actual)
            diff=phi(err)
            hit=phi((sign(vals-prior)==dr).astype(float))
            assert abs(vals[0]-s.loc[(p,'R'),'预测得分'])<1e-7 and abs(vals[-1]-s.loc[(p,m),'预测得分'])<1e-7
            parts.append([p,yr,m,dr,err[0],err[-1],err[-1]-err[0],*diff,*hit])
    return rows,sh,parts
def run():
    with ProcessPoolExecutor(max_workers=4) as ex:ar=list(ex.map(one,MAIN))
    rows,sh,parts=[list(itertools.chain.from_iterable(j)) for j in zip(*ar)]
    detail=pd.DataFrame(rows,columns=KEY+['方法','替回真实量','实际方向','原预测方向','事后方向','核算','原预测','事后得分','原误差','事后误差','误差减少','原命中','事后命中','原跨界','事后跨界'])
    save(detail,'单项替回真实值_仅诊断',QA)
    sh=pd.DataFrame(sh,columns=KEY+['方法','上年分','核算','预测','实际方向','预测方向','有符号分差','绝对分差','五项绝对贡献之和','抵消量']+TARGETS)
    save(sh,'得分误差五项精确分解',QA)
    cols=TARGETS+['命中改变'+t for t in TARGETS]
    parts=pd.DataFrame(parts,columns=KEY+['方法','实际方向','原岭绝对误差','组合绝对误差','误差增量']+cols)
    save(parts,'从稳健岭到组合_绝对误差差值分解',QA)
    t=parts.groupby('方法')[['原岭绝对误差','组合绝对误差','误差增量']+cols].mean().reset_index()
    save(t,'从稳健岭到组合_五项贡献')
    rs=[]
    for (m,tg),u in detail.groupby(['方法','替回真实量']):
        down=u[u.实际方向<0]
        rs.append([m,tg,u.原误差.mean(),u.事后误差.mean(),u.误差减少.mean(),u.原命中.sum(),u.事后命中.sum(),down.原命中.sum(),down.事后命中.sum(),((down.原命中==0)&(down.事后命中==1)).sum(),((down.原命中==1)&(down.事后命中==0)).sum(),u.原跨界.sum(),u.事后跨界.sum()])
    save(pd.DataFrame(rs,columns=['方法','替回真实量','原MAE','事后MAE','MAE减少','原命中','事后命中','原命中下降','事后命中下降','新增识别下降','原命中转为漏报','原跨界','事后跨界']),'替回真实量_误差与下降识别')
    c=[]
    for m,u in sh.groupby('方法'):
        c.append([m,*u[TARGETS].abs().mean(),u.五项绝对贡献之和.mean(),u.绝对分差.mean(),u.抵消量.mean(),1-u.绝对分差.sum()/u.五项绝对贡献之和.sum()])
    tab=pd.DataFrame(c,columns=['方法']+['绝对贡献'+v for v in TARGETS]+['绝对贡献总和均值','得分MAE','抵消量均值','总抵消比例'])
    save(tab,'误差抵消与绝对贡献')
    print(t.iloc[:,:9].round(7).to_string(index=False));print(tab.round(6).to_string(index=False))
import 预测 as algo
if __name__=='__main__':run()
