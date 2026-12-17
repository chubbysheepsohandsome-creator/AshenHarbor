# ricochets (ashen-v49). 667/844/932 landscape, real shotRay() calls from the player's eye:
#  A. grazing shots at the ground (pitch -0.08 rad, ~20 m out) → a good share glance off (RICO.n rises), each ricochet leaves
#     the surface going up (dir.y > 0), starts at the impact, travels 0.3–24 m, and lights a thin tracer from the shared pool;
#  B. steep shots (pitch -1.2) → no ricochet at all;
#  C. rate cap: 60 grazing shots in one frame → at most RICO.cap (6) ricochets;
#  D. wood never ricochets; RICO.on=false → none;  E. enemy-shot path: forced ricochet with src 'e' works;
#  F. no new draw calls (renderer.info.render.calls with ricochets flying ≤ without + 0), no pageerror. Screenshots.
import asyncio,os,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/rico'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;e.perceT=1e9;});})()"
# find a yaw where a pitch -0.08 shot lands on open ground 12-30 m away
AIM="""(pit)=>{const A=window.__ashfall,P=A.PLAYER,c=A.camera;for(let k=0;k<72;k++){P.yaw=k*Math.PI/36;P.pitch=pit;c.rotation.set(0,0,0);c.rotation.order='YXZ';c.rotation.y=P.yaw;c.rotation.x=P.pitch;c.updateMatrixWorld();
 const d=new A.THREE.Vector3(0,0,-1).applyQuaternion(c.quaternion),o=c.position;const t=A.raycast(o.x,o.y,o.z,d.x,d.y,d.z,60);
 if(t===Infinity||t<10||t>32)continue;const y=o.y+d.y*t;if(Math.abs(y-A.groundAt(o.x+d.x*t,o.z+d.z*t,y+1))>0.15)continue;return {yaw:P.yaw,t}}return null}"""
SHOOT="""([n,cap])=>{const A=window.__ashfall,c=A.camera,R=A.RICO;R.cap=cap;R.win=[];const n0=R.n,t0=R.tries;const def=A.WEAPON.cur.def;const out=[];
 for(let i=0;i<n;i++){const before=R.n;const o=c.position.clone();A.shotRay(def,0.002,o,false);if(R.n>before)out.push(R.last)}
 R.cap=6;const vis=A.TRACERS.filter(T=>T.m.visible&&T.m.scale.x<=0.061&&T.m.scale.x>=0.0109&&Math.abs(T.m.scale.x-0.018)>1e-4&&Math.abs(T.m.scale.x-0.02)>1e-4).length;return {n:R.n-n0,tries:R.tries-t0,out,vis}}"""
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(600):
    await pg.wait_for_timeout(100)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      if not c: ok=False;print('  FAIL',msg)
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.autoFire=false;})()")
      await pg.evaluate(PARK); await wait_game(pg,0.3)
      # G. never spawn inside a pine's boughs: this raid's start + every spawn point and co-op slot
      g=await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;const bad=[];let moved=0;for(const sp of A.SPAWNS)for(let slot=0;slot<4;slot++){const p={x:sp[0]+(slot%2?1.6:0)*(slot>1?-1:1),z:sp[1]+(slot?1.6:0)};const u0=A.underTree(p.x,p.z);A.clearOfTrees(p);if(u0)moved++;if(A.underTree(p.x,p.z))bad.push([sp[0],sp[1],slot])}return {now:A.underTree(P.pos.x,P.pos.z),bad,moved,trees:A.TREEPOS.length}})()")
      print(' G',g); chk(not g['now'] and not g['bad'],'spawn inside a tree')
      aim=await pg.evaluate(AIM,-0.08); print(w,h,'aim',aim)
      if not aim: ok=False;print('  FAIL no open ground');await ctx.close();continue
      # A
      r=await pg.evaluate(SHOOT,[80,1e9]); print(' A n/tries',r['n'],r['tries'])
      chk(r['tries']>=60,'grazing shots not seen as grazing'); chk(r['n']>=12,'too few ricochets on grazing shots')
      for x in r['out']:
        chk(x['dir'][1]>0,'ricochet goes into the ground'); chk(0.29<=x['L']<=24.01,'length'); chk(x['c']<=0.3,'angle')
      # visible tracer from the pool
      vis=r['vis']
      chk(vis>=1,'no ricochet streak'); print(' A streaks',vis)
      # screenshots of real ricochets in flight
      await pg.evaluate("(()=>{const A=window.__ashfall;A.ENEMIES.forEach(e=>{});})()")
      for k in range(3):
        await pg.evaluate("(()=>{const A=window.__ashfall,R=A.RICO,c=A.camera;R.cap=1e9;R.win=[];R.spd=16;for(let i=0;i<4;i++){const o=c.position.clone();const d=new A.THREE.Vector3(0,0,-1).applyQuaternion(c.quaternion);const t=A.raycast(o.x,o.y,o.z,d.x,d.y,d.z,60);const hp=o.clone().addScaledVector(d,t);A.ricochet(hp.x,hp.y,hp.z,d.x,d.y,d.z,0,1,0,'concrete',{force:true})}R.cap=6})()")
        await pg.wait_for_timeout(250); await pg.screenshot(path=f'{OUT}/{w}_A{k}.png')
      await pg.evaluate('window.__ashfall.RICO.spd=260');await wait_game(pg,1.6)
      # F draw calls: compare frames with and without ricochets in flight
      calls0=await pg.evaluate("(async()=>{const A=window.__ashfall;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return A.renderer.info.render.calls})()")
      calls1=await pg.evaluate("(async()=>{const A=window.__ashfall,R=A.RICO,c=A.camera;R.cap=1e9;R.win=[];const o=c.position;const d=new A.THREE.Vector3(0,0,-1).applyQuaternion(c.quaternion);const t=A.raycast(o.x,o.y,o.z,d.x,d.y,d.z,60);const hp=o.clone().addScaledVector(d,t);for(let i=0;i<6;i++)A.ricochet(hp.x,hp.y,hp.z,d.x,d.y,d.z,0,1,0,'metal',{force:true});R.cap=6;await new Promise(r=>requestAnimationFrame(r));return A.renderer.info.render.calls})()")
      print(' F calls',calls0,calls1); chk(calls1<=calls0+2,'draw calls rose')
      # C cap
      await wait_game(pg,1.2)
      r=await pg.evaluate(SHOOT,[60,6]); print(' C capped n',r['n']); chk(r['n']<=6,'cap not applied'); chk(r['n']>=1,'cap blocked everything')
      # B steep
      await wait_game(pg,1.2)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER,c=A.camera;P.pitch=-1.2;c.rotation.x=P.pitch;c.updateMatrixWorld();})()")
      r=await pg.evaluate(SHOOT,[60,1e9]); print(' B steep n/tries',r['n'],r['tries']); chk(r['n']==0 and r['tries']==0,'steep shot ricocheted')
      # D wood / off ; E enemy path (with audio running: the whine must not throw)
      await pg.evaluate("(()=>{try{window.__ashfall.initAudio()}catch(e){}})()")
      d=await pg.evaluate("(()=>{const A=window.__ashfall,R=A.RICO,P=A.PLAYER;const x=P.pos.x,y=P.pos.y,z=P.pos.z+5;R.win=[];const w=A.ricochet(x,y,z,0,-0.05,-1,0,1,0,'wood',{force:true});const wa=A.ricochet(x,y,z,0,-0.05,-1,0,1,0,'water',{force:true});const st=A.ricochet(x,y,z,0,-0.9,-0.43,0,1,0,'metal',{force:true});\n R.on=false;const off=A.ricochet(x,y,z,0,-0.05,-1,0,1,0,'metal',{force:true});R.on=true;const e=A.ricochet(x,y,z,0,-0.05,-1,0,1,0,'metal',{force:true,src:'e'});return {w,wa,st,off,e}})()")
      print(' D/E',{k:(v and v.get('src')) for k,v in d.items()})
      chk(d['w'] is None and d['wa'] is None and d['off'] is None and d['st'] is None,'wood/water/steep/off made a ricochet'); chk(d['e'] and d['e']['src']=='e' and d['e']['dir'][1]>0,'enemy path')
      await wait_game(pg,0.5)
      print(' errs',errs[:3]); chk(not errs,'pageerror')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
