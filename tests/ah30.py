# v54 touch controls guide: open from 操作说明 on 3 phone sizes (menu + paused in a raid, default + a custom layout);
# every visible touch button gets a label; no label overlaps a button, another label, a zone caption or the title; all on screen;
# taps on the guide never reach the buttons underneath; a tap closes it and restores the previous screen; no pageerror.
# (v56: default-layout leader limit 40 → 100 px: the contextual smoke button sits in the crowded bottom-right row on 667)
import asyncio,sys,os,json
from playwright.async_api import async_playwright
U=os.environ.get('AH','http://localhost:8765/index.html')
CHK="""(()=>{const o=__ashfall.tgLayout();const bad=[];const ov=(a,b)=>a.l<b.r-0.5&&a.r>b.l+0.5&&a.t<b.b-0.5&&a.b>b.t+0.5;
const boxes=[...o.lab.map(x=>['lab:'+x.id,x]),...o.zone.map(x=>['zone:'+x.id,x]),['title',o.title]];
for(const [n,r] of boxes){if(r.l<0||r.t<0||r.r>o.W||r.b>o.H)bad.push(n+' off');for(const b of o.btn)if(ov(r,b))bad.push(n+' x btn '+b.id);}
for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++)if(ov(boxes[i][1],boxes[j][1]))bad.push(boxes[i][0]+' x '+boxes[j][0]);
const miss=o.btn.filter(b=>!o.lab.find(l=>l.id===b.id)).map(b=>b.id);
const far=o.lab.map(l=>{const b=o.btn.find(x=>x.id===l.id);const dx=Math.max(0,b.l-l.r,l.l-b.r),dy=Math.max(0,b.t-l.b,l.t-b.b);return Math.hypot(dx,dy)}).reduce((a,b)=>Math.max(a,b),0);
return JSON.stringify({n:o.btn.length,lab:o.lab.length,bad,miss,far:Math.round(far)})})()"""
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for W,H in [(667,375),(844,390),(932,430)]:
      for custom in [False,True]:
        ctx=await b.new_context(viewport={'width':W,'height':H},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
        if custom: await pg.add_init_script("localStorage.setItem('ashfall.touchLayout',JSON.stringify({v:1,b:{tFire:[-30,-40,1.3],tReload:[-20,10,1.2],tFrag:[40,30,1],tHeal:[0,0,1.25]},op:0.6}))")
        await pg.goto(U);await pg.wait_for_timeout(5000)
        tag=f'{W}{"c" if custom else ""}'
        # menu → help → guide
        await pg.tap('#btnHelp');await pg.wait_for_timeout(400)
        vis=await pg.evaluate("!document.getElementById('tgRow').hidden")
        await pg.tap('#btnTGuide');await pg.wait_for_timeout(500)
        r=json.loads(await pg.evaluate(CHK)); ok=vis and not r['bad'] and not r['miss'] and r['lab']>=15 and r['far']<=(200 if custom else 100)
        await pg.screenshot(path=f'/tmp/ah30_{tag}_menu.png')
        # a tap right on the fire button must not fire / must only close
        fb=await pg.evaluate("(()=>{const r=document.getElementById('tFire').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
        await pg.touchscreen.tap(fb[0],fb[1]);await pg.wait_for_timeout(400)
        st=await pg.evaluate("JSON.stringify({open:__ashfall.TGUIDE.open,help:!document.getElementById('help').hidden,touch:document.getElementById('touch').hidden,tf:__ashfall.INPUT.tFire,cls:document.body.className})")
        s1=json.loads(st); ok=ok and not s1['open'] and s1['help'] and s1['touch'] and s1['tf']==0 and 'tguide' not in s1['cls']
        print(tag,'menu',r,s1['open'],s1['help'],s1['touch'],s1['tf'])
        await pg.evaluate("document.getElementById('helpClose').click()");await pg.wait_for_timeout(300)
        # in a raid: pause → help → guide
        await pg.evaluate("document.getElementById('btnDeploy').click()")
        await pg.wait_for_function("__ashfall.STATE.mode==='playing'",timeout=40000);await pg.wait_for_timeout(1500)
        await pg.evaluate("__ashfall.pause()");await pg.wait_for_timeout(400)
        await pg.evaluate("document.getElementById('btnHelp2').click()");await pg.wait_for_timeout(300)
        await pg.tap('#btnTGuide');await pg.wait_for_timeout(500)
        r2=json.loads(await pg.evaluate(CHK)); ok=ok and not r2['bad'] and not r2['miss'] and r2['far']<=(200 if custom else 100)
        await pg.screenshot(path=f'/tmp/ah30_{tag}_raid.png')
        await pg.keyboard.press('Escape');await pg.wait_for_timeout(300)
        s2=json.loads(await pg.evaluate("JSON.stringify({open:__ashfall.TGUIDE.open,help:!document.getElementById('help').hidden,mode:__ashfall.STATE.mode,touch:document.getElementById('touch').hidden,plate:document.getElementById('tPlate').hidden})"))
        ok=ok and not s2['open'] and s2['help'] and s2['mode']=='paused' and s2['touch']
        print(tag,'raid',r2,s2)
        ok=ok and not errs
        if errs: print('ERR',errs[:3])
        print(tag,'PASS' if ok else 'FAIL'); fails+=0 if ok else 1
        await ctx.close()
    await b.close()
  print('ALL PASS' if not fails else f'{fails} FAIL'); sys.exit(1 if fails else 0)
asyncio.run(main())
