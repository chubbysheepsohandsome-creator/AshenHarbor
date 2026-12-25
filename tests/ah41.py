# ah41: cover fire for the reload push (v65). 667/844/932 harbour + 844 desert:
#  B. coverPick rules: a 2nd contractor in combat who sees you is picked; one on patrol / out of sight long ago / a boss refused.
#  C. check fire: with the pusher standing in his line to you, the coverer holds fire (covHold rises, no shots).
#  A. real fight: pusher 16 m, mate 24 m off to the side, both see you; real touch reload → push + cover callouts on screen,
#     the coverer fires while the pusher rushes, stays put (< 1.5 m), ends after the push, back to normal combat. No pageerror.
import asyncio,sys,os,json,math
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah41'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
SETUP="""(()=>{const A=__ashfall;
  const free=(x,z,r)=>x<A.SEA_X-1.5&&Math.abs(A.groundAt(x,z,3))<0.05&&A.COLLIDERS.every(c=>c.ground||c.water||c.y0>1.9||c.y1<0.12||!(x>c.x0-r&&x<c.x1+r&&z>c.z0-r&&z<c.z1+r));
  const ray=(gx,gz,a,R)=>{const ex=gx+Math.cos(a)*R,ez=gz+Math.sin(a)*R;if(!free(ex,ez,0.6))return null;for(let t=0.05;t<0.97;t+=0.05){if(!free(gx+(ex-gx)*t,gz+(ez-gz)*t,0.5))return null;}if(!A.sightClear(ex,1.62,ez,gx,1.5,gz))return null;return [ex,ez]};
  for(let gx=-120;gx<=120;gx+=6)for(let gz=-120;gz<=120;gz+=6){ if(!free(gx,gz,0.6))continue;
    for(let j=0;j<16;j++){const a=j*0.3927,P=ray(gx,gz,a,16); if(!P)continue;
      for(let k=3;k<=13;k++){const b=a+k*0.3927,C=ray(gx,gz,b,24); if(!C)continue;
        return {px:gx,pz:gz,ex:P[0],ez:P[1],cx:C[0],cz:C[1],cb:b};}}}
  return null})()"""
PLACE="""((S)=>{const A=__ashfall,P=A.PLAYER;
  P.pos.set(S.px,0,S.pz);P.vel.set(0,0,0);P.yaw=Math.atan2(-(S.ex-S.px),-(S.ez-S.pz));P.pitch=-0.05;
  const put=(e,x,z)=>{e.pos.set(x,0,z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.hp=e.maxHp=1e6;e.nades=0;e.smokes=0;e.healT=0;e.reloadT=0;e.nade=null;e.ammo=e.magSize;
    e.yaw=e.yawT=Math.atan2(-(S.px-x),-(S.pz-z));e.state='combat';e.tgt=A.LOCALT;e.canSee=true;e.spotT=A.TIME;e.lastKnown.copy(P.pos);e.cover=null;e.coverT=99;e.pushT=0;e.covT=0;e.covFor=null;e.covBy=null;e.fallWant=0;e.aimT=3;};
  put(A.ENEMIES.find(e=>e.idx===window.__ev),S.ex,S.ez);put(A.ENEMIES.find(e=>e.idx===window.__cv),S.cx,S.cz);
  A.RPUSH.next=0;})"""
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
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;});const L=A.ENEMIES.filter(e=>!e.dead&&!e.boss&&!e.guard&&!e.puppet);window.__ev=L[0].idx;window.__cv=(L.slice(1).find(e=>e.kit.id==='ar')||L[1]).idx;})()")
      S=await pg.evaluate(SETUP)
      print(name,'diff',await pg.evaluate("__ashfall.RAID_DIFF"),'setup',S)
      if not S: bad.append(f'{name} no setup spot'); await ctx.close(); continue
      await pg.evaluate(PLACE,S)
      rB=await pg.evaluate("""(()=>{const A=__ashfall,R=A.RPUSH;const p=A.ENEMIES.find(e=>e.idx===window.__ev),c=A.ENEMIES.find(e=>e.idx===window.__cv);const res={};
        const go=()=>{p.pushT=A.TIME+3;c.covT=0;c.tgt=A.LOCALT;c.canSee=true;c.spotT=A.TIME;const r=A.coverPick(p);const ok=r===c?1:0;c.covEnd('test');p.pushT=0;return ok};
        res.ok=go();
        c.state='patrol';res.patrol=go();c.state='combat';
        {const s0=A.ENEMIES.map(e=>e.canSee);c.canSee=false;c.spotT=A.TIME-5;p.pushT=A.TIME+3;const r=A.coverPick(p);res.blind=r===c?1:0;c.covEnd('test');p.pushT=0;}
        c.boss=true;res.boss=go();c.boss=false;
        R.clog.length=0;R.covN=0;return res})()""")
      print(name,'B',rB)
      if not (rB['ok']==1 and rB['patrol']==0 and rB['blind']==0 and rB['boss']==0): bad.append(f'{name} coverPick rules {rB}')
      # C: check fire (pusher on his line, halfway)
      await pg.evaluate(PLACE,S)
      await pg.evaluate("""((S)=>{const A=__ashfall;const p=A.ENEMIES.find(e=>e.idx===window.__ev),c=A.ENEMIES.find(e=>e.idx===window.__cv);
        p.pos.set(S.px+(S.cx-S.px)*0.55,0,S.pz+(S.cz-S.pz)*0.55);p.root.position.copy(p.pos);p.yaw=p.yawT=Math.atan2(-(S.px-p.pos.x),-(S.pz-p.pos.z));
        p.pushT=A.TIME+30;p.pushHp=p.hp;p.pushDone=true;A.WEAPON.cur.reloadT=5;c.covT=A.TIME+30;c.covFor=p;c.covHp=c.hp;p.covBy=c;A.RPUSH.covHold=0;A.RPUSH.covShots=0;})""",S)
      await gwait(pg,0.8)
      rC=await pg.evaluate("(()=>{const A=__ashfall,R=A.RPUSH;const p=A.ENEMIES.find(e=>e.idx===window.__ev),c=A.ENEMIES.find(e=>e.idx===window.__cv);const r={hold:R.covHold,shots:R.covShots,cov:c.covT>A.TIME,push:p.pushT>A.TIME};p.pushEnd('test');c.covEnd('test');A.WEAPON.cur.reloadT=0;return r})()")
      print(name,'C',rC)
      if not (rC['hold']>5 and rC['shots']==0): bad.append(f'{name} check fire {rC}')
      # A: real fight, real touch reload button
      await pg.evaluate(PLACE,S)
      await gwait(pg,0.4)
      await pg.evaluate(PLACE,S)
      await pg.evaluate("(()=>{const A=__ashfall,w=A.WEAPON.cur,R=A.RPUSH;w.mag=3;w.reserve=Math.max(w.reserve,60);w.reloadT=0;R.next=0;R.covShots=0;R.covHold=0;R.clog.length=0;R.log.length=0;A.VOX.lastT=-9;window.__R0=Math.random;Math.random=()=>0.01;})()")
      bx=await pg.evaluate("(()=>{const r=document.getElementById('tReload').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
      await pg.touchscreen.tap(bx[0],bx[1])
      await pg.evaluate("Math.random=window.__R0")
      t0=await pg.evaluate("__ashfall.TIME"); moved=0; shotsPush=0; sub=False; shot=False; endT=None; r=None
      for k in range(90):
        r=await pg.evaluate("""((S)=>{const A=__ashfall,P=A.PLAYER,R=A.RPUSH;P.vel.set(0,0,0);const p=A.ENEMIES.find(e=>e.idx===window.__ev),c=A.ENEMIES.find(e=>e.idx===window.__cv);
          const sub=[...document.querySelectorAll('div,span')].some(el=>el.children.length===0&&/掩护|压住/.test(el.textContent)&&el.offsetParent!==null);
          return {mv:+Math.hypot(c.pos.x-S.cx,c.pos.z-S.cz).toFixed(2),push:p.pushT>A.TIME,cov:c.covT>A.TIME,shots:R.covShots,clog:R.clog.slice(),st:c.state,sub,T:A.TIME,dmr:c.kit.id==='dmr'}})""",S)
        if r['cov']: moved=max(moved,r['mv'])
        if r['push']: shotsPush=r['shots']
        if r['sub'] and not sub: sub=True; await pg.screenshot(path=f'{OUT}/{name}_cover.png')
        if r['push'] and r['T']-t0>1.2 and not shot: shot=True; await pg.screenshot(path=f'{OUT}/{name}_push.png')
        ends=[l for l in r['clog'] if l['ev']=='end']
        if ends and endT is None: endT=r['T']-t0
        if endT is not None and r['T']-t0>endT+1: break
        await pg.wait_for_timeout(120)
        if r['T']-t0>9: break
      vox=await pg.evaluate("JSON.stringify(__ashfall.VOX.log.slice(-6))")
      print(name,'A moved',moved,'shots during push',shotsPush,'clog',r['clog'],'state',r['st'],'sub',sub,'vox',vox)
      starts=[l for l in r['clog'] if l['ev']=='start']
      if not starts: bad.append(f'{name} no cover fire on real reload')
      if shotsPush<(2 if r.get('dmr') else 5): bad.append(f'{name} coverer fired only {shotsPush}')
      if moved>1.5: bad.append(f'{name} coverer moved {moved}')
      if endT is None or endT>8: bad.append(f'{name} cover fire did not end')
      if '"cover"' not in vox or '"push"' not in vox: bad.append(f'{name} callouts {vox}')
      if not sub: bad.append(f'{name} cover subtitle not on screen')
      if r['st']!='combat': bad.append(f'{name} after cover state {r["st"]}')
      if errs: bad.append(f'{name} pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS'); [print(' ',x) for x in bad]
asyncio.run(main())
