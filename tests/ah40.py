# ah40: reload push (v64). 667/844/932 harbour + 844 desert:
#  B. reloadHeard rules (direct calls, Math.random=0): 老兵 picks a contractor in combat 16 m away who sees you; the raid-wide gap
#     holds; 新兵 refused; one too close (< 7 m) refused; one on patrol refused; one far (> 18 m) and out of sight refused;
#     a failed roll (Math.random=0.99) refuses and sets a short gap.
#  A. real fight: you stand still, a contractor 16 m away in the open sees you, you tap the real touch reload button →
#     he shouts (VOX 'push' line on screen), closes ≥ 4 m within 3 s of game time, the push ends (near / reload done / time)
#     within 7 s and he goes back to normal combat. No pageerror.
import asyncio,sys,os,json,math
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah40'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
SETUP="""(()=>{const A=__ashfall;
  const free=(x,z,r)=>x<A.SEA_X-1.5&&Math.abs(A.groundAt(x,z,3))<0.05&&A.COLLIDERS.every(c=>c.ground||c.water||c.y0>1.9||c.y1<0.12||!(x>c.x0-r&&x<c.x1+r&&z>c.z0-r&&z<c.z1+r));
  for(let gx=-120;gx<=120;gx+=6)for(let gz=-120;gz<=120;gz+=6){ if(!free(gx,gz,0.6))continue;
    for(let j=0;j<16;j++){const a=j*0.3927,ex=gx+Math.cos(a)*16,ez=gz+Math.sin(a)*16; if(!free(ex,ez,0.6))continue;
      let ok=true; for(let t=0.1;t<0.95;t+=0.1){if(!free(gx+(ex-gx)*t,gz+(ez-gz)*t,0.5)){ok=false;break;}} if(!ok)continue;
      if(!A.sightClear(ex,1.62,ez,gx,1.5,gz))continue;
      return {px:gx,pz:gz,ex,ez};}}
  return null})()"""
PLACE="""((S)=>{const A=__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>e.idx===window.__ev);
  P.pos.set(S.px,0,S.pz);P.vel.set(0,0,0);P.yaw=Math.atan2(-(S.ex-S.px),-(S.ez-S.pz));P.pitch=-0.05;
  e.pos.set(S.ex,0,S.ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.hp=e.maxHp=1e6;e.nades=0;e.smokes=0;e.healT=0;e.reloadT=0;e.nade=null;
  e.yaw=e.yawT=Math.atan2(-(S.px-S.ex),-(S.pz-S.ez));e.state='combat';e.tgt=A.LOCALT;e.canSee=true;e.spotT=A.TIME;e.lastKnown.copy(P.pos);e.cover=null;e.coverT=99;e.pushT=0;e.fallWant=0;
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
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;});const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard&&!e.puppet);window.__ev=e.idx;})()")
      S=await pg.evaluate(SETUP)
      print(name,'diff',await pg.evaluate("__ashfall.RAID_DIFF"),'setup',S)
      if not S: bad.append(f'{name} no setup spot'); await ctx.close(); continue
      await pg.evaluate(PLACE,S)
      rB=await pg.evaluate("""((S)=>{const A=__ashfall,R=A.RPUSH,D=A.DIFF,P=A.PLAYER;const e=A.ENEMIES.find(e=>e.idx===window.__ev);
        const R0=Math.random;Math.random=()=>0;const res={};
        const go=(d)=>{R.next=0;e.pushT=0;e.state='combat';e.tgt=A.LOCALT;e.canSee=true;e.spotT=A.TIME;const r=A.reloadHeard(2,d);const ok=r===e?1:0;e.pushEnd('test');return ok};
        try{
          res.normal=go(D.normal);
          {R.next=0;e.pushT=0;A.reloadHeard(2,D.normal);e.pushEnd('test');res.gap=A.reloadHeard(2,D.normal)?1:0;}
          res.easy=go(D.easy); res.hard=go(D.hard);
          {const ep=e.pos.clone();const dx=S.px-S.ex,dz=S.pz-S.ez,L=Math.hypot(dx,dz);e.pos.set(S.px-dx/L*5,0,S.pz-dz/L*5);res.close=go(D.normal);e.pos.copy(ep);}
          {R.next=0;e.pushT=0;e.state='patrol';res.patrol=A.reloadHeard(2,D.normal)?1:0;e.state='combat';}
          {const ep=e.pos.clone();const dx=S.ex-S.px,dz=S.ez-S.pz,L=Math.hypot(dx,dz);e.pos.set(S.px+dx/L*24,0,S.pz+dz/L*24);R.next=0;e.canSee=false;e.spotT=A.TIME-10;res.deaf=A.reloadHeard(2,D.normal)?1:0;e.pos.copy(ep);e.canSee=true;e.spotT=A.TIME;}
          Math.random=()=>0.99;R.next=0;res.roll=A.reloadHeard(2,D.normal)?1:0;res.rollGap=+(R.next-A.TIME).toFixed(1);
        }finally{Math.random=R0;}
        R.next=0;R.n=0;R.log.length=0;e.pushT=0;return res})""",S)
      print(name,'B',rB)
      if not (rB['normal']==1 and rB['gap']==0 and rB['easy']==0 and rB['hard']==1 and rB['close']==0 and rB['patrol']==0 and rB['deaf']==0 and rB['roll']==0 and 3<rB['rollGap']<5):
        bad.append(f'{name} reloadHeard rules {rB}')
      # A: real fight, real touch reload button
      await pg.evaluate(PLACE,S)
      await gwait(pg,0.6)
      await pg.evaluate(PLACE,S)
      await pg.evaluate("(()=>{const A=__ashfall,w=A.WEAPON.cur;w.mag=3;w.reserve=Math.max(w.reserve,60);w.reloadT=0;A.RPUSH.next=0;const R0=Math.random;window.__R0=R0;Math.random=()=>0.01;})()")
      bx=await pg.evaluate("(()=>{const r=document.getElementById('tReload').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width]})()")
      await pg.touchscreen.tap(bx[0],bx[1])
      await pg.evaluate("Math.random=window.__R0")
      d0=None; t0=await pg.evaluate("__ashfall.TIME"); dmin=99; d3=None; shot=False; end=None; sub=False; r=None
      for k in range(80):
        r=await pg.evaluate("""(()=>{const A=__ashfall,e=A.ENEMIES.find(e=>e.idx===window.__ev),P=A.PLAYER;P.vel.set(0,0,0);
          const sub=[...document.querySelectorAll('div,span')].some(el=>el.children.length===0&&/换弹|冲|压上/.test(el.textContent)&&/他|趁/.test(el.textContent)&&el.offsetParent!==null);
          return {d:+Math.hypot(e.pos.x-P.pos.x,e.pos.z-P.pos.z).toFixed(2),push:e.pushT>A.TIME,log:A.RPUSH.log.slice(),st:e.state,sub,T:A.TIME,rl:A.WEAPON.cur.reloadT}})()""")
        if d0 is None: d0=r['d']
        dmin=min(dmin,r['d'])
        if r['T']-t0<=3: d3=r['d']
        if r['sub'] and not sub: sub=True; await pg.screenshot(path=f'{OUT}/{name}_callout.png')
        if r['push'] and r['T']-t0>0.8 and not shot: shot=True; await pg.screenshot(path=f'{OUT}/{name}_push.png')
        ends=[l for l in r['log'] if l['ev']=='end']
        if ends and end is None: end=ends[0]; endT=r['T']-t0
        if end and r['T']-t0>endT+1: break
        await pg.wait_for_timeout(120)
        if r['T']-t0>9: break
      vox=await pg.evaluate("JSON.stringify(__ashfall.VOX.log.slice(-6))")
      starts=[l for l in r['log'] if l['ev']=='start']
      print(name,'A d0',d0,'d@3s',d3,'dmin',dmin,'start',starts,'end',end,'state',r['st'],'sub',sub,'vox',vox)
      if not starts: bad.append(f'{name} no push on real reload {r}')
      if d3 is None or d0-d3<4: bad.append(f'{name} did not close in: {d0} -> {d3}')
      if not end or endT>7: bad.append(f'{name} push did not end {end}')
      if '"push"' not in vox: bad.append(f'{name} no push callout {vox}')
      if not sub: bad.append(f'{name} push subtitle not on screen')
      if r['st']!='combat': bad.append(f'{name} after push state {r["st"]}')
      await pg.screenshot(path=f'{OUT}/{name}_after.png')
      if errs: bad.append(f'{name} pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS'); [print(' ',x) for x in bad]
asyncio.run(main())
