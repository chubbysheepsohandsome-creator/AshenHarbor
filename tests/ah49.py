# ah49: contractors' weapon lights (v73). 667/844/932 harbour + 844 desert:
#  A. contractor out in the open near you → no lamp, glare/pool meshes hidden.
#  B. contractor 10 m away in a dark shed → lamp on: glare + pool instances shown (≤ 2 extra draw calls); screenshot.
#  C. he faces you → glare much bigger than from the side; your notice time in his beam < 0.9× outside his beam (same spot).
#  D. killed → lamp fades out. E. result screen → meshes hidden. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah49';os.makedirs(OUT,exist_ok=True)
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
      if not (sp['open'] and sp['best']): bad.append((name,'no spots',sp));await ctx.close();continue
      O,B=sp['open'],sp['best']
      # A: open ground, contractor 8 m in front
      oo=dict(B,x=O['x'],z=O['z'],g=O['g'],D=8)
      await pg.evaluate("(s)=>{const A=__ashfall;let k=null;for(let a=0;a<16;a++){const fx=-Math.sin(a/16*6.283),fz=-Math.cos(a/16*6.283);const x=s.x+fx*8,z=s.z+fz*8;if(A.sampleSkyMap(x,z)>0.8&&A.groundAt(x,z,2.5)>-0.2){k={fx,fz,yaw:a/16*6.283};break}}Object.assign(s,k||{});return s}",oo)
      oo=await pg.evaluate("(s)=>{const A=__ashfall;for(let a=0;a<16;a++){const fx=-Math.sin(a/16*6.283),fz=-Math.cos(a/16*6.283);const x=s.x+fx*8,z=s.z+fz*8;if(A.sampleSkyMap(x,z)>0.8&&A.groundAt(x,z,2.5)>-0.2){return Object.assign(s,{fx,fz,lx:-fz,lz:fx,yaw:a/16*6.283})}}return s}",oo)
      await pg.evaluate(HOLD,oo);await gwait(pg,0.8)
      s=await pg.evaluate(ST);print(name,'A open',s)
      if not (s['lamp']==0 and s['g']==0 and s['p']==0): bad.append((name,'A',s))
      c0=s['calls']
      await pg.evaluate("window.__hold=null")
      # B: dark shed, side-on, 10 m
      await pg.evaluate(HOLD,dict(B,D=10));await gwait(pg,1.0)
      s=await pg.evaluate(ST);print(name,'B side',s)
      if not (s['lamp']==1 and s['g']>=1 and s['p']>=1): bad.append((name,'B',s))
      await pg.evaluate("window.__hold=null;__ashfall.ELIGHT.glare.visible=__ashfall.ELIGHT.pool.visible=false");await pg.wait_for_timeout(500)
      c_off=await pg.evaluate("__ashfall.renderer.info.render.calls")
      await pg.evaluate(HOLD,dict(B,D=10));await gwait(pg,0.6)
      c_on=await pg.evaluate("__ashfall.renderer.info.render.calls");print(name,'calls off/on',c_off,c_on)
      if c_on-c_off>2: bad.append((name,'calls',c_off,c_on))
      await pg.screenshot(path=f'{OUT}/{name}_side.png');gside=s['gs']
      await pg.evaluate("window.__hold=null")
      # C: facing you
      await pg.evaluate(HOLD,dict(B,D=10,face=True,calm=True));await gwait(pg,0.8)
      s=await pg.evaluate(ST);print(name,'C face',s)
      await pg.screenshot(path=f'{OUT}/{name}_face.png')
      if not (s['g']>=1 and s['gs']>gside*1.6): bad.append((name,'C glare',gside,s))
      await pg.evaluate("window.__hold=null")
      no={}
      for yo in (0,0.85):
        await pg.evaluate(HOLD,dict(B,D=10,face=True,calm=True,yo=yo));await gwait(pg,0.5)
        no[yo]=await pg.evaluate("(()=>{const e=window.__e;return [+(e.notice||0).toFixed(3),e.lamp]})()")
        await pg.evaluate("window.__hold=null")
      print(name,'C notice in/out beam',no)
      if not (no[0][0]>0 and no[0.85][0]>0 and no[0][0]<no[0.85][0]*0.9): bad.append((name,'C notice',no))
      # D: killed
      await pg.evaluate(HOLD,dict(B,D=10));await gwait(pg,0.4);await pg.evaluate("window.__hold=null")
      await pg.evaluate("(()=>{const A=__ashfall,e=window.__e;e.damage(9999,'head',A.PLAYER.pos)})()");await gwait(pg,1.0)
      s=await pg.evaluate(ST);print(name,'D dead',s)
      if s['lamp']!=0: bad.append((name,'D',s))
      # E: result screen
      e2=await pg.evaluate("(()=>{const A=__ashfall;return A.ENEMIES.findIndex(e=>!e.dead)})()")
      await pg.evaluate("(i)=>{window.__e=__ashfall.ENEMIES[i]}",e2)
      await pg.evaluate(HOLD,dict(B,D=8));await gwait(pg,0.8);await pg.evaluate("window.__hold=null")
      s1=await pg.evaluate(ST)
      await pg.evaluate("__ashfall.STATE.mode='result'");await pg.wait_for_timeout(1500)
      s2=await pg.evaluate(ST);print(name,'E',s1,s2)
      if not (s1['g']>=1 and s2['g']==0 and s2['p']==0): bad.append((name,'E',s1,s2))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
