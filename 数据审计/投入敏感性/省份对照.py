from pathlib import Path
import pandas as pd,json
p=Path(__file__).resolve().parent
a=pd.read_csv(p/'各省逐年效率及名次.csv').query("year>=2014 and 口径.str.endswith('固定')",engine="python")
z=pd.read_csv(p/'十年均值排名.csv')
rows=[]
for rule in ('VRS','CRS'):
    t=a[a.口径.eq(rule+'_固定')]
    for k in 'BC':
        rows.append((rule+' · A → '+k,t[['province','year','A',k]].copy()))
    h=pd.read_csv(p/(rule+'就业替换_四年.csv'))
    rows.append((rule+' · 人口 → 就业',h.iloc[:,:4].copy()))
rows.insert(2,('A · VRS → CRS',pd.read_csv(p/'A规模假设比较.csv').iloc[:,:4].copy()))
db={}
for label,t in rows:
    t.columns=['省','年','原','新']
    packs={}
    for year,g in [('均分',t.groupby('省',as_index=False)[['原','新']].mean()),*t.groupby('年')]:
        g=g.copy()
        for k in ['原','新']:g[k+'名次']=g[k].rank(ascending=False)
        if year=='均分' and 'A →' in label:
            zz=z[z.口径.eq(label[:3]+'_固定')].set_index('province')
            assert (g['新名次']==g.省.map(zz[label[-1]+'均分排名'])).all()
        g['变动']=g.原名次-g.新名次
        g['分差']=g.新-g.原
        assert len(g)==g.省.nunique()==30 and g.notna().all().all()
        packs[str(year)]=g[['省','原','新','分差','原名次','新名次','变动']].values.tolist()
    db[label]=packs
html="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>30 省碳排放效率对照</title><style>
body{background:#f4f6f6;color:#152d39;margin:4vw auto;padding:0 4vw;max-width:960px;font:17px/1.55 'Times New Roman',SimSun}
h1{font-size:clamp(23px,4vw,34px);margin:0}p{font-size:16px}select,input{border:1px solid #91a7ae;background:white;padding:9px;font:inherit;color:inherit;border-radius:6px;max-width:95%}section{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0 10px}
label{display:grid;gap:3px;font-size:16px}#info{border-left:4px solid #087665;padding:8px 14px;background:#e4efec}
div{max-height:68vh;overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;background:white;text-align:right;font-variant-numeric:tabular-nums}
td,th{padding:8px 13px;border-bottom:1px solid #e5eaed}th{position:sticky;top:0;background:#183947;color:white}
tr:hover{background:#eaf3f7}th:first-child,td:first-child{text-align:left}button{color:inherit;background:none;border:0;cursor:pointer;font:inherit}
.up{color:#006759;background:#ddf2eb}.down{color:#993e1a;background:#ffeadf}footer{font-size:15px;color:#455e6c;margin-top:14px}
</style><h1>北京资本修订前的历史试验</h1><a href="../北京核查/各省效率修订.csv">查看修订后结果</a>
<p>A 沿用正式资本　 B 改用分层估算　 C 移除资本<br>VRS 允许规模报酬变化　 CRS 假设规模报酬不变</p>
<section><label>比较方案<select id="model"></select></label><label>时间<select id="time"></select></label>
<label>查找省份<input id="find" placeholder="例如 湖南" size="12"></label><label>排序<select id="sort"><option>原排名</option><option>新排名</option><option>名次移动最大</option><option>分差绝对值最大</option></select></label></section>
<p id="explain"></p><p id="info"></p><div><table><thead><tr><th>省份</th><th>原效率</th><th>新效率</th><th>效率差</th><th>原排名</th><th>新排名</th><th>名次提升</th></tr></thead><tbody></tbody></table></div>
<footer>正值表示名次上升。均分排名按各省期间平均效率从高到低排列。统计条覆盖全部 30 省，搜索只筛选明细。结果按未舍入的分数排序。</footer>
<script>
const db=DATA, $=s=>document.querySelector(s),m=$('#model'),t=$('#time'),q=$('#find'),s=$('#sort');
Object.keys(db).forEach(k=>m.add(new Option(k,k)));
function draw(){
 const a=db[m.value][t.value].slice(),sign=(x,n)=> (x>0?'+':'')+x.toFixed(n);
 const r=a.map(x=>Math.abs(x[6])), mean=r.reduce((a,b)=>a+b)/30;
 $('#info').textContent='平均移动 '+mean.toFixed(2)+' 位　　最大移动 '+Math.max(...r)+' 位　　移动至少 5 位的有 '+r.filter(x=>x>=5).length+' 省';
 a.sort([(x,y)=>x[4]-y[4],(x,y)=>x[5]-y[5],(x,y)=>Math.abs(y[6])-Math.abs(x[6]),(x,y)=>Math.abs(y[3])-Math.abs(x[3])][s.selectedIndex]);
 $('tbody').innerHTML=a.filter(x=>x[0].includes(q.value.trim())).map(x=>'<tr>'+x.map((v,i)=>'<td class="'+(i!=6||!v?'':v>0?'up':'down')+'">'+(i===3?sign(v,4):i===6?sign(v,0):i===1||i===2?v.toFixed(4):v)+'</td>').join('')+'</tr>').join('')||'<tr><td colspan="7">未找到该省份</td></tr>';
}
function reset(){
 let old=t.value,job=m.value.includes('就业');t.innerHTML='';
 t.add(new Option(job?'2020–2023 均分':'2014–2023 均分','均分'));
 Object.keys(db[m.value]).filter(x=>x!=='均分').forEach(y=>t.add(new Option(y,y)));
 t.value=db[m.value][old]?old:'均分';
 $('#explain').textContent=job?'两版均用 2020–2023 年四年全局参比，仅比较劳动代理。':'两版各用 2014–2021 年固定前沿。2022、2023 年仅用于回溯验证。';
 draw();
}
m.onchange=reset;t.onchange=s.onchange=q.oninput=draw;reset();
</script></html>"""
(p/'省份对照.html').write_text(html.replace('DATA',json.dumps(db,ensure_ascii=False,allow_nan=False)),encoding='utf-8')
print(len(db),sum(len(v)*30 for v in db.values()))

