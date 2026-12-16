# grenade aim (ashen-v45): hold the grenade button → dotted arc + blast ring, drag to aim, release to throw, slide onto ✕ to cancel.
# 667/844/932 landscape with real CDP touch events:
#  - hold: arc dots + ring visible, ✕ chip shown, inside the screen, >= 44 px, no overlap with any other visible touch button;
#  - release: frag thrown; where it actually goes off is within 1.5 m of the predicted ring centre (open ground and bouncing off a wall);
#  - drag while holding turns the view; slide onto ✕ and release → no throw, frag count unchanged; pointercancel → no throw;
#  - quick tap still throws; no frags → nothing shown; keyboard T hold/release; no pageerror. Screenshots while aiming.
import asyncio,os,sys,math
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/na'; MAP=os.environ.get('MAP','harbor')
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;});})()"
SPOTS={'harbor':[(0,-112,math.pi,0.12),(30,-112,math.pi,0.05)],'desert':[(0,-60,math.pi,0.12),(0,-60,0,0.12)]}
OVL="""(()=>{const x=document.getElementById('tNadeX'),r=x.getBoundingClientRect();const bad=[];
 const hn=document.getElementById('nadeHint').getBoundingClientRect();
 for(const b of [x,...document.querySelectorAll('#touch .tbtn')]){const q0=b.getBoundingClientRect();if(b!==x&&q0.width&&getComputedStyle(b).display!=='none'&&hn.left<q0.right&&hn.right>q0.left&&hn.top<q0.bottom&&hn.bottom>q0.top)bad.push('hint/'+b.id);if(b===x)continue;const q=b.getBoundingClientRect();if(!q.width||getComputedStyle(b).display==='none'||getComputedStyle(b).visibility==='hidden')continue;
  if(q.left<r.right&&q.right>r.left&&q.top<r.bottom&&q.bottom>r.top)bad.push(b.id);}
 return {r:[r.left,r.top,r.width,r.height],bad,W:innerWidth,H:innerHeight,shown:getComputedStyle(x).display!=='none'}})()"""
ST="(()=>{const A=window.__ashfall,N=A.NAIM,P=A.PLAYER;return {on:N.on,n:N.n,dv:N.dots?N.dots.visible:false,rv:N.ring?N.ring.visible:false,end:[N.end.x,N.end.y,N.end.z],frags:P.frags,nades:A.NADES.length,yaw:P.yaw,over:N.over}})()"
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(600):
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
    for si,(w,h) in enumerate(SIZES):
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      cdp=await ctx.new_cdp_session(pg)
      async def touch(kind,x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[] if kind in('touchEnd','touchCancel') else [{'x':x,'y':y,'id':1}]})
      await pg.goto(f'http://localhost:8765/index.html?map={MAP}');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()")
      for _ in range(120):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("window.__ashfall.STATE.mode==='playing'"): break
      await pg.wait_for_timeout(1500)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;P.stam=1;A.SETTINGS.autoFire=false;P.frags=9;})()")
      await pg.evaluate(PARK)
      fb=await pg.evaluate("(()=>{const r=document.getElementById('tFrag').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
      print(w,h,'frag btn',fb)
      for ci,(x,z,yaw,pitch) in enumerate(SPOTS[MAP]):
        await pg.evaluate(f"(()=>{{const A=window.__ashfall,P=A.PLAYER;P.pos.set({x},0,{z});P.vel.set(0,0,0);P.yaw={yaw};P.pitch={pitch};P.nadeCD=0;}})()")
        await wait_game(pg,0.6)
        f0=(await pg.evaluate(ST))['frags']
        await touch('touchStart',*fb); await wait_game(pg,0.4)
        s=await pg.evaluate(ST); o=await pg.evaluate(OVL)
        chk(s['on'] and s['dv'] and s['rv'] and s['n']>=6,f'case {ci}: hold shows arc ({s["n"]} dots) + ring')
        R=o['r']
        chk(o['shown'] and R[0]>=0 and R[1]>=0 and R[0]+R[2]<=o['W'] and R[1]+R[3]<=o['H'] and min(R[2],R[3])>=44,f'✕ chip inside screen, >=44px {R}')
        chk(not o['bad'],f'✕ chip overlaps nothing {o["bad"]}')
        hint=await pg.evaluate("(()=>{const e=document.getElementById('nadeHint'),r=e.getBoundingClientRect();return {t:e.innerText,hid:e.hidden,near:e.classList.contains('near'),r:[r.left,r.top,r.right,r.bottom]}})()")
        dd=math.hypot(s['end'][0]-x,s['end'][2]-z)
        chk(not hint['hid'] and hint['near']==(dd<7) and hint['r'][0]>=0 and hint['r'][2]<=w and hint['r'][2]<=o['r'][0],f'hint "{hint["t"]}" (landing {dd:.1f} m)')
        await pg.screenshot(path=f'{OUT}/aim_{w}_{ci}.png')
        pred=s['end']
        await touch('touchEnd',0,0); await wait_game(pg,0.15)
        s2=await pg.evaluate(ST)
        chk(s2['frags']==f0-1 and s2['nades']>=1 and not s2['on'] and not s2['dv'],'release throws, arc hidden')
        last=None
        for _ in range(300):
          r=await pg.evaluate("(()=>{const N=window.__ashfall.NADES;return N.length?[N[0].p.x,N[0].p.y,N[0].p.z,N[0].fuse]:null})()")
          if r is None: break
          last=r; await pg.wait_for_timeout(30)
        d=math.dist(last[:3],pred) if last else 99
        chk(d<1.5,f'goes off {d:.2f} m from the predicted ring (fuse left {last[3] if last else -1:.2f})')
      # drag + cancel
      await pg.evaluate("(()=>{const P=window.__ashfall.PLAYER;P.nadeCD=0;})()"); await wait_game(pg,0.2)
      f0=(await pg.evaluate(ST))['frags']; y0=(await pg.evaluate(ST))['yaw']
      await touch('touchStart',*fb); await wait_game(pg,0.2)
      xr=(await pg.evaluate(OVL))['r']; cx,cy=xr[0]+xr[2]/2,xr[1]+xr[3]/2
      for k in range(1,9): await touch('touchMove',fb[0]+(cx-fb[0])*k/8,fb[1]+(cy-fb[1])*k/8); await pg.wait_for_timeout(30)
      await wait_game(pg,0.15)
      s=await pg.evaluate(ST)
      chk(abs(s['yaw']-y0)>0.05,f'dragging the held button turns the view (dyaw {s["yaw"]-y0:.2f})')
      hh=await pg.evaluate("document.getElementById('nadeHint').hidden")
      chk(s['over'] and not s['dv'] and not s['rv'] and hh,'over ✕: arc + hint hidden, chip highlighted')
      await pg.screenshot(path=f'{OUT}/cancel_{w}.png')
      await touch('touchEnd',0,0); await wait_game(pg,0.2)
      s=await pg.evaluate(ST)
      chk(s['frags']==f0 and not s['on'] and s['nades']==0 and await pg.evaluate("document.getElementById('nadeHint').hidden"),'release on ✕ cancels, frag kept')
      # pointercancel
      await touch('touchStart',*fb); await wait_game(pg,0.2)
      await touch('touchCancel',0,0); await wait_game(pg,0.2)
      s=await pg.evaluate(ST); chk(s['frags']==f0 and not s['on'],'touchcancel → no throw')
      # quick tap
      await pg.touchscreen.tap(*fb); await wait_game(pg,0.2)
      s=await pg.evaluate(ST); chk(s['frags']==f0-1 and not s['on'],'quick tap still throws')
      await wait_game(pg,3.4)
      # no frags
      await pg.evaluate("(()=>{const P=window.__ashfall.PLAYER;P.frags=0;P.nadeCD=0;})()")
      await touch('touchStart',*fb); await wait_game(pg,0.2)
      s=await pg.evaluate(ST); t=await pg.evaluate("document.getElementById('toasts').innerText")
      chk(not s['on'] and not s['dv'] and '没有手雷' in t,'no frags: no arc, toast')
      await touch('touchEnd',0,0); await wait_game(pg,0.1)
      if si==1:
        await pg.evaluate("(()=>{const P=window.__ashfall.PLAYER;P.frags=3;P.nadeCD=0;})()")
        await pg.keyboard.down('KeyT'); await wait_game(pg,0.3)
        s=await pg.evaluate(ST); chk(s['on'] and s['dv'],'keyboard T hold shows arc')
        await pg.keyboard.up('KeyT'); await wait_game(pg,0.15)
        s=await pg.evaluate(ST); chk(s['frags']==2 and not s['on'],'T release throws')
      chk(not errs,f'no pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAILED'); sys.exit(0 if ok else 1)
asyncio.run(main())
