# ah43: barrel heat smoke (v67). 667/844/932 harbour + 844 desert:
#  A. heatAdd is finite and > 0 for every gun def; big rounds > K7 > pistols; a suppressor adds heat.
#  B. a single tap of the real touch fire button (CDP touch on #tFire): heat small (< HEAT.min), no wisps afterwards.
#  C. hold the real touch fire button for a full K7 magazine: heat > 0.45 (game runs slow in swiftshader, so the burst cools while firing), then after release wisps rise from the muzzle
#     (emitN grows, live smoke particles within 0.6 m above the muzzle, moving up), none while firing; screenshot.
#  D. the barrel cools: after ~12 s of game time heat < HEAT.min and the wisps stop. No pageerror.
import asyncio,sys,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah43'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
async def touch(cdp,pg,typ,x,y):
  pts=[] if typ=='touchEnd' else [{'x':x,'y':y,'id':7,'radiusX':6,'radiusY':6,'force':1}]
  await cdp.send('Input.dispatchTouchEvent',{'type':typ,'touchPoints':pts})
LIVE="""(()=>{const A=__ashfall,S=A.FX_SMOKE,L=A.HEAT.last;if(!L)return 0;let n=0;for(const p of S.P){if(p.life>0&&Math.hypot(p.x-L.x,p.z-L.z)<0.6&&p.y>L.y-0.02&&p.y<L.y+0.9&&p.vy>0.1)n++;}return n})()"""
async def main():
  os.makedirs(OUT,exist_ok=True); bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for name,w,h,mp in [x for x in [('667',667,375,'harbor'),('844',844,390,'harbor'),('932',932,430,'harbor'),('844d',844,390,'desert')] if not os.environ.get('ONLY') or x[0] in os.environ['ONLY'].split(',')]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      cdp=await ctx.new_cdp_session(pg)
      await pg.goto(URL+('?map=desert' if mp=='desert' else ''));await pg.wait_for_timeout(6000)
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;});A.PLAYER.pitch=0.12;})()")
      # A
      r=await pg.evaluate("""(()=>{const A=__ashfall,o={};for(const w of A.WEAPON.list)o[w.def.id]=A.heatAdd(w.def);
        const ds=A.WEAPON.list.map(w=>w.def);const k7=ds.find(d=>d.id==='ar');const all={};
        for(const d of (A.WDEFS||[]))all[d.id]=A.heatAdd(d);
        const sup=Object.assign({},k7,{snd:'sup'});return {o,all,k7:A.heatAdd(k7),sup:A.heatAdd(sup),big:A.heatAdd(Object.assign({},k7,{dmg:165})),pis:A.heatAdd(Object.assign({},k7,{pistol:true,dmg:30}))}})()""")
      vals=list(r['o'].values())+list(r['all'].values())
      if not all(isinstance(v,(int,float)) and v>0 and v<0.2 for v in vals): bad.append((name,'A heatAdd',r))
      if not (r['big']>r['k7']>r['pis'] and r['sup']>r['k7']): bad.append((name,'A order',r))
      cur=await pg.evaluate("__ashfall.WEAPON.cur.def.id")
      box=await pg.evaluate("(()=>{const b=document.getElementById('tFire').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2,b.width]})()")
      # B single tap
      await pg.evaluate("__ashfall.WEAPON.list.forEach(w=>w.heat=0);__ashfall.HEAT.emitN=0")
      n0=await pg.evaluate("__ashfall.WEAPON.shotN")
      await touch(cdp,pg,'touchStart',box[0],box[1]);await pg.wait_for_timeout(60);await touch(cdp,pg,'touchEnd',0,0)
      await gwait(pg,1.5)
      B=await pg.evaluate("({shots:__ashfall.WEAPON.shotN,heat:__ashfall.WEAPON.cur.heat,emit:__ashfall.HEAT.emitN,min:__ashfall.HEAT.min})")
      if not (B['shots']-n0>=1 and B['heat']<B['min'] and B['emit']==0): bad.append((name,'B tap',B,n0))
      # C full mag
      await pg.evaluate("(()=>{const w=__ashfall.WEAPON.cur;w.mag=w.def.mag;w.heat=0;w.dur=100;w.jam=false;__ashfall.HEAT.emitN=0})()")
      n0=await pg.evaluate("__ashfall.WEAPON.shotN")
      await touch(cdp,pg,'touchStart',box[0],box[1])
      mid=None
      for i in range(40):
        await pg.wait_for_timeout(150)
        st=await pg.evaluate("({m:__ashfall.WEAPON.cur.mag,e:__ashfall.HEAT.emitN,f:__ashfall.WEAPON.firingT})")
        if i==6: mid=st
        if st['m']<=1: break
      await touch(cdp,pg,'touchEnd',0,0)
      C0=await pg.evaluate("({shots:__ashfall.WEAPON.shotN,heat:__ashfall.WEAPON.cur.heat,emit:__ashfall.HEAT.emitN})")
      if mid and mid['e']!=0: bad.append((name,'C wisps while firing',mid))
      await gwait(pg,0.9)
      await pg.screenshot(path=f'{OUT}/{name}_hot.png')
      live=await pg.evaluate(LIVE)
      await gwait(pg,1.2)
      C=await pg.evaluate("({heat:__ashfall.WEAPON.cur.heat,emit:__ashfall.HEAT.emitN,last:__ashfall.HEAT.last})")
      print(name,cur,'B',B,'C0',C0,'live',live,'C',C['heat'],C['emit'])
      if not (C0['shots']-n0>=20 and C0['heat']>0.45): bad.append((name,'C heat',C0))
      if not (C['emit']>=8 and live>=3): bad.append((name,'C wisps',C,live))
      # D cooling
      await gwait(pg,12)
      e1=await pg.evaluate("__ashfall.HEAT.emitN");await gwait(pg,1.5)
      D=await pg.evaluate("({heat:__ashfall.WEAPON.cur.heat,emit:__ashfall.HEAT.emitN,min:__ashfall.HEAT.min})")
      print(name,'D',D)
      if not (D['heat']<D['min'] and D['emit']==e1): bad.append((name,'D cool',D,e1))
      await pg.screenshot(path=f'{OUT}/{name}_cool.png')
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
