from PIL import Image, ImageDraw, ImageFont, ImageFilter
import json, math, subprocess
K="/mnt/user-data/uploads/Pictures/Twinkle Toes Promo/Reels/99 Claude Working Files/anim-kit/"; F="/home/claude/fonts/"
W,H=1080,1920
CREAM=(255,243,220,255); RED=(178,28,42,255); GOLD=(242,193,78,255); SILVER=(214,218,224,255)
logo=Image.open(K+'logo-bolt-1400.png').convert('RGBA'); logo=logo.crop(logo.getbbox())
cover=Image.open(K+'twinkle-toes-cover-800.jpg').convert('RGBA')
def rs(im,w): return im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
def tracked(d,cx,y,txt,font,fill,track):
    ws=[font.getlength(c) for c in txt]; tot=sum(ws)+track*(len(txt)-1); x=cx-tot/2
    for c,w in zip(txt,ws): d.text((x,y),c,font=font,fill=fill); x+=w+track
    return tot
def star(d,cx,cy,r,fill):
    d.polygon([(cx+(r if i%2==0 else r*.28)*math.cos(math.pi/4*i-math.pi/2),cy+(r if i%2==0 else r*.28)*math.sin(math.pi/4*i-math.pi/2)) for i in range(8)],fill=fill)
def title(txt,size):
    f=ImageFont.truetype(F+'AlfaSlabOne.ttf',size); L=Image.new('RGBA',(int(f.getlength(txt))+80,size*2),(0,0,0,0)); d=ImageDraw.Draw(L)
    d.text((46,size*.25+6),txt,font=f,fill=(120,14,26,255),stroke_width=6,stroke_fill=(120,14,26,255))
    d.text((40,size*.25),txt,font=f,fill=CREAM,stroke_width=6,stroke_fill=RED); return L.crop(L.getbbox())
def shadow(L,b=10,a=170):
    al=L.split()[3].filter(ImageFilter.GaussianBlur(b)); s=Image.new('RGBA',L.size,(0,0,0,0)); s.putalpha(al.point(lambda v:v*a//255)); return s
CX=520  # center of the safe band x 90-950
bg=Image.open('/tmp/s01_full.png').convert('RGB')
bgv=bg.resize((round(bg.width*H/bg.height),H),Image.LANCZOS); l=(bgv.width-W)//2; bgv=bgv.crop((l,0,l+W,H)).filter(ImageFilter.GaussianBlur(3)).convert('RGBA')
bgv.alpha_composite(Image.new('RGBA',(W,H),(6,12,32,110)))
# ---- cover card (full frame, opaque) ----
C=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(C)
lg=rs(logo,700); C.alpha_composite(lg,(CX-lg.width//2,445))
T=title('TWINKLE',150); T2=title('TOES',150)
y=445+lg.height+50; C.alpha_composite(T,(CX-T.width//2,y)); y+=T.height+18; C.alpha_composite(T2,(CX-T2.width//2,y)); y+=T2.height+50
fb=ImageFont.truetype(F+'BigShoulders-800.ttf',50); fi=ImageFont.truetype(F+'Inter-600.ttf',32)
tw=tracked(d,CX,y,'OFFICIAL LYRIC VIDEO',fb,SILVER,9)
for s in (-1,1): star(d,CX+s*(tw/2+40),y+30,16,GOLD)
tracked(d,CX,y+96,'ALMOST LEGENDARY',fi,GOLD,11)
card=bgv.copy(); card.alpha_composite(shadow(C)); card.alpha_composite(C); card.convert('RGB').save('reel-cover.jpg',quality=94); card.save('reel-cover.png')
print('cover bottom y',y+96+40)
# ---- persistent frame overlay: logo strip above the video ----
O=Image.new('RGBA',(W,H),(0,0,0,0)); lg2=rs(logo,330); O.alpha_composite(shadow(Image.new('RGBA',(1,1)),1,0).resize((1,1)),(0,0))
L2=Image.new('RGBA',(W,H),(0,0,0,0)); L2.alpha_composite(lg2,(CX-lg2.width//2,438)); O.alpha_composite(shadow(L2,8,160)); O.alpha_composite(L2)
O.save('reel-frame.png'); print('logo2 h',lg2.height)
# ---- rounded mask for the 900x506 video ----
M=Image.new('L',(900,506),0); ImageDraw.Draw(M).rounded_rectangle((0,0,899,505),radius=30,fill=255); M.save('mask.png')
# ---- end card ----
E=Image.new('RGBA',(W,H),(6,12,32,175)); C=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(C)
cv=rs(cover,430); C.alpha_composite(Image.new('RGBA',(cv.width+14,cv.height+14),CREAM),(CX-cv.width//2-7,443)); C.alpha_composite(cv,(CX-cv.width//2,450))
y=450+cv.height+46
fo=ImageFont.truetype(F+'BigShoulders-900.ttf',66); fs=ImageFont.truetype(F+'BigShoulders-800.ttf',48)
tracked(d,CX,y,'STREAMING EVERYWHERE',fo,GOLD,4); y+=92
tracked(d,CX,y,'FULL VIDEO ON YOUTUBE',fs,CREAM,6); y+=70
tracked(d,CX,y,'JUNIORANDTHEPUSH.COM/TT',fs,SILVER,5); y+=70
tracked(d,CX,y,'@JUNIORANDTHEPUSH',fs,SILVER,6); y+=84
tracked(d,CX,y,'ALMOST LEGENDARY',fi,GOLD,11); print('end bottom', y+40)
E.alpha_composite(shadow(C)); E.alpha_composite(C); E.save('reel-end.png')
