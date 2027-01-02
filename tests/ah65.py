# ah65: two-column pause dialog on short landscape phones (ashen-v89, PAUSE2). Harbour 667/740/844/932 landscape + desert 844,
#  phone UA, three seeded contracts. Pause -> dialog needs no scroll, all 4 buttons fully on screen, >= 44 px tall, hit-testable
#  (elementFromPoint at centre), buttons do not overlap the contract list/sub line, contract rows inside the dialog.
#  ?p2=0 -> v88 single column (667 scrolls again). 1280x800 desktop -> not a grid. Screenshots /tmp/ah65. No pageerror.
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah65';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SEED={"value":0,"runs":0,"kills":0,"raids":0,"streak":0,"contracts":[
 {"type":"kills","target":2,"desc":"单局消灭 2 名灰隼承包商","reward":13000},
 {"type":"val","target":30000,"desc":"单局带出 ≥ ¥30,000 物资","reward":13500},
 {"type":"loot","target":3,"desc":"单局搜索 3 个物资容器","reward":13500}]}
PROBE="""(()=>{const d=document.querySelector('#pause .dialog'),q=d.getBoundingClientRect();const R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]};
 const btn=[...d.querySelectorAll('.menuBtns .btn')].map(b=>{const r=b.getBoundingClientRect();const h=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);return {id:b.id,r:R(b),hit:!!h&&(h===b||b.contains(h)),on:r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth,inD:r.top>=q.top-.5&&r.bottom<=q.bottom+.5}});
 const info=[document.getElementById('pauseSub'),document.getElementById('pauseCt'),d.querySelector('h2')].filter(e=>!e.hidden).map(R);
 const ov=[];for(const b of btn)for(const a of info)if(Math.min(a[2],b.r[2])-Math.max(a[0],b.r[0])>1&&Math.min(a[3],b.r[3])-Math.max(a[1],b.r[1])>1)ov.push(b.id);
 const items=[...d.querySelectorAll('#pauseCt .ctItem')].map(R);const itemsIn=items.every(r=>r[0]>=q.left-.5&&r[2]<=q.right+.5&&r[3]<=q.bottom+.5);
 return {grid:getComputedStyle(d).display,scroll:d.scrollHeight>d.clientHeight+1,dlg:R(d),vh:innerHeight,btn,ov,n:items.length,itemsIn}})()"""
async def run(b,w,h,mp,q='',mobile=True):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=mobile,has_touch=mobile,**({'user_agent':UA} if mobile else {}))
  await ctx.add_init_script("localStorage.setItem('ashfall.stash',%s);localStorage.setItem('ashfall.map',%s)"%(json.dumps(json.dumps(SEED)),json.dumps(json.dumps(mp))))
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
  await pg.goto(URL+q);await pg.wait_for_timeout(5000)
  await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
  await pg.evaluate("(()=>{const A=__ashfall;setInterval(()=>{A.PLAYER.hp=A.PLAYER.maxHp;},100);A.PLAYER.kills=2})()");await pg.wait_for_timeout(800)
  await pg.evaluate("__ashfall.pause()");await pg.wait_for_timeout(600)
  tag=f'{mp}{w}{"off" if q else ""}{"" if mobile else "dt"}'
  R=await pg.evaluate(PROBE);R['tag']=tag
  await pg.screenshot(path=f'{OUT}/{tag}.png')
  # resume still works
  await pg.evaluate("document.getElementById('btnResume').click()");await pg.wait_for_timeout(400)
  R['resumed']=await pg.evaluate("document.getElementById('pause').hidden")
  R['errs']=errs[:3];await ctx.close();return R
async def main():
  fails=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for w,h,mp,q,mob in [(667,375,'harbor','',True),(740,360,'harbor','',True),(844,390,'harbor','',True),(932,430,'harbor','',True),(844,390,'desert','',True),(667,375,'harbor','?p2=0',True),(1280,800,'harbor','',False)]:
      R=await run(b,w,h,mp,q,mob);print(json.dumps(R,ensure_ascii=False))
      if R['errs']: fails.append((R['tag'],'pageerror'))
      if not R['resumed']: fails.append((R['tag'],'resume'))
      if q:
        if R['grid']=='grid' or not R['scroll']: fails.append((R['tag'],'off'))
        continue
      if not mob:
        if R['grid']=='grid': fails.append((R['tag'],'desktop grid'))
        continue
      ok=[R['grid']=='grid',not R['scroll'],len(R['btn'])==4,all(x['on'] and x['inD'] and x['hit'] and x['r'][3]-x['r'][1]>=44 for x in R['btn']),not R['ov'],R['n']==3 and R['itemsIn']]
      if not all(ok): fails.append((R['tag'],ok))
    await b.close()
  print('FAIL',fails) if fails else print('PASS')
asyncio.run(main())
