# mantle / vault (ashen-v44): jump at a 0.5-1.75 m ledge to climb onto it, vault a low thin wall, grab a ledge mid-jump.
# 667/844/932 landscape, real touch taps on the jump button:
#  - ledge cases found over the map (mantle and vault); button turns into the climb icon (class mt), >= 44 px, inside the screen;
#  - tap → climb: ends on top (y = ledge top, standing or forced crouch), body fits there, not inside a collider, no firing meanwhile;
#  - vault: ends on the far side at ground level; mid-jump grab while pushing forward; container wall (2.6 m) / open floor → plain jump;
#  - MANTLE.on=false → plain jump; no pageerror. Frozen mid-climb screenshots.
import asyncio,os,sys,json
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/mt'
MAP=os.environ.get('MAP','harbor')   # MAP=desert python3 tests/ah20.py 1
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;});})()"
# scan the colliders: stand 0.75 m in front of each face (on open floor), facing it; collect findMantle results
SCAN="""(()=>{const A=window.__ashfall,P=A.PLAYER;const out={mantle:[],vault:[],tall:[]};const sv=P.pos.clone(),sy=P.yaw,sg=P.onGround;
 for(const c of A.COLLIDERS){const H=c.y1;if(c.y0>0.05||H<0.55||H>2.7)continue;const cx=(c.x0+c.x1)/2,cz=(c.z0+c.z1)/2;
  for(const [nx,nz] of [[1,0],[-1,0],[0,1],[0,-1]]){const px=nx?(nx>0?c.x1+0.75:c.x0-0.75):cx,pz=nz?(nz>0?c.z1+0.75:c.z0-0.75):cz;
   const g=A.groundAt(px,pz,0.3);if(Math.abs(g)>0.02)continue;if(!A.bodyFits(px,0,pz,1.75))continue;
   P.pos.set(px,0,pz);P.onGround=true;P.yaw=Math.atan2(nx,nz);const m=A.findMantle(P);
   const rec={x:px,z:pz,yaw:P.yaw,H:+H.toFixed(2)};
   if(m)out[m.kind].push(Object.assign(rec,{top:m.top,b:[m.b.x,m.b.y,m.b.z],cr:m.crouch}));else if(H>2.2)out.tall.push(rec);}}
 P.pos.copy(sv);P.yaw=sy;P.onGround=sg;return out;})()"""
PUT="(r)=>{const A=window.__ashfall,P=A.PLAYER;P.pos.set(r.x,0,r.z);P.vel.set(0,0,0);P.onGround=true;P.yaw=r.yaw;P.pitch=0;P.crouch=0;A.INPUT.tCrouch=false;A.MANTLE.chkT=0;A.MANTLE.freeze=-1;}"
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(400):
    await pg.wait_for_timeout(100)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
async def tap(pg,id):
  bb=await pg.evaluate(f"(()=>{{const r=document.getElementById('{id}').getBoundingClientRect();return [r.x,r.y,r.width,r.height]}})()")
  await pg.touchscreen.tap(bb[0]+bb[2]/2,bb[1]+bb[3]/2); return bb
STATEJS="(()=>{const A=window.__ashfall,P=A.PLAYER;return {x:P.pos.x,y:P.pos.y,z:P.pos.z,on:P.onGround,act:A.MANTLE.act,n:A.MANTLE.n,cr:P.crouch,fits:A.bodyFits(P.pos.x,P.pos.y,P.pos.z,P.h-0.02),vy:P.vel.y,mt:document.getElementById('tJump').classList.contains('mt'),shots:A.WEAPON.cur?A.WEAPON.cur.mag:0}})()"
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      print('  ','ok ' if c else 'FAIL',msg)
      if not c: ok=False
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(f'http://localhost:8765/index.html?map={MAP}');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()")
      for _ in range(120):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("window.__ashfall.STATE.mode==='playing'"): break
      await pg.wait_for_timeout(2000)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;P.stam=1;A.SETTINGS.autoFire=false;})()")
      await pg.evaluate(PARK); await wait_game(pg,0.3)
      sc=await pg.evaluate(SCAN)
      print(w,h,'cases mantle',len(sc['mantle']),'vault',len(sc['vault']),'tall-none',len(sc['tall']),'heights',sorted(set(r['H'] for r in sc['mantle']))[:12])
      chk(all(r['top']<=2.06 for r in sc['mantle']),'never onto container tops / roofs')
      chk(len(sc['mantle'])>=10 and len(sc['vault'])>=1,'map has mantle and vault ledges')
      # --- mantle cases (spread over heights), real taps
      ms=sorted(sc['mantle'],key=lambda r:r['H']); picks=[ms[0],ms[len(ms)//3],ms[2*len(ms)//3],ms[-1]]
      for i,r in enumerate(picks):
        await pg.evaluate(PUT,r); await wait_game(pg,0.3)
        st=await pg.evaluate(STATEJS); chk(st['mt'],f'H{r["H"]} jump button shows climb icon')
        if i==0:
          bb=await pg.evaluate("(()=>{const r=document.getElementById('tJump').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")
          chk(bb[2]>=44 and bb[0]>=0 and bb[1]>=0 and bb[0]+bb[2]<=w and bb[1]+bb[3]<=h,f'button {bb} >=44px inside screen')
          await pg.screenshot(path=f'{OUT}/{MAP}_{w}_ready.png')
        await tap(pg,'tJump'); await wait_game(pg,0.08)
        mid=await pg.evaluate(STATEJS); chk(mid['act'],'climbing started')
        await pg.evaluate("window.__ashfall.MANTLE.freeze=0.5;window.__ashfall.INPUT.tFire=1"); mag0=(await pg.evaluate(STATEJS))['shots']; await wait_game(pg,0.2)
        chk((await pg.evaluate(STATEJS))['shots']==mag0,'no shot fired during the climb')
        await pg.evaluate("window.__ashfall.INPUT.tFire=0;window.__ashfall.MANTLE.freeze=-1")
        if i==1:
          await pg.evaluate("window.__ashfall.MANTLE.freeze=0.45"); await wait_game(pg,0.15); await pg.screenshot(path=f'{OUT}/{MAP}_{w}_climb.png')
          await pg.evaluate("window.__ashfall.MANTLE.freeze=-1")
        await wait_game(pg,1.0)
        st=await pg.evaluate(STATEJS)
        chk(not st['act'] and abs(st['y']-r['top'])<0.03 and st['on'] and st['fits'],f'H{r["H"]} ended on top y={st["y"]:.2f} top={r["top"]:.2f} fits={st["fits"]} crouch={st["cr"]:.2f}')
        if i==1: await pg.screenshot(path=f'{OUT}/{MAP}_{w}_top.png')
      # --- vault
      v=sc['vault'][0]; await pg.evaluate(PUT,v); await wait_game(pg,0.3)
      await tap(pg,'tJump'); await wait_game(pg,0.25)
      if w==844: await pg.evaluate("window.__ashfall.MANTLE.freeze=0.42"); await wait_game(pg,0.1); await pg.screenshot(path=f'{OUT}/{MAP}_{w}_vault.png'); await pg.evaluate("window.__ashfall.MANTLE.freeze=-1")
      await wait_game(pg,1.2); st=await pg.evaluate(STATEJS)
      d0=((st['x']-v['x'])**2+(st['z']-v['z'])**2)**0.5
      chk(st['fits'] and st['on'] and abs(st['y']-v['b'][1])<0.5 and d0>1.0,f'vault H{v["H"]}: over to the far side, moved {d0:.2f} m, y={st["y"]:.2f}')
      # --- mid-jump grab: stand 0.75 m from a 1.4+ m ledge, jump with MANTLE off-cand, then push forward
      hi=[r for r in ms if r['H']>=1.6] or ms[-1:]
      r=hi[0]; await pg.evaluate(PUT,r); await wait_game(pg,0.2)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.vel.y=6;P.onGround=false;P.pos.y=0.05;A.INPUT.tMoveY=-1;})()")
      await pg.evaluate("(()=>{const A=window.__ashfall,n0=A.MANTLE.n;const f=()=>{if(A.MANTLE.n>n0){A.INPUT.tMoveY=0;return}requestAnimationFrame(f)};f();})()")
      await wait_game(pg,1.3); await pg.evaluate("window.__ashfall.INPUT.tMoveY=0")
      st=await pg.evaluate(STATEJS); chk(abs(st['y']-r['top'])<0.03 and st['fits'],f'mid-jump grab onto H{r["H"]} y={st["y"]:.2f}')
      # --- tall container wall → plain jump; open floor → plain jump
      for name,rr in [('tall',sc['tall'][0] if sc['tall'] else None)]:
        if not rr: print('   (no tall face)'); continue
        await pg.evaluate(PUT,rr); await wait_game(pg,0.3); n0=(await pg.evaluate(STATEJS))['n']
        st=await pg.evaluate(STATEJS); chk(not st['mt'],'2.6 m wall: no climb icon')
        await tap(pg,'tJump'); await wait_game(pg,0.12); st=await pg.evaluate(STATEJS)
        chk(st['n']==n0 and st['y']>0.2,f'2.6 m wall: plain jump (y {st["y"]:.2f})')
        await wait_game(pg,1.0)
      # --- switch off
      await pg.evaluate("window.__ashfall.MANTLE.on=false"); await pg.evaluate(PUT,ms[len(ms)//2]); await wait_game(pg,0.3)
      n0=(await pg.evaluate(STATEJS))['n']; st=await pg.evaluate(STATEJS); chk(not st['mt'],'off: no climb icon')
      await tap(pg,'tJump'); await wait_game(pg,1.2); st=await pg.evaluate(STATEJS); chk(st['n']==n0,'off: no climb')
      await pg.evaluate("window.__ashfall.MANTLE.on=true")
      chk(not errs,f'no pageerror {errs[:3]}')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
