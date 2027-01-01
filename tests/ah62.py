# ah62: soft contact shadows under soldiers on 'low' (ashen-v86, BLOBSH). Harbour + desert, 667/844/932 landscape, phone UA.
#  A calm contractor 5 m in front of you on open ground: BLOBSH.n >= 1, draw calls +1 vs BLOBSH.on=false, the floor right
#  at his feet (sampled in the screenshot, on the side away from the sun) is darker with it on and an open floor patch 2.5 m
#  aside is unchanged; killed -> his blob goes; medium quality -> no blob (real shadows), back to low -> blob again.
#  Screenshots /tmp/ah62. No pageerror.
import asyncio,os,math
from playwright.async_api import async_playwright
from PIL import Image
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah62';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(250)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
FIND="""(()=>{const A=__ashfall;
 const ok=(x,z)=>{const g=A.groundAt(x,z,2.5);return g>-0.2&&g<0.4&&A.spotFree(x,z,0.6,g+0.1,g+1.8)?g:null};
 for(let x=-110;x<110;x+=1.7)for(let z=-110;z<110;z+=1.7){const g=ok(x,z);if(g===null)continue;if(A.sampleSkyMap(x,z)<0.8)continue;
  for(let k=0;k<12;k++){const a=k/12*6.283,fx=-Math.sin(a),fz=-Math.cos(a);let good=true;
   for(const d of [2.5,5,7]){const px=x+fx*d,pz=z+fz*d;if(ok(px,pz)===null||A.sampleSkyMap(px,pz)<0.8||!A.sightClear(x,g+1.6,z,px,g+0.1,pz))good=false;}
   for(const s of [-2.5,2.5]){const px=x+fx*5-fz*s,pz=z+fz*5+fx*s;if(ok(px,pz)===null||A.sampleSkyMap(px,pz)<0.8)good=false;}
   if(good)return {x,z,g,yaw:a,fx,fz};}}
 return null})()"""
HOLD="""(s)=>{const A=__ashfall,e=A.ENEMIES.find(e=>!e.dead&&!e.boss&&!e.guard);window.__e=e;
 const ex=s.x+s.fx*5,ez=s.z+s.fz*5;
 window.__hold=()=>{if(e.dead)return;e.pos.set(ex,s.g,ez);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.alert=0;e.seeT=0;e.perceT=1e9;e.yaw=s.yaw+1.2};
 const P=A.PLAYER;window.__pin={x:s.x,y:s.g,z:s.z,yaw:s.yaw};
 if(!window.__hk){window.__hk=1;const f=()=>{try{window.__hold&&window.__hold();const q=window.__pin;if(q){P.pos.set(q.x,q.y,q.z);P.vel&&P.vel.set(0,0,0);P.yaw=q.yaw;P.pitch=-0.2;P.crouch=0}}catch(_){};requestAnimationFrame(f)};f();}
 return e.idx}"""
# screen points (css px): blob centre (a little past his feet, away from the sun) and an open floor spot 2.5 m to the side
PROJ="""(s)=>{const A=__ashfall,T=A.THREE,c=A.camera,B=A.BLOBSH,e=window.__e;c.updateMatrixWorld();
 const pr=(x,y,z)=>{const v=new T.Vector3(x,y,z).project(c);return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight,v.z]};
 const d=0.45,ox=-Math.sin(B.ang)*d,oz=-Math.cos(B.ang)*d;
 const ring=[];for(let k=0;k<8;k++){const a=k/8*6.283;ring.push(pr(e.pos.x+Math.sin(a)*0.34,e.pos.y,e.pos.z+Math.cos(a)*0.34))}
 return {ring,blob:pr(e.pos.x+ox,e.pos.y,e.pos.z+oz),open:pr(e.pos.x-s.fz*2.5+ox,e.pos.y,e.pos.z+s.fx*2.5+oz),n:B.n,calls:A.renderer.info.render.calls,q:A.SETTINGS.quality,sh:A.Q.shadows}}"""
def lum(path,pt,r=5):
  im=Image.open(path).convert('RGB');W,H=im.size;sx=W/VW;x=int(pt[0]*sx);y=int(pt[1]*sx);tot=0;n=0
  for i in range(x-r,x+r+1):
    for j in range(y-r,y+r+1):
      if 0<=i<W and 0<=j<H: p=im.getpixel((i,j));tot+=0.2126*p[0]+0.7152*p[1]+0.0722*p[2];n+=1
  return tot/max(n,1)
SWQ="""(v)=>{document.getElementById('qualSeg').querySelector(`button[data-v="${v}"]`).click();return __ashfall.SETTINGS.quality}"""
VW=0
async def mincalls(pg):
  return await pg.evaluate("(async()=>{const A=__ashfall;let m=1e9;for(let i=0;i<12;i++){await new Promise(r=>requestAnimationFrame(r));m=Math.min(m,A.renderer.info.render.calls)}return m})()")
def crop(a,bb,pt,outp):
  ims=[Image.open(x).convert('RGB') for x in (a,bb)];W,H=ims[0].size;sx=W/VW;x,y=int(pt[0]*sx),int(pt[1]*sx);box=(max(0,x-130),max(0,y-170),min(W,x+130),min(H,y+60))
  cs=[i.crop(box).resize(((box[2]-box[0])*2,(box[3]-box[1])*2)) for i in ims];o=Image.new('RGB',(cs[0].width*2+10,cs[0].height),'white');o.paste(cs[0],(0,0));o.paste(cs[1],(cs[0].width+10,0));o.save(outp)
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
      B=await pg.evaluate(FIND);print(name,'spot',B and (round(B['x'],1),round(B['z'],1)))
      if not B: bad.append((name,'no spot'));await ctx.close();continue
      await pg.evaluate(HOLD,B);await gwait(pg,1.5)
      await pg.evaluate("__ashfall.BLOBSH.on=false");await gwait(pg,0.6);off=await pg.evaluate(PROJ,B);off['calls']=await mincalls(pg);await pg.screenshot(path=f'{OUT}/{name}_off.png')
      await pg.evaluate("__ashfall.BLOBSH.on=true");await gwait(pg,0.6);on=await pg.evaluate(PROJ,B);on['calls']=await mincalls(pg);await pg.screenshot(path=f'{OUT}/{name}_on.png')
      lb0,lb1=lum(f'{OUT}/{name}_off.png',off['blob']),lum(f'{OUT}/{name}_on.png',on['blob'])
      lo0,lo1=lum(f'{OUT}/{name}_off.png',off['open']),lum(f'{OUT}/{name}_on.png',on['open'])
      crop(f'{OUT}/{name}_off.png',f'{OUT}/{name}_on.png',on['blob'],f'{OUT}/{name}_cmp.png')
      print(name,'q',on['q'],'n',off['n'],on['n'],'calls',off['calls'],on['calls'],'feet lum %.1f -> %.1f'%(lb0,lb1),'open %.1f -> %.1f'%(lo0,lo1))
      if on['q']!='low' or on['sh']: bad.append((name,'not low',on))
      if off['n']!=0 or on['n']<1: bad.append((name,'blob count',off['n'],on['n']))
      if on['calls']-off['calls']>1: bad.append((name,'draw calls',off['calls'],on['calls']))
      rd=[lum(f'{OUT}/{name}_on.png',b,3)/max(1,lum(f'{OUT}/{name}_off.png',a,3)) for a,b in zip(off['ring'],on['ring'])];print(name,'ring on/off',[round(x,2) for x in rd])
      if sum(1 for x in rd if x<0.88)<3: bad.append((name,'floor around the feet not darker',rd))
      if abs(lo1-lo0)>max(3,lo0*0.04): bad.append((name,'open floor changed',lo0,lo1))
      # killed -> his blob goes
      n1=on['n'];await pg.evaluate("(()=>{const A=__ashfall,e=window.__e;e.die(false,A.LOCALT,A.PLAYER.pos)})()");await gwait(pg,0.6)
      r=await pg.evaluate("(()=>{const A=__ashfall,c=A.camera.position;const exp=A.ENEMIES.filter(e=>!e.dead&&e.root.visible!==false&&Math.hypot(e.pos.x-c.x,e.pos.z-c.z)<A.BLOBSH.maxD-0.3).length;return [!!window.__e.dead,A.BLOBSH.n,exp]})()");print(name,'killed',r)
      if not r[0] or r[1]!=r[2]: bad.append((name,'blob count after death (dead, n, live in range)',r))
      # medium -> none, low -> back (with a new live contractor)
      await pg.evaluate(SWQ,'medium');await gwait(pg,0.6);m=await pg.evaluate("[__ashfall.SETTINGS.quality,__ashfall.Q.shadows,__ashfall.BLOBSH.n,!!(__ashfall.BLOBSH.im&&__ashfall.BLOBSH.im.visible)]");print(name,'medium',m)
      if m[2]!=0 or m[3]: bad.append((name,'blob on medium',m))
      await pg.screenshot(path=f'{OUT}/{name}_medium.png')
      await pg.evaluate(HOLD,B);await pg.evaluate(SWQ,'low');await gwait(pg,0.8);l=await pg.evaluate("[__ashfall.SETTINGS.quality,__ashfall.BLOBSH.n]");print(name,'low again',l)
      if l[0]!='low' or l[1]<1: bad.append((name,'no blob back on low',l))
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('BAD',bad) if bad else print('ah62 PASS')
asyncio.run(main())
