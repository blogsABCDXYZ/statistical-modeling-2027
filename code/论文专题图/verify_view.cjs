// 在临时浏览器上下文中只渲染本地成品，不读取日常用户配置，不向网络发出请求。
// node verify_view.cjs 图集目录 一个全新的检查目录 [--svg|--html]
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {createHash} = require('node:crypto');
const {chromium} = require('playwright-core');
const [root, out, only] = process.argv.slice(2);
const assert = require('node:assert/strict');
const clean = (v) => Math.round(v*100)/100;
if(!root || !out || fs.existsSync(out)) throw Error('须指定图集目录和独立的新输出目录');
fs.mkdirSync(out,{recursive:true});
const results = {svg:[],html:[],pages:[],errors:[],external:[]};
async function checkSVG(page, mode, name) {
    const filename=path.join(root,mode+'矢量',name);
    const svg=fs.readFileSync(filename,'utf8').split(/(?=<svg )/).at(-1);
    const width=mode==='论文'?960:1152;
    await page.setViewportSize({width:width,height:790});
    await page.setContent('<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><style>body{margin:0;background:white}svg{display:block;width:100%;height:auto}</style><body>'+svg+'</body></html>');
    const values = await page.evaluate(async()=>{
        await document.fonts.ready;
        const box = document.querySelector('svg').getBoundingClientRect();
        const nodes=[...document.querySelectorAll('text')];
        const data=nodes.map(n=>{
            const b=n.getBoundingClientRect();
            return {s:n.textContent,x:b.x,y:b.y,r:b.right,b:b.bottom,f:getComputedStyle(n).fontFamily};
        });
        const badFont=data.filter(z=>!z.f.includes('SimSun')||!z.f.includes('Times New Roman')).length;
        const outside=data.filter(z=>z.x<0||z.y<0||z.r>box.width||z.b>box.height);
        const overlaps=[];
        for(let i=0;i<data.length;i++)for(let j=i+1;j<data.length;j++){
            const a=data[i],b=data[j];
            const dx=Math.min(a.r,b.r)-Math.max(a.x,b.x);
            const dy=Math.min(a.b,b.b)-Math.max(a.y,b.y);
            if(dx>.7&&dy>.7) overlaps.push([a.s,b.s,Math.round(dx*10)/10,Math.round(dy*10)/10]);
        }
        return {n:nodes.length,badFont,outside,overlaps,width:box.width,height:box.height};
    });
    values.height=clean(values.height);
    if(values.outside.length||values.overlaps.length||values.badFont)console.log(mode,name,JSON.stringify(values).slice(0,340));
    await page.locator('svg').screenshot({path:path.join(out,mode+name.slice(0,2)+'.png')});
    results.svg.push({mode,name,...values});
}
async function checkHTML(page) {
    await page.goto(pathToFileURL(path.resolve(root,'组会放映.html')).href);
    const decoded=async()=>page.evaluate(async()=>{
        const p=document.getElementById('plate');
        await p.decode();
        return {number:Number(p.dataset.page),width:p.naturalWidth,height:p.naturalHeight,
            alt:p.alt,notes:document.getElementById('lead').textContent};
    });
    for(let i=1;i<=13;i++) {
        const slide=await decoded();
        assert.equal(i,slide.number);
        assert(slide.notes.length>28&&slide.alt.length>25);
        assert.equal(slide.width,3200);assert.equal(slide.height,1800);
        await page.keyboard.press('t');
        assert(await page.locator('#datawin').isVisible());
        const n=await page.locator('#grid tbody tr').count();
        assert.equal(n,[8,2,30,9,30,7,5,18,18,5,8,5,6][i-1]);
        const cols=await page.locator('#grid thead th').count();
        assert.equal(await page.locator('#grid tbody td').count(),n*cols);
        if(i===8||i===12)await page.screenshot({path:path.join(out,'查数'+i+'.png')});
        await page.locator('#datawin button.close').click();
        const [d]=await Promise.all([page.waitForEvent('download',{timeout:5000}),page.locator('#download').click()]);
        const physical=path.join(root,'讲解图',d.suggestedFilename());
        const digest=p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex');
        const h=digest(await d.path());
        assert.equal(h,digest(physical));
        results.pages.push({i,n,cols,download:d.suggestedFilename(),sha256:h});
        if(i<13)await page.keyboard.press('ArrowRight');
    }
    await page.keyboard.press('ArrowRight');
    assert.equal((await decoded()).number,13);
    await page.keyboard.press('Home');
    assert.equal((await decoded()).number,1);
    await page.keyboard.press('End');
    await page.keyboard.press('ArrowLeft');
    assert.equal((await decoded()).number,12);
    await page.locator('#map').click();
    await page.locator('#choose [data-to="8"]').click();
    assert.equal((await decoded()).number,8);
    await page.locator('#notes').click();
    assert(await page.locator('#help').isVisible());
    for(const [width,height] of [[1440,900],[1280,720],[900,680],[390,844],[844,390],[320,667]]){
        await page.setViewportSize({width,height});
        await page.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(r))});
        const size=await page.evaluate(()=>{
            const side=document.documentElement, stage=document.getElementById('plate');
            const r=stage.getBoundingClientRect();
            const items=['prev','next','map','notes','full','count'].map(id=>document.getElementById(id))
                .filter(z=>z&&z.getBoundingClientRect().width>0).map(z=>z.getBoundingClientRect().right);
            return {page:side.scrollWidth,box:[r.left,r.top,r.right,r.bottom].map(Math.round),
                    controls:Math.max(...items),h:side.scrollHeight};
        });
        assert(size.page<=width+1 && size.box[0]>=-1 && size.box[2]<=width+1 && size.controls<=width+1,JSON.stringify([width,height,size]));
        results.html.push({width,height,...size});
        await page.screenshot({path:path.join(out,'预览'+width+'.png'),fullPage:true});
    }
    await page.setViewportSize({width:1280,height:800});
    await page.keyboard.press('n');
    assert(!await page.locator('#help').isVisible());
    await page.keyboard.press('Home');
    await page.screenshot({path:path.join(out,'放映首页.png')});
    await page.keyboard.press('m');
    await page.screenshot({path:path.join(out,'放映目录.png')});
    await page.keyboard.press('Escape');
    await page.locator('#next').click();
    assert.equal((await decoded()).number,2);
    await page.locator('#prev').click();
    assert.equal((await decoded()).number,1);
    await page.locator('#full').click();
    await page.waitForFunction(()=>!!document.fullscreenElement,null,{timeout:4000});
    await page.keyboard.press('ArrowRight');
    assert.equal((await decoded()).number,2);
    await page.keyboard.press('f');
    await page.waitForFunction(()=>!document.fullscreenElement,null,{timeout:4000});
    await page.reload();
    assert.equal((await decoded()).number,2);
    results.controls='13 张解码、下载字节、13 张查数表、顺序与边界、按钮、键盘、目录选择、讲解提示、全屏切换与页码恢复通过';
    const mobile=await page.context().browser().newContext({viewport:{width:390,height:844},hasTouch:true,isMobile:true,offline:true});
    const phone=await mobile.newPage();
    await phone.goto(pathToFileURL(path.resolve(root,'组会放映.html')).href);
    await phone.waitForSelector('#plate');
    await phone.evaluate(()=>document.getElementById('plate').decode());
    const cdp=await mobile.newCDPSession(phone);
    for (const [type,x] of [['touchStart',320],['touchMove',242],['touchMove',130],['touchEnd',0]]){
        await cdp.send('Input.dispatchTouchEvent',{type,touchPoints:x?[{x,y:180}]:[]});
    }
    await phone.waitForFunction(()=>document.querySelector('#plate').dataset.page==='2',null,{timeout:3500});
    assert(await phone.locator('#help').isVisible());
    results.touch='模拟触屏左滑至第 2 页，竖屏默认展开讲解';
    await phone.evaluate(()=>document.querySelector('#plate').decode());
    // 不留人为间隔，刻意测试快速滑动后立即查数。
    await phone.locator('#data').tap();
    await phone.locator('#datawin[open]').waitFor({state:'visible',timeout:2500});
    await phone.screenshot({path:path.join(out,'小屏查数.png')});
    assert(await phone.locator('#datawin').isVisible());
    await phone.locator('#datawin .close').tap();
    await phone.locator('#datawin').waitFor({state:'hidden',timeout:2500});
    results.touch+='，滑动后立即查数、关闭成功';
    await mobile.close();
}
(async()=>{
    const browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL||'msedge',headless:true,
        args:['--disable-background-networking','--disable-sync','--disable-default-apps','--disable-extensions']});
    try {
        results.browser=browser.version();
        const ctx=await browser.newContext({viewport:{width:1280,height:800},offline:true,deviceScaleFactor:1});
        const page=await ctx.newPage();
        page.on('pageerror',e=>results.errors.push(String(e)));
        page.on('request',rq=>{if(/^https?:/.test(rq.url()))results.external.push(rq.url().split('/')[2])});
        if(only!='--html'){
            for(const m of ['论文','讲解']){
                const names=fs.readdirSync(path.join(root,m+'矢量')).filter(f=>f.endsWith('.svg')).sort();
                for(const n of names)await checkSVG(page,m,n);
            }
        }
        if(only!='--svg')await checkHTML(page);
        assert.equal(results.errors.length+results.external.length,0);
        results.svgReview=results.svg.filter(s=>s.badFont+s.outside.length+s.overlaps.length).length;
        console.log('SVG',results.svg.length,'需查看',results.svgReview,'HTML 版面',results.html.length);
    } finally {
        fs.writeFileSync(path.join(out,'浏览器检查.json'),JSON.stringify(results,null,2)+'\n');
        await browser.close();
    }
})().catch(e=>{console.error(e);process.exitCode=1});
