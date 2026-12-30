# ah56: picking up and tossing a contractor's burning flare (v80). Flare lands 1.2 m beside you in a dark spot: at 3.2 m no grab;
#  at 1.1 m the context button is the red 扔开 (in view, no overlap, prompt mentions 照明棒); real touch tap → it flies along your aim,
#  lands >= 4 m away (or in the water), you are no longer lit, one stick mesh; almost burnt out → not offered; KeyF tosses; harbour: toss
#  into the sea → fizzles; button back to 搜索 after. 667/844/932 harbour + 844 desert. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah56';os.makedirs(OUT,exist_ok=True)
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
      if not B: bad.append((name,'no spot'));await ctx.close();continue
      await pg.evaluate(PLACE,B)
      ok=await pg.evaluate(LAND,B);await gwait(pg,2.5)
      st=await pg.evaluate("(()=>{const c=__ashfall.FLARE.C[0];return c?{landed:!c.n,k:+c.k.toFixed(2)}:null})()");print(name,'enemy flare',ok,st)
      if not ok or not st or not st['landed']: bad.append((name,'setup flare',ok,st));await ctx.close();continue
      # far (3.2 m): no grab button
      await pg.evaluate(NEAR,dict(B,d=3.2));await gwait(pg,0.4)
      far=await pg.evaluate(BTN);print(name,'far',far)
      if far['flr']: bad.append((name,'grab offered at 3.2 m',far))
      # near (1.1 m): red 扔开 button
      await pg.evaluate(NEAR,dict(B,d=1.1));await gwait(pg,0.4)
      nb=await pg.evaluate(BTN);print(name,'near',nb,await pg.evaluate("(()=>{const A=__ashfall,c=A.FLARE.C[0],P=A.PLAYER,cp=A.camera.position;return {cy:+c.y.toFixed(2),py:+P.pos.y.toFixed(2),cx:c.x,cz:c.z,px:P.pos.x,pz:P.pos.z,m:!!c.m,n:!!c.n,los:A.sightClear(cp.x,cp.y-0.2,cp.z,c.x,c.y+0.08,c.z),cd:P.nadeCD,T:A.TIME,mode:A.STATE.mode,life:c.life-c.t}})()"))
      if not nb['show'] or not nb['flr'] or not nb['inV'] or nb['ov'] or '照明棒' not in nb['pr'] or nb['w']<44: bad.append((name,'near button',nb))
      await pg.screenshot(path=f'{OUT}/{name}_grab.png')
      lit0=await pg.evaluate("(()=>{const A=__ashfall,P=A.PLAYER;return +A.flareLight(P.pos.x,P.pos.y,P.pos.z).toFixed(2)})()")
      # real touch tap on it
      await pg.touchscreen.tap(nb['x'],nb['y']);await gwait(pg,0.15)
      t1=await pg.evaluate("(()=>{const F=__ashfall.FLARE,c=F.C[0];return {tossed:F.tossed,fly:!!(c&&c.n),log:F.log.slice(-1)}})()");print(name,'tap',t1)
      if t1['tossed']!=1 or not t1['fly']: bad.append((name,'tap did not toss',t1))
      await gwait(pg,2.6)
      r=await pg.evaluate("""(()=>{const A=__ashfall,F=A.FLARE,c=F.C[0],P=A.PLAYER;if(!c)return {none:true,log:F.log.slice(-2)};
        return {landed:!c.n,d:+Math.hypot(c.x-P.pos.x,c.z-P.pos.z).toFixed(1),k:+c.k.toFixed(2),light:+A.flareLight(P.pos.x,P.pos.y,P.pos.z).toFixed(2),mesh:!!(c.m&&c.m.parent),meshes:A.scene.children.filter(m=>m.geometry&&m.geometry.type==='CylinderGeometry'&&m.geometry.parameters.radiusTop===0.018).length,wet:c.wet}})()""")
      print(name,'after toss',lit0,r)
      if r.get('none'):
        if not any(l.get('ev')=='wet' for l in r['log']): bad.append((name,'flare vanished',r))
      elif not r['landed'] or (r['d']<4 and not r['wet']) or r['light']>0.3 or r['meshes']!=1 or lit0<0.5: bad.append((name,'after toss',lit0,r))
      b2=await pg.evaluate(BTN)
      if b2['flr']: bad.append((name,'still offered',b2))
      # look at where it landed
      await pg.evaluate("(()=>{const A=__ashfall,c=A.FLARE.C[0],P=A.PLAYER,q=window.__pin;if(!c)return;q.yaw=Math.atan2(-(c.x-P.pos.x),-(c.z-P.pos.z))})()");await gwait(pg,0.6)
      await pg.screenshot(path=f'{OUT}/{name}_after.png')
      # keyboard F + no grab when the flare is almost out
      await pg.evaluate(LAND,B);await gwait(pg,2.5);await pg.evaluate(NEAR,dict(B,d=1.0));await pg.evaluate("__ashfall.PLAYER.nadeCD=0");await gwait(pg,0.3)
      await pg.evaluate("(()=>{const c=__ashfall.FLARE.C[0];c.life=c.t+1.2})()");await gwait(pg,0.2)
      lo=await pg.evaluate(BTN);print(name,'almost out',lo['flr'])
      if lo['flr']: bad.append((name,'offered almost out'))
      await pg.evaluate("(()=>{const c=__ashfall.FLARE.C[0];c.life=c.t+20})()");await gwait(pg,0.3)
      await pg.keyboard.press('KeyF');await gwait(pg,0.2)
      kf=await pg.evaluate("__ashfall.FLARE.tossed");print(name,'KeyF tossed',kf)
      if kf!=2: bad.append((name,'KeyF',kf))
      # sea toss (harbour)
      if not q:
        sea=await pg.evaluate("""(()=>{const A=__ashfall;for(let z=-100;z<100;z+=3){const x=A.SEA_X-2.5,g=A.groundAt(x,z,3);if(g>-0.3&&g<1.5&&A.spotFree(x,z,0.45,g+0.1,g+1.8)&&A.sightClear(x,g+1.5,z,A.SEA_X+10,g+1,z))return {x,z,g};}return null})()""")
        if sea:
          await pg.evaluate("window.__pin=null");await gwait(pg,3)
          await pg.evaluate("(s)=>{const A=__ashfall;A.flareClear();const P=A.PLAYER;P.pos.set(s.x,s.g,s.z);const e=window.__e;e.flares=1;e.pos.set(s.x-9,s.g,s.z);e.root.position.copy(e.pos);A.enemyThrowFlare(e,s.x-1,s.z);e.pos.set(-150,0,e.pos.z);e.root.position.copy(e.pos)}",sea)
          await gwait(pg,2.5)
          await pg.evaluate("(s)=>{const A=__ashfall,c=A.FLARE.C[0],P=A.PLAYER;window.__pin={x:c.x+0.8,y:A.groundAt(c.x+0.8,c.z,c.y+1),z:c.z,yaw:-Math.PI/2};A.PLAYER.nadeCD=0}",sea);await gwait(pg,0.4)
          sb=await pg.evaluate(BTN)
          if sb['flr']: await pg.touchscreen.tap(sb['x'],sb['y'])
          await gwait(pg,3)
          so=await pg.evaluate("(()=>{const F=__ashfall.FLARE;return {n:F.C.length,wet:F.log.some(l=>l.ev==='wet'),toss:F.log.some(l=>l.ev==='toss')}})()");print(name,'sea',sb['flr'],so)
          if not sb['flr'] or so['n'] or not so['wet']: bad.append((name,'sea toss',sb,so))
      # search button goes back to the magnifier
      await pg.evaluate("window.__pin=null;__ashfall.flareClear()");await gwait(pg,0.3)
      lb=await pg.evaluate(BTN)
      if lb['flr'] or lb['lab']!='搜索': bad.append((name,'button reset',lb))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
