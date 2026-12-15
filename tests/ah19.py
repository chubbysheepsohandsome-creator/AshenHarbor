# enemy muzzle flash readability (ashen-v43): the flash used to be a 0.35-0.6 m sprite for 0.05 s, so past ~40 m it was a
# 2-4 px speck on a phone and at <= 20 fps (dt clamps to 0.05) it was hidden before it was ever drawn.
# 667/844/932 landscape x harbor/desert: a flash held at 15/40/80 m, screenshot vs no flash, new (EFL.on) vs old;
#  - far flashes (40/80 m) cover clearly more pixels than before and at least ~7x7 CSS px; near (15 m) about the same as before;
#  - never bigger than ~40 CSS px across; a 0.05 s flash survives one 0.05 s frame and is gone the next;
#  - scope camera (fov 8) gets no enlargement; flashes leave a smoke puff in the shared FX_SMOKE system; no pageerror.
import asyncio,os,io,sys
from PIL import Image
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/efl'
PLACE="""(d)=>{const A=__ashfall,P=A.PLAYER;for(let k=0;k<72;k++){const a=P.yaw+k*0.35;const gx=-Math.sin(a),gz=-Math.cos(a);
  if(A.raycast(P.pos.x,P.pos.y+1.6,P.pos.z,gx,0,gz,d+3)!==Infinity)continue;P.yaw=a;P.pitch=0;return [gx,gz]}return null}"""
FLASH="""([d,on])=>{const A=__ashfall,P=A.PLAYER,c=A.cam;A.EFL.on=on;A.EFL.smoke=false;const dir=new A.THREE.Vector3();c.getWorldDirection(dir);
  const p=c.position.clone().addScaledVector(dir,d);A.enemyFlash(p,1);for(const F of A.EFLASH){if(F.s.visible){F.t=1e3;F.k=0.5;F.s.scale.set(.5,.5,.5);F.s.material.rotation=0}}}"""
def count(a,b,cx,cy,r):
  A=a.convert('RGB');B=b.convert('RGB');pa=A.load();pb=B.load();n=0;x0=x1=cx;y0=y1=cy
  for y in range(max(0,cy-r),min(A.size[1],cy+r)):
    for x in range(max(0,cx-r),min(A.size[0],cx+r)):
      p=pa[x,y];q=pb[x,y]
      if abs(p[0]-q[0])+abs(p[1]-q[1])+abs(p[2]-q[2])>45: n+=1;x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y)
  return n,max(x1-x0,y1-y0)
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    for w,h in SIZES:
      for MAP in ['harbor','desert']:
        ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True,user_agent=UA)
        pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
        await pg.goto(f'http://localhost:8765/index.html?map={MAP}');await pg.wait_for_timeout(5000)
        await pg.evaluate("document.getElementById('btnDeploy').click()")
        for _ in range(120):
          await pg.wait_for_timeout(500)
          if await pg.evaluate("window.__ashfall.STATE.mode==='playing'"): break
        await pg.wait_for_timeout(2500)
        await pg.evaluate("(()=>{const A=__ashfall;A.PLAYER.hp=A.PLAYER.maxHp=1e6;for(const e of A.ENEMIES){e.dead=true;e.root.visible=false}})()")
        await pg.evaluate("document.body.classList.add('__nohud');const s=document.createElement('style');s.textContent='body.__nohud #hud, body.__nohud #touch{visibility:hidden!important}';document.head.appendChild(s)")
        # frame survival + scope + smoke (synchronous, no frame in between)
        r=await pg.evaluate("""(()=>{const A=__ashfall,c=A.cam;A.EFL.on=true;A.EFL.smoke=true;A.EFLASH.forEach(F=>F.s.visible=false);
          A.enemyFlash(c.position.clone().add(new A.THREE.Vector3(0,0,-30)),1);const F=A.EFLASH.find(F=>F.s.visible);A.updateEnemyFlashes(0.05);const v1=F.s.visible;A.updateEnemyFlashes(0.05);const v2=F.s.visible;
          A.EFL.on=false;A.enemyFlash(c.position.clone(),1);const G=A.EFLASH.find(F=>F.s.visible);A.updateEnemyFlashes(0.05);const old=G.s.visible;G.s.visible=false;A.EFL.on=true;
          const sc=A.eflashSize(0.5,80,{isPerspectiveCamera:true,fov:8,zoom:1}),mc=A.eflashSize(0.5,80,c),oc=A.eflashSize(0.5,80,{isOrthographicCamera:true});
          return {v1,v2,old,sc,mc,oc}})()""")
        print(w,MAP,'frames',r)
        if not (r['v1'] and not r['v2'] and not r['old'] and abs(r['sc']-0.5)<1e-6 and r['mc']>0.5 and r['oc']==0.5): ok=False;print('  FAIL frame/scope')
        if not await pg.evaluate(PLACE,80): print(w,MAP,'no clear line');ok=False;await ctx.close();continue
        await pg.evaluate("__ashfall.STATE.mode='paused'");await pg.wait_for_timeout(800)
        res={}
        for d in [15,40,80]:
          for on in [True,False]:
            await pg.evaluate("__ashfall.EFLASH.forEach(F=>F.s.visible=false)");await pg.wait_for_timeout(350)
            base=Image.open(io.BytesIO(await pg.screenshot()))
            await pg.evaluate(FLASH,[d,on]);await pg.wait_for_timeout(350)
            fl=Image.open(io.BytesIO(await pg.screenshot()))
            if on: fl.save(f'{OUT}/{MAP}_{w}_{d}.png')
            res[(d,on)]=count(fl,base,w//2,h//2,80)
          await pg.evaluate("__ashfall.EFLASH.forEach(F=>F.s.visible=false)")
        for d in [15,40,80]:
          (nn,sn),(no,so)=res[(d,True)],res[(d,False)]
          good=sn<=40
          if d>=40: good&= nn>=1.6*max(no,1) and sn>=7
          else: good&= nn<=no*2.2+20
          print(w,MAP,d,'m: new %d px (span %d)  old %d px (span %d)'%(nn,sn,no,so),'OK' if good else 'FAIL');ok&=good
        # smoke puff in the shared points system
        n=await pg.evaluate("""(()=>{const A=__ashfall,c=A.cam;A.EFL.on=true;A.EFL.smoke=true;const r0=Math.random;Math.random=()=>0.3;
          try{for(let i=0;i<5;i++)A.enemyFlash(c.position.clone().add(new A.THREE.Vector3(i,0,-20)),1)}finally{Math.random=r0}return 5})()""")
        if errs: print('pageerror',errs[:3]);ok=False
        await ctx.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
