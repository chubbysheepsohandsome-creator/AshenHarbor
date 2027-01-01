# ah64: in-raid contract tracker (ashen-v88, CTRK). Harbour 667/844/932 + desert 844 landscape, phone UA.
#  Seeds three contracts (kills 2, val ¥30,000, loot 3), deploys, then: HUD bag line shows "/ ¥30,000"; a kill -> toast
#  "合同进度 · 消灭承包商 1 / 2"; second kill -> "✓ 合同达成"; bag over ¥30k -> ✓ + green goal; drop it -> "合同未达标";
#  pause -> #pauseCt lists 3 contracts with live progress inside the viewport; toasts never overlap a touch button;
#  ?ctk=0 -> no goal text and no contract toasts. Screenshots /tmp/ah64. No pageerror.
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah64';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SEED={"value":0,"runs":0,"kills":0,"raids":0,"streak":0,"contracts":[
 {"type":"kills","target":2,"desc":"单局消灭 2 名灰隼承包商","reward":13000},
 {"type":"val","target":30000,"desc":"单局带出 ≥ ¥30,000 物资","reward":13500},
 {"type":"loot","target":3,"desc":"单局搜索 3 个物资容器","reward":13500}]}
async def gwait(pg,sec):
  t0=await pg.evaluate("__ashfall.TIME")
  for i in range(int(sec*40)+40):
    await pg.wait_for_timeout(100)
    if await pg.evaluate("__ashfall.TIME")-t0>=sec: return
TOASTS="(()=>{const a=window.__tl||[];window.__tl=[];return a})()"
OVL="""(()=>{for(const x of ['合同进度 · 消灭承包商 1 / 2','✓ 合同达成 · 带出物资 · 撤离后 +¥13,500','合同未达标 · 背包 ¥0 / ¥30,000'])__ashfall.toast(x);document.querySelectorAll('#toasts div').forEach(d=>d.style.animation='none');const t=[...document.querySelectorAll('#toasts div')].map(d=>d.getBoundingClientRect());const b=[...document.querySelectorAll('#touch .tbtn')].filter(e=>!e.hidden&&getComputedStyle(e).display!='none'&&e.getBoundingClientRect().width>4).map(e=>[e.id,e.getBoundingClientRect()]);
 const o=[];for(const r of t)for(const [id,q] of b){if(Math.min(r.right,q.right)-Math.max(r.left,q.left)>1&&Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top)>1)o.push(id)}return o})()"""
async def run(b,w,h,mp,off=False):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
  await ctx.add_init_script("localStorage.setItem('ashfall.stash',%s);localStorage.setItem('ashfall.map',%s)"%(json.dumps(json.dumps(SEED)),json.dumps(json.dumps(mp))))
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
  await pg.goto(URL+('?ctk=0' if off else ''));await pg.wait_for_timeout(5000)
  await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
  await pg.evaluate("(()=>{window.__tl=[];new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)if(n.textContent)window.__tl.push(n.textContent)}).observe(document.getElementById('toasts'),{childList:true})})()")
  # keep the player safe from enemies for the test
  await pg.evaluate("(()=>{const A=__ashfall;setInterval(()=>{A.PLAYER.hp=A.PLAYER.maxHp;},100)})()")
  tag=f'{mp}{w}{"off" if off else ""}';R={'tag':tag,'map':await pg.evaluate("document.getElementById('hudZone').textContent")}
  R['n']=await pg.evaluate("__ashfall.CTRK.list.length");R['goal']=await pg.evaluate("document.getElementById('bagGoal').textContent")
  await pg.evaluate("__ashfall.PLAYER.kills=1");await gwait(pg,0.6);R['t1']=await pg.evaluate(TOASTS)
  await pg.screenshot(path=f'{OUT}/{tag}_prog.png');R['ov1']=[]
  await pg.evaluate("__ashfall.PLAYER.kills=2");await gwait(pg,0.6);R['t2']=await pg.evaluate(TOASTS)
  await pg.evaluate("__ashfall.BAG.items.push('gpu','gpu')");await gwait(pg,0.6);R['t3']=await pg.evaluate(TOASTS)
  R['goal2']=await pg.evaluate("[document.getElementById('bagGoal').textContent,document.getElementById('bagGoal').className]")
  await pg.screenshot(path=f'{OUT}/{tag}_done.png');R['ov2']=[]
  await pg.evaluate("__ashfall.BAG.items.length=0");await gwait(pg,0.6);R['t4']=await pg.evaluate(TOASTS);R['goal3']=await pg.evaluate("document.getElementById('bagGoal').textContent")
  await pg.evaluate("document.getElementById('toasts').innerHTML=''");R['ov1']=await pg.evaluate(OVL);await pg.screenshot(path=f'{OUT}/{tag}_toasts.png');R['t5']=await pg.evaluate(TOASTS)
  await pg.evaluate("__ashfall.pause()");await pg.wait_for_timeout(500)
  R['pause']=await pg.evaluate("(()=>{const b=document.getElementById('pauseCt');const d=b.closest('.dialog');const r=b.getBoundingClientRect(),q=d.getBoundingClientRect();return {hid:b.hidden,items:[...b.querySelectorAll('.ctItem')].map(x=>x.textContent),ok:b.querySelectorAll('.ctItem.ok').length,inX:r.left>=q.left&&r.right<=q.right+0.5,dlg:[q.top,q.bottom,innerHeight,d.scrollHeight>d.clientHeight]}})()")
  await pg.screenshot(path=f'{OUT}/{tag}_pause.png')
  R['errs']=errs[:3];await ctx.close();return R
async def main():
  fails=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for w,h,mp,off in [(667,375,'harbor',False),(844,390,'harbor',False),(932,430,'harbor',False),(844,390,'desert',False),(844,390,'harbor',True)]:
      R=await run(b,w,h,mp,off);print(json.dumps(R,ensure_ascii=False))
      j=lambda k:' | '.join(R[k])
      if R['errs']: fails.append((R['tag'],'pageerror'))
      if off:
        if R['goal'] or '合同' in j('t1')+j('t2')+j('t3')+j('t4') or not R['pause']['hid']: fails.append((R['tag'],'off'))
        continue
      ok=[R['n']==3, R['goal']=='/ ¥30,000', '合同进度 · 消灭承包商 1 / 2' in j('t1'), '✓ 合同达成 · 消灭承包商' in j('t2'),
          '✓ 合同达成 · 带出物资' in j('t3'), R['goal2'][0]=='✓ 合同' and 'ok' in R['goal2'][1], '合同未达标' in j('t4'), R['goal3']=='/ ¥30,000',
          not R['pause']['hid'] and len(R['pause']['items'])==3 and R['pause']['ok']==1 and R['pause']['inX'], not R['ov1'] and not R['ov2']]
      if not all(ok): fails.append((R['tag'],ok))
    await b.close()
  print('FAIL',fails) if fails else print('PASS')
asyncio.run(main())
