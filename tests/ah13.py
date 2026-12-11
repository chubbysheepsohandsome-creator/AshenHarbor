# dropped rifles (ashen-v37): a killed contractor lets go of his rifle; it tumbles to the floor beside him, lies flat
# on its side, gun-in-hands LOD copy hidden, far dropped rifles not drawn. 667/844/932 landscape; mid-air + rest
# screenshots; no pageerror.
import asyncio,os
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)][:int(os.environ.get('GDN','3'))]
OUT='/tmp/gd'
SETUP="""(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;
 const L=A.ENEMIES.filter(e=>!e.dead&&!e.boss);L.forEach((e,i)=>{e.pos.set(P.pos.x+300+i*4,P.pos.y,P.pos.z+300);e.root.position.copy(e.pos);e.home.copy(e.pos);});
 for(const da of [0,0.5,-0.5,1,-1,1.5,-1.5,2,-2,2.6,-2.6,3.1]){const a=P.yaw+da,gx=-Math.sin(a),gz=-Math.cos(a),ey=P.pos.y+1.2;
   if(A.raycast(P.pos.x,ey,P.pos.z,gx,0,gz,11)!==Infinity)continue;if(A.raycast(P.pos.x,P.pos.y+0.3,P.pos.z,gx,0,gz,11)!==Infinity)continue;
   P.yaw=a;P.pitch=-0.18;window.__dir={a,gx,gz,x:P.pos.x,y:P.pos.y,z:P.pos.z};break;}
 window.__L=L;return !!window.__dir})()"""
PLACE="""([i,d,turn])=>{const A=window.__ashfall,P=A.PLAYER,D=window.__dir,e=window.__L[i];
 P.pos.set(D.x,D.y,D.z);P.vel.set(0,0,0);P.yaw=D.a;P.pitch=-0.18;
 e.pos.set(D.x+D.gx*d,D.y,D.z+D.gz*d);e.vel.set(0,0,0);e.root.position.copy(e.pos);e.home.copy(e.pos);e.guard=true;e.pts=[[e.pos.x,e.pos.z]];
 e.yaw=e.yawT=D.a+turn;e.root.rotation.y=e.yaw;e.state='guard';e.alert=0;e.seeT=0;e.tgt=null;return true}"""
KILL="""([i,part])=>{const A=window.__ashfall,P=A.PLAYER,e=window.__L[i];e.damage(5000,part,P.pos.clone(),A.LOCALT);return e.dead}"""
STATE="""(i)=>{const A=window.__ashfall,T=A.THREE,e=window.__L[i],D=A.GUNDROP.list.find(d=>d.e===e);if(!D)return null;
 const g=D.gun,up=new T.Vector3(1,0,0).applyQuaternion(D.piv.quaternion);
 return {inScene:D.piv.parent===A.cam.parent||!!D.piv.parent&&D.piv.parent.isScene,inArms:g.parent!==D.piv,done:D.done,y:+(D.piv.position.y-D.gy).toFixed(3),gy:D.gy,
  hx:+(D.piv.position.y-D.gy).toFixed(3),flat:+Math.abs(up.y).toFixed(3),dist:+Math.hypot(D.piv.position.x-e.pos.x,D.piv.position.z-e.pos.z).toFixed(2),
  lo:e.s.gunLo.visible,side:(()=>{const F=e.fall,fa=F.yaw0+F.twist,s=F.dir>0?-1:1,fx=-Math.sin(fa)*s,fz=-Math.cos(fa)*s,dx=D.piv.position.x-e.pos.x,dz=D.piv.position.z-e.pos.z;return [+(dx*fx+dz*fz).toFixed(2),+Math.abs(dx*fz-dz*fx).toFixed(2)]})(),vis:D.piv.visible,gv:g.visible,bounce:D.bounce}}"""
async def wait(pg,s): await pg.evaluate(f"(async()=>{{const A=window.__ashfall,t0=A.TIME;while(A.TIME-t0<{s})await new Promise(r=>setTimeout(r,40));}})()")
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
      await ctx.add_init_script("try{localStorage.setItem('ashfall.settings',JSON.stringify({autoFire:false}))}catch(e){}")
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      if not await pg.evaluate(SETUP): print(w,'no clear lane');ok=False;await ctx.close();continue
      # 1) body shot, side-on at 6 m: mid-air screenshot, then at rest
      await pg.evaluate(PLACE,[0,6,1.57]);await wait(pg,0.3)
      await pg.evaluate(KILL,[0,'chest']);await wait(pg,0.12)
      await pg.evaluate("window.__ashfall.GUNDROP.freeze=true");await wait(pg,0.2)
      mid=await pg.evaluate(STATE,0);print(w,h,'mid',mid)
      chk(mid is not None and mid['inScene'] and not mid['inArms'] and not mid['lo'],'gun not detached '+str(mid))
      chk(mid and mid['y']>0.15,'not airborne when frozen')
      await pg.screenshot(path=f'{OUT}/{w}_air.png')
      await pg.evaluate("window.__ashfall.GUNDROP.freeze=false");await wait(pg,1.8)
      r=await pg.evaluate(STATE,0);print('  rest',r)
      chk(r['done'],'not settled');chk(0.015<r['y']<0.08,'not lying on the floor');chk(r['flat']>0.97,'not flat on its side');chk(r['dist']<2.6,'flew too far');chk(r['side'][1]>0.5,'rifle under the body');chk(r['gv'] and r['vis'],'not visible near')
      await pg.screenshot(path=f'{OUT}/{w}_rest.png')
      # close look without HUD / viewmodel (review only)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER,D=window.__dir;const e=window.__L[0],G=A.GUNDROP.list.find(d=>d.e===e).piv.position;P.pos.set(G.x+D.gz*2.2,D.y,G.z-D.gx*2.2);P.yaw=Math.atan2(-(G.x-P.pos.x),-(G.z-P.pos.z));P.pitch=-0.55;A.WEAPON.root.traverse(c=>{if(c.isMesh){c.userData.v=c.visible;c.visible=false}});document.querySelectorAll('#hud,#touch').forEach(el=>el.style.visibility='hidden');})()")
      await wait(pg,0.3);await pg.screenshot(path=f'{OUT}/{w}_close.png')
      await pg.evaluate("(()=>{const A=window.__ashfall;A.WEAPON.root.traverse(c=>{if(c.isMesh&&c.userData.v!==undefined)c.visible=c.userData.v});document.querySelectorAll('#hud,#touch').forEach(el=>el.style.visibility='');})()")
      # 2) head shot, facing the player at 4.5 m
      await pg.evaluate(PLACE,[1,4.5,0]);await wait(pg,0.3)
      await pg.evaluate(KILL,[1,'head']);await wait(pg,2.0)
      r2=await pg.evaluate(STATE,1);print('  head',r2)
      chk(r2 and r2['done'] and 0.015<r2['y']<0.08 and r2['flat']>0.97 and r2['dist']<2.6 and r2['side'][1]>0.5,'headshot drop '+str(r2))
      await pg.screenshot(path=f'{OUT}/{w}_head.png')
      # 3) killed with his back right against cover: the rifle must not go through it
      wall=await pg.evaluate("""(()=>{const A=window.__ashfall,P=A.PLAYER,e=window.__L[2];
        for(let k=0;k<400;k++){const x=P.pos.x+(Math.random()-0.5)*120,z=P.pos.z+(Math.random()-0.5)*120,a=Math.random()*6.283,dx=-Math.sin(a),dz=-Math.cos(a);
          const y=A.PLAYER.pos.y;const t=A.raycast(x,y+1.1,z,dx,0,dz,3);if(t===Infinity||t<0.9)continue;if(A.raycast(x,y+1.1,z,-dx,0,-dz,3)!==Infinity)continue;
          e.pos.set(x+dx*(t-0.5),y,z+dz*(t-0.5));e.root.position.copy(e.pos);e.yaw=a+Math.PI;e.root.rotation.y=e.yaw;e.state='guard';
          const from=new A.THREE.Vector3(e.pos.x-dx*5,y,e.pos.z-dz*5);e.damage(5000,'chest',from,A.LOCALT);return {x:e.pos.x,z:e.pos.z,dx,dz,t:t-0.5};}return null})()""")
      if wall:
        await wait(pg,1.8)
        r3=await pg.evaluate("""(w)=>{const A=window.__ashfall,D=A.GUNDROP.list.find(d=>d.e===window.__L[2]);const p=D.piv.position;
          const along=(p.x-w.x)*w.dx+(p.z-w.z)*w.dz;return {done:D.done,along:+along.toFixed(2),wall:+w.t.toFixed(2)}}""",wall)
        print('  wall',r3);chk(r3['done'] and r3['along']<r3['wall']+0.05,'rifle went through cover '+str(r3))
      else: print('  wall case: no spot found (skipped)')
      # 4) walk 45 m away: far dropped rifles are not drawn
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER,D=window.__dir;P.pos.set(D.x-D.gx*45,D.y+40,D.z-D.gz*45);})()");await wait(pg,0.7)
      far=await pg.evaluate("window.__ashfall.GUNDROP.list.filter(d=>d.e===window.__L[0]).map(d=>d.piv.visible)")
      chk(far==[False],'far rifle still drawn '+str(far))
      print('  errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
