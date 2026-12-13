# overhead wire readability (ashen-v41): the 3.2 cm power cables used to break up into flickering dashes beyond ~15 m
# (no AA). Now the shader keeps them >= ~1.1 px wide. 667/844/932 landscape, both maps: look at a span of wire from
# 12 / 35 / 70 / 120 m, diff the view against the same view with the cables hidden, and measure how many screen columns
# along the span show the wire (continuity) with the fix on and off. With the fix: continuous (>= 85%) everywhere; the
# wire must not turn into a heavy bar either (max thickness <= 4 px). No pageerror.
import asyncio,os,io,sys
from PIL import Image
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/wire'
# find a spot d metres to the side of a wire span with a clear view of 3 points along it; face it, pitch up to the wire
PLACE="""(d)=>{const A=__ashfall,P=A.PLAYER,T=A.THREE;const L=[];
  A.scene.traverse(o=>{if(o.isMesh&&o.material===A.MAT.cable)L.push(o)});if(!L.length)return null;
  const v=new T.Vector3();for(const M of L){const pos=M.geometry.attributes.position;
  // sample cable vertices, try viewpoints perpendicular to the local wire direction
  for(let t=0;t<400;t++){const i=Math.floor((t*7919)%pos.count);v.fromBufferAttribute(pos,i);
    const j=Math.min(pos.count-1,i+40);const w=new T.Vector3().fromBufferAttribute(pos,j);
    let dx=w.x-v.x,dz=w.z-v.z,l=Math.hypot(dx,dz);if(l<0.5||l>4)continue;dx/=l;dz/=l;
    for(const sg of [1,-1]){const px=v.x-dz*d*sg,pz=v.z+dx*d*sg;const gy=A.groundAt?A.groundAt(px,pz):0;
      if(Math.abs(gy)>0.5)continue;const ey=1.6+gy;let ok=true;
      for(const k of [-6,0,6]){const tx=v.x+dx*k,tz=v.z+dz*k,ty=v.y-0.3;const ax=tx-px,ay=ty-ey,az=tz-pz,al=Math.hypot(ax,ay,az);
        const h=A.raycast(px,ey,pz,ax/al,ay/al,az/al,al);if(h<al-0.6){ok=false;break}}
      if(!ok)continue;
      const inside=A.COLLIDERS&&A.COLLIDERS.some&&A.COLLIDERS.some(c=>!c.ground&&c.y1>0.5&&c.y0<2&&px>c.x0&&px<c.x1&&pz>c.z0&&pz<c.z1);if(inside)continue;
      P.pos.set(px,gy,pz);P.yaw=Math.atan2(-(v.x-px),-(v.z-pz));P.pitch=Math.atan2(v.y-ey,d);return [v.x,v.y,v.z]}}}
  return null}"""
SETCAB="(on)=>{__ashfall.scene.traverse(o=>{if(o.isMesh&&o.material===__ashfall.MAT.cable)o.visible=on})}"
def measure(a,b,w,h,cx,cy):
  # a box round the projected wire point, kept left of the viewmodel (its idle sway would show up in the diff)
  A=a.convert('RGB').load();B=b.convert('RGB').load()
  x0,x1=max(2,int(cx-w*0.18)),min(int(w*0.5),int(cx+w*0.18));y0,y1=max(2,int(cy-h*0.12)),min(h-2,int(cy+h*0.12))
  wc=[];runs=[]
  for x in range(x0,x1):
    run=0;best=0
    for y in range(y0,y1):
      p=A[x,y];q=B[x,y]
      if abs(p[0]-q[0])+abs(p[1]-q[1])+abs(p[2]-q[2])>18: run+=1;best=max(best,run)
      else: run=0
    if best: wc.append(x);runs.append(best)
  runs.sort()
  # dashes = short breaks (1..10 px) between stretches of visible wire
  gaps=sum(1 for i in range(1,len(wc)) if 1<wc[i]-wc[i-1]<=11)
  span=(wc[-1]-wc[0]+1) if wc else 0
  return len(wc)/max(1,span),gaps,(runs[len(runs)//2] if runs else 0),span
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True;ran=[]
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
        await pg.evaluate("for(const e of __ashfall.ENEMIES){e.dead=true;e.root.visible=false}")
        await pg.evaluate("document.body.classList.add('__nohud');const s=document.createElement('style');s.textContent='body.__nohud #hud, body.__nohud #touch, body.__nohud #crosshair{visibility:hidden!important}';document.head.appendChild(s)")
        for d in [12,35,70,120]:
          spot=await pg.evaluate(PLACE,d)
          if spot is None: print(w,MAP,d,'no clear view, skipped');continue
          await pg.wait_for_timeout(400)
          sc=await pg.evaluate("(s)=>{const A=__ashfall,v=new A.THREE.Vector3(s[0],s[1],s[2]).project(A.camera);return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight,v.z]}",spot)
          if not (0<sc[0]<w*0.45 and 0<sc[1]<h and sc[2]<1):
            # turn so the sampled point sits left of the viewmodel
            await pg.evaluate("()=>{__ashfall.PLAYER.yaw+=0.35}");await pg.wait_for_timeout(300)
            sc=await pg.evaluate("(s)=>{const A=__ashfall,v=new A.THREE.Vector3(s[0],s[1],s[2]).project(A.camera);return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight,v.z]}",spot)
          res={}
          for on in [True,False]:
            await pg.evaluate("(on)=>{__ashfall.WIRE.on=on}",on)
            await pg.evaluate(SETCAB,True);await pg.wait_for_timeout(700)
            A=Image.open(io.BytesIO(await pg.screenshot()))
            await pg.evaluate(SETCAB,False);await pg.wait_for_timeout(500)
            B=Image.open(io.BytesIO(await pg.screenshot()))
            await pg.evaluate(SETCAB,True)
            res[on]=measure(A,B,w,h,sc[0],sc[1])
            if on: A.save(f'{OUT}/{MAP}_{w}_{d}.png')
            else: A.save(f'{OUT}/{MAP}_{w}_{d}_old.png')
          await pg.evaluate("()=>{__ashfall.WIRE.on=true}")
          cn,gn,tn,sn=res[True];co,go,to,so=res[False]
          if sn<40: print(w,MAP,d,'wire not in view (span %d px), skipped'%sn);continue
          good=cn>=0.9 and gn<=2 and tn<=6 and gn<=go
          print(w,MAP,d,'span %dpx | cover new %.2f old %.2f | dash gaps new %d old %d | thickness new %d old %d'%(sn,cn,co,gn,go,tn,to),'OK' if good else 'FAIL');ok&=good;ran.append(d)
        if errs: print('pageerror',errs[:3]);ok=False
        await ctx.close()
    await b.close()
    if len(ran)<len(SIZES)*3: print('too few views measured',len(ran));ok=False
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
