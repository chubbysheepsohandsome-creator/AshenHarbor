# sound visualisation (ashen-v39): unseen gunfire / footsteps get a marker on a ring round the crosshair.
# 667/844/932 landscape: real enemy shot from behind → orange marker below crosshair with distance; shot in plain sight in front → none;
# footsteps behind → white marker; 24-direction sweep: markers inside the screen, never over touch buttons / HUD panels;
# max 6, fade after hold; setting off → none; no pageerror.
import asyncio,os,math
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
import sys
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/sv'
MK="""(()=>{const r=[];for(const b of document.querySelectorAll('#sndVis b')){const o=+getComputedStyle(b).opacity;if(o<0.05)continue;const q=b.getBoundingClientRect(),e=b.lastChild.getBoundingClientRect();
 r.push({cls:b.className,t:b.lastChild.textContent,x:(q.left+q.right)/2,y:(q.top+q.bottom)/2,l:Math.min(q.left,e.width?e.left:1e9),tp:q.top,rr:Math.max(q.right,e.width?e.right:-1e9),bt:Math.max(q.bottom,e.width?e.bottom:-1e9),o})}return r})()"""
RECTS="""(()=>{const o={};for(const el of document.querySelectorAll('#touch .tbtn, #vitals, #topLeft, #weaponInfo, #minimapWrap, #compass')){if(el.hidden||getComputedStyle(el).display==='none'||el.getBoundingClientRect().width<2)continue;const b=el.getBoundingClientRect();o[(el.id||el.className)+'@'+Math.round(b.left)]=[b.left,b.top,b.right,b.bottom]}return o})()"""
CLEAR="(()=>{const A=window.__ashfall;A.sndVisClear();})()"
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(200):
    await pg.wait_for_timeout(150)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;});})()")
      await wait_game(pg,0.3); await pg.evaluate(CLEAR); await wait_game(pg,0.2)
      # 1. real enemy shot from behind (24 m), aimed at the player
      r=await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss);const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);
        e.pos.set(P.pos.x-fx*24,P.pos.y,P.pos.z-fz*24);e.root.position.copy(e.pos);e.updateMatrixWorld&&0;e.root.updateMatrixWorld(true);e.state='combat';e.tgt=A.LOCALT;e.ammo=10;e.burst=1;e.shotCD=0;e.aimT=9;e.reloadT=0;
        e.yaw=e.yawT=Math.atan2(-fx,-fz)+Math.PI;const n=A.SNDVIS.n;e.shoot(0.016,24,A.DIFF.normal);return [A.SNDVIS.n-n,e.idx]})()""")
      await wait_game(pg,0.15)
      m=await pg.evaluate(MK);print(w,h,'behind shot pings',r,'markers',[(x['cls'],x['t'],round(x['x']),round(x['y'])) for x in m])
      cx,cy=w/2,h/2
      if not (len(m)==1 and m[0]['cls']=='' and m[0]['y']>cy+90 and abs(m[0]['x']-cx)<14 and m[0]['t'].endswith('m') and abs(int(m[0]['t'][:-1])-24)<=2): ok=False;print('  FAIL behind-shot marker')
      await pg.screenshot(path=f'{OUT}/{w}_behind.png')
      # 2. shot in plain sight straight ahead → no marker
      await pg.evaluate(CLEAR)
      r=await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss);
        for(const d of [10,8,12,6])for(const da of [0,0.3,-0.3,0.6,-0.6,1,-1,1.5,-1.5,2,-2,2.5,-2.5,3]){const a=P.yaw+da,gx=-Math.sin(a),gz=-Math.cos(a),x=P.pos.x+gx*d,z=P.pos.z+gz*d,ey=P.pos.y+1.6;
          if(A.raycast(P.pos.x,ey,P.pos.z,gx,0,gz,d+1)!==Infinity)continue;P.yaw=a;e.pos.set(x,P.pos.y,z);e.root.position.copy(e.pos);e.root.updateMatrixWorld(true);e.yaw=e.yawT=Math.atan2(P.pos.x-x,P.pos.z-z)+Math.PI;
          e.state='combat';e.tgt=A.LOCALT;e.ammo=10;e.burst=1;e.shotCD=0;e.aimT=9;e.reloadT=0;return [d,da]}return null})()""")
      await wait_game(pg,0.2)
      n0=await pg.evaluate("window.__ashfall.SNDVIS.n")
      await pg.evaluate("(()=>{const A=window.__ashfall;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss);e.shoot(0.016,10,A.DIFF.normal)})()")
      await wait_game(pg,0.15)
      m=await pg.evaluate(MK);n1=await pg.evaluate("window.__ashfall.SNDVIS.n");print(' front shot placed',r,'markers',len(m),'pings',n1-n0)
      if r and (len(m) or n1!=n0): ok=False;print('  FAIL marker for a shot in plain sight')
      await pg.screenshot(path=f'{OUT}/{w}_front.png')
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;});})()")
      # 3. footsteps 6 m behind (walk cycle driven directly)
      await pg.evaluate(CLEAR)
      st=await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss);const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw),rx=Math.cos(P.yaw),rz=-Math.sin(P.yaw);
        e.state='patrol';e.tgt=null;e.pos.set(P.pos.x-fx*6+rx*3,P.pos.y,P.pos.z-fz*6+rz*3);e.root.position.copy(e.pos);const n=A.SNDVIS.n;
        for(let i=0;i<40;i++)A.animateSoldierT(e.s,0.03,2.6,0,0,0,0,0);return A.SNDVIS.n-n})()""")
      await wait_game(pg,0.1)
      m=await pg.evaluate(MK);print(' step pings',st,'markers',[(x['cls'],round(x['x']),round(x['y'])) for x in m])
      if not (st>0 and len(m)==1 and m[0]['cls']=='step' and m[0]['y']>cy and m[0]['x']>cx): ok=False;print('  FAIL step marker')
      await pg.screenshot(path=f'{OUT}/{w}_step.png')
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;});})()")
      # 4. 24-direction sweep, 6 at a time: inside screen, no overlap with HUD / touch buttons
      await pg.evaluate(CLEAR); await wait_game(pg,1.2); rects=await pg.evaluate(RECTS); bad=0; allm=[]
      for k in range(4):
        await pg.evaluate("""(k)=>{const A=window.__ashfall,P=A.PLAYER;A.sndVisClear();for(let j=0;j<6;j++){const i=k*6+j,a=P.yaw+i*Math.PI/12+0.01,d=8+i;
          A.soundPing('t'+i,j%2?'step':'gun',{x:P.pos.x-Math.sin(a)*d,y:P.pos.y+40,z:P.pos.z-Math.cos(a)*d},d,200)}}""",k)
        await wait_game(pg,0.1)
        m=await pg.evaluate(MK);allm+=m
        if len(m)!=6: ok=False;print('  FAIL sweep count',k,len(m))
        for x in m:
          if x['l']<0 or x['tp']<0 or x['rr']>w or x['bt']>h: bad+=1;print('  FAIL offscreen',x)
          for nm,B in rects.items():
            if x['l']<B[2] and B[0]<x['rr'] and x['tp']<B[3] and B[1]<x['bt']: bad+=1;print('  FAIL overlap',nm,[round(v) for v in B],round(x['x']),round(x['y']),x['t'])
      if bad: ok=False
      print(' sweep markers',len(allm),'problems',bad)
      await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER;A.sndVisClear();for(let i=0;i<10;i++){const a=P.yaw+i*0.63+0.2,d=9+i*3;A.soundPing('s'+i,i<3?'gun':'step',{x:P.pos.x-Math.sin(a)*d,y:P.pos.y+40,z:P.pos.z-Math.cos(a)*d},d,200)}})()""")
      await wait_game(pg,0.1)
      m=await pg.evaluate(MK);g=sum(1 for x in m if x['cls']=='');print(' 10 sources → shown',len(m),'gun',g)
      if len(m)!=6 or g!=3: ok=False;print('  FAIL cap/priority')
      await pg.screenshot(path=f'{OUT}/{w}_many.png')
      await wait_game(pg,2.0)
      m=await pg.evaluate(MK);print(' after 2 s',len(m),await pg.evaluate("[...window.__ashfall.SNDVIS.src].map(([k,s])=>[k,s.kind,Math.round(s.d),+(window.__ashfall.TIME-s.t).toFixed(2)])"))
      if m: ok=False;print('  FAIL did not fade')
      # 5. setting off
      await pg.evaluate("(()=>{const A=window.__ashfall;document.getElementById('svSeg').querySelector('[data-v=\"0\"]').click();const P=A.PLAYER;A.soundPing('x','gun',{x:P.pos.x+20,y:P.pos.y+40,z:P.pos.z},20,200)})()")
      await wait_game(pg,0.1)
      m=await pg.evaluate(MK);print(' setting off',len(m))
      if m: ok=False;print('  FAIL setting off')
      await pg.evaluate("document.getElementById('svSeg').querySelector('[data-v=\"1\"]').click()")
      print(' errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
