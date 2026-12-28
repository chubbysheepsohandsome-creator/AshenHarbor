# ah51: going dark after his light is shot out (v75). Based on ah50.
#  Dark shed, contractor 10 m away facing you, in combat. Shoot out his light, release him:
#  he goes low (crouch > 0.6 within 1 s), fires nothing for the 2.6 s hold, picks new cover (LAMPDARK log 'cover') and moves off his spot;
#  control run (LAMPDARK.on=false) only printed. Close case: darkHold active but you 4 m away → he still fires. No pageerror.
# ah49 header: 667/844/932 harbour + 844 desert:
#  A. contractor out in the open near you → no lamp, glare/pool meshes hidden.
#  B. contractor 10 m away in a dark shed → lamp on: glare + pool instances shown (≤ 2 extra draw calls); screenshot.
#  C. he faces you → glare much bigger than from the side; your notice time in his beam < 0.9× outside his beam (same spot).
#  D. killed → lamp fades out. E. result screen → meshes hidden. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah51';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
FIND="""(()=>{const A=__ashfall;
 const ok=(x,z)=>{const g=A.groundAt(x,z,2.5);return g>-0.2&&g<0.4&&A.spotFree(x,z,0.45,g+0.1,g+1.8)?g:null};
 let open=null,best=null;
 for(let x=-120;x<120;x+=1.7)for(let z=-120;z<120;z+=1.7){const g=ok(x,z);if(g===null)continue;const sk=A.sampleSkyMap(x,z);
  if(!open&&sk>0.85&&A.wxRoofAt(x,z)<0.05)open={x,z,g};
  if(best||sk>0.4)continue;
  for(let k=0;k<16;k++){const a=k/16*6.283,fx=-Math.sin(a),fz=-Math.cos(a),lx=-fz,lz=fx;let good=true;
   for(let d=2;d<=12&&good;d+=1.5)if(ok(x+fx*d,z+fz*d)===null||A.sampleSkyMap(x+fx*d,z+fz*d)>0.45)good=false;
   for(let s=-2;s<=2&&good;s+=1){const px=x+fx*10+lx*s,pz=z+fz*10+lz*s;if(ok(px,pz)===null||!A.sightClear(x,g+1.5,z,px,g+0.1,pz))good=false;}
   if(good&&A.sightClear(x,g+1.5,z,x+fx*16,g+1.2,z+fz*16)&&ok(x+fx*16,z+fz*16)!==null){best={x,z,g,yaw:a,fx,fz,lx,lz,f16:true};break}
   if(good&&!best)best={x,z,g,yaw:a,fx,fz,lx,lz,f16:false};}
  if(best&&best.f16&&open)return {open,best};}
 return {open,best}})()"""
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
      sp=await pg.evaluate(FIND);print(name,'spots',sp)
      if not sp['best']: bad.append((name,'no spot',sp));await ctx.close();continue
      B=sp['best']
      for mode in ['on','off']:
        await pg.evaluate("(m)=>{const A=__ashfall;A.LAMPDARK.on=m==='on';const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);e.lampBroken=false;e.darkT=0;e.darkHold=0;e.cover=null;e.pushT=0;e.covT=0;e.hp=e.maxHp=1e5;e.reloadT=0;}",mode)
        await pg.evaluate(HOLD,dict(B,D=10,face=True,calm=True));await gwait(pg,1.0)
        s=await pg.evaluate(ST)
        if mode=='on' and not (s['lamp']==1 and s['g']>=1): bad.append((name,'not lit',s))
        r=await pg.evaluate("(off)=>{window.__hold=null;return ("+SHOOT+")(off)}",0.0);print(name,mode,'hit',r)
        if not (r.get('n')==1 and r.get('broken')): bad.append((name,mode,'hit',r))
        await pg.evaluate("""(()=>{const A=__ashfall,e=window.__e;window.__hold=null;window.__fires=[];window.__p0={x:e.pos.x,z:e.pos.z};
          if(!e.__f0){e.__f0=e.fire;}e.fire=function(...a){window.__fires.push(+__ashfall.TIME.toFixed(2));return e.__f0.apply(this,a)};window.__t0=A.TIME})()""")
        await gwait(pg,1.0)
        c1=await pg.evaluate("+window.__e.crouch.toFixed(2)")
        if mode=='on': await pg.screenshot(path=f'{OUT}/{name}_dark.png')
        await gwait(pg,1.45)
        r=await pg.evaluate("""(()=>{const A=__ashfall,e=window.__e;return {ft:window.__fires.slice(0,4),inHold:window.__fires.filter(t=>t<(e.darkHold||0)).length,dh:+(e.darkHold||0).toFixed(2),t0:+window.__t0.toFixed(2),fires:window.__fires.length,cr:+e.crouch.toFixed(2),moved:+Math.hypot(e.pos.x-window.__p0.x,e.pos.z-window.__p0.z).toFixed(2),st:e.state,cover:e.cover?1:0,log:A.LAMPDARK.log.slice(-2)}})()""")
        r['c1']=c1;print(name,mode,'2.45s',r)
        if mode=='on':
          if c1<0.6: bad.append((name,'not low',r))
          if r['inHold']>0: bad.append((name,'fired in hold',r))
          if r['moved']<0.8 and not any(l.get('ev')=='cover' for l in r['log']): bad.append((name,'no relocation',r))
        await gwait(pg,2.5)
        r=await pg.evaluate("(()=>({fires:window.__fires.length,cr:+window.__e.crouch.toFixed(2),st:window.__e.state}))()");print(name,mode,'5s',r)
        if mode=='on': await pg.screenshot(path=f'{OUT}/{name}_after.png')
      # close: on top of him the hold does not apply
      await pg.evaluate("(()=>{const A=__ashfall;A.LAMPDARK.on=true;const e=window.__e;e.fire=e.__f0;})()")
      await pg.evaluate(HOLD,dict(B,D=4,face=True,st='combat'))
      await pg.evaluate("(()=>{const A=__ashfall,e=window.__e;e.state='combat';e.tgt=A.LOCALT;e.alert=1;e.spotT=A.TIME;e.darkT=A.TIME+9;e.darkHold=A.TIME+9;e.cover=null;e.coverT=99;e.reloadT=0;window.__fires=[];e.fire=function(...a){window.__fires.push(1);return e.__f0.apply(this,a)}})()")
      await gwait(pg,2.5)
      n=await pg.evaluate("window.__fires.length");print(name,'close fires',n)
      if n<1: bad.append((name,'close no fire',n))
      await pg.evaluate("window.__hold=null")
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
