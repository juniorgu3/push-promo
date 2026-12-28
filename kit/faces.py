"""Band face finder: harvest faces from clips, group the same person, and (once named) tag who is on screen.
Only the band gets names (kit/band/gallery.npz). Everyone else stays an unnamed 'fan' and is never stored by name.
Usage:
  python3 kit/faces.py harvest CLIP_DIR --out faces/<name>      # faces + embeddings, 1 per second
  python3 kit/faces.py groups faces/<name> [faces/<other> ...]  # group the same person, sheet to name them
"""
import cv2, numpy as np, subprocess, json, sys, os, glob
M=os.path.join(os.path.dirname(__file__),'models')
def models():
    d=cv2.FaceDetectorYN.create(M+'/yunet.onnx','',(320,320),0.8,0.3,5000)
    r=cv2.FaceRecognizerSF.create(M+'/sface.onnx','')
    return d,r
def frames(path,fps=1.0,w=960):
    p=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:stream_side_data=rotation','-of','json',path],capture_output=True,text=True)
    s=json.loads(p.stdout)['streams'][0]; W,H=s['width'],s['height']
    rot=0
    for sd in s.get('side_data_list',[]): rot=int(sd.get('rotation',0) or 0)
    if abs(rot)==90: W,H=H,W
    h=int(round(H*w/W/2))*2
    pr=subprocess.Popen(['ffmpeg','-v','error','-skip_frame','nokey','-i',path,'-vf',f'fps={fps},scale={w}:{h}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    i=0
    while True:
        b=pr.stdout.read(w*h*3)
        if len(b)<w*h*3: break
        yield i/fps, np.frombuffer(b,np.uint8).reshape(h,w,3); i+=1
def detect(d,img):
    h,w=img.shape[:2]; d.setInputSize((w,h)); _,f=d.detect(img); return [] if f is None else f
def harvest(src,out,fps=1.0):
    os.makedirs(out+'/crops',exist_ok=True); d,r=models(); meta=[]; embs=[]
    clips=sorted(glob.glob(src+'/*.mov')+glob.glob(src+'/*.mp4')+glob.glob(src+'/*.MOV'))
    for c in clips:
        for t,img in frames(c,fps):
            for f in detect(d,img):
                if f[2]<48 or f[3]<48: continue
                al=r.alignCrop(img,f); e=r.feature(al).flatten(); e/=np.linalg.norm(e)
                k=len(meta); cv2.imwrite(f'{out}/crops/{k}.jpg',al)
                meta.append({'clip':os.path.basename(c),'t':round(t,1),'box':[int(x) for x in f[:4]],'score':float(f[14])}); embs.append(e)
        print(os.path.basename(c),len(meta),flush=True)
    np.save(out+'/emb.npy',np.array(embs,np.float32)); json.dump(meta,open(out+'/meta.json','w'))
def groups(dirs,th=0.42):
    E=[];Mt=[]
    for dd in dirs:
        E.append(np.load(dd+'/emb.npy')); Mt+= [dict(m,dir=dd,k=i) for i,m in enumerate(json.load(open(dd+'/meta.json')))]
    E=np.concatenate(E); n=len(E); lab=-np.ones(n,int); cents=[]; cnt=[]
    order=np.argsort([-m['box'][2]*m['box'][3] for m in Mt])  # big clear faces first
    for i in order:
        if cents:
            s=np.array(cents)@E[i]; j=int(np.argmax(s))
            if s[j]>th: lab[i]=j; cnt[j]+=1; c=cents[j]*(cnt[j]-1)+E[i]; cents[j]=c/np.linalg.norm(c); continue
        lab[i]=len(cents); cents.append(E[i].copy()); cnt.append(1)
    out=dirs[0]+'/groups.json'; json.dump({'labels':lab.tolist(),'meta':Mt},open(out,'w'))
    np.save(dirs[0]+'/centroids.npy',np.array(cents,np.float32))
    big=[g for g in np.argsort(cnt)[::-1] if cnt[g]>=5][:24]
    from PIL import Image,ImageDraw
    rows=[]
    for gi,g in enumerate(big):
        idx=[i for i in range(n) if lab[i]==g]; idx=sorted(idx,key=lambda i:-Mt[i]['box'][2]*Mt[i]['box'][3])
        pick=[idx[int(x)] for x in np.linspace(0,len(idx)-1,min(6,len(idx)))]
        row=Image.new('RGB',(130+6*112,118),'white'); dr=ImageDraw.Draw(row)
        dr.text((6,40),f'#{gi+1}',fill='black'); dr.text((6,62),f'{cnt[g]} shots',fill='gray')
        for j,i in enumerate(pick):
            im=Image.open(f"{Mt[i]['dir']}/crops/{Mt[i]['k']}.jpg").convert('RGB').resize((112,112)); row.paste(im,(130+j*112,3))
        rows.append(row)
    sheet=Image.new('RGB',(rows[0].width*2,((len(rows)+1)//2)*118),'white')
    for i,rw in enumerate(rows): sheet.paste(rw,((i%2)*rw.width,(i//2)*118))
    sheet.save(dirs[0]+'/groups.jpg',quality=88); json.dump([int(g) for g in big],open(dirs[0]+'/groups_order.json','w'))
    print(len(cents),'people,',len(big),'shown; sheet',dirs[0]+'/groups.jpg')
if __name__=='__main__':
    a=sys.argv
    if a[1]=='harvest': harvest(a[2],a[a.index('--out')+1])
    elif a[1]=='groups': groups(a[2:])
