import os,sys,time,json
from selenium import webdriver
o=webdriver.SafariOptions(); o.set_capability('platformName','iOS'); o.set_capability('safari:useSimulator',True); o.set_capability('safari:deviceUDID',sys.argv[2]); d=None
for k in range(5):
    try: d=webdriver.Safari(options=o); break
    except Exception as e: os.system('pkill -x safaridriver'); time.sleep(15)
os.makedirs('out',exist_ok=True)
for n,u in(('live','https://juniorguthrie.com/links/'),('draft','http://127.0.0.1:8124/links/'),('band','http://127.0.0.1:8123/links/')):
    d.get(u)
    for i,s in enumerate((.3,1.5,4)): time.sleep(s); d.save_screenshot(f'out/jg-{sys.argv[1]}-{n}-load{i}.png')
    H=d.execute_script('return document.documentElement.scrollHeight')
    for y in range(0,H,700): d.execute_script('window.scrollTo(0,arguments[0])',y); time.sleep(.1)
    d.save_screenshot(f'out/jg-{sys.argv[1]}-{n}-bottom.png'); d.execute_script('window.scrollTo(0,0)')
    for i,s in enumerate((.4,1,3)): time.sleep(s); d.save_screenshot(f'out/jg-{sys.argv[1]}-{n}-top{i}.png')
    print(n,d.execute_script("return [scrollY,innerHeight,document.querySelector('.page').getBoundingClientRect().top,getComputedStyle(document.querySelector('.mark')).opacity]"),flush=True)
d.quit()
