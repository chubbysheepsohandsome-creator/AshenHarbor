# ah57: contractors react to a flare you threw back (v81). A burning 'you' flare 2 m from a contractor who faces it: he calls it
#  out (照明扔回来了 / 离开红光 / 散开), sprints out of the red light (> R) within ~4 s and stops evading once out; his findCover never
#  returns a spot in the light; one flare triggers him once; a contractor's own flare (v79, by != you) does not trigger it; one
#  facing away with the flare 5 m behind him does not react; FLRBACK.on=false → no reaction. 667/844/932 harbour + 844 desert.
# (helpers copied from ah56) ah56: picking up and tossing a contractor's burning flare (v80). Flare lands 1.2 m beside you in a dark spot: at 3.2 m no grab;
#  at 1.1 m the context button is the red 扔开 (in view, no overlap, prompt mentions 照明棒); real touch tap → it flies along your aim,
#  lands >= 4 m away (or in the water), you are no longer lit, one stick mesh; almost burnt out → not offered; KeyF tosses; harbour: toss
#  into the sea → fizzles; button back to 搜索 after. 667/844/932 harbour + 844 desert. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah57';os.makedirs(OUT,exist_ok=True)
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
      async def setup(by,d,away=False):
        await pg.evaluate("window.__pin=null")
        ok=await pg.evaluate(LAND,B);await gwait(pg,2.5)
        if not ok: return None
        # player stays at the spot (pinned) looking at the flare
        await pg.evaluate("(()=>{const A=__ashfall,c=A.FLARE.C[0],P=A.PLAYER;window.__pin={x:P.pos.x,y:P.pos.y,z:P.pos.z,yaw:Math.atan2(-(c.x-P.pos.x),-(c.z-P.pos.z))};if(!window.__pk){window.__pk=1;const f=()=>{const q=window.__pin;if(q){P.pos.set(q.x,q.y,q.z);P.vel&&P.vel.set(0,0,0);P.yaw=q.yaw;P.pitch=-0.08}requestAnimationFrame(f)};f()}})()")
        r=await pg.evaluate(PUT.replace("const P=A.PLAYER;window.__pin={x:c.x+s.fx*-1+0.01,y:P.pos.y,z:c.z,yaw:0};",""),dict(B,by=by,d=d,away=away))
        return r
      # 1) thrown-back flare, he faces it from 2 m
      r=await setup('you',2.0)
      print(name,'put',r)
      if not r: bad.append((name,'setup')); await ctx.close(); continue
      seen=False;outd=None;shot=False
      for i in range(24):
        await gwait(pg,0.25);wv=await pg.evaluate(WATCH)
        if wv['flr']: seen=True
        if seen and not shot and wv['d']>3.2: await pg.screenshot(path=f'{OUT}/{name}_run.png');shot=True
        if seen and not wv['nade']: outd=wv['d'];break
      wv=await pg.evaluate(WATCH);print(name,'react',seen,outd,wv)
      if not seen or outd is None or outd<6.5 or not any(l['ev']=='see' for l in wv['log']) or not any(l['ev']=='out' for l in wv['log']): bad.append((name,'no proper reaction',seen,outd,wv))
      vx=await pg.evaluate("document.body.innerText")
      if not any(t in vx for t in ['照明扔回来了','离开红光','散开']): bad.append((name,'no callout'))
      if not shot: await pg.screenshot(path=f'{OUT}/{name}_run.png')
      fc=await pg.evaluate("(()=>{const A=__ashfall,e=window.__e,c=A.FLARE.C[0];let bad=0,n=0;for(let k=0;k<6;k++){e.pos.set(c.x+0.5+k*0.2,e.pos.y,c.z+0.3);const C=e.findCover(A.LOCALT,true);if(C){n++;if(A.flareZone(C.x,e.pos.y,C.z))bad++}}return {n,bad}})()")
      print(name,'cover',fc)
      if fc['bad']: bad.append((name,'cover in light',fc))
      # once per flare: back next to it, facing it -> no second reaction
      n0=(await pg.evaluate(WATCH))['n']
      await pg.evaluate(PUT.replace("const P=A.PLAYER;window.__pin={x:c.x+s.fx*-1+0.01,y:P.pos.y,z:c.z,yaw:0};","").replace("e.flrSeen=null;",""),dict(B,by='you',d=2.0,away=False))
      await gwait(pg,1.5);n1=(await pg.evaluate(WATCH))['n']
      if n1!=n0: bad.append((name,'reacted twice',n0,n1))
      # 2) contractor's own flare: no reaction
      r=await setup(0,2.0);await gwait(pg,1.5);wv=await pg.evaluate(WATCH);print(name,'own flare',wv['flr'],wv['n'])
      if wv['flr'] or wv['n']!=n1: bad.append((name,'own flare triggered',wv))
      # 3) facing away, 5 m: no reaction
      r=await setup('you',5.0,True);await pg.evaluate("(()=>{const P=__ashfall.PLAYER;window.__pin={x:P.pos.x>0?140:-140,y:0,z:P.pos.z,yaw:0};const e=window.__e;e.state='patrol';e.tgt=null;e.alert=0;e.seeT=0})()");wv0=await pg.evaluate(WATCH)
      await pg.evaluate("(()=>{const e=window.__e,c=__ashfall.FLARE.C[0];const fy=Math.atan2(-(c.x-e.pos.x),-(c.z-e.pos.z))+Math.PI;window.__yawpin=()=>{e.yaw=fy;e.yawT=fy};const f=()=>{if(window.__yawpin){window.__yawpin();requestAnimationFrame(f)}};f()})()")
      await gwait(pg,1.2);wv=await pg.evaluate(WATCH);await pg.evaluate("window.__yawpin=null");print(name,'behind',r,wv['flr'],wv['n'])
      if r and wv['n']!=n1: bad.append((name,'behind triggered',wv))
      # 4) switch off: no reaction
      await pg.evaluate("__ashfall.FLRBACK.on=false");r=await setup('you',2.0);await gwait(pg,1.5);wv=await pg.evaluate(WATCH);print(name,'off',wv['flr'])
      if wv['flr']: bad.append((name,'off triggered'))
      await pg.evaluate("__ashfall.FLRBACK.on=true")
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
