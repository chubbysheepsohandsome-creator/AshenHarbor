import asyncio,sys
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for name,w,h in [('l',844,390),('p',390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=3,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(''+__import__('os').environ.get('AH','http://localhost:8765/index.html')+'');await pg.wait_for_timeout(6000)
      await pg.screenshot(path=f'/tmp/ah_{name}_menu.png')
      try:
        await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(9000)
      except Exception as e: print('deploy err',e)
      await pg.screenshot(path=f'/tmp/ah2_{name}_game.png')
      print(name,errs[:4]);await ctx.close()
    await b.close()
asyncio.run(main())
