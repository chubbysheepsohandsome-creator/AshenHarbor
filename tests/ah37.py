# ah37: contractors shoot the fuel drum next to you (v61). 667/844/932 harbour + 844 desert:
#  A. you stand 1.4 m from a drum, one contractor 18-24 m away in the open fights you → within ~14 s of game time he picks
#     that drum (BAR.elog), shouts (VOX 'drum' line on screen), his rounds light it (who 'e'), it blows and you take blast damage;
#  B. drumPick refuses: 新兵 (easy), a drum with another contractor beside it, a shooter closer than R+3, BAR.eShoot=false,
#     a target up on a roof, you standing between him and that drum; the raid-wide gap holds (a second pick right after is refused);
#  C. a stray contractor round into a drum damages it (eHits +1, hp drops); reset clears the counters. No pageerror.
import asyncio,sys,os,json,math
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah37'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
# find drum + player spot (1.4 m) + shooter spot (18-24 m) with clear sight lines, all on open ground
SETUP="""((skip)=>{const A=__ashfall,B=A.BAR;
  const free=(x,z,r)=>x<A.SEA_X-1.5&&Math.abs(A.groundAt(x,z,3))<0.05&&A.COLLIDERS.every(c=>c.ground||c.water||c.barrel!=null&&false||c.y0>1.9||c.y1<0.12||!(x>c.x0-r&&x<c.x1+r&&z>c.z0-r&&z<c.z1+r));
  for(const b of B.list){ if(skip.includes(b.i)||b.st!==0)continue;
    for(let k=0;k<12;k++){const a=k*0.5236,px=b.x+Math.cos(a)*1.4,pz=b.z+Math.sin(a)*1.4; if(!free(px,pz,0.35))continue;
      for(let j=0;j<16;j++){const a2=j*0.3927;for(const D of [20,24,18]){const ex=b.x+Math.cos(a2)*D,ez=b.z+Math.sin(a2)*D;
        if(!free(ex,ez,0.5))continue; if(B.list.some(o=>Math.hypot(o.x-ex,o.z-ez)<BAR_R))continue;
        const dx=b.x-ex,dz=b.z-ez,L=Math.hypot(dx,dz);
        {const t=((px-ex)*dx+(pz-ez)*dz)/L;if(t>0&&t<L&&Math.abs((px-ex)*dz-(pz-ez)*dx)/L<0.9)continue;}
        if(!A.sightClear(ex,1.62,ez,b.x-dx/L*0.42,0.55,b.z-dz/L*0.42))continue;
        if(!A.sightClear(ex,1.62,ez,px,1.2,pz))continue;
        return {i:b.i,px,pz,ex,ez,bx:b.x,bz:b.z};}}}}
  return null})""".replace('BAR_R','10.5')
async def main():
  os.makedirs(OUT,exist_ok=True); bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    for name,w,h,mp in [x for x in [('667',667,375,'harbor'),('844',844,390,'harbor'),('932',932,430,'harbor'),('844d',844,390,'desert')] if not os.environ.get('ONLY') or x[0] in os.environ['ONLY'].split(',')]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL+('?map=desert' if mp=='desert' else ''));await pg.wait_for_timeout(6000)
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(5000)
      diff=await pg.evaluate("__ashfall.RAID_DIFF")
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.nades=0;e.smokes=0;})})()")
      S=await pg.evaluate(SETUP+"([])")
      print(name,diff,'setup',S)
      if not S: bad.append(f'{name} no setup spot'); await ctx.close(); continue
      # B first (direct calls, deterministic)
      rB=await pg.evaluate("""((S)=>{const A=__ashfall,B=A.BAR,P=A.PLAYER,D=A.DIFF;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.puppet);
        P.pos.set(S.px,0,S.pz);P.vel.set(0,0,0);e.pos.set(S.ex,0,S.ez);e.root.position.copy(e.pos);e.tgt=A.LOCALT;
        const R0=Math.random;Math.random=()=>0;const res={};const go=(d)=>{B.eNext=0;e.drumT=0;const r=A.drumPick(e,d);return r?r.i:null};
        try{
          res.normal=go(D.normal); res.gap=(e.drumT=0,A.drumPick(e,D.normal)?1:0);
          res.easy=go(D.easy);
          B.eShoot=false;res.off=go(D.normal);B.eShoot=true;
          const o=A.ENEMIES.find(o=>o!==e&&!o.dead&&!o.puppet);const op=o.pos.clone();o.pos.set(S.bx+2,0,S.bz);res.mate=go(D.normal);o.pos.copy(op);
          const ep=e.pos.clone();const dx=S.bx-S.ex,dz=S.bz-S.ez,L=Math.hypot(dx,dz);e.pos.set(S.bx-dx/L*9,0,S.bz-dz/L*9);res.close=go(D.normal);e.pos.copy(ep);
          P.pos.y=4;res.roof=go(D.normal);P.pos.y=0;
          {const b=B.list[res.normal];const dx=b.x-e.pos.x,dz=b.z-e.pos.z,L=Math.hypot(dx,dz);const pp=P.pos.clone();P.pos.set(b.x-dx/L*1.2,0,b.z-dz/L*1.2);
           const r=A.drumPick(e,D.normal);B.eNext=0;e.drumT=0;res.block=r&&r.i===res.normal?1:0;P.pos.copy(pp);}
          res.again=go(D.normal);
        }finally{Math.random=R0;}
        B.eNext=0;B.eTries=0;B.elog.length=0;e.drumT=0;e.drumAim=null;return res})""",S)
      print(name,'B',rB)
      if not (rB['normal'] is not None and rB['gap']==0 and rB['easy'] is None and rB['off'] is None and rB['mate'] is None and rB['close'] is None and rB['roof'] is None and rB['block']==0 and rB['again']==rB['normal']):
        bad.append(f'{name} drumPick rules {rB}')
      # A: real fight
      await pg.evaluate("""((S)=>{const A=__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.puppet);window.__ev=e.idx;
        P.pos.set(S.px,0,S.pz);P.vel.set(0,0,0);P.yaw=Math.atan2(-(S.ex-S.px),-(S.ez-S.pz));P.pitch=-0.05;
        e.pos.set(S.ex,0,S.ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.hp=e.maxHp=1e6;e.nades=0;e.smokes=0;e.yaw=e.yawT=Math.atan2(-(S.px-S.ex),-(S.pz-S.ez));
        e.damage(0.01,'legs',P.pos.clone(),A.LOCALT);})""",S)
      # drive his trigger: each step he is held in place, facing you, aimed in (the AI would otherwise run to cover first)
      t0=await pg.evaluate("__ashfall.TIME"); picked=None; sub=False; lit=None; r=None
      for k in range(120):
        r=await pg.evaluate("""((S)=>{const A=__ashfall,B=A.BAR,e=A.ENEMIES.find(e=>e.idx===window.__ev),P=A.PLAYER;
          P.pos.set(S.px,0,S.pz);P.vel.set(0,0,0);
          const lb=B.elog.length?B.list[B.elog[B.elog.length-1].i]:null;
          if(!B.elog.length||(!e.drumAim&&lb&&lb.st===0)){B.eNext=0;e.drumT=0;e.pos.set(S.ex,0,S.ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='combat';e.tgt=A.LOCALT;e.cover=null;e.crouch=0;
            e.yaw=e.yawT=Math.atan2(-(S.px-S.ex),-(S.pz-S.ez));e.aimT=3;e.reloadT=0;e.supAim=null;
            for(let j=0;j<6;j++){e.shoot(0.05,Math.hypot(S.px-S.ex,S.pz-S.ez),A.DIFF.normal);if(!B.elog.length)e.drumT=0;}}
          else if(e.drumAim){e.pos.set(S.ex,0,S.ez);e.root.position.copy(e.pos);e.yaw=e.yawT=Math.atan2(-(S.px-S.ex),-(S.pz-S.ez));e.aimT=3;e.reloadT=0;e.shoot(0.05,20,A.DIFF.normal);}
          const b=B.list[B.elog.length?B.elog[B.elog.length-1].i:S.i];
          const sub=[...document.querySelectorAll('div,span')].some(el=>el.children.length===0&&/油桶/.test(el.textContent)&&el.offsetParent!==null);
          return {el:B.elog.slice(),st:b.st,hp:+b.hp.toFixed(1),log:B.log.slice(),eh:B.eHits,sub,T:A.TIME}})""",S)
        if r['sub'] and not sub: sub=True; await pg.screenshot(path=f'{OUT}/{name}_callout.png')
        if r['el'] and not picked: picked=r['el'][0]
        if r['st']>=1 and lit is None:
          lit=[l for l in r['log'] if l['ev']=='lit']; await pg.evaluate("(()=>{const A=__ashfall,e=A.ENEMIES.find(e=>e.idx===window.__ev);e.drumAim=null;e.burst=0;e.pos.set(e.pos.x>0?150:-150,0,e.pos.z);e.state='patrol';e.tgt=null})()")
          await gwait(pg,0.5); await pg.screenshot(path=f'{OUT}/{name}_lit.png')
        if r['st']==2: break
        await pg.wait_for_timeout(150)
        if r['T']-t0>20: break
      hits=await pg.evaluate("__ashfall.DLOG.hits.filter(h=>h.kind==='blast').length")
      vox=await pg.evaluate("JSON.stringify(__ashfall.VOX.log.slice(-6))")
      print(name,'A picked',picked,'lit',lit,'final',r['st'],'eHits',r['eh'],'blast hits',hits,'sub',sub,'t',round(r['T']-t0,1))
      if not picked or picked['d']>3.3: bad.append(f'{name} no drum pick in fight {r}')
      if r['st']!=2 or not lit or lit[0]['who']!='e': bad.append(f'{name} drum not lit/blown by contractor {r["st"]} {lit}')
      if hits<1: bad.append(f'{name} player not hurt by the drum blast')
      if '"drum"' not in vox: bad.append(f'{name} no drum callout {vox}')
      await gwait(pg,0.4); await pg.screenshot(path=f'{OUT}/{name}_after.png')
      # C: stray round into another drum
      await pg.evaluate("(()=>{const A=__ashfall;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null})})()")
      S2=await pg.evaluate(SETUP+f"([{S['i']}])")
      if S2:
        rC=await pg.evaluate("""((S)=>{const A=__ashfall,B=A.BAR,P=A.PLAYER,b=B.list[S.i];const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.puppet);
          const dx=S.bx-S.ex,dz=S.bz-S.ez,L=Math.hypot(dx,dz);P.pos.set(S.bx+dx/L*1.2,0,S.bz+dz/L*1.2);P.crouch=1;
          e.pos.set(S.ex,0,S.ez);e.root.position.copy(e.pos);e.yaw=e.yawT=Math.atan2(-dx,-dz);e.tgt=A.LOCALT;e.supAim=null;e.drumAim=b;e.root.updateMatrixWorld(true);
          const h0=b.hp,n0=B.eHits;const R0=Math.random;Math.random=()=>0.5;try{e.fire(L,A.DIFF.normal);}finally{Math.random=R0;}e.drumAim=null;P.crouch=0;
          return {h0,h1:b.hp,st:b.st,dh:B.eHits-n0}})""",S2)
        print(name,'C',rC)
        if not (rC['dh']==1 and (rC['h1']<rC['h0'] or rC['st']>=1)): bad.append(f'{name} contractor round did not hit drum {rC}')
      else: print(name,'C skipped (no second drum spot)')
      await pg.evaluate("__ashfall.barrelsReset()")
      rR=await pg.evaluate("(()=>{const B=__ashfall.BAR;return [B.eTries,B.eHits,B.elog.length,B.eNext]})()")
      if any(rR): bad.append(f'{name} reset {rR}')
      if errs: bad.append(f'{name} pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS'); [print(' ',x) for x in bad]
asyncio.run(main())
