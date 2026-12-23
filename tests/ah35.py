# ah35: birds (v59). 3 phone sizes, harbour (+ desert at 844): flocks placed and drawn (1 draw call), a perched flock seen
# up close, walking into a ground flock flushes it (up > 3 m within 2 s, contractor nearby comes to look), a gunshot flushes a
# roof flock, flocks land again somewhere else, roof birds ignore people below, pause freezes them, no pageerror.
import asyncio,sys,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah35'
LOOK="""((i)=>{const A=__ashfall,P=A.PLAYER,f=A.BIRDS.F[i];const a=Math.random()*6.283;let x=f.px+Math.cos(a)*9,z=f.pz+Math.sin(a)*9;
  for(let k=0;k<24;k++){const b=k*0.2618;const xx=f.px+Math.cos(b)*9,zz=f.pz+Math.sin(b)*9;if(xx<A.SEA_X-0.8&&A.wxRoofAt(xx,zz)<0.05&&A.COLLIDERS.every(c=>c.ground||c.pass||c.water||c.y0>1.9||c.y1<0.15||!(xx>c.x0-0.6&&xx<c.x1+0.6&&zz>c.z0-0.6&&zz<c.z1+0.6))){x=xx;z=zz;break}}
  P.pos.set(x,0,z);P.vel.set(0,0,0);P.yaw=Math.atan2(-(f.px-x),-(f.pz-z));P.pitch=-0.12;return [x,z]})"""
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
async def main():
  os.makedirs(OUT,exist_ok=True); bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    for name,w,h,mp in [x for x in [('667',667,375,'harbor'),('844',844,390,'harbor'),('932',932,430,'harbor'),('844d',844,390,'desert')] if not os.environ.get('ONLY') or x[0] in os.environ['ONLY'].split(',')]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')

      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      u=URL+('?map=desert' if mp=='desert' else '')
      await pg.goto(u);await pg.wait_for_timeout(6000)
      mid=await pg.evaluate("(()=>{try{return __ashfall.MAP_ID||document.title}catch(e){return '?'}})()")
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(5000)
      await pg.evaluate("__ashfall.WX.force=false;__ashfall.SETTINGS.autoFire=false")
      st=await pg.evaluate("""(()=>{const A=__ashfall,B=A.BIRDS;return {flocks:B.F.length,n:B.n,inst:B.im.geometry.instanceCount,vis:B.im.visible,perch:A.birdPerches().length,
        roof:B.F.filter(f=>f.roof).length,ground:B.F.filter(f=>!f.roof).length,dark:B.im.material.uniforms.uDark.value,sit:B.F.every(f=>f.st==='sit')}})()""")
      print(name,mid,json.dumps(st))
      if not (st['flocks']>=4 and st['inst']==st['n'] and st['n']>=10 and st['vis'] and st['sit']): bad.append(f'{name} placement {st}')
      # keep contractors out of the way (except the one we test hearing with)
      await pg.evaluate("__ashfall.ENEMIES.forEach(e=>{e.pos.set(e.pos.x>0?140:-140,0,e.pos.z);e.vel.set(0,0,0);e.state='patrol'})")
      gi=await pg.evaluate("__ashfall.BIRDS.F.findIndex(f=>!f.roof)")
      ri=await pg.evaluate("__ashfall.BIRDS.F.findIndex(f=>f.roof&&f.py>3.6)")
      if gi>=0:
        xz=await pg.evaluate(LOOK+f"({gi})");await pg.wait_for_timeout(900)
        s0=await pg.evaluate(f"__ashfall.BIRDS.F[{gi}].st")
        if s0!='sit': bad.append(f'{name} flock flushed at 9 m standing still: {s0}')
        await pg.screenshot(path=f'{OUT}/{name}_perched.png')
        # contractor 9 m from the flock, unaware, standing still
        await pg.evaluate(f"""(()=>{{const A=__ashfall,f=A.BIRDS.F[{gi}],e=A.ENEMIES.find(e=>!e.dead&&!e.boss);window.__he=e.idx;const P=A.PLAYER.pos;let dx=f.px-P.x,dz=f.pz-P.z;const L=Math.hypot(dx,dz)||1;dx/=L;dz/=L;e.pos.set(f.px+dx*10,0,f.pz+dz*10);e.vel.set(0,0,0);e.state='patrol';e.alert=0;e.yaw=e.yawT=Math.atan2(-dx,-dz);window.__hs0=e.state}})()""")
        # walk in: put the player 2 m from the flock
        await pg.evaluate(f"(()=>{{const A=__ashfall,P=A.PLAYER,f=A.BIRDS.F[{gi}];const dx=P.pos.x-f.px,dz=P.pos.z-f.pz,L=Math.hypot(dx,dz)||1;P.pos.set(f.px+dx/L*2.2,0,f.pz+dz/L*2.2)}})()")
        await gwait(pg,0.6)
        await pg.screenshot(path=f'{OUT}/{name}_takeoff.png')
        await gwait(pg,1.1)
        r=await pg.evaluate(f"""(()=>{{const A=__ashfall,f=A.BIRDS.F[{gi}],e=A.ENEMIES.find(e=>e.idx===window.__he);const y=f.B.reduce((s,b)=>s+b.p.y,0)/f.B.length;
          return {{st:f.st,up:y-f.py,log:A.BIRDS.log.find(l=>l.why==='near'&&l.who==='you')||A.BIRDS.log.slice(-1)[0],estate:e&&e.state,alerted:A.BIRDS.alerted}}}})()""")
        print(name,'flush',json.dumps(r,ensure_ascii=False))
        if not (r['st'] in ('up','circle') and r['up']>3 and r['up']<15 and r['log']['who']=='you' and r['log']['why']=='near'): bad.append(f'{name} walk-in flush {r}')
        if r['estate'] not in ('investigate','combat') or r['alerted']<1: bad.append(f'{name} contractor did not come to look {r}')
        await pg.evaluate("__ashfall.ENEMIES.forEach(e=>{e.dead=true;e.root.visible=false})")
        # look up at them
        await pg.evaluate("__ashfall.PLAYER.pitch=0.45");await pg.wait_for_timeout(1800)
        await pg.screenshot(path=f'{OUT}/{name}_flying.png')
        # pause freezes
        await pg.evaluate("__ashfall.pause()");await pg.wait_for_timeout(300)
        p1=await pg.evaluate(f"__ashfall.BIRDS.F[{gi}].B[0].p.toArray()");await pg.wait_for_timeout(800)
        p2=await pg.evaluate(f"__ashfall.BIRDS.F[{gi}].B[0].p.toArray()")
        await pg.evaluate("__ashfall.resume()")
        if abs(p1[0]-p2[0])+abs(p1[1]-p2[1])+abs(p1[2]-p2[2])>0.02: bad.append(f'{name} birds moved during pause {p1} {p2}')
        # they settle again, away from where they were scared
        for k in range(30):
          await gwait(pg,1.5)
          s=await pg.evaluate(f"(()=>{{const f=__ashfall.BIRDS.F[{gi}];return [f.st,f.px,f.pz,f.fx,f.fz]}})()")
          if s[0]=='sit': break
          if k%10==9: print(name,'wait',await pg.evaluate(f"(()=>{{const A=__ashfall,f=A.BIRDS.F[{gi}];return JSON.stringify({{m:A.STATE.mode,t:f.t,dur:f.dur,al:A.PLAYER.alive}})}})()"))
        print(name,'settle',k,s)
        if s[0]!='sit' or ((s[1]-s[3])**2+(s[2]-s[4])**2)**0.5<25: bad.append(f'{name} did not land elsewhere {s}')
      else: bad.append(f'{name} no ground flock')
      if ri>=0:
        # someone right under a roof flock (street level) does not flush it; a shot 20 m away does
        await pg.evaluate(f"(()=>{{const A=__ashfall,P=A.PLAYER,f=A.BIRDS.F[{ri}];P.pos.set(f.px+0.5,0,f.pz);P.vel.set(0,0,0)}})()");await pg.wait_for_timeout(600)
        s1=await pg.evaluate(f"__ashfall.BIRDS.F[{ri}].st")
        if s1!='sit': bad.append(f'{name} roof flock flushed by someone below ({s1})')
        await pg.evaluate(LOOK+f"({ri})");await pg.wait_for_timeout(500)
        n=await pg.evaluate(f"(()=>{{const A=__ashfall,f=A.BIRDS.F[{ri}];return A.birdsDisturb({{x:f.px+20,y:0,z:f.pz}},38,'shot')}})()")
        await gwait(pg,1.5)
        s2=await pg.evaluate(f"(()=>{{const f=__ashfall.BIRDS.F[{ri}];return [f.st,f.B[0].p.y-f.py]}})()")
        if not (n>=1 and s2[0] in ('up','circle') and s2[1]>2): bad.append(f'{name} shot did not flush roof flock {n} {s2}')
        await pg.screenshot(path=f'{OUT}/{name}_roof.png')
      dc=await pg.evaluate("(()=>{const r=__ashfall.renderer;return r.info.render.calls})()")
      print(name,'calls',dc)
      if errs: bad.append(f'{name} pageerror {errs[:3]}')
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
