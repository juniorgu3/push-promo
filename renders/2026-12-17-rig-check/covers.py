import sys,subprocess
sys.path.insert(0,'/home/claude/push-promo/kit'); import reel_kit as K, look
from PIL import Image
import numpy as np
A='/home/claude/push-promo/kit/assets/'
def grab(src,t,grade):
    v="scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"+((','+look.vf()) if grade else '')
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',src,'-frames:v','1','-vf',v,'g.png'],check=True); return Image.open('g.png').convert('RGB')
def shade(im,y0,y1,amt):
    a=np.asarray(im).astype(np.float32); r=np.clip((np.arange(1920)-y0)/(y1-y0),0,1)[:,None,None]; return Image.fromarray((a*(1-amt*r)).astype('uint8'))
def put(im,els):
    im=im.convert('RGBA')
    for n,e in els: K.check_safe(e,n); im.alpha_composite(e)
    return im.convert('RGB')
def logo(cy,w=330):
    im=Image.open('/home/claude/job/logo.png').convert('RGBA'); im=im.crop(im.getbbox()); im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS); return K._place(im,cy,0)
if __name__=='__main__':
    im=shade(grab('C.mov',80.2,True),900,1150,.6)
    put(im,[('rig',K.hero('RIG CHECK',205,'#FFFFFF',1050)),('logo',logo(1225,320))]).save('out/rig-check-cover.jpg',quality=95)
    im=shade(grab('../push-promo/renders/2026-12-11/band-twinkle-toes-out-now.mp4',22.0,False),600,950,.6)
    put(im,[('m',K.hero('MIKEY',215,'#FFFFFF',800)),('a',K.pill('AND THE',54,945,rot=-3)),('d',K.hero('DULCITONES',185,'#FFFFFF',1085)),('l',logo(1225,320))]).save('out/dulcitones-cover.jpg',quality=95)
