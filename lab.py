import sys,json,os,time
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8123'; J='http://127.0.0.1:8124'; CK=open('checks.js').read()
PG=['/','/links/','/tip/','/next/','/gen/','/tc/','/stageae/','/winners/','/playlist/','/twinkle-toes/','/not-a-page-123','JG/links/']
S=[(360,740),(375,667),(375,812),(390,844),(430,932),(768,1024),(820,1180),(1024,640),(1280,680),(1366,650),(1440,780),(1536,740),(1920,960)]
tag=sys.argv[1]; engines=sys.argv[2].split(','); full='full' in sys.argv; android='android' in sys.argv
os.makedirs('out',exist_ok=True); R=[]
def block(c):
    c.route('**/*supabase.co/**',lambda r:r.abort())
    c.route('**/assets.mailerlite.com/**',lambda r:r.fulfill(status=200,content_type='application/json',body='{"success":true}',headers={'access-control-allow-origin':'*'}))
def ev(t): return t.evaluate('()=>{'+CK+'}')
def scroll(t):
    H=t.evaluate('document.documentElement.scrollHeight')
    for y in range(0,H,700): t.evaluate('y=>window.scrollTo(0,y)',y); t.wait_for_timeout(90)
    t.wait_for_timeout(900); t.evaluate('window.scrollTo(0,0)'); t.wait_for_timeout(400)
def journey(t,w):
    j={}; nav='.subnav' if w<761 else '.nav'
    for x in ('shows','band','music','merch','fans'):
        t.click(f'{nav} a[href="#{x}"]'); t.wait_for_timeout(900)
        F="x=>{const k=document.querySelector('#'+x+' h2,#'+x+' h3');return Math.round(k.getBoundingClientRect().top-document.querySelector('#top-bar').getBoundingClientRect().bottom)}"
        if android: j[x+'_1s']=t.evaluate(F,x); t.wait_for_timeout(4000)
        j[x]=t.evaluate(F,x)
    t.click('.nav a.pln'); t.wait_for_timeout(5000 if android else 900); j['pushletter']=t.evaluate("Math.round(document.querySelector('#pushletter h2').getBoundingClientRect().top-document.querySelector('#top-bar').getBoundingClientRect().bottom)")
    t.fill('#plEmail','bad'); t.click('#plForm button'); j['bad']=t.inner_text('#plMsg'); t.fill('#plEmail','test@example.com'); t.click('#plForm button'); t.wait_for_timeout(700); j['ok']=t.inner_text('#plMsg')
    t.click('.allshows'); j['dates']=t.evaluate("[...document.querySelectorAll('#showList .show')].filter(e=>e.offsetHeight).length")
    t.click('.flip >> nth=0'); t.wait_for_timeout(600); j['flip']=t.evaluate("document.querySelector('.flip').classList.contains('on')")
    t.click('#bts'); t.wait_for_timeout(500); j['video']=t.evaluate("!!document.querySelector('.bts iframe')")
    t.reload(wait_until='domcontentloaded'); t.wait_for_timeout(1200); j['reloadTop']=t.evaluate('window.pageYOffset'); return j
def run(name,t,w,h,pg,shot,jr):
    er=[]; t.on('pageerror',lambda e:er.append(str(e)[:160])); r={'where':tag,'engine':name,'size':f'{w}x{h}','page':pg}
    try:
        t.goto((J+pg[2:] if pg.startswith('JG') else U+pg),wait_until='domcontentloaded',timeout=45000); t.wait_for_timeout(1500); scroll(t); r.update(ev(t))
        if jr: t.wait_for_timeout(300)
        if shot: t.screenshot(path=f"out/{tag}-{name}-{pg.strip('/').replace('/','_') or 'home'}-{w}.png")
        if jr: r['j']=journey(t,w)
    except Exception as e: r['EXC']=str(e)[:300]
    r['js']=er; R.append(r); print(json.dumps(r),flush=True)
with sync_playwright() as p:
    if android:
        b=p.chromium.connect_over_cdp('http://127.0.0.1:9222'); c=b.contexts[0]; block(c); t=c.pages[0]; t.goto(U+'/tip/'); w,h=t.evaluate('[innerWidth,innerHeight]')
        for pg in PG: run('chrome',t,w,h,pg,True,pg=='/')
    else:
        for e in engines:
            kind,ch=(e,None) if e in('chromium','firefox','webkit') else ('chromium',e)
            b=getattr(p,kind).launch(channel=ch) if ch else getattr(p,kind).launch(); print(tag,e,b.version,flush=True)
            sizes=S if full else [(390,844),(820,1180),(1440,780)]
            for w,h in sizes:
                m={'viewport':{'width':w,'height':h}}
                if kind!='firefox' and w<900: m.update(is_mobile=True,has_touch=True,device_scale_factor=2)
                for pg in (PG if (w,h) in ((390,844),(1440,780)) or not full else ['/','/links/','JG/links/']):
                    c=b.new_context(**m); block(c); t=c.new_page(); run(e,t,w,h,pg,pg in('/','/links/','/tip/','JG/links/') and w in(390,820,1440),pg=='/'); c.close()
            for w,h in [(360,740),(390,844)]:
                for pg in PG:
                    c=b.new_context(viewport={'width':w,'height':h}); block(c); c.route('**/*.woff2*',lambda r:r.abort()); c.route('**/fonts.g*/**',lambda r:r.abort()); t=c.new_page(); run(e+'-slowfont',t,w,h,pg,pg=='/links/' and w==390,False); c.close()
            b.close()
json.dump(R,open(f'out/{tag}-{"_".join(engines)}.json','w'))
