"""Venue lockup (their real TC mark in one ink + name) and the three Dec 26 specs. Run from kit/."""
from fontTools.ttLib import TTFont
import json
from PIL import Image,ImageDraw,ImageFont
B='/home/claude/site-backups/brand/'
f=TTFont(B+'fonts/alfa-slab-one-400.woff2');f.flavor=None;f.save('/tmp/slab.ttf')
ink=(22,36,63)
L=Image.open(B+'venue-logos/tequila-cowboy.png').convert('RGBA');L=L.crop(L.getbbox())
s=Image.new('RGBA',L.size,ink+(0,));s.putalpha(L.split()[3]);s=s.resize((520,520),Image.LANCZOS)
F=ImageFont.truetype('/tmp/slab.ttf',236);d=ImageDraw.Draw(Image.new('L',(10,10)))
b1=d.textbbox((0,0),'TEQUILA',font=F);b2=d.textbbox((0,0),'COWBOY',font=F);w=max(b1[2]-b1[0],b2[2]-b2[0])
im=Image.new('RGBA',(580+w,520),ink+(0,));im.paste(s,(0,0),s);D=ImageDraw.Draw(im)
h=b1[3]-b1[1];h2=b2[3]-b2[1];gap=44;y=(520-h-h2-gap)//2
D.text((580-b1[0]+(w-(b1[2]-b1[0]))//2,y-b1[1]),'TEQUILA',font=F,fill=ink)
D.text((580-b2[0]+(w-(b2[2]-b2[0]))//2,y+h+gap-b2[1]),'COWBOY',font=F,fill=ink)
im.save('assets/t-venue-tequila-cowboy.png');print(L.size,im.size)
base=dict(act='band',step='10d',logo='ink-jatp-bolt.png',venue='Tequila Cowboy',venue_logo='t-venue-tequila-cowboy.png',town='Pittsburgh, PA',date='2026-12-26',time='19:00',end='22:00',address='380 N Shore Dr, Pittsburgh, PA 15212',site='juniorandthepush.com/tc')
S=[dict(base,headline='SATURDAY NIGHT',format='feed',photo='band-field.jpg',venue_h=225,photo_h=395,out='band-tequila-cowboy-feed.jpg'),
 dict(base,headline='TOMORROW NIGHT',format='story',photo='jatp-hero-outdoor.jpg',venue_h=250,photo_h=430,head_size=176,out='band-tequila-cowboy-tomorrow-story.jpg'),
 dict(base,headline='TONIGHT',format='story',photo='band-field.jpg',venue_h=250,photo_h=430,head_size=210,out='band-tequila-cowboy-tonight-story.jpg')]
json.dump(S,open('../renders/2026-12-17-tequila-cowboy/specs.json','w'),indent=1)
