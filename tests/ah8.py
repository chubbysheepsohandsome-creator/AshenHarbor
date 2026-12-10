import asyncio,json,os
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
FIND="""(()=>{const A=window.__ashfall,H=window.__hit,P=A.PLAYER;const rc=H.raycast;
const blocked=(a,b)=>{const dx=b[0]-a[0],dy=b[1]-a[1],dz=b[2]-a[2],L=Math.hypot(dx,dy,dz);return H.bulletcast(a[0],a[1],a[2],dx/L,dy/L,dz/L,L)<L-0.05};
const ground=(x,z)=>{const t=rc(x,P.pos.y+25,z,0,-1,0,60,false);return t===Infinity?null:P.pos.y+25-t};
let seed=7;const R=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
for(let i=0;i<40000;i++){const x=P.pos.x+(R()-.5)*240,z=P.pos.z+(R()-.5)*240;const y=ground(x,z);if(y==null||Math.abs(y-P.pos.y)>0.6)continue;
 const yaw=R()*6.283,fx=-Math.sin(yaw),fz=-Math.cos(yaw),rx=Math.cos(yaw),rz=-Math.sin(yaw);
 for(const side of [1,-1]){
 const qx=x+fx*14,qz=z+fz*14,qy=ground(qx,qz);if(qy==null||Math.abs(qy-y)>0.6)continue;
 const side_t=rc(x,y+1.62,z,rx*side,0,rz*side,0.75,false);if(side_t!==Infinity)continue;
 const Q=[qx,qy+1.5,qz];
 let cov=true;for(const o of [-0.35,0,0.2])for(const hh of [0.3,1.0,1.4,1.7]){if(!blocked(Q,[x+rx*side*o,y+hh,z+rz*side*o])||!blocked([Q[0]+rx*0.3,Q[1],Q[2]+rz*0.3],[x+rx*side*o,y+hh,z+rz*side*o])||!blocked([Q[0]-rx*0.3,Q[1],Q[2]-rz*0.3],[x+rx*side*o,y+hh,z+rz*side*o]))cov=false}if(!cov)continue;
 const lx=x+rx*side*0.42,lz=z+rz*side*0.42;
 if(blocked(Q,[lx,y+1.56,lz])||blocked(Q,[lx,y+1.2,lz]))continue;
 if(blocked([x,y+1.62,z],[x+fx*0.6,y+1.62,z+fz*0.6]))continue;
 return {x,y,z,yaw,side,qx,qy,qz};}}return null})()"""
FIRE="""(s)=>{const A=window.__ashfall,P=A.PLAYER;const E=A.ENEMIES.find(e=>!e.dead);const T=A.LOCALT;
 P.hp=P.maxHp=1e6;P.armor=0;let hits=0,heads=0;const h0=A.DLOG?A.DLOG:null;
 const sx=E.pos.x,sy=E.pos.y,sz=E.pos.z;
 E.pos.set(s.qx,s.qy,s.qz);E.yaw=Math.atan2(-(P.pos.x-s.qx),-(P.pos.z-s.qz));E.root.position.copy(E.pos);E.root.rotation.y=E.yaw;E.tgt=T;E.aimT=3;
 const D=A.DIFF.easy;const nlog=()=>(window.__ashfall.DLOG.hits||window.__ashfall.DLOG.list||[]).length;
 for(let i=0;i<400;i++){const hp=P.hp;E.fire(14,D);if(P.hp<hp)hits++;}
 const cam=A.cam.position;E.root.updateMatrixWorld(true);return {hits,lean:P.lean,camOff:Math.hypot(cam.x-P.pos.x,cam.z-P.pos.z)}}"""
async def main():
  os.makedirs('/tmp/lean/s',exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      rects=await pg.evaluate("""(()=>{const o={};for(const el of document.querySelectorAll('#touch .tbtn, #vitals, #topLeft, #weaponInfo, #minimapWrap, #compass')){if(el.hidden||getComputedStyle(el).display==='none')continue;const b=el.getBoundingClientRect();o[el.id]=[b.left,b.top,b.right,b.bottom]}return o})()""")
      ov=[]
      for a in ['tLeanL','tLeanR']:
        A=rects[a]
        if A[2]-A[0]<44 or A[3]-A[1]<44: ov.append((a,'small',A))
        if A[0]<0 or A[2]>w or A[3]>h: ov.append((a,'off',A))
        for k,B in rects.items():
          if k==a: continue
          if A[0]<B[2] and B[0]<A[2] and A[1]<B[3] and B[1]<A[3]: ov.append((a,k))
      stick=await pg.evaluate("(()=>{const b=document.getElementById('stick').getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]})()")
      for a in ['tLeanL','tLeanR']:
        A=rects[a]
        if A[0]<stick[2] and stick[0]<A[2] and A[1]<stick[3] and stick[1]<A[3]: ov.append((a,'stickHint'))
      print(w,h,'lean rects',rects['tLeanL'],rects['tLeanR'],'tFire2',rects['tFire2'],'vitals',rects['vitals'],'stick',stick,'overlaps',ov)
      if ov: ok=False
      async def tap(id):
        r=rects[id];await pg.touchscreen.tap((r[0]+r[2])/2,(r[1]+r[3])/2);await pg.wait_for_timeout(1500)
        return await pg.evaluate("[window.__ashfall.INPUT.tLean, window.__ashfall.PLAYER.lean, Math.hypot(window.__ashfall.cam.position.x-window.__ashfall.PLAYER.pos.x, window.__ashfall.cam.position.z-window.__ashfall.PLAYER.pos.z), document.getElementById('tLeanL').classList.contains('on'), document.getElementById('tLeanR').classList.contains('on')]")
      seq=[]
      seq.append(('L',await tap('tLeanL')))
      await pg.screenshot(path=f'/tmp/lean/s/{w}_leanL.png')
      seq.append(('L again',await tap('tLeanL')))
      seq.append(('R',await tap('tLeanR')))
      await pg.screenshot(path=f'/tmp/lean/s/{w}_leanR.png')
      seq.append(('L from R',await tap('tLeanL')))
      await pg.evaluate("window.__ashfall.INPUT.tMoveY=-1;window.__ashfall.INPUT.tSprint=true");await pg.wait_for_timeout(700)
      seq.append(('sprint',await pg.evaluate("[window.__ashfall.INPUT.tLean, window.__ashfall.PLAYER.lean, window.__ashfall.PLAYER.sprinting]")))
      await pg.evaluate("window.__ashfall.INPUT.tMoveY=0;window.__ashfall.INPUT.tSprint=false");await pg.wait_for_timeout(300)
      print(' taps',seq)
      exp=[-1,0,1,-1]
      for (n,v),e in zip(seq,exp):
        if v[0]!=e or abs(v[1]-e)>0.4: ok=False;print('  FAIL',n,v)
      if seq[4][1][0]!=0: ok=False;print('  FAIL sprint did not cancel')
      if w==844:
        s=await pg.evaluate(FIND);print(' corner',s)
        if not s: ok=False;print("  FAIL no corner")
        if s:
          await pg.evaluate("(s)=>{const A=window.__ashfall,P=A.PLAYER;P.pos.set(s.x,s.y,s.z);P.vel.set(0,0,0);P.yaw=s.yaw;P.pitch=0;A.setTLean(0)}",s);await pg.wait_for_timeout(800)
          r0=await pg.evaluate(FIRE,s)
          await pg.evaluate("(s)=>{const A=window.__ashfall,P=A.PLAYER;P.pos.set(s.x,s.y,s.z);P.vel.set(0,0,0);P.yaw=s.yaw;A.setTLean(s.side)}",s);await pg.wait_for_timeout(900)
          await pg.screenshot(path=f'/tmp/lean/s/{w}_peek.png')
          r1=await pg.evaluate(FIRE,s)
          print(' AI fire 400 shots: straight',r0,' leaning',r1)
          if r0['hits']>4 or r1['hits']<20: ok=False;print('  FAIL AI exposure')
      print(' errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
