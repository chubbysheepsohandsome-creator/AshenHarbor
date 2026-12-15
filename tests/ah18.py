# squad morale fall-back (ashen-v42): when squadmates drop around him, a contractor shouts, sprints to cover further from
# the shooter (hidden from him), then stays cautious. 667/844/932 landscape:
#  - 3 squadmates shot next to him → he falls back: FALL.n +1, 'fall' callout, ends >= 4 m further from the player within 5 game-s,
#    his spot is out of the player's line of sight at torso height, he does not fire while running;
#  - only one squadmate shot and he is healthy → he holds (no fall-back);
#  - FALL.on=false → never; no pageerror. Screenshots: callout on screen.
import asyncio,os,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/fb'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;});})()"
# put a squad of 4 at a spot (12-26 m in front, in sight) where the survivor has a fall-back spot; returns info
SETUP="""(want)=>{const A=window.__ashfall,P=A.PLAYER,T=A.LOCALT;const live=A.ENEMIES.filter(e=>!e.dead&&!e.boss&&!e.guard&&!e.puppet&&!e.fellBack);
 if(live.length<4)return null;const sq=live.slice(0,4);
 for(const d of [16,20,13,24,18])for(let k=0;k<24;k++){const a=P.yaw+(k%2?1:-1)*Math.floor((k+1)/2)*0.26;const gx=-Math.sin(a),gz=-Math.cos(a);
  const x=P.pos.x+gx*d,z=P.pos.z+gz*d,y=A.groundAt(x,z,P.pos.y+1.5);if(Math.abs(y-P.pos.y)>0.3)continue;
  if(A.raycast(P.pos.x,P.pos.y+1.6,P.pos.z,gx,0,gz,d+1)!==Infinity)continue;
  const s=sq[0];s.pos.set(x,y,z);s.root.position.copy(s.pos);const F=s.findFallback(T);if(!F&&want)continue;
  P.yaw=a;sq.forEach((e,i)=>{const ox=i?(i-2)*1.3:0,oz=i?1.2:0;e.pos.set(x+ox,y,z+oz);if(i)e.pos.y=A.groundAt(e.pos.x,e.pos.z,y+1.5);e.root.position.copy(e.pos);e.vel.set(0,0,0);
   e.state='combat';e.tgt=T;e.alert=1;e.lastKnown.copy(P.pos);e.spotT=A.TIME;e.cover=null;e.coverT=0.5;e.hp=e.maxHp;e.losses=[];e.fallWant=0;e.fellBack=false;});
  return {idx:s.idx,d,F:!!F,x,z}}
 return null}"""
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(400):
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
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.autoFire=false;})()")
      await pg.evaluate(PARK); await wait_game(pg,0.3)
      # 1. three squadmates shot next to him → fall back
      info=await pg.evaluate(SETUP,True); print(w,h,'setup',info)
      if not info: ok=False;print('  FAIL no spot with a fall-back'); await ctx.close(); continue
      await wait_game(pg,0.4)
      r=await pg.evaluate("""(i)=>{const A=window.__ashfall,P=A.PLAYER,T=A.LOCALT;const s=A.ENEMIES.find(e=>e.idx===i);const others=A.ENEMIES.filter(e=>!e.dead&&e!==s&&e.pos.distanceTo(s.pos)<4);
        const n0=A.FALL.n,r0=Math.random;Math.random=()=>0.1;try{for(const o of others.slice(0,3))o.damage(999,'body',P.pos,T);}finally{Math.random=r0}
        window.__fb={n0,d0:Math.hypot(s.pos.x-P.pos.x,s.pos.z-P.pos.z),shots:0};const sh=s.fire.bind(s);s.fire=(...a)=>{if(s.cover&&s.cover.fall&&Math.hypot(s.cover.x-s.pos.x,s.cover.z-s.pos.z)>0.7)window.__fb.shots++;return sh(...a)};
        return {killed:others.slice(0,3).length,want:!!s.fallWant}}""",info['idx'])
      print(' killed',r)
      await wait_game(pg,1.0)
      await pg.screenshot(path=f'{OUT}/{w}_call.png')
      mind=99
      for _ in range(16):
        await wait_game(pg,0.25)
        q=await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i),L=A.FALL.log.filter(l=>l.idx===i).pop();return L?Math.hypot(L.x-s.pos.x,L.z-s.pos.z):99}",info['idx'])
        mind=min(mind,q)
      res=await pg.evaluate("""(i)=>{const A=window.__ashfall,P=A.PLAYER;const s=A.ENEMIES.find(e=>e.idx===i);const d1=Math.hypot(s.pos.x-P.pos.x,s.pos.z-P.pos.z);
        const Lg=A.FALL.log.filter(l=>l.idx===i).pop()||{x:s.pos.x,z:s.pos.z};const ey=P.pos.y+1.6,tx=Lg.x-P.pos.x,ty=s.pos.y+0.8-ey,tz=Lg.z-P.pos.z,L=Math.hypot(tx,ty,tz);const blocked=A.raycast(P.pos.x,ey,P.pos.z,tx/L,ty/L,tz/L,L)<L-0.3;
        const cv=s.cover;const cd=cv?Math.hypot(cv.x-s.pos.x,cv.z-s.pos.z):-1;return {n:A.FALL.n-window.__fb.n0,cd,cfall:!!(cv&&cv.fall),crouch:s.crouch,peek:s.peeking,fell:!!s.fellBack,dead:s.dead,d0:window.__fb.d0,d1,blocked,shots:window.__fb.shots,vox:A.VOX.log.includes('fall'),state:s.state}}""",info['idx'])
      res['reach']=mind;print(' fall-back',res)
      if not (mind<1.5 and res['n']==1 and res['fell'] and res['vox'] and res['d1']-res['d0']>=4 and res['blocked'] and res['shots']==0): ok=False;print('  FAIL fall-back')
      await pg.screenshot(path=f'{OUT}/{w}_after.png')
      # 2. one squadmate down, survivor healthy → holds
      await pg.evaluate(PARK); await wait_game(pg,0.3)
      info=await pg.evaluate(SETUP,True)
      if info:
        await wait_game(pg,0.3)
        r=await pg.evaluate("""(i)=>{const A=window.__ashfall,P=A.PLAYER,T=A.LOCALT;const s=A.ENEMIES.find(e=>e.idx===i);const o=A.ENEMIES.find(e=>!e.dead&&e!==s&&e.pos.distanceTo(s.pos)<4);
          A.ENEMIES.filter(e=>!e.dead&&e!==s&&e!==o&&e.pos.distanceTo(s.pos)<4).forEach((e,k)=>{e.pos.x+=400+k;e.root.position.copy(e.pos)});
          const n0=A.FALL.n,r0=Math.random;Math.random=()=>0.1;try{o.damage(999,'body',P.pos,T)}finally{Math.random=r0}return n0}""",info['idx'])
        await wait_game(pg,2.5)
        n=await pg.evaluate("window.__ashfall.FALL.n")-r
        print(' one loss, healthy: fall-backs',n)
        if n: ok=False;print('  FAIL fell back after one loss')
      else: print(' (no spot for case 2)')
      # 3. feature off
      await pg.evaluate(PARK); await wait_game(pg,0.3)
      info=await pg.evaluate(SETUP,True)
      if info:
        await wait_game(pg,0.3)
        r=await pg.evaluate("""(i)=>{const A=window.__ashfall,P=A.PLAYER,T=A.LOCALT;A.FALL.on=false;const s=A.ENEMIES.find(e=>e.idx===i);const os=A.ENEMIES.filter(e=>!e.dead&&e!==s&&e.pos.distanceTo(s.pos)<4).slice(0,3);
          const n0=A.FALL.n,r0=Math.random;Math.random=()=>0.1;try{os.forEach(o=>o.damage(999,'body',P.pos,T))}finally{Math.random=r0}return n0}""",info['idx'])
        await wait_game(pg,2.5)
        n=await pg.evaluate("window.__ashfall.FALL.n")-r
        print(' off: fall-backs',n)
        if n: ok=False;print('  FAIL fell back with FALL.on=false')
        await pg.evaluate("window.__ashfall.FALL.on=true")
      print(' errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
