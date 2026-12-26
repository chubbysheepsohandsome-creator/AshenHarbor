# ah46: tactical laser (v70). 667/844/932 harbour + 844 desert:
#  A. K7 with grip 'laser': def.laser, hip spread x0.72; module visible on the model; hip-fire → red dot drawn at the crosshair point
#     (projects to screen centre), beam from the emitter; screenshot.
#  B. real touch tap on #tAds → laser off while aiming; tap again → back on; reload → off; switch to pistol (no laser) → off.
#  C. an unaware contractor facing away from you sees the dot crawl next to him → 'laser' callout, he investigates (LASER.alerts).
#     Control: same setup with no laser → he stays on patrol.
#  D. menu after the raid: no dot/beam left in the scene. No pageerror.
import asyncio,os,math
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah46';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
FIND="""(()=>{const A=__ashfall;
 const ok=(x,z)=>{const g=A.groundAt(x,z,2.5);return g>-0.2&&g<0.4&&A.spotFree(x,z,0.45,g+0.1,g+1.8)&&A.wxRoofAt(x,z)<0.05?g:null};
 for(let x=-95;x<95;x+=2.1)for(let z=-95;z<95;z+=2.1){const g=ok(x,z);if(g===null)continue;
   for(let k=0;k<16;k++){const a=k/16*6.283,fx=-Math.sin(a),fz=-Math.cos(a),lx=-fz,lz=fx;let good=true;
    for(let d=2;d<=18&&good;d+=2)if(ok(x+fx*d,z+fz*d)===null)good=false;
    for(let s=-4;s<=4&&good;s+=1){const px=x+fx*16+lx*s,pz=z+fz*16+lz*s;if(ok(px,pz)===null||!A.sightClear(x,g+1.5,z,px,g+0.2,pz))good=false;}
    if(good)return {x,z,g,yaw:a,fx,fz,lx,lz};}}
 return null})()"""
SETLASER="""(on)=>{const A=__ashfall,G=A.getGear();G.att=G.att||{};G.att[G.primary]=Object.assign({},G.att[G.primary]||{},{grip:on?'laser':'none'});
 G.attOwn=G.attOwn||{};A.saveGear(G);A.applyLoadout();A.equip(0,true);const w=A.WEAPON.cur;const base=A.WDEFS.find(d=>d.id===A.WEAPON.pool[Object.keys(A.WEAPON.pool).find(k=>A.WEAPON.pool[k].model===w.model)].def.id);
 return {laser:!!w.def.laser,hip:w.def.hip,mod:!!(w.model.att.grip.laser&&w.model.att.grip.laser.visible)}}"""
PLACE="(s)=>{const A=__ashfall,P=A.PLAYER;P.pos.set(s.x,s.g,s.z);P.vel&&P.vel.set(0,0,0);P.yaw=s.yaw;P.pitch=-0.12}"
# contractor 16 m down the lane, facing sideways (l); you aim at the ground 1.8 m in front of him
SETUP="""(s)=>{const A=__ashfall,e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);window.__e=e;
 const ex=s.x+s.fx*16,ez=s.z+s.fz*16,Y=Math.atan2(-s.lx,-s.lz);e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.alert=0;e.seeT=0;e.perceT=0.05;e.lzT=0;e.lzNext=0;e.voxT=-99;e.yaw=Y;
 window.__hold=()=>{if(e.state==='patrol'){e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.yaw=Y;}};
 if(!window.__hk){window.__hk=1;const f=()=>{try{window.__hold&&window.__hold()}catch(_){};requestAnimationFrame(f)};f();}
 const P=A.PLAYER;P.crouch=1;const c=A.camera.position,dx=ex+s.lx*1.8-c.x,dz=ez+s.lz*1.8-c.z,dy=s.g+0.02-c.y;P.yaw=Math.atan2(-dx,-dz);P.pitch=Math.atan2(dy,Math.hypot(dx,dz));
 A.LASER.alerts=0;return e.idx}"""
STATE_JS="""(()=>{const A=__ashfall,L=A.LASER,m=L.mesh,c=A.camera;let ndc=null;if(m&&m.dot.visible){const v=m.dot.position.clone().project(c);ndc=[+v.x.toFixed(3),+v.y.toFixed(3)]}
 return {on:L.on,dot:!!(m&&m.dot.visible),beam:!!(m&&m.beam.visible),dist:+L.dist.toFixed(2),ndc,tipd:m?+L.tip.distanceTo(c.position).toFixed(2):null,ads:+A.WEAPON.adsT.toFixed(2)}})()"""
async def tap(pg,sel):
  bb=await pg.locator(sel).bounding_box();await pg.touchscreen.tap(bb['x']+bb['width']/2,bb['y']+bb['height']/2)
async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    RUNS=[('667',667,375,'harbor'),('844',844,390,'harbor'),('932',932,430,'harbor'),('844d',844,390,'desert')]
    if os.environ.get('ONLY'): RUNS=[r for r in RUNS if r[0] in os.environ['ONLY'].split(',')]
    for name,w,h,mp in RUNS:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL+('?map=desert' if mp=='desert' else ''));await pg.wait_for_timeout(6000)
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.SETTINGS.aimAssist=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;e.perceT=1e9});})()")
      sp=await pg.evaluate(FIND)
      if not sp: bad.append((name,'no spot'));print(name,'no spot');await ctx.close();continue
      r0=await pg.evaluate(SETLASER,False); r1=await pg.evaluate(SETLASER,True)
      print(name,'att',r0,r1)
      if not (r1['laser'] and r1['mod'] and abs(r1['hip']-r0['hip']*0.72)<1e-6 and not r0['laser']): bad.append((name,'att',r0,r1))
      # A
      await pg.evaluate(PLACE,sp);await gwait(pg,0.6)
      a=await pg.evaluate(STATE_JS);print(name,'hip',a)
      await pg.screenshot(path=f'{OUT}/{name}_hip.png')
      if not (a['on'] and a['dot'] and a['beam'] and a['ndc'] and abs(a['ndc'][0])<0.03 and abs(a['ndc'][1])<0.03 and a['tipd']<0.8): bad.append((name,'hip',a))
      # B
      await tap(pg,'#tAds');await gwait(pg,0.6);bA=await pg.evaluate(STATE_JS)
      await tap(pg,'#tAds');await gwait(pg,0.6);bB=await pg.evaluate(STATE_JS)
      await pg.evaluate("(()=>{const w=__ashfall.WEAPON.cur;w.mag=3;__ashfall.startReload()})()");await gwait(pg,0.3);bR=await pg.evaluate(STATE_JS)
      await gwait(pg,3);await pg.evaluate("__ashfall.equip(2)");await gwait(pg,1.2);bP=await pg.evaluate(STATE_JS)
      await pg.evaluate("__ashfall.equip(0)");await gwait(pg,1.2);bQ=await pg.evaluate(STATE_JS)
      print(name,'ads',bA['on'],bA['ads'],'back',bB['on'],'reload',bR['on'],'pistol',bP['on'],'rifle again',bQ['on'])
      if bA['on'] or bA['dot'] or not bB['on'] or bR['on'] or bP['on'] or not bQ['on']: bad.append((name,'toggles',bA,bB,bR,bP,bQ))
      # C
      for lz in (True,False):
        await pg.evaluate(SETLASER,lz);await pg.evaluate(PLACE,sp);await gwait(pg,0.2)
        idx=await pg.evaluate(SETUP,sp);await gwait(pg,0.4)
        if lz: await pg.screenshot(path=f'{OUT}/{name}_spot.png')
        st=None
        for i in range(12):
          await gwait(pg,0.25)
          st=await pg.evaluate("(()=>{const A=__ashfall,e=window.__e;return {st:e.state,al:A.LASER.alerts,on:A.LASER.on,vox:A.VOX.log.slice(-3),seen:e.seeT.toFixed(2)}})()")
          if st['st']!='patrol': break
        if lz: await gwait(pg,0.4);await pg.screenshot(path=f'{OUT}/{name}_callout.png')
        print(name,'laser' if lz else 'no laser','enemy',st)
        if lz and not (st['al']>=1 and st['st'] in ('investigate','combat') and 'laser' in st['vox']): bad.append((name,'spot',st))
        if not lz and (st['al'] or st['st']!='patrol'): bad.append((name,'control',st))
        await pg.evaluate("window.__hold=null")
      # D
      await pg.evaluate(SETLASER,True);await pg.evaluate(PLACE,sp);await gwait(pg,0.5)
      await pg.evaluate("__ashfall.endRaid('extracted')");await pg.wait_for_timeout(2500)
      d=await pg.evaluate("(()=>{const m=__ashfall.LASER.mesh;return {on:__ashfall.LASER.on,dot:m.dot.visible,beam:m.beam.visible,mode:__ashfall.STATE.mode}})()")
      print(name,'after raid',d)
      if d['on'] or d['dot'] or d['beam']: bad.append((name,'after',d))
      await pg.evaluate(SETLASER,False)
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
