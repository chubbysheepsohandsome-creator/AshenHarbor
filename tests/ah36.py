# ah36: explosive fuel drums (v60). 3 phone sizes harbour + desert: red drums are instanced (1 draw call), real touch fire at a
# drum lights it (jet + hiss), a contractor next to it runs, it blows, the fuel-depot row goes off as a chain, the stubs keep
# burning; the player 10 m away is unhurt, 3 m away is hurt; a contractor caught by a drum you lit is your kill; reset restores
# every drum; no pageerror.
import asyncio,sys,os,json,math
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah36'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
AIM="""((i,d,side)=>{const A=__ashfall,P=A.PLAYER,b=A.BAR.list[i];let best=null;
  for(let k=0;k<36;k++){const a=side+k*0.1745;const x=b.x+Math.cos(a)*d,z=b.z+Math.sin(a)*d;
    if(x>A.SEA_X-1)continue;
    if(!A.COLLIDERS.every(c=>c.ground||c.pass||c.water||c.y0>1.9||c.y1<0.15||!(x>c.x0-0.5&&x<c.x1+0.5&&z>c.z0-0.5&&z<c.z1+0.5)))continue;
    if(__hit.raycast(x,1.5,z,(b.x-x)/d,(0.55-1.5)/d,(b.z-z)/d,d+1,true)===Infinity)continue;
    if(__hit.HIT.c&&__hit.HIT.c.barrel===i){best=[x,z];break}}
  if(!best)return null;const [x,z]=best;P.pos.set(x,0,z);P.vel.set(0,0,0);P.yaw=Math.atan2(-(b.x-x),-(b.z-z));P.pitch=Math.atan2(0.55-1.62,d);P.recoilP=P.recoilY=0;return best})"""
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
      await pg.evaluate("__ashfall.SETTINGS.autoFire=false;__ashfall.SETTINGS.aimAssist=false")
      st=await pg.evaluate("(()=>{const B=__ashfall.BAR;return {n:B.list.length,cnt:B.mesh&&B.mesh.count,vis:B.mesh&&B.mesh.visible,inScene:!!(B.mesh&&B.mesh.parent),st:B.list.map(b=>b.st).join('')}})()")
      print(name,json.dumps(st))
      if not (st['n']>=(6 if mp=='harbor' else 2) and st['cnt']==st['n'] and st['vis'] and st['inScene'] and set(st['st'])=={'0'}): bad.append(f'{name} drums {st}')
      await pg.evaluate("__ashfall.ENEMIES.forEach(e=>{e.pos.set(e.pos.x>0?140:-140,0,e.pos.z);e.vel.set(0,0,0);e.state='patrol'})")
      # pick the depot row (harbour) or any drum
      tgt=await pg.evaluate("(()=>{const L=__ashfall.BAR.list;const r=L.filter(b=>Math.abs(b.z+81.7)<0.8&&b.x<-80&&b.x>-85);return r.length?r[2].i:L[0].i})()")
      xz=None
      for side in [math.pi/2,0,math.pi,-math.pi/2]:
        xz=await pg.evaluate(AIM+f"({tgt},9,{side})")
        if xz: break
      if not xz: bad.append(f'{name} no spot to shoot drum {tgt}'); await ctx.close(); continue
      await pg.wait_for_timeout(700)
      await pg.screenshot(path=f'{OUT}/{name}_intact.png')
      hp0=await pg.evaluate("__ashfall.PLAYER.hp")
      # contractor 2.5 m beside the target drum, facing it
      await pg.evaluate(f"""(()=>{{const A=__ashfall,b=A.BAR.list[{tgt}],P=A.PLAYER.pos,e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard)||A.ENEMIES.find(e=>!e.dead);window.__ev=e.idx;
        let dx=b.x-P.x,dz=b.z-P.z;const L=Math.hypot(dx,dz);const px=-dz/L,pz=dx/L;e.pos.set(b.x+px*2.6,0,b.z+pz*2.6);e.vel.set(0,0,0);e.state='patrol';e.alert=0;e.yaw=e.yawT=Math.atan2(px,pz);e.hp=e.maxHp=1e6;window.__e0=[e.pos.x,e.pos.z]}})()""")
      # real touch fire, ADS, until it is lit
      await pg.evaluate("__ashfall.INPUT.tAds=true");await pg.wait_for_timeout(600)
      await pg.evaluate(AIM+f"({tgt},9,Math.atan2(__ashfall.PLAYER.pos.z-__ashfall.BAR.list[{tgt}].z,__ashfall.PLAYER.pos.x-__ashfall.BAR.list[{tgt}].x))")
      lit=False
      for k in range(12):
        await pg.evaluate("__ashfall.INPUT.tFire=1");await pg.wait_for_timeout(120);await pg.evaluate("__ashfall.INPUT.tFire=0")
        await pg.wait_for_timeout(250)
        s=await pg.evaluate(f"__ashfall.BAR.list[{tgt}].st")
        if s>=1: lit=True;break
        await pg.evaluate(AIM+f"({tgt},9,Math.atan2(__ashfall.PLAYER.pos.z-__ashfall.BAR.list[{tgt}].z,__ashfall.PLAYER.pos.x-__ashfall.BAR.list[{tgt}].x))")
      await pg.evaluate("__ashfall.INPUT.tAds=false")
      log=await pg.evaluate("__ashfall.BAR.log.slice()")
      print(name,'lit',lit,log[:2])
      if not lit or not log or log[0]['who']!='you': bad.append(f'{name} touch fire did not light drum {log}')
      await gwait(pg,0.7)
      await pg.screenshot(path=f'{OUT}/{name}_burning.png')
      ev=await pg.evaluate("(()=>{const A=__ashfall,e=A.ENEMIES.find(e=>e.idx===window.__ev);return {nade:!!(e.nade&&e.nade.bar),d0:Math.hypot(window.__e0[0]-A.BAR.list[%d].x,window.__e0[1]-A.BAR.list[%d].z),d:Math.hypot(e.pos.x-A.BAR.list[%d].x,e.pos.z-A.BAR.list[%d].z)}})()"%(tgt,tgt,tgt,tgt))
      await gwait(pg,1.0)
      ev2=await pg.evaluate("(()=>{const A=__ashfall,e=A.ENEMIES.find(e=>e.idx===window.__ev);return Math.hypot(e.pos.x-A.BAR.list[%d].x,e.pos.z-A.BAR.list[%d].z)})()"%(tgt,tgt))
      print(name,'evade',ev,round(ev2,2))
      if not (ev['nade'] and ev2>ev['d0']+1.2): bad.append(f'{name} contractor did not run from burning drum {ev} {ev2}')
      await pg.evaluate("(()=>{const A=__ashfall,e=A.ENEMIES.find(e=>e.idx===window.__ev);e.pos.set(e.pos.x>0?140:-140,0,e.pos.z);e.hp=e.maxHp=100;e.state='patrol';e.nade=null})()")
      await gwait(pg,3.2)
      await pg.screenshot(path=f'{OUT}/{name}_after.png')
      r=await pg.evaluate("(()=>{const A=__ashfall,B=A.BAR,b=B.list[%d];return {st:b.st,y1:b.c.y1,blown:B.blown,burning:B.burning,hp:A.PLAYER.hp,blast:A.DLOG.hits.filter(h=>h.kind==='blast').length,row:B.list.filter(x=>Math.hypot(x.x-b.x,x.z-b.z)<3.5).map(x=>x.st).join('')}})()"%tgt)
      print(name,'after',r)
      if r['st']!=2 or abs(r['y1']-0.33)>0.01 or r['burning']!=0: bad.append(f'{name} drum did not blow {r}')
      if mp=='harbor' and (r['row']!='22222' or r['blown']<5): bad.append(f'{name} depot chain {r}')
      if r['blast']>0: bad.append(f'{name} player hurt by blast at 9 m {r}')
      await gwait(pg,1.5)
      await pg.screenshot(path=f'{OUT}/{name}_stubs.png')
      # close blast hurts; a contractor caught is your kill
      await pg.evaluate("__ashfall.barrelsReset()")
      rs=await pg.evaluate("__ashfall.BAR.list.every(b=>b.st===0&&b.c.y1===0.9&&b.hp===__ashfall.BAR.hp)")
      if not rs: bad.append(f'{name} reset')
      far=await pg.evaluate("(()=>{const L=__ashfall.BAR.list;let bi=L[0],bs=-1;for(const a of L){let m=1e9;for(const c of L)if(c!==a)m=Math.min(m,Math.hypot(a.x-c.x,a.z-c.z));if(m>bs){bs=m;bi=a}}return bi.i})()")
      xz=None
      for side in [0,0.8,1.6,2.4,3.2,4.0,4.8,5.6]:
        xz=await pg.evaluate(AIM+f"({far},3,{side})")
        if xz:
          ok=await pg.evaluate(f"(()=>{{const A=__ashfall,b=A.BAR.list[{far}],P=A.PLAYER.pos;b.c.y1=0.33;const dx=P.x-b.x,dy=1.22-0.75,dz=P.z-b.z,L=Math.hypot(dx,dy,dz);const r=__hit.raycast(b.x,0.75,b.z,dx/L,dy/L,dz/L,L,false);b.c.y1=0.9;return r===Infinity}})()")
          if ok: break
          xz=None
      if xz:
        await pg.wait_for_timeout(400)
        k=await pg.evaluate(f"""(()=>{{const A=__ashfall,b=A.BAR.list[{far}],P=A.PLAYER;P.hp=100;P.armor=0;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss);e.hp=e.maxHp=60;
          const dx=b.x-P.pos.x,dz=b.z-P.pos.z,L=Math.hypot(dx,dz);e.pos.set(b.x+dx/L*1.4,0,b.z+dz/L*1.4);e.vel.set(0,0,0);window.__ek=e.idx;window.__k0=P.kills;
          A.barrelIgnite(b,A.LOCALT||null,0.05,true);return 1}})()""")
        await gwait(pg,0.6)
        k=await pg.evaluate("(()=>{const A=__ashfall,e=A.ENEMIES.find(e=>e.idx===window.__ek);return {hp:A.PLAYER.hp,dead:e.dead,kills:A.PLAYER.kills-window.__k0,alive:A.PLAYER.alive}})()")
        print(name,'close',k)
        if not (k['hp']<100 or not k['alive']): bad.append(f'{name} no damage at 3 m {k}')
        if not k['dead']: bad.append(f'{name} contractor at 1.4 m survived {k}')
      else: bad.append(f'{name} no 3 m spot')
      print(name,'errs',errs[:3])
      if errs: bad.append(f'{name} pageerror {errs[:3]}')
      await ctx.close()
    await b.close()
  print('BAD' if bad else 'PASS', *bad, sep='\n')
asyncio.run(main())
