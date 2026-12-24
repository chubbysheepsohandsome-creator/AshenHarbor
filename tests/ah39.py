# ah39: indoor footsteps (ashen-v63). Uses ah38's room finder.
# (header kept from ah38 below)
# ah38: indoor gunshot acoustics (ashen-v62). 667/844/932 harbour + 844 desert, audio autoplay on:
#  room + hall reverbs exist; a real touch shot inside a room is routed 'room', a shot on the open quay 'out';
#  a contractor shot outside while you are inside (and inside while you are out) is 'wall' (muffled: measured
#  > 2 kHz energy well below the same shot in the open); a contractor in the same room is 'room'; the analyser
#  shows a longer/louder 0.15-0.6 s tail low band for your shot indoors. No pageerror. ONLY=844 to run one size.
import asyncio,os,json,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
OUT='/tmp/steps';os.makedirs(OUT,exist_ok=True)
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
MEAS="""async(arg)=>{const A=__ashfall,AU=A.AU;const keep={...AU};const AC0=window.AudioContext,R0=Math.random;const st0=A.STEPS.room,last0=A.STEPS.last;
 // offline render with a seeded Math.random so the ambience is identical in both renders; measure the difference signal
 const sr=22050,len=Math.floor(sr*0.9);let oc;
 const render=async(fire)=>{let sd=12345;Math.random=()=>{sd=(sd*16807)%2147483647;return sd/2147483647};
   window.AudioContext=function(){oc=new OfflineAudioContext(2,len,sr);return oc};AU.ctx=null;A.initAudio();window.AudioContext=AC0;
   if(fire){A.STEPS.last=-9;if(arg.pos){const V=A.THREE.Vector3;A.sfxSoldierStep(new V(arg.pos[0],arg.pos[1],arg.pos[2]),3.2,0,null)}else A.sfxStep(false,'concrete')}
   const buf=await oc.startRendering();Math.random=R0;return [buf.getChannelData(0).slice(),buf.getChannelData(1).slice()]};
 let r;try{const b=await render(false),s=await render(true);let pk=0,head=0,tail=0;
   for(let i=0;i<len;i++){const m=((s[0][i]-b[0][i])+(s[1][i]-b[1][i]))*0.5,t=i/sr;if(t<0.09){head+=m*m;pk=Math.max(pk,Math.abs(m))}else if(t>0.13&&t<0.85)tail+=m*m}
   r={pk:+(pk*1e3).toFixed(2),head:+(head*1e3).toFixed(4),tail:+(tail*1e3).toFixed(5),sent:A.STEPS.room-st0}}
 finally{Math.random=R0;window.AudioContext=AC0;Object.assign(AU,keep);A.STEPS.last=last0}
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
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;if(!A.AU.ctx)A.initAudio();A.AU.ctx&&A.AU.ctx.resume();A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150:-150,0,e.pos.z);e.root.position.copy(e.pos);e.state='patrol';e.perceT=1e9})})()")
      sp=await pg.evaluate(FIND+'(null)')
      if sp['ins'] and not sp['outs']: sp=await pg.evaluate(FIND+'('+json.dumps(sp['ins'])+')')
      if not sp['ins'] or not sp['outs']: bad.append(f'{name} spots {sp}'); await ctx.close(); continue
      I,O=sp['ins'],sp['outs']
      def place(s,yaw):
        return pg.evaluate(f"(()=>{{const P=__ashfall.PLAYER;P.pos.set({s['x']},{s['g']},{s['z']});P.vel&&P.vel.set(0,0,0);P.yaw={yaw};P.pitch=-0.05}})()")
      # inside: real touch walk (joystick forward) must send steps to the room
      await place(I,0); await wait_game(pg,0.5)
      r0=await pg.evaluate("__ashfall.STEPS.room")
      await pg.evaluate("__ashfall.INPUT.tMoveY=-1");await wait_game(pg,1.2);await pg.evaluate("__ashfall.INPUT.tMoveY=0")
      r1=await pg.evaluate("__ashfall.STEPS.room")
      await pg.screenshot(path=f'{OUT}/{name}_inside.png')
      await place(I,0); await wait_game(pg,0.4)
      inOwn=await pg.evaluate(MEAS,{})
      same=await pg.evaluate(MEAS,{'pos':[I['x2'],I['g2'],I['z2']]})
      fromOut=await pg.evaluate(MEAS,{'pos':[O['x'],O['g'],O['z']]})
      await place(O,0); await wait_game(pg,0.5)
      o0=await pg.evaluate("__ashfall.STEPS.room")
      await pg.evaluate("__ashfall.INPUT.tMoveY=-1");await wait_game(pg,1.0);await pg.evaluate("__ashfall.INPUT.tMoveY=0")
      o1=await pg.evaluate("__ashfall.STEPS.room")
      await pg.screenshot(path=f'{OUT}/{name}_outside.png')
      await place(O,0); await wait_game(pg,0.4)
      outOwn=await pg.evaluate(MEAS,{})
      print(name,f'walk sends in={r1-r0} out={o1-o0}\n  own in',inOwn,'\n  own out',outOwn,'\n  same-room man',same,'\n  man outside (you in)',fromOut)
      if r1-r0<1: bad.append(f'{name} real indoor walk sent no step to room')
      if o1-o0!=0: bad.append(f'{name} outdoor walk sent {o1-o0} steps to room')
      if not (inOwn['sent']==1 and outOwn['sent']==0): bad.append(f'{name} own sends {inOwn} {outOwn}')
      if not inOwn['tail']>outOwn['tail']*3+1e-5: bad.append(f'{name} indoor step has no room tail {inOwn} {outOwn}')
      if not inOwn['pk']<outOwn['pk']*1.6: bad.append(f'{name} indoor step peak too loud {inOwn} {outOwn}')
      if same['sent']!=1: bad.append(f'{name} same-room contractor step not sent {same}')
      if fromOut['sent']!=0: bad.append(f'{name} outside contractor step got room send {fromOut}')
      if errs: bad.append(f'{name} pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('\n'.join(bad) if bad else 'PASS')
asyncio.run(main())
