# silent takedown (ashen-v36): creep up behind an unaware contractor -> red knife button (same spot as search) -> tap ->
# lunge, knife kill, quiet (nobody far away is alerted). Not offered face to face, in combat, against the boss or out of reach.
# 667/844/932 landscape, real touch tap, button size/overlap, frozen-phase screenshots; no pageerror.
import asyncio,os
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)][:int(os.environ.get('TDN','3'))]
OUT='/tmp/td'
SETUP="""(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;
 const L=A.ENEMIES.filter(e=>!e.dead&&!e.boss);L.forEach((e,i)=>{e.pos.set(P.pos.x+300+i*4,P.pos.y,P.pos.z+300);e.root.position.copy(e.pos);e.home.copy(e.pos);});
 for(const da of [0,0.5,-0.5,1,-1,1.5,-1.5,2,-2,2.6,-2.6,3.1]){const a=P.yaw+da,gx=-Math.sin(a),gz=-Math.cos(a),ey=P.pos.y+1.2;
   if(A.raycast(P.pos.x,ey,P.pos.z,gx,0,gz,6)!==Infinity)continue;if(A.raycast(P.pos.x,P.pos.y+0.4,P.pos.z,gx,0,gz,6)!==Infinity)continue;
   P.yaw=a;P.pitch=0;window.__dir={a,gx,gz,x:P.pos.x,y:P.pos.y,z:P.pos.z};break;}
 window.__L=L;return !!window.__dir})()"""
# put enemy i at distance d straight ahead, facing away (or toward), unaware
PLACE="""([i,d,face,state])=>{const A=window.__ashfall,P=A.PLAYER,D=window.__dir,e=window.__L[i];
 P.pos.set(D.x,D.y,D.z);P.vel.set(0,0,0);P.yaw=D.a;P.pitch=-0.05;
 window.__L.forEach((o,j)=>{if(j!==i&&Math.hypot(o.pos.x-D.x,o.pos.z-D.z)<40){o.pos.set(D.x+300+j*4,o.pos.y,D.z+300);o.root.position.copy(o.pos);o.home.copy(o.pos);if(!o.dead)o.state='guard';o.tgt=null;o.alert=0;o.seeT=0;}});
 e.pos.set(D.x+D.gx*d,D.y,D.z+D.gz*d);e.vel.set(0,0,0);e.root.position.copy(e.pos);e.home.copy(e.pos);e.guard=true;e.pts=[[e.pos.x,e.pos.z]];
 e.yaw=e.yawT=D.a+(face?Math.PI:0);e.root.rotation.y=e.yaw;e.state=state||'guard';e.alert=0;e.seeT=0;e.tgt=state==='combat'?A.LOCALT:null;e.nade=null;
 A.TD.chkT=0;return true}"""
STATUS="""(()=>{const A=window.__ashfall,TD=A.TD,b=document.getElementById('tTakedown'),s=document.getElementById('tInteract'),pr=document.getElementById('prompt');
 const r=b.getBoundingClientRect();return {cand:TD.cand?TD.cand.idx:-1,on:TD.on,btn:getComputedStyle(b).display!=='none',search:getComputedStyle(s).display!=='none',
 prompt:pr.hidden?'':pr.textContent,rect:[r.left,r.top,r.width,r.height]}})()"""
OVERLAP="""(()=>{const b=document.getElementById('tTakedown').getBoundingClientRect(),bad=[];
 for(const el of document.querySelectorAll('#touch .tbtn, #touch [id^=t]')){if(el.id==='tTakedown'||el.id==='tInteract')continue;const st=getComputedStyle(el);if(st.display==='none'||el.hidden||st.visibility==='hidden')continue;
  const r=el.getBoundingClientRect();if(!r.width)continue;if(r.left<b.right&&r.right>b.left&&r.top<b.bottom&&r.bottom>b.top)bad.push(el.id);}
 for(const id of ['prompt']){const el=document.getElementById(id);if(el.hidden)continue;const r=el.getBoundingClientRect();if(r.left<b.right&&r.right>b.left&&r.top<b.bottom&&r.bottom>b.top)bad.push(id);}
 return bad})()"""
async def wait(pg,s): await pg.evaluate(f"(async()=>{{const A=window.__ashfall,t0=A.TIME;while(A.TIME-t0<{s})await new Promise(r=>setTimeout(r,40));}})()")
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      if not c: ok=False;print('  FAIL',msg)
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      await ctx.add_init_script("try{localStorage.setItem('ashfall.settings',JSON.stringify({autoFire:false}))}catch(e){}")   # no touch auto-fire: the test fires on purpose only
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      if not await pg.evaluate(SETUP): print(w,'no clear lane');ok=False;await ctx.close();continue
      await pg.evaluate("window.__ashfall.INPUT.tCrouch=true")
      # negatives
      # (the combat case uses its own man: touch auto-fire shoots alerted enemies under the crosshair)
      for args,why in [([4,1.3,False,'combat'],'in combat'),([3,1.3,True,'guard'],'face to face'),([0,2.6,False,'guard'],'out of reach')]:
        await pg.evaluate(PLACE,args);await wait(pg,0.25);st=await pg.evaluate(STATUS)
        chk(st['cand']<0 and not st['btn'],f'offered {why} {st}')
        if os.environ.get('TDDBG'): print(why, await pg.evaluate("[window.__L.slice(0,5).map(e=>[e.idx,e.dead,e.state,Math.round(e.pos.x)]),document.getElementById('killfeed').innerText,window.__ashfall.WEAPON.shotN]"))
      await pg.evaluate("[3,4].forEach(i=>{const e=window.__L[i];e.pos.set(e.pos.x+250,e.pos.y,e.pos.z+250);e.root.position.copy(e.pos);e.home.copy(e.pos);e.state='guard';e.tgt=null;})")
      # boss
      bi=await pg.evaluate("(()=>{const A=window.__ashfall,b=A.ENEMIES.find(e=>e.boss&&!e.dead);if(!b)return -1;window.__L.push(b);return window.__L.length-1})()")
      if bi>=0:
        await pg.evaluate(PLACE,[bi,1.3,False,'guard']);await wait(pg,0.25);st=await pg.evaluate(STATUS);chk(st['cand']<0,'offered on boss')
        await pg.evaluate(f"(()=>{{const e=window.__L[{bi}];e.pos.set(e.pos.x+250,e.pos.y,e.pos.z+250);e.root.position.copy(e.pos);e.home.copy(e.pos);}})()")
      # creep in from 3.2 m crouched; he must not notice; button appears
      await pg.evaluate(PLACE,[0,3.2,False,'guard'])
      cr=await pg.evaluate("""(async()=>{const A=window.__ashfall,P=A.PLAYER,e=window.__L[0],t0=A.TIME;A.INPUT.tMoveY=-1;let d=0;
        while(A.TIME-t0<3&&!A.TD.cand)await new Promise(r=>requestAnimationFrame(r));A.INPUT.tMoveY=0;d=Math.hypot(e.pos.x-P.pos.x,e.pos.z-P.pos.z);
        const t1=A.TIME;while(A.TIME-t1<0.12)await new Promise(r=>requestAnimationFrame(r));return {t:+(t1-t0).toFixed(2),d:+d.toFixed(2)}})()""")
      st=await pg.evaluate(STATUS);appeared=st['btn']
      e0=await pg.evaluate("(()=>{const e=window.__L[0];return {state:e.state,seeT:+e.seeT.toFixed(2)}})()")
      chk(appeared,'button never appeared while creeping in');chk(e0['state']!='combat','noticed while creeping '+str(e0))
      st=await pg.evaluate(STATUS);print(w,h,'creep',cr,e0,st)
      chk('背后处决' in st['prompt'] and not st['search'],'prompt/search state')
      x,y,bw,bh=st['rect'];chk(bw>=44 and bh>=44 and x>=0 and y>=0 and x+bw<=w and y+bh<=h,'button size/inside screen')
      ov=await pg.evaluate(OVERLAP);chk(not ov,'button overlaps '+str(ov))
      await pg.screenshot(path=f'{OUT}/{w}_prompt.png')
      # a bystander 16 m away (facing away, out of sight) must stay calm after the quiet kill
      await pg.evaluate("(()=>{const A=window.__ashfall,D=window.__dir,f=window.__L[1];f.pos.set(D.x-D.gx*16,D.y,D.z-D.gz*16);f.root.position.copy(f.pos);f.home.copy(f.pos);f.guard=true;f.pts=[[f.pos.x,f.pos.z]];f.state='guard';f.alert=0;f.seeT=0;f.yaw=f.yawT=D.a+Math.PI;})()")
      # guards sway their view slowly; keep him looking away for the tap (the screenshot above took a while)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER,e=window.__L[0];e.yaw=e.yawT=Math.atan2(-(e.pos.x-P.pos.x),-(e.pos.z-P.pos.z));e.root.rotation.y=e.yaw;e.seeT=0;A.TD.chkT=0;})()");await wait(pg,0.1)
      await pg.evaluate("(()=>{window.__kf=[];new MutationObserver(()=>{const t=document.getElementById('killfeed').textContent;if(t)window.__kf.push(t)}).observe(document.getElementById('killfeed'),{childList:true,subtree:true})})()")
      await pg.touchscreen.tap(x+bw/2,y+bh/2)
      await wait(pg,0.05);on=await pg.evaluate("window.__ashfall.TD.on");chk(on,'tap did not start the takedown')
      if os.environ.get('TDDBG'): print(await pg.evaluate("(()=>{const A=window.__ashfall,e=window.__L[0];return [A.TD.on,A.TD.t,A.TD.n,!!A.TD.cand,A.takedownOK(e,A.PLAYER),e.state,document.elementFromPoint(%s,%s).id,document.elementFromPoint(%s,%s).tagName]})()"%(x+bw/2,y+bh/2,x+bw/2,y+bh/2)))
      await wait(pg,1.2)
      r=await pg.evaluate("""(()=>{const A=window.__ashfall,e=window.__L[0],f=window.__L[1];return {dead:e.dead,on:A.TD.on,kn:A.TD.kn.visible,feed:window.__kf.join('|'),bystander:f.state,
        dist:+Math.hypot(e.pos.x-A.PLAYER.pos.x,e.pos.z-A.PLAYER.pos.z).toFixed(2),kills:A.PLAYER.kills,gun:A.WEAPON.root.position.y.toFixed(3)}})()""")
      print('  kill',r)
      chk(r['dead'] and not r['on'] and not r['kn'],'kill / cleanup');chk('背后处决' in r['feed'],'killfeed');chk(r['bystander']!='combat','bystander alerted')
      # can shoot again afterwards
      fired=await pg.evaluate("(async()=>{const A=window.__ashfall,n=A.WEAPON.shotN;A.INPUT.tFire=1;const t0=A.TIME;while(A.TIME-t0<0.3)await new Promise(r=>setTimeout(r,40));A.INPUT.tFire=0;return A.WEAPON.shotN>n})()")
      chk(fired,'cannot fire after takedown')
      # frozen phases for screenshots on a fresh target
      await pg.evaluate(PLACE,[2,1.2,False,'guard']);await wait(pg,0.25)
      for k,nm in [(0.2,'ready'),(0.44,'thrust')]:
        await pg.evaluate(f"(()=>{{const A=window.__ashfall;A.TD.freeze={k};if(!A.TD.on)A.startTakedown(window.__L[2]);A.TD.t={k}*A.TD.dur;}})()")
        await wait(pg,0.35);await pg.screenshot(path=f'{OUT}/{w}_{nm}.png')
      vis=await pg.evaluate("window.__ashfall.TD.kn.visible");chk(vis,'knife not visible while frozen')
      await pg.evaluate("window.__ashfall.TD.freeze=-1");await wait(pg,1.0)
      r2=await pg.evaluate("(()=>{const A=window.__ashfall;return {dead:window.__L[2].dead,on:A.TD.on}})()");chk(r2['dead'] and not r2['on'],'second takedown '+str(r2))
      await pg.screenshot(path=f'{OUT}/{w}_after.png')
      print('  errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
