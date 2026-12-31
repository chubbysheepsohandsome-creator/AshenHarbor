# ah60: the v84 dazzle cue. A calm contractor 0.6 m beyond a flare you threw (in its red light) shades his eyes: left
#  forearm raised (s.shade visible, shadeK > 0.9), rifle in the right hand only (armsR geometry); SHADE.on=false -> none; after
#  he fires the arm drops at once and comes back; out of the light / under his own flare -> none; killed -> gone. Draw calls
#  +<=2. 667/844/932 harbour + 844 desert. Screenshots /tmp/ah60. No pageerror.
# (helpers from ah58) ah58: dazzled in your thrown-back flare light (v82). A contractor standing in the red light of a flare you threw (v80) and
#  looking out at you 12.8 m away in the dark is dazed: notice time x~1.45 and shot spread x~1.4 vs FLRDAZE.on=false; with you
#  standing in the same red light he is not dazed. 667/844/932 harbour + 844 desert. No pageerror. Helpers copied from ah57.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah60';os.makedirs(OUT,exist_ok=True)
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


LAND="""(s)=>{const A=__ashfall;A.flareClear();A.FLARE.on=true;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);window.__e=e;e.flares=1;e.perceT=1e9;e.state='patrol';
 e.vel.set(0,0,0);let c=null;for(const k of [1.2,-1.2,0.6,-0.6,0]){for(const D of [10,8,6]){e.pos.set(s.x+s.fx*D,s.g,s.z+s.fz*D);e.root.position.copy(e.pos);e.flares=1;c=A.enemyThrowFlare(e,s.x+s.lx*k,s.z+s.lz*k);if(c)break}if(c)break}
 e.pos.set(e.pos.x>0?150:-150,0,e.pos.z);e.root.position.copy(e.pos);return !!c}"""
NEAR="""(s)=>{const A=__ashfall,c=A.FLARE.C[0],P=A.PLAYER;const d=s.d;let ux=s.x-c.x,uz=s.z-c.z,L=Math.hypot(ux,uz);if(L<0.3){ux=-s.fx;uz=-s.fz;L=1}ux/=L;uz/=L;const px=c.x+ux*d,pz=c.z+uz*d;P.pos.set(px,A.groundAt(px,pz,c.y+1.2),pz);P.vel&&P.vel.set(0,0,0);P.crouch=0;
 P.yaw=s.yaw;P.pitch=-0.05;window.__pin={x:px,y:P.pos.y,z:pz,yaw:s.yaw};if(!window.__pk){window.__pk=1;const f=()=>{const q=window.__pin;if(q){P.pos.set(q.x,q.y,q.z);P.vel&&P.vel.set(0,0,0);P.yaw=q.yaw;P.pitch=-0.05}requestAnimationFrame(f)};f()}
 return {d:+Math.hypot(c.x-px,c.z-pz).toFixed(2)}}"""
BTN="""(()=>{const b=document.getElementById('tInteract'),r=b.getBoundingClientRect(),cs=getComputedStyle(b);const ov=[];
 if(cs.display!=='none')document.querySelectorAll('#touch .tbtn').forEach(o=>{if(o===b||o.offsetParent===null||getComputedStyle(o).display==='none'||o.hidden)return;const q=o.getBoundingClientRect();if(q.width<2)return;if(r.left<q.right-2&&r.right>q.left+2&&r.top<q.bottom-2&&r.bottom>q.top+2)ov.push(o.id)});
 return {show:b.classList.contains('show')&&cs.display!=='none',flr:b.classList.contains('flr'),x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height,inV:r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight,ov,
  pr:document.getElementById('prompt').hidden?'':document.getElementById('prompt').textContent,lab:b.getAttribute('aria-label')}})()"""

PUT="""(s)=>{const A=__ashfall,c=A.FLARE.C[0],e=window.__e;c.by=s.by;
 let best=null;for(let k=0;k<16;k++){const a=k/16*6.283,x=c.x+Math.sin(a)*s.d,z=c.z+Math.cos(a)*s.d,g=A.groundAt(x,z,c.y+1.5);
  if(Math.abs(g-c.y)>0.4||!A.spotFree(x,z,0.45,g+0.1,g+1.8)||!A.sightClear(x,g+1.6,z,c.x,c.y+0.12,c.z))continue;best={x,z,g,a};break}
 if(!best)return null;e.pos.set(best.x,best.g,best.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.alert=0;e.nade=null;e.flrSeen=null;e.cover=null;
 const fy=Math.atan2(-(c.x-best.x),-(c.z-best.z));e.yaw=s.away?fy+Math.PI:fy;e.perceT=0.05;e.voxT=-99;
 const P=A.PLAYER;window.__pin={x:c.x+s.fx*-1+0.01,y:P.pos.y,z:c.z,yaw:0};
 return {d:+Math.hypot(best.x-c.x,best.z-c.z).toFixed(2)}}"""
WATCH="""(()=>{const A=__ashfall,c=A.FLARE.C[0],e=window.__e;return {d:c?+Math.hypot(e.pos.x-c.x,e.pos.z-c.z).toFixed(2):null,nade:!!e.nade,flr:!!(e.nade&&e.nade.flr),st:e.state,n:A.FLRBACK.n,log:A.FLRBACK.log.slice(-3),vox:[...document.querySelectorAll('#vox *, .vox, .voxLine')].map(x=>x.textContent).join('|')}})()"""

SETF="""(s)=>{const A=__ashfall,c=A.FLARE.C[0],e=window.__e;c.by='you';c.life=1e4;c.t=1;
 c.x=s.x+s.fx*12;c.z=s.z+s.fz*12;c.y=A.groundAt(c.x,c.z,s.g+1);if(c.m)c.m.position.set(c.x,c.y+0.02,c.z);
 const ex=s.x+s.fx*12.8,ez=s.z+s.fz*12.8,Y=Math.atan2(s.fx,s.fz);e.flrSeen=[c];e.nade=null;
 window.__hold=()=>{e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.yaw=Y;e.state='combat';e.tgt=A.LOCALT;e.nade=null;e.evadeT=0;e.cover=null};
 if(!window.__hk){window.__hk=1;const f=()=>{try{window.__hold&&window.__hold()}catch(_){};requestAnimationFrame(f)};f();}
 e.perceT=0.05;e.seeT=0;e.alert=1;e.lampBroken=false;
 const P=A.PLAYER;window.__pin={x:s.x+s.fx*s.pd,y:s.g,z:s.z+s.fz*s.pd,yaw:s.yaw};return {zone:!!A.flareZone(ex,s.g,ez)}}"""
RD="""(()=>{const A=__ashfall,e=window.__e;return {dz:!!e.dazed,see:!!e.canSee,notice:+(e.notice||0).toFixed(3),sig:e.lastSig?+e.lastSig.toFixed(4):null,n:A.FLRDAZE.n,pz:!!A.flareZone(A.PLAYER.pos.x,A.PLAYER.pos.y,A.PLAYER.pos.z)}})()"""

SET2="""(s)=>{const A=__ashfall,c=A.FLARE.C[0],e=window.__e;c.by='you';c.life=1e4;c.t=1;
 c.x=s.x+s.fx*s.fd;c.z=s.z+s.fz*s.fd;c.y=A.groundAt(c.x,c.z,s.g+1);if(c.m)c.m.position.set(c.x,c.y+0.02,c.z);
 const ed=s.fd+s.eo,ex=s.x+s.fx*ed,ez=s.z+s.fz*ed,Y=Math.atan2(s.fx,s.fz)+(s.yo||0);e.nade=null;e.dead=false;
 window.__hold=()=>{if(e.dead)return;e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.yaw=Y;e.state='patrol';e.tgt=null;e.nade=null;e.perceT=1e9;e.alert=0;e.seeT=0};
 if(!window.__hk){window.__hk=1;const f=()=>{try{window.__hold&&window.__hold()}catch(_){};requestAnimationFrame(f)};f();}
 const P=A.PLAYER;window.__pin={x:s.x+s.fx*s.pd,y:s.g,z:s.z+s.fz*s.pd,yaw:s.yaw};
 P.pitch=-0.05;return {zone:!!A.flareZone(ex,s.g,ez),d:+Math.hypot(ex-window.__pin.x,ez-window.__pin.z).toFixed(2)}}"""
RS="""(()=>{const A=__ashfall,e=window.__e,s=e.s;return {on:!!s.shadeOn,vis:!!(s.shade&&s.shade.visible),k:+(e.shadeK||0).toFixed(2),armsR:s.armsM.geometry===A.ENEMY_GEO[s.k+'armsR'],n:A.SHADE.n,calls:A.renderer.info.render.calls,lod:s.lod}})()"""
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
      sp=await pg.evaluate(FIND);B=sp['best'];print(name,'spot',B and (round(B['x'],1),round(B['z'],1)))
      if not B: bad.append((name,'no spot'));await ctx.close();continue
      await pg.evaluate(PLACE,B)
      ok=await pg.evaluate(LAND,B);await gwait(pg,2.0)
      if not ok: bad.append((name,'no flare'));await ctx.close();continue
      await pg.evaluate("(()=>{const P=__ashfall.PLAYER;if(!window.__pk){window.__pk=1;const f=()=>{const q=window.__pin;if(q){P.pos.set(q.x,q.y,q.z);P.vel&&P.vel.set(0,0,0);P.yaw=q.yaw;P.pitch=-0.05}requestAnimationFrame(f)};f()}})()")
      c0=None
      # baseline: no flare effect (switched off) for draw calls
      await pg.evaluate("__ashfall.SHADE.on=false")
      z=await pg.evaluate(SET2,dict(B,fd=11,eo=0.6,pd=6.5));await gwait(pg,1.0);r=await pg.evaluate(RS);c0=r['calls'];print(name,'off',z,r)
      if r['on'] or r['vis']: bad.append((name,'shade while SHADE.on=false',r))
      await pg.screenshot(path=f'{OUT}/{name}_off.png')
      await pg.evaluate("__ashfall.SHADE.on=true");await gwait(pg,1.2);r=await pg.evaluate(RS);print(name,'in light',r)
      if not (r['on'] and r['vis'] and r['armsR'] and r['k']>0.9): bad.append((name,'no shade in light',r))
      if r['calls']-c0>2: bad.append((name,'draw calls',c0,r['calls']))
      await pg.screenshot(path=f'{OUT}/{name}_shade.png')
      # he fires: the arm drops at once, comes back after SHADE.rest
      await pg.evaluate("window.__e.fireT=__ashfall.TIME");await gwait(pg,0.3);r=await pg.evaluate(RS);print(name,'fired',r)
      if r['on'] or r['vis']: bad.append((name,'shade kept while firing',r))
      await gwait(pg,1.0);r=await pg.evaluate(RS);print(name,'after',r)
      if not r['on']: bad.append((name,'no shade back after firing',r))
      # out of the light: arm down
      z=await pg.evaluate(SET2,dict(B,fd=3,eo=8,pd=0.5));await gwait(pg,0.8);r=await pg.evaluate(RS);print(name,'out',z,r)
      if z['zone'] or r['on']: bad.append((name,'shade out of the light',z,r))
      # contractor's own flare: nothing
      z=await pg.evaluate(SET2,dict(B,fd=11,eo=0.6,pd=6.5));await pg.evaluate("__ashfall.FLARE.C[0].by='e'");await gwait(pg,0.8);r=await pg.evaluate(RS);print(name,'own flare',r)
      if r['on']: bad.append((name,'shade under own flare',r))
      # killed while shading: arm gone, normal arms back
      await pg.evaluate("__ashfall.FLARE.C[0].by='you'");await gwait(pg,1.0)
      await pg.evaluate("(()=>{const A=__ashfall,e=window.__e;e.die(false,A.LOCALT,A.PLAYER.pos)})()");await gwait(pg,0.5);r=await pg.evaluate(RS);print(name,'dead',r)
      if r['on'] or r['vis'] or r['armsR']: bad.append((name,'shade on a dead man',r))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
