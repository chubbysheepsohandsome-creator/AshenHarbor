# ah45: wet footsteps in rain (v69). 667/844/932 harbour in forced rain + 844 harbour dry + 844 desert:
#  A. rain, open quay: a contractor sent walking (e.hear) across open ground ~16 m in front of you kicks up puddle splashes
#     (RSTEP.kick, live drops (FX_ADD) + mist (FX_SMOKE) + ground ring near his feet), his steps get the wet slap (RSTEP.en); you walk (real KeyW) and
#     your steps get it too (RSTEP.pl); screenshot mid-run.
#  B. rain, under a roof: your steps stay dry (RSTEP.pl does not grow).
#  C. dry harbour and desert: no kicks, no wet steps. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah45';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
FIND="""(()=>{const A=__ashfall;let roof=null,open=null;
 const ok=(x,z)=>{const g=A.groundAt(x,z,2.5);return g>-0.2&&g<0.4&&A.spotFree(x,z,0.45,g+0.1,g+1.8)&&A.wxRoofAt(x,z)<0.05&&A.acouAt(x,g+1.55,z).in===0?g:null};
 for(let x=-95;x<95;x+=2.1)for(let z=-95;z<95;z+=2.1){const g=A.groundAt(x,z,2.5);if(!(g>-0.2&&g<0.4))continue;
  if(!A.spotFree(x,z,0.45,g+0.1,g+1.8))continue;
  if(!roof&&A.acouAt(x,g+1.55,z).in>=1&&A.wxRoofAt(x,z)>g+2.2)roof={x,z,g};
  if(!open&&ok(x,z)!==null){
   for(let k=0;k<16&&!open;k++){const a=k/16*6.283,fx=-Math.sin(a),fz=-Math.cos(a),lx=-fz,lz=fx;let good=true;
    for(let d=2;d<=20&&good;d+=2)if(ok(x+fx*d,z+fz*d)===null)good=false;
    for(let s=-8;s<=8&&good;s+=2){const px=x+fx*16+lx*s,pz=z+fz*16+lz*s;if(ok(px,pz)===null||!A.sightClear(x,g+1.6,z,px,g+0.3,pz))good=false;}
    if(good)open={x,z,g,yaw:a,fx,fz,lx,lz};}}
  if(roof&&open)return {roof,open};}
 return {roof,open}})()"""
PLACE="(s)=>{const P=__ashfall.PLAYER;P.pos.set(s.x,s.g,s.z);P.vel&&P.vel.set(0,0,0);P.pitch=-0.09;if(s.yaw!==undefined)P.yaw=s.yaw}"
SEND="""(s)=>{const A=__ashfall;const e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);if(!e)return null;
 const D=s.D||16,x=s.x+s.fx*D-s.lx*8,z=s.z+s.fz*D-s.lz*8;e.pos.set(x,s.g,z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.perceT=1e9;e.srch=null;
 e.hear({x:s.x+s.fx*D+s.lx*8,y:s.g,z:s.z+s.fz*D+s.lz*8},0);e.spotT=A.TIME;window.__e=e;return e.idx}"""
LIVE="""(()=>{const A=__ashfall,e=window.__e;let n=0;for(const p of [...A.FX_SMOKE.P,...A.FX_ADD.P]){if(p.life>0&&Math.hypot(p.x-e.pos.x,p.z-e.pos.z)<1.6&&p.y<e.pos.y+0.8)n++}
 const r=A.WATERFX.R.filter(r=>r.y>-0.5&&Math.hypot(r.x-e.pos.x,r.z-e.pos.z)<3).length;return {n,r,st:e.state,sp:Math.hypot(e.vel.x,e.vel.z).toFixed(2)}})()"""
async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    RUNS=[('667',667,375,'harbor',True),('844',844,390,'harbor',True),('932',932,430,'harbor',True),('844dry',844,390,'harbor',False),('844d',844,390,'desert',False)]
    if os.environ.get('ONLY'): RUNS=[r for r in RUNS if r[0] in os.environ['ONLY'].split(',')]
    for name,w,h,mp,rain in RUNS:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL+('?map=desert' if mp=='desert' else ''));await pg.wait_for_timeout(6000)
      await pg.evaluate(f"__ashfall.WX.force={'true' if rain else 'false'};document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;if(!A.AU.ctx)A.initAudio();A.AU.ctx&&A.AU.ctx.resume();A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;e.perceT=1e9});})()")
      sp=await pg.evaluate(FIND)
      if not sp['open']: bad.append((name,'no open spot',sp)); print(name,'no open spot'); await ctx.close(); continue
      await pg.evaluate(PLACE,sp['open']);await gwait(pg,0.3)
      sp['open']['D']=float(os.environ.get('D','16'));idx=await pg.evaluate(SEND,sp['open'])
      await pg.evaluate("(()=>{const R=__ashfall.RSTEP;R.kick=R.en=R.pl=0})()")
      best=None
      for i in range(10):
        await gwait(pg,0.25)
        lv=await pg.evaluate(LIVE)
        if best is None or lv['n']+lv['r']*3>best['n']+best['r']*3: best=lv
        if rain and lv['n']>=3 and lv['r']>=1 and i>=3:
          await pg.screenshot(path=f'{OUT}/{name}_kick.png');break
      else:
        await pg.screenshot(path=f'{OUT}/{name}_kick.png')
      A=await pg.evaluate("(()=>{const R=__ashfall.RSTEP;return {kick:R.kick,en:R.en,last:R.last,st:window.__e.state}})()")
      print(name,'rain' if rain else 'dry','enemy',A,'best',best)
      if rain:
        if not (A['kick']>=3 and best['n']>=3 and best['r']>=1): bad.append((name,'kicks',A,best))
        if A['en']<2: bad.append((name,'enemy wet steps',A))
      else:
        if A['kick'] or A['en']: bad.append((name,'dry kicks',A))
      # your own steps: walk forward with a real key for ~1.6 s
      await pg.evaluate("__ashfall.RSTEP.pl=0")
      await pg.keyboard.down('KeyW');await gwait(pg,1.6);await pg.keyboard.up('KeyW')
      pl=await pg.evaluate("__ashfall.RSTEP.pl")
      print(name,'player wet steps open',pl)
      if rain and pl<2: bad.append((name,'player wet',pl))
      if not rain and pl: bad.append((name,'player dry wet',pl))
      if rain and sp['roof']:
        await pg.evaluate(PLACE,sp['roof']);await gwait(pg,0.3)
        await pg.evaluate("__ashfall.RSTEP.pl=0;__ashfall.STEPS.n=0")
        wet=await pg.evaluate("__ashfall.stepWet(__ashfall.PLAYER.pos.x,__ashfall.PLAYER.pos.y,__ashfall.PLAYER.pos.z)")
        pl2=await pg.evaluate("(()=>{const A=__ashfall;for(let i=0;i<4;i++)A.sfxStep(i&1,'concrete');return {pl:A.RSTEP.pl,wet:A.stepWet(A.PLAYER.pos.x,A.PLAYER.pos.y,A.PLAYER.pos.z)}})()")
        print(name,'roof',wet,pl2)
        if wet or pl2['pl']: bad.append((name,'roof wet',wet,pl2))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
