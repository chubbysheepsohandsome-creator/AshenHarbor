# clear scope glass (ashen-v53). 667/844/932 landscape, battery-saver 'low' (phone default, renders without the composer) + 'medium':
#  A. lens picture matches the world: with the lens set to 1x (lensFov = camera fov) and every other gun part hidden, the centre of the
#     lens must look like the same spot with the lens hidden too (same brightness, no shift). Before v53 the 'low' lens skipped tone
#     mapping + sRGB and came out ~2.5x too dark.
#  B. the lens window (only the square the lens covers is rendered) is aligned: 'window' vs 'whole screen' picture differ < 3/255, best shift 0.
#  C. scope render costs no more pixels than the old whole-screen pass (fewer on medium+) (0.45 / 0.65 of the screen).
#  D. ACOG on the K7: window found and smaller than the screen. No pageerror.
import asyncio,os,sys,io
from playwright.async_api import async_playwright
from PIL import Image, ImageChops, ImageStat, ImageFilter
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/scope'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.aimAssist=false;A.SETTINGS.gyro='off';A.ENEMIES.forEach((e,i)=>{e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.perceT=1e9;});})()"
def gray(b): return Image.open(io.BytesIO(b)).convert('L')
def cmp(a,b,R,shift=6):
  w,h=a.size; box=(w//2-R,h//2-R,w//2+R,h//2+R)
  A=a.crop(box).filter(ImageFilter.GaussianBlur(3))
  res=[]
  for dx in range(-shift,shift+1,2):
    for dy in range(-shift,shift+1,2):
      B=b.crop((box[0]+dx,box[1]+dy,box[2]+dx,box[3]+dy)).filter(ImageFilter.GaussianBlur(3))
      res.append((ImageStat.Stat(ImageChops.difference(A,B)).mean[0],dx,dy))
  return min(res), ImageStat.Stat(A).mean[0], ImageStat.Stat(b.crop(box).filter(ImageFilter.GaussianBlur(3))).mean[0]
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      if not c: ok=False;print('  FAIL',msg)
    for w,h in SIZES:
     for ql in ['low','medium']:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(4500)
      await pg.evaluate(f"document.querySelector('#qualSeg button[data-v={ql}]').click()")
      await pg.evaluate("(()=>{const A=window.__ashfall,G=A.getGear();G.att=G.att||{};G.att.k7={optic:'acog'};A.saveGear(G);})()")
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      await pg.evaluate(PARK)
      # SR-9 6x
      await pg.evaluate("window.__ashfall.equip(1,true)");await pg.wait_for_timeout(700)
      await pg.evaluate("window.__ashfall.INPUT.tAds=true");await pg.wait_for_timeout(1800)
      await pg.evaluate("window.__ashfall.SCOPE.full=true");await pg.wait_for_timeout(400)
      full=gray(await pg.screenshot())
      await pg.evaluate("window.__ashfall.SCOPE.full=false");await pg.wait_for_timeout(400)
      winb=await pg.screenshot(); win=gray(winb); open(f'{OUT}/{w}_{ql}_sr9.png','wb').write(winb)
      r=await pg.evaluate("""(()=>{const A=window.__ashfall,S=A.SCOPE,v=new A.THREE.Vector2();A.renderer.getDrawingBufferSize(v);
        const q=A.SETTINGS.quality,k=q==='low'?0.45:0.65;return {q,win:S.win,px:S.rtPx,old:Math.round(v.x*k)*Math.round(v.y*k),W:v.x,H:v.y,n:S.n}})()""")
      (d,dx,dy),m1,m2=cmp(full,win,int(h*0.25))
      print(w,h,ql,'B',r,'diff',round(d,2),'shift',dx,dy)
      chk(r['q']==ql,'quality not applied')
      chk(d<3 and dx==0 and dy==0,'window picture differs / shifted')
      chk(r['win'][2]<r['W'] and r['win'][3]<=r['H'],'no lens window found')
      chk(r['px']<=r['old']*1.02,'scope pass costs more than the old one')
      # A: 1x lens vs bare world
      await pg.evaluate("""(()=>{const A=window.__ashfall,W=A.WEAPON.cur;W._fov=W.def.lensFov;W.def.lensFov=A.camera.fov;
        W._hid=[];W.model.g.traverse(o=>{if(o.isMesh&&o.material!==A.SCOPE.mat&&o.visible){o.visible=false;W._hid.push(o);}});})()""")
      await pg.wait_for_timeout(500)
      lens=gray(await pg.screenshot(path=f'{OUT}/{w}_{ql}_1x_lens.png'))
      await pg.evaluate("(()=>{const A=window.__ashfall,W=A.WEAPON.cur;W.model.g.traverse(o=>{if(o.material===A.SCOPE.mat)o.visible=false;});})()")
      await pg.wait_for_timeout(400)
      bare=gray(await pg.screenshot(path=f'{OUT}/{w}_{ql}_1x_bare.png'))
      (d,dx,dy),ml,mb=cmp(lens,bare,int(h*0.18),4)
      print('   A lens',round(ml,1),'bare',round(mb,1),'diff',round(d,2),'shift',dx,dy)
      chk(abs(ml-mb)<mb*0.12+3 and d<10,'lens brightness does not match the world')
      await pg.evaluate("""(()=>{const A=window.__ashfall,W=A.WEAPON.cur;W.def.lensFov=W._fov;W._hid.forEach(o=>o.visible=true);
        W.model.g.traverse(o=>{if(o.material===A.SCOPE.mat)o.visible=true;});A.INPUT.tAds=false;})()""")
      await pg.wait_for_timeout(700)
      # D: ACOG
      await pg.evaluate("window.__ashfall.equip(0,true)");await pg.wait_for_timeout(700)
      await pg.evaluate("window.__ashfall.INPUT.tAds=true");await pg.wait_for_timeout(1800)
      r=await pg.evaluate("(()=>{const A=window.__ashfall,S=A.SCOPE,v=new A.THREE.Vector2();A.renderer.getDrawingBufferSize(v);return {sc:A.WEAPON.cur.def.scope,win:S.win,W:v.x,H:v.y}})()")
      await pg.screenshot(path=f'{OUT}/{w}_{ql}_acog.png')
      print('   D',r)
      chk(r['sc']=='acog' and r['win'][2]<r['W']*0.6,'acog window')
      chk(not errs,'pageerror '+str(errs[:2]))
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
