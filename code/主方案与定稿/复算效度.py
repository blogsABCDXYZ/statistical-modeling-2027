"""从正式面板重建有效性检验。保留历史脚本的独立求解、残差和一致性检验。"""
from 基准 import *
os.environ['SBM_AUDIT_OUTPUT']=str(OUT)
os.environ['SBM_AUDIT_GRID']='1'
sys.path.insert(0,str(HERE.parent/'效率有效性'))
import 基础 as model
from 网格来源 import CACHE
def data(name):
    folder=OUT/'核对输入' if name=='投入与排放边界' else OLD/'有效性复核/核对输入'
    return get(name,folder)
model.input_table=data
model.mainx=panel
model.HI=C_DIR
import 主对照 as main
import 边界与参照 as ref
import 分项对照 as pairs
import 计分与投影 as proj
import 效度旁证 as other
import 规模和旁证复核 as scale
import 碳能比与单项 as single
import 同升机制 as cases
import 名次核对 as compare
def rebuild():
    declare()
    with model.Pool(2) as pool:
        b=pd.concat(list(pool.map(main.model,model.SCALES)),ignore_index=True)
    main.check(b)
    src=get('共同前沿明细',C_DIR).set_index(['规模',*KEY]).sort_index()
    x=b.set_index(['规模',*KEY]).sort_index()
    assert x.index.equals(src.index)
    check(x[model.FORMS],src[model.FORMS])
    put(b,'主对照逐省年')
def tests():
    pairs.calc()
    pairs.more()
    proj.run()
def aux():
    assert fingerprint(CACHE/'内部核对.csv')=='def4763d924dfcd00a133ef4f40a6f1a11a041c5fceb284ae0794df90dd92b33'
    other.run()
    scale.run()
    # 旧模块曾按燃烧能耗给相关系数命名，此处实际传入的是总能耗与属地排放。
    label='能耗与碳能比年度分布'
    cov=get(label).rename(columns={'燃烧能耗排放秩相关':'能源消费总量与属地排放秩相关'})
    put(cov,label)
    single.base()
    single.links()
    cases.dominance()
    cases.example()
    cases.all_pairs()
    compare.analyze(get('共同前沿明细',A_DIR),'燃烧口径')
    print('参照、投影、计分、旁证及反转检验完成。')
if __name__=='__main__':
    if not __debug__: raise RuntimeError('需要启用断言')
    stages={'主测度':rebuild,'前沿':ref.run,'计分':tests,'效度':aux}
    for stage,action in stages.items():
        if len(sys.argv)==1 or stage in sys.argv:
            print('正在复算',stage,flush=True)
            action()
