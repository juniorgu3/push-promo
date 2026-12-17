"""Press-mention poster in the approved Hatch kit (kit/bold.py): the outlet's real logo is the hero."""
import sys, os, numpy as np, cv2
H_=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H_,'../../kit'))
from PIL import Image, ImageFilter, ImageOps
import bold, heritage
# 1. crisp, transparent outlet logo, made from their own file
src=sys.argv[1] if len(sys.argv)>1 else None
L=os.path.join(heritage.A,'t-press-triblive.png')
if src:
    im=cv2.resize(cv2.imread(src),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC); im=cv2.GaussianBlur(im,(0,0),3).astype(float)
    ink=im.min(2)<128; red=(im[...,2]-im[...,1])>70; grey=~red
    h,w=ink.shape; out=np.zeros((h,w,4),np.uint8); out[...,3]=ink*255
    x=np.arange(w)[None,:]*np.ones((h,1)); cols=np.where(ink.any(0))[0]; split=np.where(np.diff(cols)>40)[0]
    out[...,:3]=(0,0,0); rx=np.where((red&ink).any(0))[0].min()
    out[(x>=rx-12)]=np.where(ink[...,None],np.array([0xC0,0x20,0x26,255]),0)[(x>=rx-12)]
    seg=np.split(cols,np.where(np.diff(cols)>20)[0]+1)
    for s in seg:
        if len(s)<60*1.0 and s[0]<rx: out[:,s[0]:s[-1]+1][ink[:,s[0]:s[-1]+1]]=(0x5f,0x5f,0x5f,255)
    r=Image.fromarray(out,'RGBA'); r=r.crop(r.getbbox()); r.resize((1500,round(1500*r.height/r.width)),Image.LANCZOS).save(L)
# 2. torn print of the single's artwork
def torn(photo,pw,ph,frac,style):
    S=1.5; OW,OH=int(pw*S),int(ph*S); rng=np.random.default_rng(4)
    c=Image.open(os.path.join(H_,'cover.jpg')).convert('RGB'); PW={484:780,534:860}[ph]; pw=PW; OW=int(pw*S); W=748; hh=W*ph/pw; y1=766
    img=c.crop((26,int(y1-hh),26+W,y1)).resize((OW,OH),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2,70,2))
    yy=np.linspace(0,1,OH)[:,None]; xx=np.linspace(0,1,OW)[None,:]
    def rough(n,amp):
        v=np.cumsum(rng.normal(0,1,n)); v=v-np.linspace(v[0],v[-1],n); v=v/(np.abs(v).max()+1e-6); return amp*v+amp*.35*rng.normal(0,1,n)
    Lx=.012+rough(OH,.005)[:,None]; R=1-.012+rough(OH,.005)[:,None]; T=.025+rough(OW,.012)[None,:]; B=1-.025+rough(OW,.012)[None,:]
    a=((xx>Lx)&(xx<R)&(yy>T)&(yy<B)); lip=(xx>Lx-.005)&(xx<R+.005)&(yy>T-.009)&(yy<B+.009)
    o=img.convert('RGBA'); o.putalpha(Image.fromarray((a*255).astype('uint8')))
    paper=Image.new('RGBA',(OW,OH),(246,240,226,0)); paper.putalpha(Image.fromarray((lip*235).astype('uint8')))
    return heritage._b64(Image.alpha_composite(paper,o),'PNG'),None,(pw,ph)
bold.frame_photo=torn
base=dict(act='band',logo='ink-jatp-bolt.png',venue='TribLIVE',venue_logo='t-press-triblive.png',town='X, PA',date='2026-12-17',time='12:00',address='',
 site='juniorandthepush.com/twinkle-toes',headline='TWINKLE TOES',at_label='MADE THE NEWS',rib_text="BY MIKE PALM",photo='band-field.jpg')
specs=[dict(base,format='feed',photo_h=484,venue_h=165,head_size=205,out='band-trib-twinkle-toes-feed.jpg'),
       dict(base,format='story',photo_h=534,venue_h=175,head_size=215,out='band-trib-twinkle-toes-story.jpg')]
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in specs:
        h,W,H=bold.html(s); story=s['format']=='story'
        h=h.replace('X, PENNSYLVANIA','DECEMBER MUSIC RELEASES').replace('</style>','.vlogo{max-width:%dpx!important;margin:8px 0 6px}.photo{margin-top:12px}%s</style>'%(800,'.wrap{top:225px!important;bottom:auto!important;height:1330px}.foot,.foot2{display:none}.rib{padding-top:30px!important}' if story else '.foot{display:none}.wrap{top:56px!important}.rib{height:112px!important;margin-top:8px;padding-top:19px!important}.rib span{font-size:60px}.place{margin-top:0;font-size:44px}.at{margin-bottom:0}.logo{max-height:112px}.foot2{margin-top:2px}'))
        g=b.new_page(viewport={'width':W,'height':H}); g.set_content(h); g.wait_for_timeout(600)
        print(s['out'],g.evaluate("[...document.querySelectorAll('.wrap>*')].map(e=>{const r=e.getBoundingClientRect();return [e.className,Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)].join(' ')})"))
        g.screenshot(path=os.path.join(H_,s['out']),type='jpeg',quality=93)
