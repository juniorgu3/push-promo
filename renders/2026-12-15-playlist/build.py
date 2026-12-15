"""Playlist Reel (Dec 15 2026): jukebox title strips on the approved vintage cream look.
Song: Guitars, Whiskey and Women hook. Real playlist order, songs 1-10. Usage: python3 build.py [still|full]"""
import sys, os, subprocess
KIT='/home/claude/pp-main/kit/'; sys.path.insert(0,KIT)
from render import uri, ff
from heritage import GRAIN, BLOTCH
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); T='/tmp/w/pl'; os.makedirs(T,exist_ok=True)
INK='#16243F'; HOT='#C42A1E'; CREAM='#FBF3DF'
P1=[('GUITARS, WHISKEY, AND WOMEN','JUNIOR AND THE PUSH',1),('SOUNDS LIKE THE RADIO','ZACH TOP',0),("DRINKIN' PROBLEM",'MIDLAND',0),("IT AIN'T MY FAULT",'BROTHERS OSBORNE',0),('PITTSBURGH, PA','JUNIOR AND THE PUSH',1)]
P2=[('YOU IN A HONKY TONK','RANDALL KING',0),('I NEVER LIE','ZACH TOP',0),("CHOOSIN' TEXAS",'ELLA LANGLEY',0),('HEAD OVER BOOTS','JON PARDI',0),('TWINKLE TOES','JUNIOR AND THE PUSH',1)]
KEYS=['A1','A2','A3','A4','A5','B1','B2','B3','B4','B5']
faces=''.join(f"@font-face{{font-family:'{n}';font-weight:{w};src:url({ff(f,w)})}}" for n,f,w in [('Alfa','alfa-slab-one',400),('Barlow','barlow-condensed',700),('Barlow','barlow-condensed',600)])
def strip(p,k,s):
    t,a,us=s; return (f"<div class='st {'us' if us else ''}' id='s{p*5+k}' style='top:{612+k*139}px'><svg viewBox='0 0 820 126'><path d='M18 3H802Q802 18 817 18V50L806 63L817 76V108Q802 108 802 123H18Q18 108 3 108V76L14 63L3 50V18Q18 18 18 3Z' fill='{CREAM}' stroke='{HOT if us else INK}' stroke-width='5'/><path d='M100 63H800' stroke='{HOT if us else INK}' stroke-width='3'/></svg>"
      f"<b class='k'>{KEYS[p*5+k]}</b><b class='t'>{t}</b><b class='a'>{a}</b></div>")
stars="<div class='stars' style='top:%dpx'>"+"<i>★</i>"*15+"</div>"
HTML=f"""<meta charset=utf-8><style>{faces}
*{{box-sizing:border-box;margin:0}}html,body{{width:1080px;height:1920px;overflow:hidden;background:#E4C39A}}
.lay{{position:absolute;inset:0}}.stars{{position:absolute;left:40px;right:40px;display:flex;justify-content:space-between;color:{HOT};font-size:34px}}.stars i{{font-style:normal}}
.st{{position:absolute;left:130px;width:820px;height:126px;opacity:0;will-change:transform}}.st svg{{position:absolute;inset:0;filter:drop-shadow(0 5px 0 rgba(22,36,63,.22))}}
.st b{{position:absolute;white-space:nowrap}}.k{{left:24px;top:33px;width:66px;text-align:center;font:400 40px/60px Alfa;color:{HOT}}}
.t{{left:100px;right:22px;top:6px;height:56px;text-align:center;font:400 37px/58px Alfa;color:{INK}}}.us .t{{color:{HOT}}}.a{{left:100px;right:22px;top:66px;text-align:center;font:700 36px/50px Barlow;letter-spacing:3px;color:{INK}}}
.hd{{position:absolute;left:0;width:1080px;text-align:center;white-space:nowrap}}
#h1{{top:442px;font:400 47px/62px Alfa;color:{HOT}}}#h2{{top:512px;font:700 46px/54px Barlow;letter-spacing:9px;color:{INK}}}
#np{{position:absolute;left:676px;top:556px;background:{HOT};color:{CREAM};font:700 34px/52px Barlow;letter-spacing:3px;border-radius:26px;padding:0 24px;transform:rotate(-4deg);opacity:0}}
.logo{{position:absolute;left:215px;width:650px}}
.rib{{position:absolute;left:110px;width:840px}}.rib svg{{display:block}}.rib b{{position:absolute;left:0;right:0;top:0;text-align:center;font:400 50px/100px Alfa;color:{CREAM}}}
#sp{{position:absolute;left:50%;top:1168px;transform:translateX(-50%);background:#1DB954;color:#0d0e10;border-radius:60px;font:400 43px/104px Alfa;padding:0 52px;white-space:nowrap}}
#end,#cov{{opacity:0}}
</style><div class=lay id=bg style="background:radial-gradient(circle at 50% 44%,#F0D9B5 0,#E4C39A 62%,#CFA678 100%)"><div class=lay style="background:url(&quot;{BLOTCH}&quot;);background-size:cover;opacity:.35"></div><div class=lay style="background:url(&quot;{GRAIN}&quot;);opacity:.38;mix-blend-mode:multiply"></div><div style="position:absolute;inset:26px;border:5px solid {INK}"></div>{stars%62}{stars%1816}</div>
<div class=lay id=rack><div class=hd id=h1>HONKY-TONK COUNTRY ROCK</div><div class=hd id=h2>THE PLAYLIST</div>{''.join(strip(0,k,s) for k,s in enumerate(P1))}{''.join(strip(1,k,s) for k,s in enumerate(P2))}<div id=np>NOW PLAYING</div></div>
<div class=lay id=cov><img class=logo style="top:500px" src="{uri('ink-jatp-bolt.png')}"><div class=rib style="top:836px"><svg width=840 height=122><path d='M0 22H60V122H0L26 72ZM840 22H780V122H840L814 72Z' fill='#0E182B'/><path d='M38 0H802V100H38Z' fill='{INK}'/></svg><b>ALMOST LEGENDARY</b></div><div class=hd style="top:990px;font:400 78px/88px Alfa;color:{HOT}">HONKY-TONK<br>COUNTRY ROCK</div><div class=hd style="top:1190px;font:700 52px/60px Barlow;letter-spacing:9px;color:{INK}">THE PLAYLIST</div></div>
<div class=lay id=end><img class=logo style="top:470px;width:560px;left:260px" src="{uri('ink-jatp-bolt.png')}"><div class=hd style="top:784px;font:400 86px/98px Alfa;color:{HOT}">HONKY-TONK<br>COUNTRY ROCK</div><div class=hd style="top:1014px;font:700 50px/60px Barlow;letter-spacing:5px;color:{INK}">25 SONGS · THE PLAYLIST</div><div id=sp>LISTEN ON SPOTIFY</div></div>
<script>
const $=i=>document.getElementById(i),c=x=>Math.max(0,Math.min(1,x)),pop=(t,t0)=>{{const p=c((t-t0)/.16);return [p,1.10-.10*p]}};
document.querySelectorAll('.st .t').forEach(e=>{{let s=37;while(e.scrollWidth>e.clientWidth&&s>20){{s--;e.style.fontSize=s+'px'}}}});
const B=[.5,.5,1.1,1.52,1.96],C=[5.63,6.05,6.58,7.0,7.42],FL=5.21,EN=9.46;
window.seek=t=>{{const cov=t<.5,end=t>=EN;$('cov').style.opacity=cov?1:0;$('rack').style.opacity=(cov||end)?0:1;$('end').style.opacity=end?1:0;
 const D=[.6,1.1,1.96,2.75,3.52];
 for(let k=0;k<5;k++){{const e=$('s'+k),p=c((t-D[k])/.14),q=c((t-FL)/.22);e.style.opacity=p*(q<1?1:0);const us=(k==0&&t>4.38)?1+.018*Math.max(0,1-((t-4.38)%.42)/.3):1;e.style.transform=`perspective(1400px) rotateX(${{-90*q}}deg) translateY(${{(1-p)*-34}}px) scale(${{us}})`;
  const f=$('s'+(5+k)),r=c((t-C[k]+.0)/.14);f.style.opacity=r;f.style.transform=`translateY(${{(1-r)*-34}}px)`;}}
 const n=pop(t,1.3);$('np').style.opacity=n[0]*(t<FL?1:0);$('np').style.transform=`rotate(-4deg) scale(${{n[1]}})`;
 if(t>7.84){{const u=1+.02*Math.max(0,1-((t-7.84)%.42)/.3);$('s9').style.transform=`scale(${{u}})`}}
 const g=pop(t,EN);$('end').style.transform=`scale(${{1+.05*(1-g[0])}})`;const z=1+.03*Math.max(0,1-((t-EN)%.84)/.4);$('sp').style.transform=`translateX(-50%) scale(${{z}})`;
}};</script>"""
def main(mode):
    with sync_playwright() as p:
        b=p.chromium.launch(); pg=b.new_page(viewport={'width':1080,'height':1920}); pg.set_content(HTML); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(400)
        # flatten the paper once so every frame is cheap
        pg.evaluate("for(const i of ['rack','cov','end'])document.getElementById(i).style.visibility='hidden'")
        pg.screenshot(path=T+'/bg.png'); import base64; d=base64.b64encode(open(T+'/bg.png','rb').read()).decode()
        pg.evaluate("d=>{const e=document.getElementById('bg');e.innerHTML='';e.style.background='url(data:image/png;base64,'+d+')';for(const i of ['rack','cov','end'])document.getElementById(i).style.visibility=''}",d); pg.wait_for_timeout(400)
        if mode=='still':
            for i,t in enumerate([.2,.9,1.5,4.6,5.3,6.6,8.3,9.6,12]): pg.evaluate(f'seek({t})'); pg.screenshot(path=f'{T}/q{i}.png')
            subprocess.run(f'cd {T} && convert q0.png q1.png q2.png q3.png q4.png q5.png q6.png q7.png q8.png -resize 400x +append q.jpg',shell=True); return
        pg.evaluate('seek(0)'); pg.screenshot(path=HERE+'/band-playlist-cover.jpg',type='jpeg',quality=94)
        raw=T+'/raw.mp4'
        ff_=subprocess.Popen(f"ffmpeg -v error -y -f image2pipe -c:v mjpeg -r 30 -i - -i /home/claude/pp-main/songs/guitars-whiskey-and-women-hook.m4a -filter_complex \"[0:v]format=yuv420p[v];[1:a]aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=in:d=0.05,afade=t=out:st=13:d=0.9,adelay=500|500,apad[a]\" -map [v] -map [a] -t 14.5 -r 30 -c:v libx264 -preset veryfast -crf 17 -c:a aac -b:a 192k -ar 48000 -movflags +faststart {raw}",shell=True,stdin=subprocess.PIPE)
        for f in range(435): pg.evaluate(f'seek({f/30})'); ff_.stdin.write(pg.screenshot(type='jpeg',quality=93))
        ff_.stdin.close(); ff_.wait()
    subprocess.run(['python3',KIT+'filmify.py',raw,HERE+'/band-playlist-reel.mp4'],check=True)
main(sys.argv[1])
