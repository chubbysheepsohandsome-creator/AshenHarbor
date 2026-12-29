# ah55: hand flares (v79). A contractor whose light was shot out, 16 m away, lost you in a dark shed: he lobs a flare near your
#  last known spot; it burns (glare + pool drawn), lights you (flareLight>0.5, lampBlindAt false) so he notices you; FLARE.on=false: no throw;
#  a flare thrown into the sea fizzles (harbour); burn-out removes it. 667/844/932 harbour + 844 desert. No pageerror.
# (was ah53 header:) Player in a dark shed. Contractor 16 m away facing you, light shot out:
#  never notices you in 3 s (LAMPBLIND skips); control (LAMPBLIND off) notices; your muzzle flash gives you away; an intact lamp still sees you;
#  at 8 m his notice time is >= 1.4x slower and blindAim set. 667/844/932 harbour + 844 desert. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah55';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
FIND="""(()=>{const A=__ashfall;
 const ok=(x,z)=>{const g=A.groundAt(x,z,2.5);return g>-0.2&&g<0.4&&A.spotFree(x,z,0.45,g+0.1,g+1.8)?g:null};
 for(let x=-120;x<120;x+=1.3)for(let z=-120;z<120;z+=1.3){const g=ok(x,z);if(g===null)continue;if(A.sampleSkyMap(x,z)>0.35)continue;
  for(let k=0;k<24;k++){const a=k/24*6.283,fx=-Math.sin(a),fz=-Math.cos(a),lx=-fz,lz=fx;let good=true;
   for(const d of [8,16]){if(ok(x+fx*d,z+fz*d)===null||!A.sightClear(x,g+1.55,z,x+fx*d,g+1.55,z+fz*d)||!A.sightClear(x,g+1.0,z,x+fx*d,g+1.55,z+fz*d))good=false;}
   if(good)return {best:{x,z,g,yaw:a,fx,fz,lx,lz,f16:true}};}}
 return {best:null}})()"""
PLACE="(s)=>{const P=__ashfall.PLAYER;P.pos.set(s.x,s.g,s.z);P.vel&&P.vel.set(0,0,0);P.yaw=s.yaw||0;P.pitch=-0.1}"
HOLD="""(s)=>{const A=__ashfall,e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);window.__e=e;
 const D=s.D,ex=s.x+s.fx*D,ez=s.z+s.fz*D,Y=s.face?Math.atan2(s.fx,s.fz)+(s.yo||0):Math.atan2(-s.lx,-s.lz);e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);
 e.state=s.st||'patrol';e.tgt=s.st==='combat'?A.LOCALT:null;e.alert=0;e.seeT=0;e.perceT=0.05;e.flT=0;e.flNext=0;e.voxT=-99;e.yaw=Y;e.glareT=0;
 window.__hold=()=>{if(s.calm){e.alert=0;e.seeT=0;e.state='patrol';}if(e.state===(s.st||'patrol')||s.st==='combat'){e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);if(s.st!=='combat')e.yaw=Y;}};
 if(!window.__hk){window.__hk=1;const f=()=>{try{window.__hold&&window.__hold()}catch(_){};requestAnimationFrame(f)};f();}
 const P=A.PLAYER;P.pos.set(s.x,s.g,s.z);P.vel&&P.vel.set(0,0,0);P.crouch=0;A.camera.updateMatrixWorld();
 const c={x:s.x,y:s.g+1.62,z:s.z},tx=s.pool?ex+s.lx*1.8:ex,tz=s.pool?ez+s.lz*1.8:ez,ty=s.pool?s.g+0.02:s.g+1.2,dx=tx-c.x,dz=tz-c.z,dy=ty-c.y;
 P.yaw=Math.atan2(-dx,-dz)+(s.off||0);P.pitch=Math.atan2(dy,Math.hypot(dx,dz));A.WLIGHT.alerts=0;A.WLIGHT.glares=0;return e.idx}"""
ST="""(()=>{const A=__ashfall,E=A.ELIGHT,e=window.__e;const m=new A.THREE.Matrix4(),v=new A.THREE.Vector3();let gs=0;if(E.glare.count){E.glare.getMatrixAt(0,m);v.setFromMatrixScale(m);gs=v.x}
 return {lamp:e?+(e.lamp||0).toFixed(2):null,g:E.glare.visible?E.glare.count:0,p:E.pool.visible?E.pool.count:0,gs:+gs.toFixed(3),hit:e?+(e.lampHit||0).toFixed(2):0,calls:A.renderer.info.render.calls,sky:e?+A.sampleSkyMap(e.pos.x,e.pos.z).toFixed(2):0}})()"""
SHOOT="""(off)=>{const A=__ashfall,e=window.__e,c=A.camera;if(!e.lampPos)return {err:'nolamp'};
 const L=e.lampPos.clone();c.updateMatrixWorld();const o=c.position.clone();
 const up=new A.THREE.Vector3(0,1,0),d=L.clone().sub(o).normalize(),side=new A.THREE.Vector3().crossVectors(d,up).normalize();
 L.addScaledVector(side,off);c.lookAt(L);c.updateMatrixWorld();const hp0=e.hp,n0=A.LAMPHIT.n;
 A.shotRay(A.WEAPON.cur.def,0,o,false);return {n:A.LAMPHIT.n-n0,broken:!!e.lampBroken,dhp:+(hp0-e.hp).toFixed(1),st:e.state,dist:+o.distanceTo(L).toFixed(2)}}"""

async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    RUNS=[('667',667,375,''),('844',844,390,''),('932',932,430,''),('844d',844,390,'?map=desert')]
    if os.environ.get('ONLY'): RUNS=[r for r in RUNS if r[0] in os.environ['ONLY'].split(',')]
    for name,w,h,q in RUNS:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL+q);await pg.wait_for_timeout(6000)
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.SETTINGS.aimAssist=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;e.perceT=1e9});})()")
      sp=await pg.evaluate(FIND);B=sp['best'];print(name,'spot',B)
      if not B or not B['f16']: bad.append((name,'no 16m spot',sp));await ctx.close();continue
      async def setup(on):
        await pg.evaluate("(on)=>{const A=__ashfall;A.flareClear();A.FLARE.on=on;A.FLARE.lastT=-99;A.LAMPBLIND.on=true;A.LAMPBLIND.flashAt=-10;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);e.lampBroken=true;e.lamp=0;e.darkT=0;e.darkHold=0;e.hp=e.maxHp=1e5;e.flares=1;e.nades=0;e.smokes=0;e.healT=0;e.pushT=0;e.lampBrokeT=A.TIME}",on)
        await pg.evaluate(HOLD,dict(B,D=16,face=True,st='combat'))
        await pg.evaluate("(s)=>{const A=__ashfall,e=window.__e;e.lastKnown.set(s.x,s.g,s.z);e.spotT=A.TIME-2;e.state='combat';e.tgt=A.LOCALT;e.canSee=false;e.seeT=0;e.lostT=0;A.PLAYER.crouch=1}",B)
      async def waitThrow(sec):
        for i in range(int(sec/0.25)):
          await gwait(pg,0.25)
          if await pg.evaluate("__ashfall.FLARE.n")>n0: return (i+1)*0.25
        return None
      # control: flares off
      n0=await pg.evaluate("__ashfall.FLARE.n");await setup(False)
      t=await waitThrow(5);print(name,'control throw',t)
      if t is not None: bad.append((name,'threw with FLARE.on=false'))
      await pg.evaluate("window.__hold=null")
      # real
      n0=await pg.evaluate("__ashfall.FLARE.n");await setup(True)
      t=await waitThrow(7);print(name,'throw after',t)
      if t is None: bad.append((name,'no flare thrown',await pg.evaluate("(()=>{const e=window.__e;return {st:e.state,canSee:e.canSee,lk:[e.lastKnown.x,e.lastKnown.z],spotT:e.spotT,darkT:e.darkT,fl:e.flares,T:__ashfall.TIME}})()")));await pg.evaluate("window.__hold=null");await ctx.close();continue
      await gwait(pg,2.4)
      r=await pg.evaluate("""(s)=>{const A=__ashfall,F=A.FLARE,c=F.C[0];if(!c)return {none:true,log:F.log};const P=A.PLAYER;
        return {n:F.C.length,landed:!c.n,dLK:+Math.hypot(c.x-s.x,c.z-s.z).toFixed(2),k:+c.k.toFixed(2),light:+A.flareLight(P.pos.x,P.pos.y,P.pos.z).toFixed(2),blind:A.lampBlindAt(window.__e,A.LOCALT),
          g:F.glare.visible?F.glare.count:0,p:F.pool.visible?F.pool.count:0,mesh:!!(c.m&&c.m.parent),sky:+A.sampleSkyMap(P.pos.x,P.pos.z).toFixed(2),log:F.log.slice(-1)}}""",B)
      print(name,'flare',r)
      if r.get('none') or not r['landed'] or r['dLK']>3.5 or r['light']<0.5 or r['blind'] or not r['p'] or not r['mesh']: bad.append((name,'flare state',r))
      # does he now pick you out (you are lit)? 
      seen=None
      for i in range(16):
        await gwait(pg,0.25)
        if await pg.evaluate("window.__e.canSee"): seen=(i+1)*0.25;break
      print(name,'seen after flare',seen)
      if seen is None: bad.append((name,'not seen in flare light'))
      await pg.evaluate("window.__hold=null")
      # view: step back 5 m from the flare and look at it
      await pg.evaluate("(s)=>{const A=__ashfall,c=A.FLARE.C[0],P=A.PLAYER;P.crouch=0;const e=window.__e;e.perceT=1e9;e.state='patrol';const fx=c.x+s.fx*6,fz=c.z+s.fz*6;P.pos.set(fx,A.groundAt(fx,fz,s.g+1.5),fz);P.yaw=Math.atan2(-(c.x-fx),-(c.z-fz));P.pitch=-0.28}",B)
      await gwait(pg,0.6)
      await pg.screenshot(path=f'{OUT}/{name}_flare.png')
      calls=await pg.evaluate("__ashfall.renderer.info.render.calls");print(name,'calls',calls)
      # burn out
      await pg.evaluate("(()=>{const c=__ashfall.FLARE.C[0];c.life=c.t+0.4})()");await gwait(pg,1.0)
      o=await pg.evaluate("(()=>{const F=__ashfall.FLARE;return {n:F.C.length,g:F.glare.visible,p:F.pool.visible}})()");print(name,'burnout',o)
      if o['n'] or o['g'] or o['p']: bad.append((name,'burnout',o))
      # sea (harbour only): a flare lobbed into the water fizzles
      if not q:
        sea=await pg.evaluate("""(()=>{const A=__ashfall,e=window.__e;let z0=null;for(let z=-100;z<100;z+=4){const x=A.SEA_X-3,g=A.groundAt(x,z,3);if(g>-0.3&&g<1.5&&A.spotFree(x,z,0.45,g+0.1,g+1.8)&&A.sightClear(x,g+1.5,z,A.SEA_X+8,g+1,z)){z0={x,z,g};break}}
          if(!z0)return {skip:true};e.pos.set(z0.x,z0.g,z0.z);e.root.position.copy(e.pos);e.flares=1;A.FLARE.on=true;const c=A.enemyThrowFlare(e,A.SEA_X+8,z0.z);return {thrown:!!c}})()""")
        print(name,'sea',sea)
        if sea.get('thrown'):
          await gwait(pg,3)
          s2=await pg.evaluate("(()=>{const F=__ashfall.FLARE;return {n:F.C.length,wet:F.log.some(l=>l.ev==='wet')}})()");print(name,'sea after',s2)
          if s2['n'] or not s2['wet']: bad.append((name,'sea',s2))
        elif not sea.get('skip'): bad.append((name,'sea throw failed',sea))
      # investigate state (he already gave up the fight and is searching): still throws
      n0=await pg.evaluate("__ashfall.FLARE.n");await setup(True);await pg.evaluate("(()=>{const e=window.__e;e.state='investigate';e.srch=null})()")
      t=await waitThrow(7);print(name,'investigate throw after',t)
      if t is None: bad.append((name,'no flare in investigate'))
      await pg.evaluate("window.__hold=null")
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
