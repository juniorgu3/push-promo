# Real Safari: desktop on macOS, and Mobile Safari in the iPhone / iPad simulators
import sys,json,os,time
from selenium import webdriver
from selenium.webdriver.common.by import By
U='http://127.0.0.1:8123'; J='http://127.0.0.1:8124'; L='http://127.0.0.1:8125'; CK=open('checks.js').read(); tag=sys.argv[1]; dev=sys.argv[2] if len(sys.argv)>2 else None
PG=['/links/','JG/links/','LT/links/']
o=webdriver.SafariOptions()
if dev:
    o.set_capability('platformName','iOS'); o.set_capability('safari:useSimulator',True); o.set_capability('safari:deviceUDID',dev)
d=None
for k in range(5):
    try: d=webdriver.Safari(options=o); break
    except Exception as e: print('retry',str(e)[:120],flush=True); os.system('pkill -x safaridriver'); time.sleep(15)
d.set_page_load_timeout(60); os.makedirs('out',exist_ok=True); R=[]
print(tag,d.capabilities.get('browserVersion'),d.capabilities.get('platformName'),d.capabilities.get('safari:platformVersion'),d.capabilities.get('safari:deviceName'),flush=True)
js=d.execute_script
for size in ([None] if dev else [(1440,900),(1024,760),(500,850)]):
    if size: d.set_window_size(*size)
    for pg in PG:
        r={'where':tag,'engine':'safari','page':pg}
        try:
            d.get(J+pg[2:] if pg.startswith('JG') else L+pg[2:] if pg.startswith('LT') else U+pg); time.sleep(1.5); H=js('return document.documentElement.scrollHeight')
            for y in range(0,H,700): js('window.scrollTo(0,arguments[0])',y); time.sleep(.09)
            time.sleep(1); js('window.scrollTo(0,0)'); time.sleep(.5); r.update(js(CK)); w=r['w']
            n=pg.strip('/').replace('/','_') or 'home'; d.save_screenshot(f'out/{tag}-safari-{n}-{w}.png'); js("window.scrollTo(0,document.querySelector('.ptm').getBoundingClientRect().top+pageYOffset-400)"); time.sleep(1.2); d.save_screenshot(f'out/{tag}-safari-{n}-{w}-tix.png'); js("window.scrollTo(0,document.querySelector('.cta.fan').getBoundingClientRect().top+pageYOffset-60)"); time.sleep(2); d.save_screenshot(f'out/{tag}-safari-{n}-{w}-btns.png')
            if pg=='/':
                j={}; nav='.subnav' if w<761 else '.nav'
                for x in('shows','band','music','merch','fans','pushletter'):
                    js("document.querySelector(arguments[0]).click()",('.nav a.pln' if x=='pushletter' else f'{nav} a[href="#{x}"]')); time.sleep(4)
                    j[x]=js("var k=document.querySelector('#'+arguments[0]+' h2,#'+arguments[0]+' h3');return Math.round(k.getBoundingClientRect().top-document.querySelector('#top-bar').getBoundingClientRect().bottom)",x)
                    if x in('band','pushletter'): d.save_screenshot(f'out/{tag}-safari-{x}-{w}.png')
                js("document.querySelector('#plEmail').value='bad';document.querySelector('#plForm button').click()"); time.sleep(.4); j['bad']=js("return document.querySelector('#plMsg').textContent")
                js("document.querySelector('.allshows').click()"); j['dates']=js("return [].filter.call(document.querySelectorAll('#showList .show'),function(e){return e.offsetHeight}).length")
                js("document.querySelector('.flip').click()"); time.sleep(.7); j['flip']=js("return document.querySelector('.flip').classList.contains('on')")
                js("document.querySelector('#bts').click()"); time.sleep(.6); j['video']=js("return !!document.querySelector('.bts iframe')")
                d.refresh(); time.sleep(1.5); j['reloadTop']=js('return window.pageYOffset'); r['j']=j
        except Exception as e: r['EXC']=str(e)[:300]
        R.append(r); print(json.dumps(r),flush=True)
d.quit(); json.dump(R,open(f'out/{tag}-safari.json','w'))
