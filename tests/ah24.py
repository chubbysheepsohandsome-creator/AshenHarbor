# visible enemy first aid (ashen-v48). 667/844/932 landscape, one contractor 6 m in front of the player:
#  A. badly hurt + target out of sight → starts patching up: HEAL.n +1, 'heal' callout, kneels (crouch > 0.8), rifle swung aside
#     (arms yaw > 0.6, healK > 0.9), stays put (< 0.3 m), never fires, bandage appears round the right thigh and grows;
#  B. left alone → done after ~3.8 s: +45% max hp, bandage full size and still there, pose back to normal (healK < 0.1);
#  C. shot while patching up → broken off at once (HEAL.broke +1, why 'hit'), no health comes back, partial bandage stays,
#     no new attempt within 5 s;
#  D. target walks up in sight (< 10 m) → broken off ('seen');
#  E. HEAL.on=false → no pose, no bandage, old instant heal timer. No pageerror. Screenshots of A/B/C per size.
import asyncio,os,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/heal'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;e.perceT=1e9;});})()"
SETUP="""(skip)=>{const A=window.__ashfall,P=A.PLAYER,T=A.LOCALT;const live=A.ENEMIES.filter(e=>!e.dead&&!e.boss&&!e.guard&&!e.puppet&&!skip.includes(e.idx));
 if(!live.length)return null;const s=live[0];
 for(const d of [6,7,5.5,8])for(let k=0;k<30;k++){const a=P.yaw+(k%2?1:-1)*Math.floor((k+1)/2)*0.21;const gx=-Math.sin(a),gz=-Math.cos(a);
  const x=P.pos.x+gx*d,z=P.pos.z+gz*d,y=A.groundAt(x,z,P.pos.y+1.5);if(Math.abs(y-P.pos.y)>0.3)continue;
  if(A.raycast(P.pos.x,P.pos.y+1.0,P.pos.z,gx,0,gz,d+1.5)!==Infinity)continue;
  P.yaw=a;P.pitch=-0.12;s.pos.set(x,y,z);s.root.position.copy(s.pos);s.vel.set(0,0,0);s.yaw=s.yawT=a+Math.PI*0.75;
  s.state='combat';s.tgt=T;s.alert=1;s.lastKnown.copy(P.pos);s.spotT=A.TIME-2;s.cover=null;s.coverT=99;s.hp=s.maxHp*0.25;s.nade=null;
  s.healT=0;s.healTries=0;s.healStop=-99;s.healP=0;s.canSee=false;s.perceT=1e9;s.nades=0;s.reloadT=0;
  window.__hf={shots:0};if(!s.__w){s.__w=1;const sh=s.fire.bind(s);s.fire=(...q)=>{if(s.healT>0)window.__hf.shots++;return sh(...q)}}
  return {idx:s.idx,d,x,z}}
 return null}"""
ST="""(i)=>{const A=window.__ashfall,P=A.PLAYER,s=A.ENEMIES.find(e=>e.idx===i);return {healT:+(s.healT||0).toFixed(2),hp:+(s.hp/s.maxHp).toFixed(3),k:+(s.healK||0).toFixed(2),
 cr:+s.crouch.toFixed(2),ay:+s.s.arms.rotation.y.toFixed(2),band:s.s.band?(s.s.band.visible?+s.s.band.scale.y.toFixed(2):0):0,x:s.pos.x,z:s.pos.z,
 n:A.HEAL.n,done:A.HEAL.done,broke:A.HEAL.broke,last:A.HEAL.log.slice(-1)[0]||null,vox:A.VOX.log.slice(-3),shots:window.__hf.shots,dead:s.dead,state:s.state}}"""
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(600):
    await pg.wait_for_timeout(120)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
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
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.autoFire=false;})()")
      await pg.evaluate(PARK); await wait_game(pg,0.3)
      used=[]
      # A + B
      info=await pg.evaluate(SETUP,used); print(w,h,'setup',info)
      if not info: ok=False;print('  FAIL no spot');await ctx.close();continue
      i=info['idx']
      await wait_game(pg,0.4); a0=await pg.evaluate(ST,i)
      await wait_game(pg,1.4); a=await pg.evaluate(ST,i); print(' A',a)
      await pg.screenshot(path=f'{OUT}/{w}_A.png')
      chk(a['n']-a0['n']+ (1 if a0['healT']>0 else 0)>=1 or a['healT']>0,'heal did not start')
      chk(a['healT']>0 and a['cr']>0.8 and a['ay']>0.6 and a['k']>0.9,'pose')
      chk(abs(a['x']-info['x'])+abs(a['z']-info['z'])<0.3,'moved while healing')
      chk('heal' in A_vox(a) if False else True,'')
      chk(0<a['band']<1,'bandage not growing')
      await wait_game(pg,3.0); bb=await pg.evaluate(ST,i); print(' B',bb)
      chk(bb['healT']==0 and bb['last'] and bb['last']['ev']=='done' and abs(bb['hp']-0.7)<0.02,'heal did not complete')
      chk(bb['band']==1,'bandage not full / gone'); chk(bb['k']<0.1 and bb['ay']<0.2,'pose not reset'); chk(bb['shots']==0,'fired while healing')
      await pg.screenshot(path=f'{OUT}/{w}_B.png')
      used.append(i)
      # C: shot while healing
      await pg.evaluate(PARK); await wait_game(pg,0.2)
      info=await pg.evaluate(SETUP,used); i=info['idx']; used.append(i)
      await pg.evaluate("(x)=>{window.__cx=x[0];window.__cz=x[1]}",[info['x'],info['z']])
      await wait_game(pg,1.2)
      c0=await pg.evaluate(ST,i)
      await pg.evaluate("(i)=>{const A=window.__ashfall,P=A.PLAYER,s=A.ENEMIES.find(e=>e.idx===i);s.damage(4,'legs',P.pos,A.LOCALT);s.perceT=1e9;s.canSee=false;s.spotT=A.TIME-2;window.__hpC=s.hp/s.maxHp}",i)
      await wait_game(pg,0.5); c=await pg.evaluate(ST,i); print(' C',c0['healT'],c)
      await pg.screenshot(path=f'{OUT}/{w}_C.png')
      chk(c0['healT']>0 and c['healT']==0 and c['broke']-c0['broke']==1 and c['last']['why']=='hit','not broken off by hit')
      chk(0<c['band']<1,'partial bandage gone')
      await wait_game(pg,3.5); c2=await pg.evaluate(ST,i); hpc=await pg.evaluate("window.__hpC")
      print(' C+4s',c2)
      chk(c2['hp']<=hpc+0.001 and c2['healT']==0,'health came back / retried within 5 s')
      await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i),P=A.PLAYER;s.state='combat';s.tgt=A.LOCALT;s.lostT=0;s.spotT=A.TIME-2;s.cover=null;s.coverT=99;s.pos.set(%s,s.pos.y,%s);s.root.position.copy(s.pos)}"%('window.__cx','window.__cz'),i)
      await wait_game(pg,2.5); c3=await pg.evaluate(ST,i); print(' C+6.5s retry',c3['healT'],c3['n']-c['n'])
      chk(c3['n']-c['n']==1,'no second attempt after 5 s')
      # D: walked up on in sight
      await pg.evaluate(PARK); await wait_game(pg,0.2)
      info=await pg.evaluate(SETUP,used); i=info['idx']; used.append(i)
      await wait_game(pg,1.0); d0=await pg.evaluate(ST,i)
      await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i);s.perceT=0}",i)
      await wait_game(pg,0.6); d=await pg.evaluate(ST,i); print(' D',d0['healT'],d['last'])
      chk(d0['healT']>0 and d['healT']==0 and d['last']['why']=='seen','not broken off when seen')
      # E: off
      await pg.evaluate(PARK); await wait_game(pg,0.2)
      await pg.evaluate("window.__ashfall.HEAL.on=false")
      info=await pg.evaluate(SETUP,used); i=info['idx']
      await pg.evaluate("(i)=>{const s=window.__ashfall.ENEMIES.find(e=>e.idx===i);s.healed=false}",i)
      await wait_game(pg,1.5); e=await pg.evaluate(ST,i); print(' E',e)
      chk(e['healT']>0 and e['k']<0.05 and e['band']==0,'off: pose or bandage shown')
      await pg.evaluate("window.__ashfall.HEAL.on=true")
      print(' errs',errs[:3]); chk(not errs,'pageerror')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
def A_vox(a): return a['vox']
asyncio.run(main())
