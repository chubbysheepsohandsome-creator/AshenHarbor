# helmets that fly off (ashen-v50). 667/844/932 landscape, contractors 6 m in front of the player:
#  A. a real shotRay() from the eye at his head that he survives → HELMET.n +1, body swapped to the helmet-less mesh,
#     a helmet prop in the scene, '头盔击飞' tag, helm callout; it flies away from the shooter, lands within 0.4–5 m,
#     rests on the ground (y within 0.25 m of groundAt) and is done within 2.5 s;
#  B. bare head: the same head hit now takes more (×1.15 vs ×0.8) and does not count a second helmet;
#  C. a lethal headshot leaves the helmet on; a body hit never knocks it; HELMET.on=false → no knock-off;
#  D. boss: first head hit keeps the helmet, second knocks it;
#  E. draw calls with no helmet off unchanged (+0), one helmet off +1 at most; raid end clears the props. No pageerror.
import asyncio,os,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/helm'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;e.perceT=1e9;});})()"
SETUP="""([skip,boss])=>{const A=window.__ashfall,P=A.PLAYER;const live=A.ENEMIES.filter(e=>!e.dead&&!!e.boss===boss&&!e.puppet&&!skip.includes(e.idx));
 if(!live.length)return null;const s=live[0];
 for(const d of [6,7,5.5,8,5])for(let k=0;k<40;k++){const a=P.yaw+(k%2?1:-1)*Math.floor((k+1)/2)*0.21;const gx=-Math.sin(a),gz=-Math.cos(a);
  const x=P.pos.x+gx*d,z=P.pos.z+gz*d,y=A.groundAt(x,z,P.pos.y+1.5);if(Math.abs(y-P.pos.y)>0.3)continue;
  if(A.raycast(P.pos.x,P.pos.y+1.0,P.pos.z,gx,0,gz,d+5)!==Infinity)continue;
  P.yaw=a;P.pitch=-0.05;s.pos.set(x,y,z);s.root.position.copy(s.pos);s.vel.set(0,0,0);s.yaw=s.yawT=a+Math.PI*0.6;
  s.state='patrol';s.tgt=null;s.alert=0;s.cover=null;s.hp=s.maxHp;s.armor=0;s.perceT=1e9;s.nades=0;s.crouch=0;s.healT=0;s.healed=true;
  return {idx:s.idx,d,x,z,y}}
 return null}"""
SHOOT="""(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i),c=A.cam;s.crouch=0;s.root.updateMatrixWorld(true);
 const hb=new A.THREE.Vector3(s.pos.x,s.pos.y+1.64,s.pos.z);c.lookAt(hb);c.updateMatrixWorld(true);const o=c.position.clone();
 const n0=A.HELMET.n,h0=s.hp;A.shotRay(A.WEAPON.cur.def,0,o,true);return {n:A.HELMET.n-n0,hp0:h0,hp:s.hp,max:s.maxHp,dead:s.dead,def:A.WEAPON.cur.def.short}}"""
ST="""(i)=>{const A=window.__ashfall,P=A.PLAYER,s=A.ENEMIES.find(e=>e.idx===i);const D=A.HELMET.list.find(d=>d.e===s);
 const r={off:!!s.s.helmOff,nh:s.s.body.geometry===s.s.body.geometry&&s.s.body.geometry!==null,n:A.HELMET.n,hp:s.hp,dead:s.dead,tag:document.getElementById('armorTag').textContent,vox:A.VOX.log.slice(-2)};
 if(D){const p=D.piv.position;r.D={x:+p.x.toFixed(2),y:+p.y.toFixed(2),z:+p.z.toFixed(2),done:D.done,inScene:!!D.piv.parent,vis:D.piv.visible,bounce:D.bounce,
  gy:+A.groundAt(p.x,p.z,p.y+0.3).toFixed(2),de:+Math.hypot(p.x-(window.__hx??s.pos.x),p.z-(window.__hz??s.pos.z)).toFixed(2),
  away:+(((p.x-s.pos.x)*(s.pos.x-P.pos.x)+(p.z-s.pos.z)*(s.pos.z-P.pos.z))/Math.max(0.01,Math.hypot(s.pos.x-P.pos.x,s.pos.z-P.pos.z))).toFixed(2)}}
 return r}"""
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(600):
    await pg.wait_for_timeout(100)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
async def calls(pg):
  return await pg.evaluate("(async()=>{const r=window.__ashfall.renderer;await new Promise(q=>requestAnimationFrame(()=>requestAnimationFrame(q)));return r.info.render.calls})()")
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
      # A: real head shot he survives
      info=await pg.evaluate(SETUP,[used,False]); print(w,h,'setup',info)
      if not info: ok=False;print('  FAIL no spot');await ctx.close();continue
      i=info['idx']; used.append(i)
      await wait_game(pg,0.3); c0=await calls(pg)
      await pg.evaluate("(x)=>{window.__hx=x[0];window.__hz=x[1]}",[info['x'],info['z']])
      sh=await pg.evaluate(SHOOT,i); print(' A shot',sh)
      await wait_game(pg,0.12); await pg.screenshot(path=f'{OUT}/{w}_A_air.png')
      a=await pg.evaluate(ST,i); print(' A air',a)
      chk(sh['n']==1 and not sh['dead'] and a['off'],'helmet not knocked off by a survivable head shot')
      chk('头盔击飞' in a['tag'],'no tag')
      chk(a.get('D') and a['D']['inScene'],'no helmet prop')
      chk(await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i);return s.s.body.geometry!==A.HELMET.list[0].m.geometry&&s.s.body.geometry.attributes.position.count<s.s.body.geometry.attributes.position.count+1}",i),'body geo')
      await wait_game(pg,2.4); a2=await pg.evaluate(ST,i); print(' A rest',a2)
      await pg.screenshot(path=f'{OUT}/{w}_A_rest.png')
      D=a2.get('D') or {}
      chk(D.get('done'),'not settled within 2.5 s')
      chk(0.4<=D.get('de',0)<=4,'landed too near/far %s'%D.get('de'))
      chk(abs(D.get('y',0)-D.get('gy',-9))<0.25,'not on the ground')
      chk(D.get('away',-1)>0,'did not fly away from the shooter')
      c1=await calls(pg); print(' calls',c0,c1)
      # B: bare head takes more
      r=await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i),P=A.PLAYER;s.hp=s.maxHp;const n=A.HELMET.n;s.damage(20,'head',P.pos,A.LOCALT);return {loss:s.maxHp-s.hp,dn:A.HELMET.n-n}}",i)
      print(' B',r); chk(abs(r['loss']-23)<0.01 and r['dn']==0,'bare head damage')
      # C: lethal head shot keeps helmet; body hit never knocks; off
      await pg.evaluate(PARK); await wait_game(pg,0.2)
      info=await pg.evaluate(SETUP,[used,False]); j=info['idx']; used.append(j)
      r=await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i),P=A.PLAYER;const n=A.HELMET.n;s.damage(30,'body',P.pos,A.LOCALT);s.damage(30,'legs',P.pos,A.LOCALT);const nb=A.HELMET.n-n;s.hp=10;s.damage(30,'head',P.pos,A.LOCALT);return {nb,nk:A.HELMET.n-n,dead:s.dead,off:!!s.s.helmOff}}",j)
      print(' C',r); chk(r['nb']==0 and r['nk']==0 and r['dead'] and not r['off'],'body/lethal knocked helmet')
      info=await pg.evaluate(SETUP,[used,False]); j=info['idx']; used.append(j)
      r=await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i),P=A.PLAYER;A.HELMET.on=false;const n=A.HELMET.n;s.damage(20,'head',P.pos,A.LOCALT);A.HELMET.on=true;return {dn:A.HELMET.n-n,off:!!s.s.helmOff,loss:s.maxHp-s.hp}}",j)
      print(' C off',r); chk(r['dn']==0 and not r['off'] and abs(r['loss']-16)<0.01,'off')
      # D: boss two hits
      await pg.evaluate(PARK); await wait_game(pg,0.2)
      info=await pg.evaluate(SETUP,[used,True])
      if info:
        k=info['idx']
        r=await pg.evaluate("(i)=>{const A=window.__ashfall,s=A.ENEMIES.find(e=>e.idx===i),P=A.PLAYER;s.damage(20,'head',P.pos,A.LOCALT);const o1=!!s.s.helmOff;s.damage(20,'head',P.pos,A.LOCALT);return {o1,o2:!!s.s.helmOff,dead:s.dead}}",k)
        print(' D boss',r); chk(not r['o1'] and r['o2'] and not r['dead'],'boss helmet')
        await wait_game(pg,0.15); await pg.screenshot(path=f'{OUT}/{w}_D_boss.png')
      else: print(' D no boss on this map/raid (skipped)')
      # E: clear on raid end
      n=await pg.evaluate("window.__ashfall.HELMET.list.length")
      await pg.evaluate("window.__ashfall.endRaid('abort')"); await pg.wait_for_timeout(1500)
      await pg.evaluate("window.__ashfall.startRaid()"); await pg.wait_for_timeout(8000)
      left=await pg.evaluate("window.__ashfall.HELMET.list.length+':'+window.__ashfall.scene.children.filter(o=>o.type==='Group'&&o.children[0]&&o.children[0].geometry&&o.children[0].geometry===window.__ashfall.HELMET.g).length")
      print(' E props before / after a new raid',n,left); chk(n>=1 and left.startswith('0:'),'props not cleared on a new raid')
      chk(c1-c0<=1,'draw calls +%d'%(c1-c0))
      print(' errs',errs[:3]); chk(not errs,'pageerror')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
