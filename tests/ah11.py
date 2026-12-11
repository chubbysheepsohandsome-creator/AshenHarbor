# reload hand animation (ashen-v35): the support hand goes to the magazine, strips it (tactical) or lets it drop
# (empty), fetches a fresh one, seats it; empty rifles get the bolt release slapped, empty pistols get the slide racked.
# Checks every gun type on 667/844/932 landscape: kind, hand meets the mag, mag follows the hand, everything back at
# rest afterwards, ammo correct, slide forward after an empty pistol reload; screenshots at key phases; no pageerror.
import asyncio,os
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
OUT='/tmp/reload'
GUNS=[('k7','p17'),('mp5','m1911'),('akm','tec9'),('b30','hc50'),('mg4','usp'),('r338','fn57'),('sg12','saa'),('m14','c96')]
SETUP="""async([pri,pis])=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.ENEMIES.forEach(e=>{e.pos.x+=900;e.root.position.copy(e.pos)});
 const G=A.getGear();G.unlocked=Array.from(new Set([...G.unlocked,pri,pis]));G.primary=pri;G.primary2=null;G.pistol=pis;A.saveGear(G);A.applyLoadout();A.equip(0,true);
 const t0=performance.now();while(performance.now()-t0<9000){if(A.WEAPON.list.every(w=>w.model.ext!=='loading'))break;await new Promise(r=>setTimeout(r,200));}
 A.applyLoadout();A.equip(0,true);await new Promise(r=>setTimeout(r,400));return A.WEAPON.list.map(w=>[w.def.id,w.model.ext||'proc',A.reloadKind(w)])}"""
RUN="""async([slot,empty])=>{const A=window.__ashfall,W=A.WEAPON;if(W.idx!==slot){A.equip(slot,true);await new Promise(r=>setTimeout(r,300));}
 const w=W.cur,m=w.model,g=m.g,la=g.userData.leftArm;w.jam=false;w.mag=empty?0:Math.max(1,Math.floor(w.def.mag/3));w.reserve=999;W.switchT=0;
 const before=w.mag;A.startReload();const kind=w.rlKind,dur=w.reloadDur;const ph={};let minD=9,maxFollow=0,dropped=false;
 const hw=new A.THREE.Vector3(),mw=new A.THREE.Vector3();
 while(w.reloadT>0){await new Promise(r=>requestAnimationFrame(r));const p=A.RLP.phase;ph[p.split('+')[0]]=1;if(p.includes('drop'))dropped=true;
  if(kind!=='old'&&(p==='reach'||p==='seat'||p==='off')){/* hand to mag grab point distance in gun frame */
   const F=la.userData.rest;hw.set(F.x+la.position.x,F.y+la.position.y,F.z+la.position.z);m.mag.updateMatrixWorld(true);
   const b=m.mag.userData._rlBox;if(b&&p!=='off'){const c=b.c.clone().add(m.mag.position).sub(m.magRest);minD=Math.min(minD,Math.hypot(hw.x-c.x,hw.z-c.z));}}
  if(p==='in')maxFollow=Math.max(maxFollow,A.RLP.magOff.length());}
 await new Promise(r=>setTimeout(r,120));
 return {id:w.def.id,kind,empty,dur:+dur.toFixed(2),phases:Object.keys(ph).join(','),dropped,minD:+minD.toFixed(3),follow:+maxFollow.toFixed(3),
  magAfter:w.mag,magFull:w.def.mag,laRest:la?+la.position.length().toFixed(4):0,magRest:+m.mag.position.distanceTo(m.magRest).toFixed(4),magVis:m.mag.visible||!!m.pump,
  slide:m.slide?+m.slide.position.z.toFixed(3):null}}"""
FREEZE="""async([slot,empty,k])=>{const A=window.__ashfall,W=A.WEAPON;if(W.idx!==slot){A.equip(slot,true);await new Promise(r=>setTimeout(r,300));}
 const w=W.cur;w.mag=empty?0:5;w.reserve=999;W.switchT=0;A.startReload();const d=w.reloadDur;w.reloadDur=d;
 A.RLP.freeze=k;w.reloadT=99;const t0=performance.now();while(performance.now()-t0<500){await new Promise(r=>requestAnimationFrame(r));}return A.RLP.phase}"""
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    for si,(w,h) in enumerate(SIZES):
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      guns=GUNS if si==1 else GUNS[:3]
      for pri,pis in guns:
        info=await pg.evaluate(SETUP,[pri,pis])
        for slot in (0,1):
          for empty in (False,True):
            r=await pg.evaluate(RUN,[slot,empty])
            bad=[]
            if r['magAfter']!=r['magFull']: bad.append('ammo')
            if r['laRest']>1e-4 or r['magRest']>1e-4 or not r['magVis']: bad.append('not back at rest')
            if r['kind']!='old':
              if r['minD']>0.03: bad.append('hand never reached mag')
              if r['follow']<0.05: bad.append('mag did not follow hand')
              bolt=r['id']=='r338'
              if ((r['empty'] and not bolt) or r['kind']=='pistol') and not r['dropped']: bad.append('no drop')
              if r['kind']=='rifle' and r['empty'] and not bolt and 'slap' not in r['phases']: bad.append('no bolt slap')
              if bolt and 'slap' in r['phases']: bad.append('bolt gun slapped')
              if r['kind']=='pistol' and r['empty'] and 'rack' not in r['phases']: bad.append('no rack')
              if r['kind']=='pistol' and r['slide'] is not None and abs(r['slide'])>1e-3: bad.append('slide not forward')
            exp='old' if r['id'] in ('sg12','saa','c96','smg','fn57') else ('pistol' if slot==1 else 'rifle')
            if r['kind']!=exp: bad.append('kind '+r['kind'])
            if bad: ok=False
            print(w,r,'FAIL '+','.join(bad) if bad else 'ok')
      # screenshots of key phases (K7 + P-17)
      await pg.evaluate(SETUP,['k7','p17'])
      shots=[(0,False,0.08,'rifle_reach'),(0,False,0.25,'rifle_strip'),(0,True,0.2,'rifle_drop'),(0,False,0.55,'rifle_insert'),(0,True,0.78,'rifle_slap'),(1,True,0.2,'pistol_drop'),(1,True,0.52,'pistol_insert'),(1,True,0.79,'pistol_rack')] if si==1 else [(0,False,0.25,'rifle_strip'),(0,True,0.55,'rifle_insert'),(1,True,0.79,'pistol_rack')]
      for slot,empty,k,name in shots:
        ph=await pg.evaluate(FREEZE,[slot,empty,k])
        await pg.screenshot(path=f'{OUT}/{w}_{name}.png');print(w,name,ph)
        await pg.evaluate("async()=>{const A=window.__ashfall;A.RLP.freeze=-1;A.WEAPON.cur.reloadT=0.001;await new Promise(r=>setTimeout(r,200))}")
      print(w,'errors',errs[:3])
      if errs: ok=False
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
