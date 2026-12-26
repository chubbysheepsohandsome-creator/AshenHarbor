# ah44: rain on a hot barrel (v68). 667/844/932 harbour in forced rain + 844 harbour dry + 844 desert:
#  A. rain, out in the open (no roof over the camera): heatWet() true. Hold the real touch fire button (CDP touch on #tFire)
#     for a K7 magazine; after release the wisps are steam (live particles above the muzzle, light, rising), sizzle ticks
#     (HEAT.hissN) and drop puffs (HEAT.steamN) happen, none while firing; screenshot.
#  B. rain, under a roof (acouAt in ≥ 1, v58 roof map above head): heatWet() false; a hot barrel makes plain grey wisps, no
#     sizzle; it cools at the dry rate (rain outside cools 1.5× faster).
#  C. dry harbour and desert: heatWet() false, no sizzle after a hot barrel. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah44';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
async def touch(cdp,typ,x,y):
  pts=[] if typ=='touchEnd' else [{'x':x,'y':y,'id':7,'radiusX':6,'radiusY':6,'force':1}]
  await cdp.send('Input.dispatchTouchEvent',{'type':typ,'touchPoints':pts})
LIVE="""(()=>{const A=__ashfall,S=A.FX_SMOKE,L=A.HEAT.last;if(!L)return [0,0];let n=0,c=0;for(const p of S.P){if(p.life>0&&Math.hypot(p.x-L.x,p.z-L.z)<0.6&&p.y>L.y-0.02&&p.y<L.y+0.9&&p.vy>0.1){n++;c+=p.r}}return [n,n?c/n:0]})()"""
FIND="""(()=>{const A=__ashfall;let roof=null,open=null;
 for(let x=-128;x<128;x+=1.3)for(let z=-128;z<128;z+=1.3){const g=A.groundAt(x,z,2.5);if(!(g>-0.2&&g<0.4))continue;
  if(!A.spotFree(x,z,0.45,g+0.1,g+1.8))continue;
  if(!roof&&A.acouAt(x,g+1.55,z).in>=1&&A.wxRoofAt(x,z)>g+2.2)roof={x,z,g};
  if(!open&&A.wxRoofAt(x,z)<0.05&&A.acouAt(x,g+1.55,z).in===0)open={x,z,g};
  if(roof&&open)return {roof,open};}
 return {roof,open}})()"""
PLACE="(s)=>{const P=__ashfall.PLAYER;P.pos.set(s.x,s.g,s.z);P.vel&&P.vel.set(0,0,0);P.pitch=0.12}"
async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    RUNS=[('667',667,375,'harbor',True),('844',844,390,'harbor',True),('932',932,430,'harbor',True),('844dry',844,390,'harbor',False),('844d',844,390,'desert',False)]
    if os.environ.get('ONLY'): RUNS=[r for r in RUNS if r[0] in os.environ['ONLY'].split(',')]
    for name,w,h,mp,rain in RUNS:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      cdp=await ctx.new_cdp_session(pg)
      await pg.goto(URL+('?map=desert' if mp=='desert' else ''));await pg.wait_for_timeout(6000)
      await pg.evaluate(f"__ashfall.WX.force={'true' if rain else 'false'};document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;if(!A.AU.ctx)A.initAudio();A.AU.ctx&&A.AU.ctx.resume();A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;e.perceT=1e9});})()")
      sp=await pg.evaluate(FIND)
      if not sp['open']: bad.append((name,'no open spot',sp)); await ctx.close(); continue
      await pg.evaluate(PLACE,sp['open']);await gwait(pg,0.5)
      st=await pg.evaluate("({wet:__ashfall.heatWet(),on:__ashfall.WX.on,au:!!(__ashfall.AU.ctx&&__ashfall.AU.noise)})")
      if st['wet']!=rain: bad.append((name,'open wet',st))
      box=await pg.evaluate("(()=>{const b=document.getElementById('tFire').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()")
      await pg.evaluate("(()=>{const A=__ashfall,w=A.WEAPON.cur;w.mag=w.def.mag;w.heat=0;w.dur=100;w.jam=false;A.HEAT.emitN=0;A.HEAT.hissN=0;A.HEAT.steamN=0})()")
      await touch(cdp,'touchStart',*box)
      mid=None
      for i in range(40):
        await pg.wait_for_timeout(150)
        s=await pg.evaluate("({m:__ashfall.WEAPON.cur.mag,e:__ashfall.HEAT.emitN,hs:__ashfall.HEAT.hissN})")
        if i==6: mid=s
        if s['m']<=1: break
      await touch(cdp,'touchEnd',0,0)
      heat=await pg.evaluate("__ashfall.WEAPON.cur.heat")
      if mid and (mid['e'] or mid['hs']): bad.append((name,'emitted while firing',mid))
      if heat<(0.35 if rain else 0.45): bad.append((name,'heat low',heat))
      await gwait(pg,0.9)
      await pg.screenshot(path=f'{OUT}/{name}_open.png')
      live=await pg.evaluate(LIVE)
      await gwait(pg,1.5)
      A=await pg.evaluate("({e:__ashfall.HEAT.emitN,hs:__ashfall.HEAT.hissN,st:__ashfall.HEAT.steamN,heat:__ashfall.WEAPON.cur.heat})")
      print(name,'rain' if rain else 'dry','open',A,'live',live)
      if A['e']<6 or live[0]<3: bad.append((name,'wisps',A,live))
      if rain:
        if not (A['hs']>=3 and A['st']>=1 and live[1]>0.87): bad.append((name,'steam/sizzle',A,live))
      else:
        if A['hs'] or A['st'] or live[1]>0.86: bad.append((name,'dry sizzle',A,live))
      if rain:
        if not sp['roof']: bad.append((name,'no roof spot')); 
        else:
          await pg.evaluate(PLACE,sp['roof']);await gwait(pg,0.4)
          await pg.evaluate("(()=>{const A=__ashfall;A.WEAPON.cur.heat=0.8;A.HEAT.hissN=0;A.HEAT.steamN=0;A.HEAT.emitN=0})()")
          t0=await pg.evaluate("__ashfall.TIME");await gwait(pg,2.0)
          B=await pg.evaluate("({wet:__ashfall.heatWet(),hs:__ashfall.HEAT.hissN,st:__ashfall.HEAT.steamN,e:__ashfall.HEAT.emitN,heat:__ashfall.WEAPON.cur.heat,t:__ashfall.TIME})")
          live2=await pg.evaluate(LIVE)
          dt=B['t']-t0; 
          # dry cooling: dh/dt = -(0.07+0.05h) -> expected after dt from 0.8
          import math
          h=0.8
          for i in range(200): h-=dt/200*(0.07+0.05*h)
          print(name,'roof',B,'live',live2,'expect',round(h,3))
          await pg.screenshot(path=f'{OUT}/{name}_roof.png')
          if B['wet'] or B['hs'] or B['st'] or B['e']<4 or live2[1]>0.86 or abs(B['heat']-h)>0.03: bad.append((name,'roof',B,live2,h))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
