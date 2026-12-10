# wounded contractors (ashen-v34): below 40% health they limp (uneven gait, hip dip, hunch), move ~40% slower,
# shoot a bit worse, drip blood, shout when hit into it, and recover after patching up. 667/844/932 landscape; no pageerror.
import asyncio,os
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
OUT='/tmp/wound'
SETUP="""(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.VOX.on=true;
 const L=A.ENEMIES.filter(e=>!e.dead&&!e.boss);L.forEach((e,i)=>{if(i){e.pos.set(P.pos.x+400+i*3,P.pos.y,P.pos.z+400);e.root.position.copy(e.pos);}});
 // find a clear lane: enemy walks across the view 9 m ahead
 for(const d of [9,11,7,13])for(const da of [0,0.4,-0.4,0.8,-0.8,1.2,-1.2,1.6,-1.6,2.2,-2.2,3]){const a=P.yaw+da,gx=-Math.sin(a),gz=-Math.cos(a),cx=P.pos.x+gx*d,cz=P.pos.z+gz*d,rx=Math.cos(a),rz=-Math.sin(a),ey=P.pos.y+1.2;
   if(A.raycast(P.pos.x,ey,P.pos.z,gx,0,gz,d)!==Infinity)continue;
   if(A.raycast(cx-rx*5,ey,cz-rz*5,rx,0,rz,10)!==Infinity)continue;
   if(A.raycast(cx-rx*5,P.pos.y+0.3,cz-rz*5,rx,0,rz,10)!==Infinity)continue;
   P.yaw=a;window.__lane={x0:cx-rx*5,z0:cz-rz*5,x1:cx+rx*5,z1:cz+rz*5};break;}
 const e=L[0];window.__we=e;return !!window.__lane})()"""
RUN="""async(hpk)=>{const A=window.__ashfall,P=A.PLAYER,e=window.__we,l=window.__lane;
 e.hp=e.maxHp*hpk;e.wound=hpk<0.4?1:0;e.state='patrol';e.tgt=null;e.alert=0;e.seeT=-1e9;e.healT=0;e.nade=null;
 e.pos.set(l.x0,P.pos.y,l.z0);e.root.position.copy(e.pos);e.pts=[[l.x1,l.z1],[l.x0,l.z0]];e.pi=0;e.wait=0;
 const n0=A.WDRIP.n,t0=A.TIME;let sp=[],ry=[],ux=[];
 while(A.TIME-t0<3.2){await new Promise(r=>setTimeout(r,60));e.seeT=-1e9;e.state='patrol';e.wait=0;const v=Math.hypot(e.vel.x,e.vel.z);if(A.TIME-t0>0.8&&v>0.2)sp.push(v);ry.push(e.s.upper.position.y);ux.push(e.s.upper.rotation.x);}
 const m=a=>a.reduce((x,y)=>x+y,0)/Math.max(1,a.length);
 return {speed:+m(sp).toFixed(2),drips:A.WDRIP.n-n0,wound:+e.wound.toFixed(2),hunch:+m(ux).toFixed(3),dipRange:+(Math.max(...ry)-Math.min(...ry)).toFixed(3)}}"""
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
      lane=await pg.evaluate(SETUP)
      if not lane: print(w,'no clear lane');ok=False;await ctx.close();continue
      full=await pg.evaluate(RUN,1.0)
      wnd=await pg.evaluate(RUN,0.3)
      await pg.screenshot(path=f'{OUT}/{w}_wounded.png')
      print(w,h,'healthy',full,'wounded',wnd)
      if not(wnd['speed']<full['speed']*0.72 and wnd['speed']>full['speed']*0.45): ok=False;print('  FAIL speed')
      if full['drips']!=0 or wnd['drips']<3: ok=False;print('  FAIL drips')
      if not(wnd['hunch']>full['hunch']+0.08 and wnd['dipRange']>full['dipRange']*2): ok=False;print('  FAIL limp pose')
      # hit into the wounded state -> 'hurt' callout; patched up -> limp fades
      r=await pg.evaluate("""async()=>{const A=window.__ashfall,P=A.PLAYER,e=window.__we;A.VOX.log.length=0;A.VOX.lastT=-9;e.voxT=-99;e.hp=e.maxHp*0.5;e.armor=0;
        e.damage(e.maxHp*0.2,'leg',P.pos);const t1=A.TIME;while(A.TIME-t1<0.8)await new Promise(r=>setTimeout(r,50));const said=A.VOX.log.slice();
        e.hp=e.maxHp*0.75;const t0=A.TIME;while(A.TIME-t0<2.5)await new Promise(r=>setTimeout(r,100));return {said,wound:+e.wound.toFixed(2),dead:e.dead}}""")
      print('  hit/heal',r)
      if 'hurt' not in r['said'] or r['wound']>0.05 or r['dead']: ok=False;print('  FAIL hurt/heal')
      print('  errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
