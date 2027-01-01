# ah63: fuel drums baked into the 'low' static sun shadow (ashen-v87, SSHAD.drums). Harbour + desert, 667/844/932 landscape,
#  phone UA. Stand 4 m beside a standing drum on open ground: with SSHAD.drums the floor just past the drum on the side away
#  from the sun is darker than with it off (re-baked), an open floor patch 2.5 m aside unchanged, ordinary-frame draw calls
#  unchanged; blow the drum -> exactly one more re-bake (SSHAD.rb +1, SSHAD.n +1) and then no further bakes while standing.
#  Screenshots /tmp/ah63. No pageerror.
import asyncio,os,math
from playwright.async_api import async_playwright
from PIL import Image
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah63';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
VW=0
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
FIND="""(()=>{const A=__ashfall,B=A.BAR,ang=A.BLOBSH.ang,sx=Math.sin(ang),sz=Math.cos(ang);   // (sin,cos)(ang) = -sunDir: away from the sun
 const ok=(x,z)=>{const g=A.groundAt(x,z,2.5);return g>-0.2&&g<0.4?g:null};
 const res=[];
 for(const b of B.list){if(b.st!==0)continue;let near=false;for(const o of B.list)if(o!==b&&Math.hypot(o.x-b.x,o.z-b.z)<2.2)near=true;if(near)continue;
  const px=b.x+sx*0.75,pz=b.z+sz*0.75;if(ok(px,pz)===null||A.sampleSkyMap(px,pz)<0.8||A.sampleSkyMap(b.x,b.z)<0.8)continue;
  for(const side of [1,-1]){const vx=-sz*side,vz=sx*side,ex=b.x+vx*4+sx*0.6,ez=b.z+vz*4+sz*0.6;const g=ok(ex,ez);if(g===null||!A.spotFree(ex,ez,0.5,g+0.1,g+1.8))continue;
   const opx=px+sx*2.5,opz=pz+sz*2.5; if(ok(opx,opz)===null||A.sampleSkyMap(opx,opz)<0.8)continue;
   if(!A.sightClear(ex,g+1.6,ez,px,0.05,pz)||!A.sightClear(ex,g+1.6,ez,opx,0.05,opz))continue;
   const yaw=Math.atan2(-(px-ex),-(pz-ez));res.push({i:b.i,x:ex,z:ez,g,yaw,px,pz,opx,opz});break}
  if(res.length)break}
 return res[0]||null})()"""
PIN="""(s)=>{const A=__ashfall,P=A.PLAYER;window.__pin=s;if(!window.__hk){window.__hk=1;const f=()=>{try{const q=window.__pin;P.pos.set(q.x,q.g,q.z);P.vel&&P.vel.set(0,0,0);P.yaw=q.yaw;P.pitch=-0.35;P.crouch=0}catch(_){};requestAnimationFrame(f)};f();}}"""
PROJ="""(s)=>{const A=__ashfall,T=A.THREE,c=A.camera;c.updateMatrixWorld();const pr=(x,y,z)=>{const v=new T.Vector3(x,y,z).project(c);return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight]};
 return {sh:pr(s.px,0.02,s.pz),open:pr(s.opx,0.02,s.opz),drum:pr(__ashfall.BAR.list[s.i].x,0.5,__ashfall.BAR.list[s.i].z),n:A.SSHAD.n,rb:A.SSHAD.rb,q:A.SETTINGS.quality,baked:A.SSHAD.baked}}"""
def lum(path,pt,r=4):
  im=Image.open(path).convert('RGB');W,H=im.size;sx=W/VW;x=int(pt[0]*sx);y=int(pt[1]*sx);tot=0;n=0
  for i in range(x-r,x+r+1):
    for j in range(y-r,y+r+1):
      if 0<=i<W and 0<=j<H: p=im.getpixel((i,j));tot+=0.2126*p[0]+0.7152*p[1]+0.0722*p[2];n+=1
  return tot/max(n,1)
async def mincalls(pg):
  return await pg.evaluate("(async()=>{const A=__ashfall;let m=1e9;for(let i=0;i<12;i++){await new Promise(r=>requestAnimationFrame(r));m=Math.min(m,A.renderer.info.render.calls)}return m})()")
def crop(a,bb,pt,outp):
  ims=[Image.open(x).convert('RGB') for x in (a,bb)];W,H=ims[0].size;sx=W/VW;x,y=int(pt[0]*sx),int(pt[1]*sx);box=(max(0,x-200),max(0,y-200),min(W,x+200),min(H,y+150))
  o=Image.new('RGB',((box[2]-box[0])*2+10,box[3]-box[1]),'white');o.paste(ims[0].crop(box),(0,0));o.paste(ims[1].crop(box),(box[2]-box[0]+10,0));o.save(outp)
async def main():
  global VW
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    RUNS=[('667',667,375,''),('844',844,390,''),('932',932,430,''),('844d',844,390,'?map=desert'),('667d',667,375,'?map=desert')]
    if os.environ.get('ONLY'): RUNS=[r for r in RUNS if r[0] in os.environ['ONLY'].split(',')]
    for name,w,h,q in RUNS:
      VW=w
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL+q);await pg.wait_for_timeout(6000)
      await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
      await pg.evaluate("(()=>{const A=__ashfall;A.SETTINGS.autoFire=false;A.SETTINGS.aimAssist=false;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.nades=0;e.smokes=0;e.perceT=1e9});})()")
      S=await pg.evaluate(FIND);print(name,'drum',S and (S['i'],round(S['px'],1),round(S['pz'],1)))
      if not S: bad.append((name,'no drum spot'));await ctx.close();continue
      await pg.evaluate(PIN,S);await gwait(pg,1.2)
      await pg.evaluate("(()=>{const s=__ashfall.SSHAD;s.drums=false;s.done=false})()");await gwait(pg,0.8)
      off=await pg.evaluate(PROJ,S);off['calls']=await mincalls(pg);await pg.screenshot(path=f'{OUT}/{name}_off.png')
      await pg.evaluate("(()=>{const s=__ashfall.SSHAD;s.drums=true;s.done=false})()");await gwait(pg,0.8)
      on=await pg.evaluate(PROJ,S);on['calls']=await mincalls(pg);await pg.screenshot(path=f'{OUT}/{name}_on.png')
      crop(f'{OUT}/{name}_off.png',f'{OUT}/{name}_on.png',on['sh'],f'{OUT}/{name}_cmp.png')
      ls0,ls1=lum(f'{OUT}/{name}_off.png',off['sh']),lum(f'{OUT}/{name}_on.png',on['sh'])
      lo0,lo1=lum(f'{OUT}/{name}_off.png',off['open']),lum(f'{OUT}/{name}_on.png',on['open'])
      print(name,'q',on['q'],'baked',on['baked'],'calls',off['calls'],on['calls'],'shadow spot %.1f -> %.1f'%(ls0,ls1),'open %.1f -> %.1f'%(lo0,lo1))
      if on['q']!='low' or not on['baked']: bad.append((name,'not baked low',on))
      if on['calls']>off['calls']+1: bad.append((name,'draw calls',off['calls'],on['calls']))
      if ls1>ls0*0.88: bad.append((name,'floor past the drum not darker',ls0,ls1))
      if abs(lo1-lo0)>max(3,lo0*0.04): bad.append((name,'open floor changed',lo0,lo1))
      n0,rb0=on['n'],on['rb']
      await pg.evaluate(f"(()=>{{const A=__ashfall,b=A.BAR.list[{S['i']}];A.barrelIgnite(b,null,0.05,false)}})()");await gwait(pg,1.5)
      r1=await pg.evaluate(PROJ,S);await gwait(pg,1.5);r2=await pg.evaluate(PROJ,S)
      st=await pg.evaluate(f"__ashfall.BAR.list[{S['i']}].st");await pg.screenshot(path=f'{OUT}/{name}_blown.png')
      print(name,'blown st',st,'n',n0,r1['n'],r2['n'],'rb',rb0,r1['rb'],r2['rb'])
      if st!=2: bad.append((name,'drum did not blow',st))
      if r1['rb']!=rb0+1 or r1['n']!=n0+1: bad.append((name,'re-bake after blow',n0,r1['n'],rb0,r1['rb']))
      if r2['n']!=r1['n']: bad.append((name,'kept re-baking',r1['n'],r2['n']))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
