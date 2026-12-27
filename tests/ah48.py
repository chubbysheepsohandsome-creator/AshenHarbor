# ah48: weapon light 战术手电 (v72). 667/844/932 harbour + 844 desert:
#  A. K7 + wlight: one SpotLight in the scene, yellow 手电 chip in the weapon panel (not under any button). Out in the open: not lit.
#  B. walk into a dark shed/warehouse spot (sky openness < 0.5) → lit (intensity > 0, lens bright, chip .lit); back outside → out.
#     Real touch tap on the chip → SETTINGS.wlight false, light out at once; tap again → on. Pause → light out.
#  C. an unaware contractor 10 m away indoors, facing sideways; you aim at the floor 1.8 m beside him → he sees the pool,
#     'wlight' callout, investigates. Same with the light switched off → he stays on patrol.
#  D. contractor facing you 16 m away indoors: his notice time is shorter with the light on than off. In combat inside 14 m
#     in the beam → glare (spread ×1.35) counted; outside the beam → none.
#  E. gun without the light → SpotLight not in the scene. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah48';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
SET="""(on)=>{const A=__ashfall,G=A.getGear();G.att=G.att||{};G.att[G.primary]=Object.assign({},G.att[G.primary]||{},{grip:on?'wlight':'none'});
 A.saveGear(G);A.applyLoadout();A.equip(0,true);const w=A.WEAPON.cur;return {wl:!!w.def.wlight,mod:!!(w.model.att.grip.wlight&&w.model.att.grip.wlight.visible),inScene:!!(A.WLIGHT.spot&&A.WLIGHT.spot.parent)}}"""
# dark indoor spot with a 12 m walkable lane, sight to the floor along it, and side room for the pool
FIND="""(()=>{const A=__ashfall;
 const ok=(x,z)=>{const g=A.groundAt(x,z,2.5);return g>-0.2&&g<0.4&&A.spotFree(x,z,0.45,g+0.1,g+1.8)?g:null};
 let open=null,best=null;
 for(let x=-120;x<120;x+=1.7)for(let z=-120;z<120;z+=1.7){const g=ok(x,z);if(g===null)continue;const sk=A.sampleSkyMap(x,z);
  if(!open&&sk>0.85&&A.wxRoofAt(x,z)<0.05)open={x,z,g};
  if(best||sk>0.4)continue;
  for(let k=0;k<16;k++){const a=k/16*6.283,fx=-Math.sin(a),fz=-Math.cos(a),lx=-fz,lz=fx;let good=true;
   for(let d=2;d<=12&&good;d+=1.5)if(ok(x+fx*d,z+fz*d)===null||A.sampleSkyMap(x+fx*d,z+fz*d)>0.45)good=false;
   for(let s=-2;s<=2&&good;s+=1){const px=x+fx*10+lx*s,pz=z+fz*10+lz*s;if(ok(px,pz)===null||!A.sightClear(x,g+1.5,z,px,g+0.1,pz))good=false;}
   if(good&&A.sightClear(x,g+1.5,z,x+fx*16,g+1.2,z+fz*16)&&ok(x+fx*16,z+fz*16)!==null){best={x,z,g,yaw:a,fx,fz,lx,lz,f16:true};break}
   if(good&&!best)best={x,z,g,yaw:a,fx,fz,lx,lz,f16:false};}
  if(best&&best.f16&&open)return {open,best};}
 return {open,best}})()"""
PLACE="(s)=>{const P=__ashfall.PLAYER;P.pos.set(s.x,s.g,s.z);P.vel&&P.vel.set(0,0,0);P.yaw=s.yaw||0;P.pitch=-0.1}"
ST="""(()=>{const A=__ashfall,W=A.WLIGHT,lz=document.querySelector('#wName .lz.fl');const r=lz&&lz.getBoundingClientRect();
 return {lit:+W.lit.toFixed(2),I:+(W.spot?W.spot.intensity:0).toFixed(1),dark:W.dark,sky:+W.sky.toFixed(2),set:A.SETTINGS.wlight,chip:!!lz,clit:!!(lz&&lz.classList.contains('lit')),off:!!(lz&&lz.classList.contains('off')),
  r:r?[r.left,r.top,r.width,r.height]:null,inScene:!!(W.spot&&W.spot.parent),mode:A.STATE.mode}})()"""
HOLD="""(s)=>{const A=__ashfall,e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);window.__e=e;
 const D=s.D,ex=s.x+s.fx*D,ez=s.z+s.fz*D,Y=s.face?Math.atan2(s.fx,s.fz):Math.atan2(-s.lx,-s.lz);e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);
 e.state=s.st||'patrol';e.tgt=s.st==='combat'?A.LOCALT:null;e.alert=0;e.seeT=0;e.perceT=0.05;e.flT=0;e.flNext=0;e.voxT=-99;e.yaw=Y;e.glareT=0;
 window.__hold=()=>{if(s.calm){e.alert=0;e.seeT=0;e.state='patrol';}if(e.state===(s.st||'patrol')||s.st==='combat'){e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);if(s.st!=='combat')e.yaw=Y;}};
 if(!window.__hk){window.__hk=1;const f=()=>{try{window.__hold&&window.__hold()}catch(_){};requestAnimationFrame(f)};f();}
 const P=A.PLAYER;P.pos.set(s.x,s.g,s.z);P.vel&&P.vel.set(0,0,0);P.crouch=0;A.camera.updateMatrixWorld();
 const c={x:s.x,y:s.g+1.62,z:s.z},tx=s.pool?ex+s.lx*1.8:ex,tz=s.pool?ez+s.lz*1.8:ez,ty=s.pool?s.g+0.02:s.g+1.2,dx=tx-c.x,dz=tz-c.z,dy=ty-c.y;
 P.yaw=Math.atan2(-dx,-dz)+(s.off||0);P.pitch=Math.atan2(dy,Math.hypot(dx,dz));A.WLIGHT.alerts=0;A.WLIGHT.glares=0;return e.idx}"""
async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    RUNS=[('667',667,375,''),('844',844,390,''),('932',932,430,''),('844d',844,390,'?map=desert')]
    if os.environ.get('ONLY'): RUNS=[r for r in RUNS if r[0] in os.environ['ONLY'].split(',')]
    for name,w,h,q in RUNS:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL+q);await pg.wait_for_timeout(6000)
      await pg.evaluate("__ashfall.WX.force=false;__ashfall.SETTINGS.wlight=true;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.SETTINGS.aimAssist=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;e.perceT=1e9});})()")
      r=await pg.evaluate(SET,True)
      sp=await pg.evaluate(FIND);print(name,'spots',sp)
      if not (sp['open'] and sp['best']): bad.append((name,'no spots',sp));await ctx.close();continue
      O,B=sp['open'],sp['best']
      # A: outside
      await pg.evaluate(PLACE,O);await gwait(pg,0.8)
      s=await pg.evaluate(ST);print(name,'A',r,s)
      if not (r['wl'] and r['mod'] and r['inScene'] and s['chip'] and s['lit']==0 and s['I']==0 and not s['clit']): bad.append((name,'A',r,s))
      ov=await pg.evaluate("""(()=>{const q=document.querySelector('#wName .lz').getBoundingClientRect();const o=[];document.querySelectorAll('#touch .tbtn,#touch button,#hud button').forEach(b=>{if(b.offsetParent===null)return;const r=b.getBoundingClientRect();if(r.width<2)return;if(r.left<q.right&&r.right>q.left&&r.top<q.bottom&&r.bottom>q.top)o.push(b.id)});return o})()""")
      if ov: bad.append((name,'overlap',ov))
      # B: inside
      await pg.evaluate(PLACE,B);await gwait(pg,0.8)
      s=await pg.evaluate(ST);print(name,'B in',s)
      if not (s['lit']==1 and s['I']>3 and s['clit'] and s['dark']): bad.append((name,'B in',s))
      await pg.screenshot(path=f'{OUT}/{name}_in_on.png')
      cx=s['r'][0]+s['r'][2]/2;cy=s['r'][1]+s['r'][3]/2
      await pg.touchscreen.tap(cx,cy);await gwait(pg,0.3)
      s2=await pg.evaluate(ST);print(name,'B tap off',s2)
      if not (s2['set']==False and s2['lit']==0 and s2['I']==0 and s2['off']): bad.append((name,'B off',s2))
      await pg.wait_for_timeout(600);await pg.screenshot(path=f'{OUT}/{name}_in_off.png')
      await pg.touchscreen.tap(cx,cy);await gwait(pg,0.5)
      s3=await pg.evaluate(ST);print(name,'B tap on',s3)
      if not (s3['set']==True and s3['lit']==1): bad.append((name,'B on',s3))
      await pg.evaluate("__ashfall.STATE.mode='paused'");await pg.wait_for_timeout(700)
      s4=await pg.evaluate(ST);await pg.evaluate("__ashfall.STATE.mode='playing'");print(name,'B pause',s4['I'],s4['lit'])
      if s4['I']!=0: bad.append((name,'B pause',s4))
      await pg.evaluate(PLACE,O);await gwait(pg,0.6)
      s5=await pg.evaluate(ST);print(name,'B out',s5['lit'],s5['I'])
      if s5['lit']!=0 or s5['I']!=0: bad.append((name,'B out',s5))
      # C: pool near an unaware contractor (and the control with the light off)
      for on in (True,False):
        await pg.evaluate(f"__ashfall.SETTINGS.wlight={'true' if on else 'false'}")
        await pg.evaluate(HOLD,dict(B,D=10,pool=True));await gwait(pg,0.4)
        st=None
        for i in range(10):
          await gwait(pg,0.25)
          st=await pg.evaluate("(()=>{const A=__ashfall,e=window.__e;return {st:e.state,al:A.WLIGHT.alerts,lit:A.WLIGHT.lit,vox:A.VOX.log.slice(-3),seen:+e.seeT.toFixed(2)}})()")
          if st['st']!='patrol': break
          if os.environ.get('DBG') and on: print(await pg.evaluate("(()=>{const A=__ashfall,W=A.WLIGHT,e=window.__e;return {hit:[W.hit.x,W.hit.y,W.hit.z].map(v=>+v.toFixed(2)),e:[e.pos.x,e.pos.y,e.pos.z].map(v=>+v.toFixed(2)),yaw:+e.yaw.toFixed(2),dist:+W.dist.toFixed(2),pitch:+A.PLAYER.pitch.toFixed(3),pyaw:+A.PLAYER.yaw.toFixed(2),cam:[A.camera.position.x,A.camera.position.y,A.camera.position.z].map(v=>+v.toFixed(2)),flT:e.flT,canSee:e.canSee,perceT:e.perceT}})()"))
        if on: await gwait(pg,0.3);await pg.screenshot(path=f'{OUT}/{name}_callout.png')
        print(name,'C',on,st)
        if on and not (st['al']>=1 and st['st'] in ('investigate','combat') and 'wlight' in st['vox']): bad.append((name,'C',st))
        if not on and (st['al'] or st['st']!='patrol'): bad.append((name,'C control',st))
        await pg.evaluate("window.__hold=null")
      await pg.evaluate("__ashfall.SETTINGS.wlight=true")
      # D: notice time with / without the light; glare in combat
      D=16 if B['f16'] else 10
      no={}
      for on in (True,False):
        await pg.evaluate(f"__ashfall.SETTINGS.wlight={'true' if on else 'false'}")
        await pg.evaluate(HOLD,dict(B,D=D,face=True,calm=True));await gwait(pg,0.35)
        no[on]=await pg.evaluate("(()=>{const e=window.__e;return +(e.notice||0).toFixed(3)})()")
        await pg.evaluate("window.__hold=null")
      print(name,'D notice on/off',no)
      if not (no[True]>0 and no[False]>0 and no[True]<no[False]*0.8): bad.append((name,'D notice',no))
      await pg.evaluate("__ashfall.SETTINGS.wlight=true")
      g={}
      for off in (0,0.9):
        await pg.evaluate(HOLD,dict(B,D=8,face=True,st='combat',off=off));await gwait(pg,0.6)
        g[off]=await pg.evaluate("(()=>{const A=__ashfall,e=window.__e;return {gl:A.WLIGHT.glares,on:e.glareT>A.TIME,st:e.state}})()")
        await pg.evaluate("window.__hold=null")
      print(name,'D glare',g)
      if not (g[0]['gl']>=1 and g[0]['on'] and g[0.9]['gl']==0): bad.append((name,'D glare',g))
      # E: no light → no SpotLight in the scene
      r2=await pg.evaluate(SET,False);print(name,'E',r2)
      if r2['inScene'] or r2['wl']: bad.append((name,'E',r2))
      await pg.evaluate(SET,True)
      if errs: bad.append((name,'pageerror',errs[:3]))
      await pg.evaluate(SET,False)
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
