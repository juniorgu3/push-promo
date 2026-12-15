"""Spotify playlist cover options (square). Big genre words first, logo small, readable at 48 px."""
import sys,subprocess; KIT='/home/claude/pp-main/kit/'; sys.path.insert(0,KIT)
from render import uri, ff
from heritage import GRAIN, BLOTCH
from playwright.sync_api import sync_playwright
INK='#16243F';HOT='#C42A1E';CR='#FBF3DF'
faces=''.join(f"@font-face{{font-family:'{n}';src:url({ff(f,w)})}}" for n,f,w in [('Alfa','alfa-slab-one',400),('Barlow','barlow-condensed',700),('Yel','yellowtail',400)])
tex=lambda o=.35:f"<div class=l style=\"background:url(&quot;{BLOTCH}&quot;);background-size:cover;opacity:{o}\"></div><div class=l style=\"background:url(&quot;{GRAIN}&quot;);opacity:.35;mix-blend-mode:multiply\"></div>"
base=f"<meta charset=utf-8><style>{faces}*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1080px;overflow:hidden;position:relative}}.l{{position:absolute;inset:0}}.c{{position:absolute;left:0;width:1080px;text-align:center;white-space:nowrap}}.f{{font-family:Alfa;display:inline-block}}</style>"
L=uri('ink-jatp-bolt.png')
def poster(bg,hot,ink,rib,ribt,filt=''):
    return base+f"<div class=l style='background:{bg}'></div>{tex(.22)}<div class=c style='top:44px;font:400 206px/250px Alfa;color:{hot}'><span data-w=960>HONKY</span></div><div class=c style='top:286px;font:400 206px/290px Alfa;color:{hot}'><span data-w=950 data-m=300>TONK</span></div><svg class=l viewBox='0 0 1080 1080'><path d='M0 604H1080V782H0Z' fill='{rib}'/></svg><div class=c style='top:604px;font:400 110px/178px Alfa;color:{ribt}'><span data-w=980>COUNTRY ROCK</span></div><img src='{L}' style='position:absolute;width:470px;left:305px;top:824px;{filt}'>"
P1=poster('#EBCFA4',HOT,INK,INK,CR)
P2=poster('#C42A1E',CR,INK,INK,CR,'filter:brightness(0) invert(.97) sepia(.2)')
P3=poster('#2F8F95',CR,INK,HOT,CR,'filter:brightness(0) invert(.97) sepia(.2)')
FIT="document.querySelectorAll('[data-w]').forEach(e=>{e.style.display='inline-block';const w=+e.dataset.w;let s=60;e.style.fontSize=s+'px';while(e.offsetWidth<w&&s<(+e.dataset.m||252)){s+=2;e.style.fontSize=s+'px'}})"
import base64
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1080,'height':1080})
    for i,h in enumerate([P1,P2,P3],1):
        pg.set_content(h); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(200); pg.evaluate(FIT); pg.wait_for_timeout(100); pg.screenshot(path=f'cover-{i}.jpg',type='jpeg',quality=94)
subprocess.run("convert cover-1.jpg cover-2.jpg cover-3.jpg -resize 500x +append /tmp/w/cv.jpg",shell=True)
