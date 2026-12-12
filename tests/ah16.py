# extraction beacon readability (ashen-v40): the beacon column must not wash the screen out when you walk up to it
# (it used to turn most of the view white on 赤砂前哨), must stay see-through at mid range, and must still be seen from afar.
# 667/844/932 landscape, both maps: screenshot with the beacon on and off at 6 / 24 / 60 / 150 m, compare the view; no pageerror.
import asyncio,os,io,sys
from PIL import Image
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/bcn'
PLACE="""(d)=>{const A=__ashfall,P=A.PLAYER,e=A.STATE.extracts[0];let best=null;
  for(let k=0;k<48;k++){const a=k/48*Math.PI*2,x=e.x+Math.sin(a)*d,z=e.z+Math.cos(a)*d;const y=A.groundAt?A.groundAt(x,z):0;
    const dx=e.x-x,dz=e.z-z,l=Math.hypot(dx,dz);const h=A.raycast(x,1.6+y,z,dx/l,0,dz/l,l);if(h>=l-5){best=[x,y,z];break}}
  if(!best)return null;P.pos.set(best[0],best[1],best[2]);P.yaw=Math.atan2(-(e.x-best[0]),-(e.z-best[2]));P.pitch=0.12;return e.id}"""
def stats(a,b,box):
  A=a.crop(box).convert('RGB');B=b.crop(box).convert('RGB');pa=A.load();pb=B.load();W,H=A.size
  diff=0;white=0;n=0;gr=0
  for y in range(0,H,2):
    for x in range(0,W,2):
      p=pa[x,y];q=pb[x,y];n+=1
      diff+=abs(p[0]-q[0])+abs(p[1]-q[1])+abs(p[2]-q[2])
      gr+=(p[1]-(p[0]+p[2])/2)-(q[1]-(q[0]+q[2])/2)
      if min(p)>238 and min(q)<=238: white+=1
  return diff/n/3, white/n, gr/n
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    for w,h in SIZES:
      for MAP in ['desert','harbor']:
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
        await pg.evaluate("document.body.classList.add('__nohud');const s=document.createElement('style');s.textContent='body.__nohud #hud, body.__nohud #touch{visibility:hidden!important}';document.head.appendChild(s)")
        for d in [6,24,60,150]:
          bid=await pg.evaluate(PLACE,d)
          if bid is None: print(w,MAP,d,'no clear line, skipped');continue
          await pg.wait_for_timeout(1200)
          on=Image.open(io.BytesIO(await pg.screenshot()))
          await pg.evaluate("(id)=>{__ashfall.STATE.beacons[id].visible=false}",bid);await pg.wait_for_timeout(500)
          off=Image.open(io.BytesIO(await pg.screenshot()))
          await pg.evaluate("(id)=>{__ashfall.STATE.beacons[id].visible=true}",bid)
          on.save(f'{OUT}/{MAP}_{w}_{d}.png')
          if d<=24:  # wide view: the column must not blot out the scene
            box=(int(w*0.15),int(h*0.05),int(w*0.85),int(h*0.95));df,wh,gr=stats(on,off,box)
            good=df<14 and wh<0.01
          else:      # narrow strip round the crosshair, above the horizon: it must still show
            cw=max(6,int(w*0.012*(60/d)*3));box=(w//2-cw,int(h*0.3),w//2+cw,int(h*0.62));df,wh,gr=stats(on,off,box)
            good=gr>1.5 and wh<0.05
          print(w,MAP,d,'diff %.1f white %.3f green+ %.1f'%(df,wh,gr),'OK' if good else 'FAIL');ok&=good
        if errs: print('pageerror',errs[:3]);ok=False
        await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
