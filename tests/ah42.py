# ah42: smoke for the reload push (v66). 667/844/932 harbour + 844 desert:
#  B. pushSmoke rules: pusher with a canister 16 m off in the open throws it himself; without one his coverer does;
#     too close (< 12 m), 新兵, smoke on cooldown, lane already screened, nobody carrying one → no smoke.
#  A. real touch reload, pusher carries a smoke: 上烟 callout on screen, the canister lands near the middle of the run,
#     the pusher holds ~0.6 s then runs in, the cloud blocks his line at some point, push still ends, no pageerror.
#  A2. real touch reload, only the coverer carries one: coverer's smoke callout, cloud near the middle of the run.
import asyncio,sys,os,json,math
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah42'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
SETUP="""(()=>{const A=__ashfall;
  const free=(x,z,r)=>x<A.SEA_X-1.5&&Math.abs(A.groundAt(x,z,3))<0.05&&A.COLLIDERS.every(c=>c.ground||c.water||c.y0>1.9||c.y1<0.12||!(x>c.x0-r&&x<c.x1+r&&z>c.z0-r&&z<c.z1+r));
  const ray=(gx,gz,a,R)=>{const ex=gx+Math.cos(a)*R,ez=gz+Math.sin(a)*R;if(!free(ex,ez,0.6))return null;for(let t=0.05;t<0.97;t+=0.05){if(!free(gx+(ex-gx)*t,gz+(ez-gz)*t,0.5))return null;}if(!A.sightClear(ex,1.62,ez,gx,1.5,gz))return null;return [ex,ez]};
  for(let gx=-120;gx<=120;gx+=6)for(let gz=-120;gz<=120;gz+=6){ if(!free(gx,gz,0.6))continue;
    for(let j=0;j<16;j++){const a=j*0.3927,P=ray(gx,gz,a,14); if(!P)continue;
      for(let k=2;k<=14;k++){const b=a+k*0.3927,C=ray(gx,gz,b,16); if(!C)continue; const mx=(gx+P[0])/2,mz=(gz+P[1])/2,cd=Math.hypot(C[0]-mx,C[1]-mz); if(cd>14||cd<4||!A.sightClear(C[0],1.5,C[1],mx,1.0,mz))continue;
        return {px:gx,pz:gz,ex:P[0],ez:P[1],cx:C[0],cz:C[1],cb:b};}}}
  return null})()"""
PLACE="""((S)=>{const A=__ashfall,P=A.PLAYER;
  P.pos.set(S.px,0,S.pz);P.vel.set(0,0,0);P.yaw=Math.atan2(-(S.ex-S.px),-(S.ez-S.pz));P.pitch=-0.05;
  const put=(e,x,z)=>{e.pos.set(x,0,z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.hp=e.maxHp=1e6;e.nades=0;e.smokes=0;e.healT=0;e.reloadT=0;e.nade=null;e.ammo=e.magSize;
    e.yaw=e.yawT=Math.atan2(-(S.px-x),-(S.pz-z));e.state='combat';e.tgt=A.LOCALT;e.canSee=true;e.spotT=A.TIME;e.lastKnown.copy(P.pos);e.cover=null;e.coverT=99;e.pushT=0;e.covT=0;e.covFor=null;e.covBy=null;e.fallWant=0;e.aimT=3;};
  put(A.ENEMIES.find(e=>e.idx===window.__ev),S.ex,S.ez);put(A.ENEMIES.find(e=>e.idx===window.__cv),S.cx,S.cz);
  A.RPUSH.next=0;})"""

RESET="""(()=>{const A=__ashfall;A.SMOKE.C.length=0;A.SMOKE.lastT=-99;A.NADES.filter(n=>n.kind==='smoke').forEach(n=>{A.scene.remove(n.m)});for(let i=A.NADES.length-1;i>=0;i--)if(A.NADES[i].kind==='smoke')A.NADES.splice(i,1);A.RPUSH.smN=0;A.RPUSH.slog.length=0;A.RPUSH.log.length=0;A.RPUSH.clog.length=0;A.RPUSH.next=0;A.VOX.lastT=-9;A.VOX.q.length=0;A.VOX.live.length=0;A.ENEMIES.forEach(e=>e.voxT=-99);})()"""
async def realrun(pg,S,name,tag,psm,csm):
  await pg.evaluate(RESET); await pg.evaluate(PLACE,S)
  await gwait(pg,0.4)
  await pg.evaluate(PLACE,S); await pg.evaluate(RESET)
  await pg.evaluate(f"(()=>{{const A=__ashfall;const p=A.ENEMIES.find(e=>e.idx===window.__ev),c=A.ENEMIES.find(e=>e.idx===window.__cv);p.smokes={psm};c.smokes={csm};const w=A.WEAPON.cur;w.mag=3;w.reserve=Math.max(w.reserve,60);w.reloadT=0;window.__R0=Math.random;Math.random=()=>0.01;}})()")
  bx=await pg.evaluate("(()=>{const r=document.getElementById('tReload').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
  await pg.touchscreen.tap(bx[0],bx[1])
  await pg.evaluate("Math.random=window.__R0")
  t0=await pg.evaluate("__ashfall.TIME"); sub=False; shot=False; blocked=False; mv04=None; closest=99; r=None; pop=None
  for k in range(100):
    r=await pg.evaluate("""((S)=>{const A=__ashfall,P=A.PLAYER,R=A.RPUSH;P.vel.set(0,0,0);const p=A.ENEMIES.find(e=>e.idx===window.__ev);const E=A.LOCALT.eye;
      const sub=[...document.querySelectorAll('div,span')].some(el=>el.children.length===0&&/烟/.test(el.textContent)&&el.offsetParent!==null);
      const pop=A.SMOKE.log.filter(l=>l.ev==='pop').slice(-1)[0]||null;
      return {T:A.TIME,push:p.pushT>A.TIME,mv:+Math.hypot(p.pos.x-S.ex,p.pos.z-S.ez).toFixed(2),d:+Math.hypot(p.pos.x-P.pos.x,p.pos.z-P.pos.z).toFixed(2),
        blk:A.smokeBlocks(p.pos.x,p.pos.y+1.5,p.pos.z,E.x,E.y,E.z),sub,slog:R.slog.slice(),log:R.log.slice(),pop,nC:A.SMOKE.C.length}})""",S)
    dt=r['T']-t0
    if mv04 is None and dt>=0.4: mv04=r['mv']
    closest=min(closest,r['d'])
    if r['blk']: blocked=True
    if r['pop']: pop=r['pop']
    if r['sub'] and not sub: sub=True; await pg.screenshot(path=f'{OUT}/{name}_{tag}_call.png')
    if r['nC'] and dt>2.2 and not shot: shot=True; await pg.screenshot(path=f'{OUT}/{name}_{tag}_cloud.png')
    ends=[l for l in r['log'] if l['ev']=='end']
    if ends and dt>3.5: break
    await pg.wait_for_timeout(110)
    if dt>9: break
  vox=await pg.evaluate("JSON.stringify(__ashfall.VOX.log.slice(-6))")
  return dict(sub=sub,blocked=blocked,mv04=mv04,closest=closest,slog=r['slog'],log=r['log'],pop=pop,vox=vox)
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
      await pg.evaluate(PLACE,S); await pg.evaluate(RESET)
      rB=await pg.evaluate("""((S)=>{const A=__ashfall,R=A.RPUSH,D=A.DIFF;const p=A.ENEMIES.find(e=>e.idx===window.__ev),c=A.ENEMIES.find(e=>e.idx===window.__cv);const res={};
        const clr=()=>{A.SMOKE.C.length=0;A.SMOKE.lastT=-99;for(let i=A.NADES.length-1;i>=0;i--)if(A.NADES[i].kind==='smoke'){A.scene.remove(A.NADES[i].m);A.NADES.splice(i,1);}};
        const go=(ps,cs,Dx,useC=true)=>{clr();p.smokes=ps;c.smokes=cs;p.pushT=A.TIME+3;p.pushWait=0;const w=A.pushSmoke(p,useC?c:null,Dx||D.normal);const k=w===p?'self':w===c?'cov':'none';p.pushT=0;p.pushWait=0;return k};
        res.self=go(1,1);res.selfLeft=p.smokes;res.cov=go(0,1);res.covLeft=c.smokes;res.nobody=go(0,0);res.easy=go(1,1,D.easy);
        clr();p.smokes=1;A.SMOKE.lastT=A.TIME-2;res.cd=(A.pushSmoke(p,c,D.normal)?'thrown':'none');
        clr();A.popSmoke(new A.THREE.Vector3((S.ex+S.px)/2,0,(S.ez+S.pz)/2),null);{const q=A.SMOKE.C[A.SMOKE.C.length-1];q.t=6;q.r=5;q.k=1;}A.SMOKE.lastT=-99;p.smokes=1;res.screened=(A.pushSmoke(p,c,D.normal)?'thrown':'none');
        const ox=p.pos.x,oz=p.pos.z;p.pos.set(S.px+(S.ex-S.px)*0.6,0,S.pz+(S.ez-S.pz)*0.6);res.close=go(1,1);p.pos.set(ox,0,oz);
        clr();p.smokes=0;c.smokes=0;R.smN=0;R.slog.length=0;return res})""",S)
      print(name,'B',rB)
      if not (rB['self']=='self' and rB['selfLeft']==0 and rB['cov']=='cov' and rB['covLeft']==0 and rB['nobody']=='none' and rB['easy']=='none' and rB['cd']=='none' and rB['screened']=='none' and rB['close']=='none'): bad.append(f'{name} pushSmoke rules {rB}')
      rA=await realrun(pg,S,name,'self',1,0)
      print(name,'A',{k:v for k,v in rA.items()})
      sl=rA['slog']
      if not sl or not sl[0]['self']: bad.append(f'{name} pusher did not throw {sl}')
      else:
        mid=((S['px']+S['ex'])/2,(S['pz']+S['ez'])/2)
        if math.hypot(sl[0]['x']-mid[0],sl[0]['z']-mid[1])>1: bad.append(f'{name} aim point off mid {sl[0]}')
        if not rA['pop'] or math.hypot(rA['pop']['x']-sl[0]['x'],rA['pop']['z']-sl[0]['z'])>3.5: bad.append(f'{name} cloud far from aim {rA["pop"]} {sl[0]}')
      if rA['mv04'] is None or rA['mv04']>0.6: bad.append(f'{name} pusher did not hold for the throw (moved {rA["mv04"]})')
      if rA['closest']>9: bad.append(f'{name} pusher did not close in ({rA["closest"]})')
      if not rA['blocked']: bad.append(f'{name} cloud never screened the pusher')
      if '"spush"' not in rA['vox']: bad.append(f'{name} spush callout {rA["vox"]}')
      if not rA['sub']: bad.append(f'{name} smoke callout not on screen')
      if not [l for l in rA['log'] if l['ev']=='end']: bad.append(f'{name} push did not end')
      rC=await realrun(pg,S,name,'cov',0,1)
      print(name,'A2',{k:v for k,v in rC.items() if k in ('slog','pop','vox','sub')})
      sl=rC['slog']
      if not sl or sl[0]['self']: bad.append(f'{name} coverer did not throw {sl}')
      elif not rC['pop'] or math.hypot(rC['pop']['x']-sl[0]['x'],rC['pop']['z']-sl[0]['z'])>3.5: bad.append(f'{name} coverer cloud far {rC["pop"]} {sl[0]}')
      if '"csmoke"' not in rC['vox']: bad.append(f'{name} csmoke callout {rC["vox"]}')
      if errs: bad.append(f'{name} pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS'); [print(' ',x) for x in bad]
asyncio.run(main())
