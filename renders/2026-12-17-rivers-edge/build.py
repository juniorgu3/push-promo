"""River's Edge posters: bold.py style, navy Junior logo, bigger photo, room around the venue logo."""
import sys, os, json
K=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../kit'); sys.path.insert(0,K)
import bold
from PIL import Image
A=os.path.join(K,'assets'); p=os.path.join(A,'ink-junior-navy.png')
if not os.path.exists(p):
    i=Image.open(os.path.join(A,'ink-junior.png')).convert('RGBA'); n=Image.new('RGBA',i.size,(0x16,0x24,0x3F,0)); n.putalpha(i.getchannel('A')); n.save(p)
here=os.path.dirname(os.path.abspath(__file__))
b=dict(act='junior',step='10d',logo='ink-junior-navy.png',venue="The River's Edge",venue_logo='t-venue-rivers-edge.png',town='Connellsville, PA',date='2026-12-23',time='18:00',end='21:00',address='235 N First St, Connellsville, PA 15425',photo='junior-acoustic.jpg')
S=[dict(b,headline='WEDNESDAY NIGHT',format='feed',photo_h=412,venue_h=190,head_size=160,logo_w=160,out='junior-rivers-edge-feed.jpg'),
   dict(b,headline='TOMORROW NIGHT',format='story',photo_h=440,venue_h=198,head_size=172,logo_w=165,out='junior-rivers-edge-tomorrow-story.jpg'),
   dict(b,headline='TONIGHT',format='story',photo_h=440,venue_h=198,head_size=190,logo_w=165,out='junior-rivers-edge-tonight-story.jpg')]
json.dump(S,open(os.path.join(here,'specs.json'),'w'),indent=1)
o=bold.html
def html(s):
    h,W,H=o(s)
    css=".at{font-size:38px;margin:10px 0 16px!important}.place{font-size:38px!important;margin-top:20px!important;letter-spacing:7px}.photo{margin-top:12px!important}.rib{margin-top:18px!important}.rib>span{position:relative;top:7px}"
    if s['format']=='feed': css+=".logo{margin-top:0!important;max-height:118px!important}.head{margin-top:4px!important}"
    return h.replace('</style>',css+'</style>',1),W,H
bold.html=html
sys.argv=['bold.py',os.path.join(here,'specs.json'),here]; bold.main()
