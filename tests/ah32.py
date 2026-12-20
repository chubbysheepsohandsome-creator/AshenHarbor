# player smoke (ashen-v56): 烟雾弹 ×2 supply → a contextual smoke button (only while you carry one) next to the frag button.
# 667/844/932 landscape with real CDP touch events:
#  - supply in stock → raid starts with 2 smokes, button shown, HUD line lists 烟雾弹 ×2; button on screen, >= 40 px, no overlap
#    (and >= 8 px gap) with any other visible touch button;
#  - hold: arc + grey 5 m ring, hint "烟雾弹 · 落点 N m", ✕ chip clear of every button; release: canister (kind smoke) thrown;
#    it pops on the ground within 1.5 m of the predicted ring; the cloud then blocks a sight line through it;
#  - last smoke used → button hidden; frag button still aims with the 7 m red ring and throws a frag;
#  - touch guide shows the smoke button dashed + labelled, restores it hidden on close; keyboard Y throws; no pageerror.
import asyncio,os,sys,math,json
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/sm'; MAP=os.environ.get('MAP','harbor')
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;});})()"
SPOT={'harbor':(0,-112,math.pi,0.12),'desert':(0,-60,math.pi,0.12)}[MAP]
BTN="""(id=>{const x=document.getElementById(id),r=x.getBoundingClientRect();const bad=[];let gap=1e9;
 if(getComputedStyle(x).display==='none')return {shown:false};
 for(const b of document.querySelectorAll('#touch .tbtn')){if(b===x)continue;const q=b.getBoundingClientRect();if(!q.width||getComputedStyle(b).display==='none'||getComputedStyle(b).visibility==='hidden')continue;
  if(q.left<r.right&&q.right>r.left&&q.top<r.bottom&&q.bottom>r.top)bad.push(b.id);
  const dx=Math.max(0,q.left-r.right,r.left-q.right),dy=Math.max(0,q.top-r.bottom,r.top-q.bottom);gap=Math.min(gap,Math.hypot(dx,dy));}
 return {shown:true,r:[r.left,r.top,r.width,r.height],bad,gap:Math.round(gap),W:innerWidth,H:innerHeight}})"""
ST="(()=>{const A=window.__ashfall,N=A.NAIM,P=A.PLAYER,u=N.ring?N.ring.material.uniforms.uA.value:null;return {on:N.on,kind:N.kind,n:N.n,dv:N.dots?N.dots.visible:false,rv:N.ring?N.ring.visible:false,rs:N.ring?N.ring.scale.x:0,rc:u?[u.r,u.g,u.b]:[],end:[N.end.x,N.end.y,N.end.z],smokes:P.smokes,frags:P.frags,nades:A.NADES.map(n=>n.kind),clouds:A.SMOKE.C.map(c=>[c.x,c.y,c.z]),hid:document.getElementById('tSmoke').hidden,meds:document.getElementById('meds').textContent}})()"
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(800):
    await pg.wait_for_timeout(50)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      print('  ','ok ' if c else 'FAIL',msg)
      if not c: ok=False
    for (w,h) in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      cdp=await ctx.new_cdp_session(pg)
      async def touch(kind,x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[] if kind in('touchEnd','touchCancel') else [{'x':x,'y':y,'id':1}]})
      await pg.goto(f'http://localhost:8765/index.html?map={MAP}');await pg.wait_for_timeout(5000)
      await pg.evaluate("(()=>{const A=window.__ashfall,g=A.store.get('gear',{});g.stock=Object.assign(g.stock||{},{sup_smoke:1});A.store.set('gear',g);})()")
      await pg.evaluate("document.getElementById('btnDeploy').click()")
      for _ in range(120):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("window.__ashfall.STATE.mode==='playing'"): break
      await pg.wait_for_timeout(1500)
      print(w,h)
      s=await pg.evaluate(ST)
      chk(s['smokes']==2 and not s['hid'] and '烟雾弹 ×2' in s['meds'],f'supply → 2 smokes, button shown, HUD "{s["meds"]}"')
      stock=await pg.evaluate("window.__ashfall.store.get('gear',{}).stock.sup_smoke")
      chk(stock==0,f'supply consumed (stock {stock})')
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;P.stam=1;A.SETTINGS.autoFire=false;})()")
      await pg.evaluate(PARK)
      # contextual buttons (搜索/处决, 护甲板) shown too, so the smoke button cannot sit where they pop up
      await pg.evaluate("for(const id of ['tInteract','tTakedown','tPlate']){const e=document.getElementById(id);e.dataset.sv=e.style.display;e.dataset.sh=e.hidden?'1':'';e.style.setProperty('display','flex','important');e.hidden=false;}")
      o=await pg.evaluate(BTN+"('tSmoke')"); R=o['r']
      await pg.evaluate("for(const id of ['tInteract','tTakedown','tPlate']){const e=document.getElementById(id);e.style.display=e.dataset.sv||'';e.hidden=!!e.dataset.sh;}")
      chk(R[0]>=0 and R[1]>=0 and R[0]+R[2]<=o['W'] and R[1]+R[3]<=o['H'] and min(R[2],R[3])>=40,f'smoke button on screen, >=40px {R}')
      chk(not o['bad'] and o['gap']>=8,f'smoke button overlaps nothing {o["bad"]}, gap {o["gap"]} px')
      sb=[R[0]+R[2]/2,R[1]+R[3]/2]
      x,z,yaw,pitch=SPOT
      await pg.evaluate(f"(()=>{{const A=window.__ashfall,P=A.PLAYER;P.pos.set({x},0,{z});P.vel.set(0,0,0);P.yaw={yaw};P.pitch={pitch};P.nadeCD=0;}})()")
      await wait_game(pg,0.6)
      await touch('touchStart',*sb); await wait_game(pg,0.4)
      s=await pg.evaluate(ST); ox=await pg.evaluate(BTN+"('tNadeX')")
      chk(s['on'] and s['kind']=='smoke' and s['dv'] and s['rv'] and abs(s['rs']-5)<0.01 and s['rc'][2]>0.7,f'hold: smoke arc ({s["n"]} dots) + grey 5 m ring {s["rs"]} {[round(c,2) for c in s["rc"]]}')
      chk(ox['shown'] and not ox['bad'],f'✕ chip clear of buttons {ox.get("bad")}')
      hint=await pg.evaluate("(()=>{const e=document.getElementById('nadeHint'),r=e.getBoundingClientRect();const bad=[];for(const q0 of document.querySelectorAll('#touch .tbtn')){const q=q0.getBoundingClientRect();if(!q.width||getComputedStyle(q0).display==='none')continue;if(r.left<q.right&&r.right>q.left&&r.top<q.bottom&&r.bottom>q.top)bad.push(q0.id)}return {t:e.innerText,hid:e.hidden,near:e.classList.contains('near'),r:[r.left,r.right],bad}})()")
      chk(not hint['hid'] and hint['t'].startswith('烟雾弹') and not hint['near'] and hint['r'][0]>=0 and hint['r'][1]<=w and not hint['bad'],f'hint "{hint["t"]}" on screen, over no button {hint["bad"]}')
      await pg.screenshot(path=f'{OUT}/aim_{w}.png')
      pred=s['end']
      await touch('touchEnd',0,0); await wait_game(pg,0.15)
      s2=await pg.evaluate(ST)
      chk(s2['smokes']==1 and 'smoke' in s2['nades'] and not s2['on'],'release throws a smoke canister')
      for _ in range(200):
        await pg.wait_for_timeout(40)
        c=await pg.evaluate("window.__ashfall.SMOKE.C.length")
        if c: break
      s3=await pg.evaluate(ST)
      d=math.dist(s3['clouds'][0],pred) if s3['clouds'] else 99
      chk(len(s3['clouds'])==1 and d<1.5,f'pops {d:.2f} m from the predicted ring')
      await wait_game(pg,3.2)
      await pg.screenshot(path=f'{OUT}/cloud_{w}.png')
      bl=await pg.evaluate("(()=>{const A=window.__ashfall,c=A.SMOKE.C[0],cp=A.camera.position,dx=c.x-cp.x,dz=c.z-cp.z;return [A.smokeBlocks(cp.x,cp.y,cp.z,c.x+dx,c.y+1.2,c.z+dz),A.smokeBlocks(cp.x,cp.y,cp.z,cp.x-dx,cp.y,cp.z-dz)]})()")
      chk(bl[0] and not bl[1],f'cloud blocks a line through it, not one away from it {bl}')
      # keyboard Y throws the last one → button hidden
      await pg.evaluate("window.__ashfall.PLAYER.nadeCD=0")
      await pg.keyboard.down('KeyY'); await wait_game(pg,0.3); kon=(await pg.evaluate(ST))['kind']; await pg.keyboard.up('KeyY'); await wait_game(pg,0.4)
      s4=await pg.evaluate(ST)
      chk(kon=='smoke' and s4['smokes']==0 and s4['hid'] and '烟雾弹' not in s4['meds'],'Y throws the last one, button hidden, HUD clean')
      # frag button unchanged
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.frags=1;P.nadeCD=0;for(const c of A.SMOKE.C)c.t=c.life-0.05;})()"); await wait_game(pg,0.3)
      fb=await pg.evaluate("(()=>{const r=document.getElementById('tFrag').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
      await touch('touchStart',*fb); await wait_game(pg,0.3); sf=await pg.evaluate(ST)
      chk(sf['on'] and sf['kind']=='frag' and abs(sf['rs']-7)<0.01 and sf['rc'][0]>0.9 and sf['rc'][2]<0.3,'frag button: frag aim, red 7 m ring')
      await touch('touchEnd',0,0); await wait_game(pg,0.15); sf2=await pg.evaluate(ST)
      chk(sf2['frags']==0 and sf2['nades'][-1:]==['frag'],'frag thrown')
      await wait_game(pg,3.3)
      # touch guide from pause: smoke button dashed + labelled, hidden again after
      await pg.evaluate("window.__ashfall.PLAYER.smokes=1"); await wait_game(pg,0.3)
      await pg.evaluate("(()=>{document.getElementById('tPause').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));})()"); await pg.wait_for_timeout(400)
      await pg.evaluate("window.__ashfall.PLAYER.smokes=0")
      await pg.evaluate("window.__ashfall.tgOpen()"); await pg.wait_for_timeout(500)
      g=await pg.evaluate("(()=>{const e=document.getElementById('tSmoke');const L=[...document.querySelectorAll('#tgLab .tgl')].map(x=>x.innerText);return {disp:getComputedStyle(e).display,ctx:e.classList.contains('tgctx'),lab:L.some(t=>t.startsWith('烟雾弹'))}})()")
      await pg.screenshot(path=f'{OUT}/guide_{w}.png')
      chk(g['disp']!='none' and g['ctx'] and g['lab'],f'guide shows smoke button dashed + labelled {g}')
      await pg.evaluate("window.__ashfall.tgClose()"); await pg.wait_for_timeout(300)
      hid=await pg.evaluate("document.getElementById('tSmoke').hidden")
      chk(hid==False,'guide restores the button state it found (shown at open)')
      chk(not errs,f'no pageerror {errs[:3]}')
      await ctx.close()
    await b.close()
  print('ALL PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
asyncio.run(main())
