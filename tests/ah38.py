# ah38: indoor gunshot acoustics (ashen-v62). 667/844/932 harbour + 844 desert, audio autoplay on:
#  room + hall reverbs exist; a real touch shot inside a room is routed 'room', a shot on the open quay 'out';
#  a contractor shot outside while you are inside (and inside while you are out) is 'wall' (muffled: measured
#  > 2 kHz energy well below the same shot in the open); a contractor in the same room is 'room'; the analyser
#  shows a longer/louder 0.15-0.6 s tail low band for your shot indoors. No pageerror. ONLY=844 to run one size.
import asyncio,os,json,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
OUT='/tmp/acou';os.makedirs(OUT,exist_ok=True)
RUNS=[(667,375,'harbor'),(844,390,'harbor'),(932,430,'harbor'),(844,390,'desert')]
if os.environ.get('ONLY'): RUNS=[r for r in RUNS if str(r[0])==os.environ['ONLY']][:1]
FIND="""((ins0)=>{const A=__ashfall;let ins=ins0,outs=null,best=0;const P=A.PLAYER.pos;
 for(let x=-128;x<128;x+=1.3)for(let z=-128;z<128;z+=1.3){const g=A.groundAt(x,z,2.5);if(!(g>-0.2&&g<0.4))continue;
  if(!A.spotFree(x,z,0.45,g+0.1,g+1.8))continue;const r=A.acouAt(x,g+1.55,z);
  if(r.in>=1&&!ins){ // need a 2nd point in the same room 3-6 m away, line of sight
    for(let a=0;a<6.28;a+=0.5){const d=3.5,x2=x+Math.cos(a)*d,z2=z+Math.sin(a)*d,g2=A.groundAt(x2,z2,2.5);if(!(Math.abs(g2-g)<0.2))continue;
      const r2=A.acouAt(x2,g2+1.45,z2);if(r2.in>=0.6&&A.spotFree(x2,z2,0.3,g2+0.1,g2+1.7)&&A.raycast(x,g+1.55,z,x2-x,0,z2-z,1)===Infinity){ins={x,z,g,r,x2,z2,g2};break}}}
  if(r.in===0&&ins&&!outs&&Math.hypot(x-ins.x,z-ins.z)>7&&Math.hypot(x-ins.x,z-ins.z)<30&&A.wxRoofAt(x,z)<0.05){let ok=true;for(let i=0;i<8;i++){const a=i*0.785;if(A.raycast(x,g+1.55,z,Math.sin(a),0,Math.cos(a),14)!==Infinity){ok=false;break}}if(ok)outs={x,z,g}}
  if(ins&&outs)return {ins,outs};}
 return {ins,outs}})"""
async def wait_game(pg,s):
  t0=await pg.evaluate("__ashfall.TIME")
  for _ in range(600):
    await pg.wait_for_timeout(40)
    if await pg.evaluate("__ashfall.TIME")-t0>=s: return
MEAS="""async(arg)=>{const A=__ashfall,AU=A.AU;const keep={...AU};const AC0=window.AudioContext;
 // render the shot into an offline copy of the game's audio graph (deterministic, no frame-rate dependence)
 const sr=22050,len=Math.floor(sr*1.1);let oc;
 const render=async(fire)=>{window.AudioContext=function(){oc=new OfflineAudioContext(2,len,sr);return oc};AU.ctx=null;A.initAudio();window.AudioContext=AC0;
   if(fire){const V=A.THREE.Vector3;if(arg.pos)A.sfxGun('ar',new V(arg.pos[0],arg.pos[1],arg.pos[2]));else A.sfxGun('ar')}
   const buf=await oc.startRendering();const d=buf.getChannelData(0),e=buf.getChannelData(1);let hi=0,body=0,tail=0;
   for(let i=1;i<d.length;i++){const m=(d[i]+e[i])*0.5,m0=(d[i-1]+e[i-1])*0.5,t=i/sr;if(t<0.25)hi+=(m-m0)*(m-m0);if(t<0.25)body+=m*m;else if(t<1.05)tail+=m*m}
   return {hi,body,tail}};
 let r;try{const b=await render(false),s=await render(true);r={hi:+((s.hi-b.hi)*1e3).toFixed(3),body:+((s.body-b.body)*1e3).toFixed(3),tail:+((s.tail-b.tail)*1e3).toFixed(3),last:A.ACOU.last}}
 finally{window.AudioContext=AC0;Object.assign(AU,keep)}
 return r}"""
async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    for w,h,mp in RUNS:
      name=f'{w}_{mp}'
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html?map='+mp);await pg.wait_for_timeout(5500)
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(7000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.SETTINGS.aimAssist=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;if(!A.AU.ctx)A.initAudio();A.AU.ctx&&A.AU.ctx.resume();A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150:-150,0,e.pos.z);e.root.position.copy(e.pos);e.state='patrol';e.perceT=1e9})})()")
      au=await pg.evaluate("(()=>{const AU=__ashfall.AU;return {ctx:!!AU.ctx,st:AU.ctx&&AU.ctx.state,room:!!AU.room,hall:!!AU.hall}})()")
      print(name,'audio',au)
      if not (au['room'] and au['hall']): bad.append(f'{name} no room/hall reverb {au}')
      sp=await pg.evaluate(FIND+'(null)')
      if sp['ins'] and not sp['outs']: sp=await pg.evaluate(FIND+'('+json.dumps(sp['ins'])+')')
      print(name,'spots',json.dumps(sp))
      if not sp['ins'] or not sp['outs']: bad.append(f'{name} spots {sp}'); await ctx.close(); continue
      I,O=sp['ins'],sp['outs']
      def place(s,yaw):
        return pg.evaluate(f"(()=>{{const P=__ashfall.PLAYER;P.pos.set({s['x']},{s['g']},{s['z']});P.vel&&P.vel.set(0,0,0);P.yaw={yaw};P.pitch=-0.05}})()")
      # --- inside ---
      await place(I,0); await wait_game(pg,0.5)
      await pg.evaluate("__ashfall.ACOU.log.length=0;__ashfall.INPUT.tFire=1");await pg.wait_for_timeout(110);await pg.evaluate("__ashfall.INPUT.tFire=0");await pg.wait_for_timeout(300)
      lg=await pg.evaluate("__ashfall.ACOU.log.filter(l=>l.own)")
      print(name,'touch shot inside',lg[:2])
      if not lg or lg[0]['mode']!='room': bad.append(f'{name} own shot inside not room {lg}')
      await pg.screenshot(path=f'{OUT}/{name}_inside.png')
      inOwn=await pg.evaluate(MEAS,{})
      same=await pg.evaluate(MEAS,{'pos':[I['x2'],I['g2']+1.45,I['z2']]})
      outPos=[O['x'],O['g']+1.45,O['z']]
      wallIn=await pg.evaluate(MEAS,{'pos':outPos})
      print(name,'inside: own',inOwn,'\n  same-room',same,'\n  from outside',wallIn)
      for r,m,lab in [(inOwn,'room','own'),(same,'room','same-room contractor'),(wallIn,'wall','outside contractor heard inside')]:
        if not r or r['last']['mode']!=m: bad.append(f'{name} {lab} mode {r and r["last"]}')
      # --- outside ---
      await place(O,0); await wait_game(pg,0.5)
      await pg.evaluate("__ashfall.ACOU.log.length=0;__ashfall.INPUT.tFire=1");await pg.wait_for_timeout(110);await pg.evaluate("__ashfall.INPUT.tFire=0");await pg.wait_for_timeout(300)
      lg=await pg.evaluate("__ashfall.ACOU.log.filter(l=>l.own)")
      if not lg or lg[0]['mode']!='out': bad.append(f'{name} own shot outside not out {lg}')
      await pg.screenshot(path=f'{OUT}/{name}_outside.png')
      outOwn=await pg.evaluate(MEAS,{})
      d=((I['x']-O['x'])**2+(I['z']-O['z'])**2)**0.5
      # an open-air shot from the same distance as the inside one, for the muffling comparison
      ang=await pg.evaluate(f"(()=>{{const A=__ashfall;const O={json.dumps(O)};for(let a=0;a<6.28;a+=0.3){{const x=O.x+Math.cos(a)*{d},z=O.z+Math.sin(a)*{d};const g=A.groundAt(x,z,2.5);if(Math.abs(g-O.g)<0.3&&A.acouAt(x,g+1.45,z).in===0&&A.raycast(x,g+1.45,z,O.x-x,O.g+1.6-g-1.45,O.z-z,1)===Infinity)return [x,g+1.45,z]}}return null}})()")
      openShot=await pg.evaluate(MEAS,{'pos':ang}) if ang else None
      wallOut=await pg.evaluate(MEAS,{'pos':[I['x'],I['g']+1.45,I['z']]})
      print(name,f'outside (d={d:.1f}): own',outOwn,'\n  open shot',openShot,'\n  inside shot heard outside',wallOut)
      if not outOwn or outOwn['last']['mode']!='out': bad.append(f'{name} own outside {outOwn and outOwn["last"]}')
      if not wallOut or wallOut['last']['mode']!='wall': bad.append(f'{name} inside heard outside {wallOut and wallOut["last"]}')
      if openShot and openShot['last']['mode']!='out': bad.append(f'{name} open shot not out {openShot["last"]}')
      if inOwn and outOwn:
        if not (inOwn['body']>outOwn['body']*1.05): bad.append(f'{name} indoor shot has no room body {inOwn} {outOwn}')
        if openShot and not wallOut['hi']<openShot['hi']*0.6: bad.append(f'{name} wall not muffled hi {wallOut["hi"]} vs open {openShot["hi"]}')
      if errs: bad.append(f'{name} pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('\n'.join(bad) if bad else 'PASS')
asyncio.run(main())
