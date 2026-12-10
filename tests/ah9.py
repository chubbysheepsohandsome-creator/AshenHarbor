# enemy voice callouts (ashen-v33): subtitles placed over the shouter / at the screen side, never over buttons or HUD panels;
# real AI emits callouts in a fight; no pageerror. 667/844/932 landscape.
import asyncio,json,os
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
OUT='/tmp/vox'
PLACE="""(a)=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;const live=A.ENEMIES.filter(e=>!e.dead);
 const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw),rx=Math.cos(P.yaw),rz=-Math.sin(P.yaw);
 const put=(e,f,r)=>{e.pos.set(P.pos.x+fx*f+rx*r,P.pos.y,P.pos.z+fz*f+rz*r);e.root.position.copy(e.pos);e.voxT=-99;};
 A.VOX.live.length=0;A.VOX.lastT=-9;
 if(a==='front'){put(live[0],12,-2.5);put(live[1],16,3);A.voxSay(live[0],'reload');A.VOX.lastT=-9;A.voxSay(live[1],'nade');}
 else {put(live[0],-6,-9);put(live[1],-8,9);put(live[2],-12,-6);A.voxSay(live[0],'flank');A.VOX.lastT=-9;A.voxSay(live[1],'spot');A.VOX.lastT=-9;A.voxSay(live[2],'down');}
 return A.VOX.live.length}"""
RECTS="""(()=>{const o={};for(const el of document.querySelectorAll('#touch .tbtn, #vitals, #topLeft, #weaponInfo, #minimapWrap')){if(el.hidden||getComputedStyle(el).display==='none'||el.getBoundingClientRect().width<2)continue;const b=el.getBoundingClientRect();o[el.id||el.className]=[b.left,b.top,b.right,b.bottom]}
 const v=[...document.querySelectorAll('#voxMk b')].filter(b=>+getComputedStyle(b).opacity>0.05).map(b=>{const r=b.getBoundingClientRect();return [b.textContent,r.left,r.top,r.right,r.bottom,getComputedStyle(b.children[0]).fontSize]});return {o,v}})()"""
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    ok=True
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      await pg.evaluate("window.__ashfall.initAudio()")
      for mode in ['front','side']:
        n=await pg.evaluate(PLACE,mode);await pg.wait_for_timeout(400)
        r=await pg.evaluate(RECTS)
        await pg.screenshot(path=f'{OUT}/{w}_{mode}.png')
        vis=r['v'];print(w,h,mode,'live',n,'shown',[(t,[round(x) for x in q],fs) for t,*q,fs in [(v[0],v[1],v[2],v[3],v[4],v[5]) for v in vis]])
        if len(vis)!=n: ok=False;print('  FAIL count')
        for t,l,tp,rr,bt,fs in vis:
          if l<0 or tp<0 or rr>w or bt>h: ok=False;print('  FAIL offscreen',t)
          if mode=='side':
            for k,B in r['o'].items():
              if l<B[2] and B[0]<rr and tp<B[3] and B[1]<bt: ok=False;print('  FAIL overlap',t,k,B)
        if True:
          vs=sorted(vis,key=lambda v:v[2])
          for i in range(len(vs)):
            for j in range(i+1,len(vs)):
              A,B=vs[i],vs[j]
              if A[1]<B[3] and B[1]<A[3] and A[2]<B[4] and B[2]<A[4]: ok=False;print('  FAIL bubbles overlap',A[0],B[0])
      t0=await pg.evaluate("window.__ashfall.TIME")
      for _ in range(120):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("window.__ashfall.TIME")-t0>2.6: break
      left=await pg.evaluate("[[...document.querySelectorAll('#voxMk b')].filter(b=>+getComputedStyle(b).opacity>0.05).length, window.__ashfall.VOX.live.length, window.__ashfall.VOX.live.filter(l=>window.__ashfall.TIME-l.t0>2.4).length]")
      print(' after fade: shown/live/stale',left)
      if left[0]>left[1] or left[2]: ok=False;print('  FAIL bubbles did not fade',left)
      # real fight: put one contractor 15 m in front facing the player, run 20 s
      fe=await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);
        A.VOX.live.length=0;A.VOX.log.length=0;
        // everyone else far away; one contractor 11 m ahead, unaware, facing the player
        const L=A.ENEMIES.filter(e=>!e.dead&&!e.boss);L.forEach((e,i)=>{if(i){e.pos.set(P.pos.x+400+i*3,P.pos.y,P.pos.z+400);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;}});
        const e=L[0];let px=P.pos.x+fx*11,pz=P.pos.z+fz*11;
        found:for(const d of [11,9,13,7])for(const da of [0,0.3,-0.3,0.6,-0.6,1,-1,1.5,-1.5]){const a=P.yaw+da,gx=-Math.sin(a),gz=-Math.cos(a),x=P.pos.x+gx*d,z=P.pos.z+gz*d;
          const ey=P.pos.y+1.6;if(A.raycast(P.pos.x,ey,P.pos.z,gx,0,gz,d)!==Infinity)continue;if(A.raycast(x,ey+1,z,0,-1,0,1.7)!==Infinity)continue;px=x;pz=z;P.yaw=a;break found}
        e.pos.set(px,P.pos.y,pz);e.root.position.copy(e.pos);e.yaw=e.yawT=Math.atan2(P.pos.x-px,P.pos.z-pz)+Math.PI;e.state='patrol';e.wait=8;e.seeT=0;e.alert=1;e.tgt=null;e.voxT=-99;e.ammo=6;e.cover=null;
        return e.idx})()""")
      t0=await pg.evaluate("window.__ashfall.TIME")
      for _ in range(300):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("window.__ashfall.TIME")-t0>25: break
      print(' game seconds',round(await pg.evaluate("window.__ashfall.TIME")-t0,1))
      lg=await pg.evaluate("[window.__ashfall.VOX.log.slice(), window.__ashfall.VOX.n]")
      print(' fight log',lg, await pg.evaluate("(i)=>{const e=window.__ashfall.ENEMIES[i];return [e.state,e.dead,Math.round(e.pos.distanceTo(window.__ashfall.PLAYER.pos))]}",fe))
      if 'spot' not in lg[0]: ok=False;print('  FAIL fight did not produce a spot callout')
      rl=await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss);const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);
        e.pos.set(P.pos.x+fx*12,P.pos.y,P.pos.z+fz*12);e.root.position.copy(e.pos);e.state='combat';e.tgt=A.LOCALT;e.voxT=-99;A.VOX.lastT=-9;e.ammo=1;e.burst=1;e.shotCD=0;e.aimT=9;e.reloadT=0;
        e.yaw=e.yawT=Math.atan2(fx,fz);const n=A.VOX.log.length;e.shoot(0.016,12,A.DIFF.normal);return [e.reloadT>0,A.VOX.log.slice(n)]})()""")
      print(' reload hook',rl)
      if not rl[0] or 'reload' not in rl[1]: ok=False;print('  FAIL reload callout')
      await pg.screenshot(path=f'{OUT}/{w}_fight.png')
      print(' errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
