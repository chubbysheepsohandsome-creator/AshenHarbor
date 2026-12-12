# contractor loadouts (ashen-v38): rifleman / 冲锋手 SMG / 精确射手 DMR. Checks per phone size (667/844/932 landscape):
# roster mix and gun models per kit, fire rate + damage per kit at 15 m and 45 m (SMG strongest up close, DMR at range),
# DMR scope glint appears when a marksman lines up on you from range (and never for a rifleman), killfeed names the kit;
# line-up and glint screenshots; no pageerror.
import asyncio,os,json
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)][:int(os.environ.get('KN','3'))]
OUT='/tmp/kits'
SETUP="""(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;
 const L=A.ENEMIES.filter(e=>!e.dead&&!e.boss);L.forEach((e,i)=>{e.pos.set(P.pos.x+300+i*4,P.pos.y,P.pos.z+300);e.root.position.copy(e.pos);e.home.copy(e.pos);e.guard=true;e.pts=[[e.pos.x,e.pos.z]];e.state='guard';});
 window.__L=L;const c={};for(const e of A.ENEMIES)c[e.kit.id]=(c[e.kit.id]||0)+1;
 const len=(e)=>{const g=e.s.gunHi.geometry;g.computeBoundingBox();return +(-g.boundingBox.min.z).toFixed(3)};
 const geo={};for(const e of L)geo[e.kit.id]=[len(e),+e.muzzleLocal.z.toFixed(3),e.magSize];
 return {counts:c,geo,kitOk:A.ENEMIES.every(e=>e.kit===A.kitFor(e.idx,e.boss))}})()"""
# synchronous duel 60 m up in the sky (nothing in the way): count shots and damage per kit
DUEL="""([kid,d])=>{const A=window.__ashfall,P=A.PLAYER,e=window.__L.find(x=>x.kit.id===kid);const D=A.DIFF.normal;
 const sv={x:P.pos.x,y:P.pos.y,z:P.pos.z,ex:e.pos.x,ey:e.pos.y,ez:e.pos.z};
 P.pos.set(sv.x,sv.y+70,sv.z);P.crouch=0;P.lean=0;const cy=A.cam.position.y;A.cam.position.y+=70;
 e.pos.set(sv.x,sv.y+70,sv.z+d);e.root.position.copy(e.pos);e.root.updateMatrixWorld(true);
 e.yaw=e.yawT=Math.atan2(-(P.pos.x-e.pos.x),-(P.pos.z-e.pos.z));e.root.rotation.y=e.yaw;e.root.updateMatrixWorld(true);
 e.tgt=A.LOCALT;e.state='combat';e.aimT=6;e.suppress=0;e.wound=0;e.reloadT=0;e.ammo=e.magSize;e.burst=0;e.burstPause=0;e.shotCD=0;
 A.DLOG.hits.length=0;const h0=0;let shots=0;const of=e.fire.bind(e);e.fire=(a,b)=>{shots++;of(a,b)};
 let nh=0,dmg=0;const flush=()=>{for(const h of A.DLOG.hits){nh++;dmg+=h.hp+h.ab}A.DLOG.hits.length=0};
 const dt=1/60,T=60;for(let t=0;t<T;t+=dt){if(e.reloadT>0){e.reloadT-=dt;continue}e.shoot(dt,d,D);if(A.DLOG.hits.length>100)flush();}
 flush();e.fire=of;
 A.cam.position.y=cy;P.pos.set(sv.x,sv.y,sv.z);e.pos.set(sv.ex,sv.ey,sv.ez);e.root.position.copy(e.pos);e.state='guard';e.tgt=null;e.aimT=0;
 return {kid,d,sps:+(shots/T).toFixed(2),hit:+(nh/Math.max(1,shots)).toFixed(2),dps:+(dmg/T).toFixed(1)}}"""
LANE="""(len)=>{const A=window.__ashfall,P=A.PLAYER,y=P.pos.y;
 for(let k=0;k<3000;k++){const x=P.pos.x+(Math.random()-0.5)*160,z=P.pos.z+(Math.random()-0.5)*160,a=Math.random()*6.283,dx=-Math.sin(a),dz=-Math.cos(a);
  const gy=A.groundAt?A.groundAt(x,z,y+3):y;if(Math.abs(gy-y)>0.05)continue;
  let ok=true;for(const h of [0.3,1.0,1.65])if(A.raycast(x,y+h,z,dx,0,dz,len+1)!==Infinity){ok=false;break}
  if(!ok)continue;const ex=x+dx*len,ez=z+dz*len;const gy2=A.groundAt?A.groundAt(ex,ez,y+3):y;if(Math.abs(gy2-y)>0.05)continue;
  return {x,y,z,a,dx,dz}}return null}"""
PLACE="""([kid,lane,len,n])=>{const A=window.__ashfall,P=A.PLAYER,e=window.__L.filter(x=>x.kit.id===kid)[n||0];
 P.pos.set(lane.x,lane.y,lane.z);P.vel.set(0,0,0);P.yaw=lane.a;P.pitch=0.02;
 e.pos.set(lane.x+lane.dx*len,lane.y,lane.z+lane.dz*len);e.vel.set(0,0,0);e.root.position.copy(e.pos);e.home.copy(e.pos);e.pts=[[e.pos.x,e.pos.z]];
 e.yaw=e.yawT=lane.a+Math.PI;e.root.rotation.y=e.yaw;e.state='guard';e.alert=0;e.seeT=0;e.tgt=null;e.glintK=0;return e.idx}"""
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
      r=await pg.evaluate(SETUP);print(w,h,'roster',r)
      c=r['counts'];chk(r['kitOk'],'kit not deterministic');chk(c.get('smg',0)>=2 and c.get('dmr',0)>=1 and c.get('ar',0)>=c.get('dmr',0),'roster mix '+str(c))
      g=r['geo'];chk(g['smg'][0]<g['ar'][0]<g['dmr'][0],'gun lengths '+str(g));chk(all(abs(v[0]+v[1])<0.05 for v in g.values()),'muzzle not at the gun tip '+str(g))
      chk(g['smg'][2]==32 and g['dmr'][2]==20 and g['ar'][2]==30,'mags '+str(g))
      st={}
      for kid in ['ar','smg','dmr']:
        for d in [10,45]:
          s=await pg.evaluate(DUEL,[kid,d]);st[(kid,d)]=s;print('  duel',s)
      chk(st[('smg',10)]['dps']>st[('ar',10)]['dps'],'SMG not strongest up close')
      chk(st[('dmr',45)]['dps']>st[('ar',45)]['dps']>st[('smg',45)]['dps'],'range order wrong')
      chk(0.55<st[('dmr',10)]['sps']<1.2,'DMR fire rate')
      chk(all(v['dps']<75 for v in st.values()),'a kit is far too strong')
      # glint lane (also used for the line-up shot)
      lane=await pg.evaluate(LANE,30)
      # line-up screenshot of the three guns, side-on at 3.6 m (viewmodel + HUD hidden for review)
      if lane:
        await pg.evaluate("""(L)=>{const A=window.__ashfall,P=A.PLAYER;P.pos.set(L.x,L.y,L.z);P.vel.set(0,0,0);P.yaw=L.a;P.pitch=-0.05;
          for(const [i,kid] of ['smg','ar','dmr'].entries()){const e=window.__L.find(x=>x.kit.id===kid);
          const fx=L.dx,fz=L.dz,rx=-fz,rz=fx;e.pos.set(L.x+fx*3.6+rx*(i-1)*1.0,L.y,L.z+fz*3.6+rz*(i-1)*1.0);
          e.root.position.copy(e.pos);e.home.copy(e.pos);e.pts=[[e.pos.x,e.pos.z]];e.yaw=e.yawT=L.a+Math.PI/2;e.root.rotation.y=e.yaw;e.state='guard';}
          A.WEAPON.root.traverse(c=>{if(c.isMesh){c.userData.v=c.visible;c.visible=false}});document.querySelectorAll('#hud,#touch').forEach(el=>el.style.visibility='hidden')}""",lane)
        await wait(pg,0.4);await pg.screenshot(path=f'{OUT}/{w}_lineup.png')
        await pg.evaluate("(()=>{const A=window.__ashfall;A.WEAPON.root.traverse(c=>{if(c.isMesh&&c.userData.v!==undefined)c.visible=c.userData.v});document.querySelectorAll('#hud,#touch').forEach(el=>el.style.visibility='');})()")
      await pg.evaluate("""(()=>{const P=window.__ashfall.PLAYER;window.__L.forEach((e,i)=>{e.pos.set(P.pos.x+300+i*4,P.pos.y,P.pos.z+300);e.root.position.copy(e.pos);e.home.copy(e.pos);e.pts=[[e.pos.x,e.pos.z]];e.state='guard';e.tgt=null})})()""")
      await wait(pg,1.0)
      # glint: marksman 30 m down a clear lane spots you and lines up
      if not lane: print('  no 30 m lane found');ok=False
      else:
        await pg.evaluate(PLACE,['ar',lane,30,0])
        ar_g=0
        for _ in range(12):
          await wait(pg,0.25);ar_g=max(ar_g,await pg.evaluate("window.__ashfall.GLINT.shown"))
        chk(ar_g==0,'rifleman glints')
        await pg.evaluate("(()=>{const P=window.__ashfall.PLAYER;const e=window.__L.find(x=>x.kit.id==='ar');e.pos.set(P.pos.x+300,P.pos.y,P.pos.z+300);e.root.position.copy(e.pos);e.home.copy(e.pos);e.pts=[[e.pos.x,e.pos.z]];e.state='guard';e.tgt=null})()")
        await pg.evaluate(PLACE,['dmr',lane,30,0])
        got=None
        for it in range(90):
          await wait(pg,0.2)
          if it==50: await pg.evaluate("(()=>{const A=window.__ashfall,e=window.__L.find(x=>x.kit.id==='dmr');if(e.state!=='combat'){e.hear(A.PLAYER.pos,0);e.seeT=1;print_=1}})()".replace('print_=1',''))
          s=await pg.evaluate("""(()=>{const A=window.__ashfall,e=window.__L.find(x=>x.kit.id==='dmr');const g=A.GLINT.list.find(s=>s.visible);
            let sc=null;if(g){const v=g.position.clone().project(A.cam);sc=[(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight]}
            return {state:e.state,see:e.canSee,aim:+e.aimT.toFixed(2),k:+(e.glintK||0).toFixed(2),shown:A.GLINT.shown,sc,op:g?+g.material.opacity.toFixed(2):0,scale:g?+g.scale.x.toFixed(2):0}})()""")
          if s['shown'] and s['k']>0.9: got=s;break
        print('  glint',got or s, 'it',it)
        chk(got is not None,'no glint from a marksman lining up at 30 m')
        if got:
          chk(0<got['sc'][0]<w and 0<got['sc'][1]<h,'glint off screen');chk(1.3<got['scale']<2.0,'glint size')
          await pg.screenshot(path=f'{OUT}/{w}_glint.png')
          # facing away → no glint; close (<16 m) → no glint
          un=await pg.evaluate("""(()=>{const A=window.__ashfall,e=window.__L.find(x=>x.kit.id==='dmr'),d=e.pos.distanceTo(A.cam.position);const y=e.yaw;const a=A.GLINT.wanted(e,d);e.yaw=y+Math.PI;const b=A.GLINT.wanted(e,d);e.yaw=y;const c=A.GLINT.wanted(e,10);return [a,b,c]})()""")
          print('  wanted facing/away/close',un);chk(un==[True,False,False],'glint rule '+str(un))
      # killfeed names the kit
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER,e=window.__L.filter(x=>x.kit.id==='smg')[1]||window.__L.find(x=>x.kit.id==='smg');e.damage(5000,'chest',P.pos.clone(),A.LOCALT)})()")
      await wait(pg,0.3);kf=await pg.evaluate("(document.getElementById('killfeed')||document.body).innerText")
      chk('灰隼冲锋手' in kf,'killfeed '+kf[:80])
      print('  errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
