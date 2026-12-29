# ah53: half blind after losing his light (v77). Player in a dark shed. Contractor 16 m away facing you, light shot out:
#  never notices you in 3 s (LAMPBLIND skips); control (LAMPBLIND off) notices; your muzzle flash gives you away; an intact lamp still sees you;
#  at 8 m his notice time is >= 1.4x slower and blindAim set. 667/844/932 harbour + 844 desert. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah53';os.makedirs(OUT,exist_ok=True)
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
      sky=await pg.evaluate("(s)=>+__ashfall.sampleSkyMap(s.x,s.z).toFixed(2)",B);print(name,'player sky',sky)
      async def trial(D,blind,broken,flash=False,sec=3.0):
        await pg.evaluate("(a)=>{const A=__ashfall;A.LAMPBLIND.on=a.blind;A.LAMPBLIND.flashAt=-10;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);e.lampBroken=a.broken;e.lamp=a.broken?0:e.lamp;e.darkT=0;e.darkHold=0;e.hp=e.maxHp=1e5;e.blindAim=false;window.__fl=a.flash}",dict(blind=blind,broken=broken,flash=flash))
        await pg.evaluate(HOLD,dict(B,D=D,face=True))
        await pg.evaluate("(()=>{if(!window.__fk){window.__fk=1;const f=()=>{if(window.__fl)__ashfall.LAMPBLIND.flashAt=__ashfall.TIME;requestAnimationFrame(f)};f();}})()")
        n0=await pg.evaluate("__ashfall.LAMPBLIND.n")
        t=None
        for i in range(int(sec/0.25)):
          await gwait(pg,0.25)
          st=await pg.evaluate("window.__e.state")
          if st=='combat': t=(i+1)*0.25;break
        r=await pg.evaluate("(()=>{const e=window.__e;return {st:e.state,seeT:+e.seeT.toFixed(2),notice:+(e.notice||0).toFixed(2),blindAim:!!e.blindAim}})()")
        r['t']=t;r['skip']=await pg.evaluate("__ashfall.LAMPBLIND.n")-n0
        await pg.evaluate("window.__hold=null;window.__fl=false");return r
      a=await trial(16,True,True);print(name,'16m broken blind',a)
      if a['t'] is not None or a['skip']<3: bad.append((name,'16m saw him',a))
      await pg.screenshot(path=f'{OUT}/{name}_16m_blind.png')
      c=await trial(16,False,True);print(name,'16m control',c)
      if c['t'] is None: bad.append((name,'control never noticed',c))
      f=await trial(16,True,True,flash=True);print(name,'16m muzzle flash',f)
      if f['t'] is None: bad.append((name,'flash not noticed',f))
      u=await trial(16,True,False);print(name,'16m lamp intact',u)
      if u['t'] is None: bad.append((name,'intact lamp blind',u))
      n1=await trial(8,True,True,sec=0.5);n2=await trial(8,False,True,sec=0.5);print(name,'8m',n1,n2)
      if not (n1['blindAim'] and n1['notice']>n2['notice']*1.4): bad.append((name,'8m notice',n1,n2))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
