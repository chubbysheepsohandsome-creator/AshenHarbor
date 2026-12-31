# ah59: flare floor tint (v83 FLTINT). A contractor lobs a flare onto a dark spot; you stand 6 m back looking at the pool.
#  With FLTINT on, the floor around the stick is clearly redder (r-(g+b)/2 +6 on 赤砂 sand, +2 harbour) and not bluer, draw calls +<=2,
#  burn-out and flareClear hide it. 667/844/932 harbour + 844/667 desert. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah59';os.makedirs(OUT,exist_ok=True)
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


from PIL import Image
def red(path,box):
  im=Image.open(path).convert('RGB').crop(box);px=list(im.getdata());n=len(px)
  r=sum(p[0] for p in px)/n;g=sum(p[1] for p in px)/n;b=sum(p[2] for p in px)/n
  return round(r-(g+b)/2,1),round(r,1),round(g,1),round(b,1)
PROJ="""(()=>{const A=__ashfall,c=A.FLARE.C[0],v=new A.THREE.Vector3(c.x,A.groundAt(c.x,c.z,c.y+0.3),c.z);A.camera.updateMatrixWorld();v.project(A.camera);return {x:(v.x+1)/2*innerWidth,y:(1-v.y)/2*innerHeight,z:v.z}})()"""
async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    RUNS=[('667',667,375,''),('844',844,390,''),('932',932,430,''),('844d',844,390,'?map=desert'),('667d',667,375,'?map=desert')]
    if os.environ.get('ONLY'): RUNS=[r for r in RUNS if r[0] in os.environ['ONLY'].split(',')]
    for name,w,h,q in RUNS:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL+q);await pg.wait_for_timeout(6000)
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.SETTINGS.aimAssist=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;e.perceT=1e9});})()")
      sp=await pg.evaluate(FIND);B=sp['best']
      if not B: bad.append((name,'no spot'));await ctx.close();continue
      # contractor 16 m out lobs a flare onto your spot; you then stand 6 m back from it, looking at the floor pool
      t=await pg.evaluate("""(s)=>{const A=__ashfall,e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);window.__e=e;A.flareClear();A.FLARE.on=true;
        e.pos.set(s.x+s.fx*16,s.g,s.z+s.fz*16);e.root.position.copy(e.pos);e.flares=1;e.perceT=1e9;const c=A.enemyThrowFlare(e,s.x,s.z);return !!c}""",B)
      if not t: bad.append((name,'throw failed'));await ctx.close();continue
      await gwait(pg,2.5)
      st=await pg.evaluate("(()=>{const F=__ashfall.FLARE,c=F.C[0];return c?{landed:!c.n,k:+c.k.toFixed(2),tint:F.tint&&F.tint.visible?F.tint.count:0,pool:F.pool.visible?F.pool.count:0}:{none:1}})()")
      print(name,'flare',st)
      if st.get('none') or not st['landed'] or st['tint']!=1 or st['pool']!=1: bad.append((name,'flare state',st))
      await pg.evaluate("(s)=>{const A=__ashfall,c=A.FLARE.C[0],P=A.PLAYER;P.crouch=0;c.life=1e4;const fx=c.x+s.fx*6,fz=c.z+s.fz*6;P.pos.set(fx,A.groundAt(fx,fz,s.g+1.5),fz);P.yaw=Math.atan2(-(c.x-fx),-(c.z-fz));P.pitch=-0.42}",B)
      res={}
      for on in (False,True,False,True):
        await pg.evaluate("(on)=>{__ashfall.FLTINT.on=on}",on);await gwait(pg,0.5)
        pr=await pg.evaluate(PROJ);calls=await pg.evaluate("__ashfall.renderer.info.render.calls")
        path=f'{OUT}/{name}_{"on" if on else "off"}.png';await pg.screenshot(path=path)
        bx=(int(pr['x'])-40,int(pr['y'])+6,int(pr['x'])+40,int(pr['y'])+40)
        res[on]=(red(path,bx),calls,pr)
      print(name,'off',res[False],'on',res[True])
      d=res[True][0][0]-res[False][0][0];k=6 if q else 2
      if d<k: bad.append((name,'redness gain too small',d,res))
      if res[True][0][3]>res[False][0][3]+1: bad.append((name,'tint brightened blue',res))
      if res[True][1]-res[False][1]>2: bad.append((name,'draw calls',res[False][1],res[True][1]))
      # burn out clears the tint pool too
      await pg.evaluate("(()=>{const c=__ashfall.FLARE.C[0];c.life=c.t+0.4})()");await gwait(pg,1.0)
      o=await pg.evaluate("(()=>{const F=__ashfall.FLARE;return {n:F.C.length,t:F.tint.visible,p:F.pool.visible}})()")
      if o['n'] or o['t'] or o['p']: bad.append((name,'burnout',o))
      # raid end path: flareClear hides it
      await pg.evaluate("(s)=>{const A=__ashfall,e=window.__e;e.flares=1;A.FLARE.lastT=-99;A.enemyThrowFlare(e,s.x,s.z)}",B);await gwait(pg,2.0)
      await pg.evaluate("__ashfall.flareClear()");o=await pg.evaluate("(()=>{const F=__ashfall.FLARE;return {n:F.C.length,t:F.tint.visible,c:F.tint.count}})()")
      if o['n'] or o['t'] or o['c']: bad.append((name,'flareClear',o))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
