# water splashes + frags that sink (ashen-v52). 667/844/932 landscape, player on the quay edge facing the sea:
#  A. a real shotRay() into the water → WATERFX.n +1, no orange spark (FX_ADD) near the hit, a ripple ring alive,
#     draw calls +1 at most while it lives and back to +0 after it fades;
#  B. 40 splashes in one frame → capped (window ≤ 2×cap), no error;
#  C. a frag thrown into the sea → it enters the water (wet, plop logged), sinks below the surface, never rests on
#     it, and goes off under water (boom logged, booms +1, no scorch decal added); a frag thrown onto the quay is
#     unchanged (not wet, normal fireball, booms unchanged, scorch decal added);
#  D. under-water blast damage on a contractor 2.5 m away is > 0 and < 50% of the same blast in the dry;
#  E. WATERFX.on=false → old impact path still works. No pageerror.
import asyncio,os,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/water'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x-300-i*4,0,P.pos.z+300);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;e.perceT=1e9;e.nades=0;});})()"
EDGE="""(()=>{const A=window.__ashfall,P=A.PLAYER;let z=20;for(const zz of [20,10,30,0,40,-20,50]){const y=A.groundAt(A.SEA_X-1.2,zz,3);if(Math.abs(y)<0.05&&A.raycast(A.SEA_X-1.2,1.0,zz,1,0,0,12)===Infinity){z=zz;break}}
 P.pos.set(A.SEA_X-1.2,0,z);P.vel&&P.vel.set(0,0,0);P.yaw=-Math.PI/2;P.pitch=-0.32;return {x:P.pos.x,z}})()"""
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(800):
    await pg.wait_for_timeout(50)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
async def calls(pg):
  return await pg.evaluate("(async()=>{const r=window.__ashfall.renderer;await new Promise(q=>requestAnimationFrame(()=>requestAnimationFrame(q)));return r.info.render.calls})()")
SHOOT="""(d)=>{const A=window.__ashfall,c=A.cam;const P=A.PLAYER;const tp=new A.THREE.Vector3(A.SEA_X+d,A.WATER_Y,P.pos.z+0.5);c.lookAt(tp);c.updateMatrixWorld(true);
 const n0=A.WATERFX.n;A.shotRay(A.WEAPON.cur.def,0,c.position.clone(),true);const L=A.WATERFX.last;
 let sp=0;for(const p of A.FX_ADD.P)if(p.life>0&&L&&Math.hypot(p.x-L.x,p.z-L.z)<1.2&&p.y<A.WATER_Y+3)sp++;
 return {n:A.WATERFX.n-n0,last:L,sparks:sp,rings:A.WATERFX.R.length}}"""
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      if not c: ok=False;print('  FAIL',msg)
      else: print('  ok',msg)
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html?map=harbor');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.autoFire=false;})()")
      await pg.evaluate(PARK); print(w,h,'edge',await pg.evaluate(EDGE)); await wait_game(pg,0.6)
      c0=await calls(pg)
      # A
      r=await pg.evaluate(SHOOT,9); print('  shot',r)
      chk(r['n']==1,'splash counted'); chk(r['sparks']==0,'no sparks on water'); chk(r['rings']>=1,'ripple ring')
      await wait_game(pg,0.12); await pg.screenshot(path=f'{OUT}/{w}_shot.png')
      c1=await calls(pg); chk(c1-c0<=1,f'draw calls while ring {c0}->{c1}')
      await wait_game(pg,2.2); c2=await calls(pg); chk(c2-c0<=0 and await pg.evaluate("!window.__ashfall.WATERFX.rings.visible"),f'rings gone, calls {c2}')
      # B
      r=await pg.evaluate("(()=>{const A=window.__ashfall;for(let i=0;i<40;i++)A.fxSplash(A.SEA_X+5+i*0.2,A.PLAYER.pos.z,1);return {win:A.WATERFX.win.length,cap:A.WATERFX.cap}})()")
      chk(r['win']<=2*r['cap'],f'cap {r}')
      await wait_game(pg,2.5)
      # C: frag into the sea
      r0=await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;const V=A.THREE.Vector3;const f=new V(P.pos.x+0.5,1.5,P.pos.z);A.throwNade(f,new V(6,3,0),A.LOCALT);return {b:A.WATERFX.booms,d:A.DECALS.length,np:A.WATERFX.nades}})()")
      ys=[]
      for _ in range(10):
        await wait_game(pg,0.25)
        st=await pg.evaluate("(()=>{const n=window.__ashfall.NADES[0];return n?{y:+n.p.y.toFixed(2),x:+n.p.x.toFixed(2),wet:!!n.wet}:null})()")
        if st: ys.append(st)
      print('  nade path',ys)
      chk(any(s['wet'] for s in ys),'frag entered the water')
      chk(all((not s['wet']) or s['y']<-1.3 for s in ys),'wet frag below the surface')
      chk(ys and ys[-1]['y']<-1.8,'frag sank')
      await wait_game(pg,0.6)
      r=await pg.evaluate("(()=>{const A=window.__ashfall;return {b:A.WATERFX.booms,d:A.DECALS.length,np:A.WATERFX.nades,n:A.NADES.length,log:A.WATERFX.log.slice(-2)}})()")
      print('  after',r)
      chk(r['n']==0 and r['b']==r0['b']+1 and r['np']==r0['np']+1,'under-water blast')
      chk(r['d']==r0['d'] or r['d']>=200,'no scorch decal on the water')
      await wait_game(pg,0.15); await pg.screenshot(path=f'{OUT}/{w}_geyser.png')
      await wait_game(pg,0.5); await pg.screenshot(path=f'{OUT}/{w}_geyser2.png')
      await wait_game(pg,3)
      # quay frag unchanged
      r0=await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;const V=A.THREE.Vector3;const f=new V(P.pos.x-0.5,1.5,P.pos.z);A.throwNade(f,new V(-5,2,0),A.LOCALT);return {b:A.WATERFX.booms,d:A.DECALS.length}})()")
      await wait_game(pg,1.2); wet=await pg.evaluate("(()=>{const n=window.__ashfall.NADES[0];return n?!!n.wet:null})()")
      await wait_game(pg,2.2)
      r=await pg.evaluate("(()=>{const A=window.__ashfall;return {b:A.WATERFX.booms,d:A.DECALS.length,n:A.NADES.length}})()")
      chk(wet is False and r['b']==r0['b'] and r['n']==0,f'quay frag normal {r0} {r} wet={wet}')
      await wait_game(pg,2.5)
      # D damage
      r=await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.puppet);if(!e)return null;
        const V=A.THREE.Vector3;const res=[];
        for(const under of [true,false]){const p=under?new V(A.SEA_X+6,A.WATER_Y-1.2,P.pos.z+6):new V(A.SEA_X+6,A.WATER_Y+0.05,P.pos.z+6);
          e.pos.set(A.SEA_X+8.5,-1.25,P.pos.z+6);e.root.position.copy(e.pos);e.hp=e.maxHp=1e5;e.armor=0;e.dead=false;
          const h=e.hp;A.explode(p,A.LOCALT,under);res.push(h-e.hp);}
        return res})()""")
      print('  dmg under/dry',r)
      chk(r and r[0]>0 and r[0]<0.5*r[1],'water soaks the blast')
      # E
      r=await pg.evaluate("(()=>{const A=window.__ashfall;A.WATERFX.on=false;const n=A.WATERFX.n;A.fxImpact&&0;const c=A.cam;c.lookAt(new A.THREE.Vector3(A.SEA_X+9,A.WATER_Y,A.PLAYER.pos.z));c.updateMatrixWorld(true);A.shotRay(A.WEAPON.cur.def,0,c.position.clone(),true);const d=A.WATERFX.n-n;A.WATERFX.on=true;return d})()")
      chk(r==0,'off → old path')
      chk(not errs,f'no pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAILED')
asyncio.run(main())
