"""Who's in it: band face + voice recognition for the digger.
Only band members get names. Anyone else is 'fan' (never named, never stored by name).
  python3 kit/whois.py seed                      # starting faces from Meet the Push cards
  python3 kit/whois.py grow faces/<a> [...]      # match everything harvested against the band, sheet to confirm
  python3 kit/whois.py name N=Name [...]         # after he names groups on the sheet, add them to the band
  python3 kit/whois.py voices CLIP_DIR           # learn each member's voice from lines said while their face is on screen
  python3 kit/whois.py tag CLIP                  # per-second faces + per-line speaker (cached)
The band gallery (kit/band/gallery.npz) is not in this public repo: copy it from private juniorgu3/site-backups private/push-band/gallery.npz
"""
import os, sys, json, glob, hashlib, numpy as np, subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); BAND=os.path.join(HERE,'band'); GAL=os.path.join(BAND,'gallery.npz')
CACHE=os.path.expanduser('~/.cache/push-whois'); TH_FACE=0.52; TH_VOICE=0.78
sys.path.insert(0,HERE)
def load():
    if not os.path.exists(GAL): return {'names':[],'faces':np.zeros((0,128),np.float32),'fname':np.array([]),'voices':np.zeros((0,256),np.float32),'vname':np.array([])}
    z=np.load(GAL,allow_pickle=True); return {k:z[k] for k in z.files}
def save(g): os.makedirs(BAND,exist_ok=True); np.savez(GAL,**g)
def who_face(g,e):
    if not len(g['faces']): return 'fan',0.
    s=g['faces']@e; best={}
    for n,v in zip(g['fname'],s): best[n]=max(best.get(n,-1),v)
    n=max(best,key=best.get); return (n if best[n]>TH_FACE else 'fan'), float(best[n])
def who_voice(g,e):
    if not len(g['voices']): return 'other',0.
    s=g['voices']@e; best={}
    for n,v in zip(g['vname'],s): best[n]=max(best.get(n,-1),v)
    n=max(best,key=best.get); return (n if best[n]>TH_VOICE else 'other'), float(best[n])
def seed():
    import cv2, faces as F
    d,r=F.models(); v=os.path.join(HERE,'..','footage','band-ref','meet-the-push.mp4')
    win={'Junior':(2.5,4.3),'Dave':(5.25,7.0),'Jeff':(7.75,9.5),'Ryan':(10.5,11.8)}; g=load(); fs=list(g['faces']); fn=list(g['fname'])
    for name,(a,b) in win.items():
        for t in np.arange(a,b,0.25):
            png=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',v,'-frames:v','1','-f','image2pipe','-vcodec','png','-'],capture_output=True).stdout
            im=cv2.imdecode(np.frombuffer(png,np.uint8),1)
            f=sorted(F.detect(d,im),key=lambda f:-f[2]*f[3])
            if not len(f) or f[0][2]<28: continue
            e=r.feature(r.alignCrop(im,f[0])).flatten(); fs.append(e/np.linalg.norm(e)); fn.append(name)
    g['faces']=np.array(fs,np.float32); g['fname']=np.array(fn); g['names']=np.array(sorted(set(fn)|set(g['names']))); save(g)
    print({n:fn.count(n) for n in set(fn)})
def grow(dirs):
    """Every harvested face: best band match. Groups the unmatched so new members (fill-in drummers) can be named. Sheet for Junior."""
    from PIL import Image,ImageDraw
    g=load(); E=[];M=[]
    for d in dirs:
        E.append(np.load(d+'/emb.npy')); M+=[dict(m,dir=d,k=i) for i,m in enumerate(json.load(open(d+'/meta.json')))]
    E=np.concatenate(E); res=[who_face(g,e) for e in E]
    # self-train: faces matched with high confidence join the gallery (cap 40 per person, spread out)
    add={}
    for i,(n,s) in enumerate(res):
        if n!='fan' and s>0.55: add.setdefault(n,[]).append(i)
    add={}  # no self-training: only faces Junior confirms join the band
    # cluster the rest (unknown people with 6+ shots), biggest first
    rest=[i for i,(n,s) in enumerate(res) if n=='fan']; cents=[];mem=[]
    for i in sorted(rest,key=lambda i:-M[i]['box'][2]*M[i]['box'][3]):
        if cents:
            s=np.array(cents)@E[i]; j=int(np.argmax(s))
            if s[j]>0.42: mem[j].append(i); c=cents[j]*(len(mem[j])-1)+E[i]; cents[j]=c/np.linalg.norm(c); continue
        cents.append(E[i].copy()); mem.append([i])
    unk=sorted([m for m in mem if len(m)>=6],key=len,reverse=True)[:12]
    rows=[]
    def row(label,ix,sub):
        ix=sorted(ix,key=lambda i:-M[i]['box'][2]*M[i]['box'][3]); pick=[ix[int(x)] for x in np.linspace(0,len(ix)-1,min(6,len(ix)))]
        rw=Image.new('RGB',(170+6*112,118),'white'); dr=ImageDraw.Draw(rw); dr.text((6,36),label,fill='black'); dr.text((6,58),sub,fill='gray')
        for j,i in enumerate(pick): rw.paste(Image.open(f"{M[i]['dir']}/crops/{M[i]['k']}.jpg").convert('RGB').resize((112,112)),(170+j*112,3))
        rows.append(rw)
    for n in g['names']:
        ix=[i for i,(m,s) in enumerate(res) if m==n]
        if ix: row(f'{n}?',ix,f'{len(ix)} shots')
    groups={}
    for n in g['names']:
        ix=[i for i,(m,s) in enumerate(res) if m==n]
        if ix: groups[str(n)]=[int(i) for i in ix]
    for k,m in enumerate(unk): row(f'? #{k+1}',m,f'{len(m)} shots'); groups[str(k+1)]=[int(i) for i in m]
    sheet=Image.new('RGB',(rows[0].width,118*len(rows)),'white')
    for i,rw in enumerate(rows): sheet.paste(rw,(0,i*118))
    out=os.path.join(BAND,'confirm.jpg'); sheet.save(out,quality=88)
    json.dump({'dirs':dirs,'groups':groups},open(os.path.join(BAND,'unknown_groups.json'),'w'))
    print({n:sum(1 for m,s in res if m==n) for n in list(g['names'])+['fan']}); print('sheet',out)
def name(pairs):
    """name 1=Boo 3=fan  (fan = drop). Adds those groups' faces to the band under that name."""
    g=load(); u=json.load(open(os.path.join(BAND,'unknown_groups.json'))); E=np.concatenate([np.load(d+'/emb.npy') for d in u['dirs']])
    fs=list(g['faces']); fn=list(g['fname'])
    for p in pairs:
        k,n=p.split('='); 
        if n.lower()=='fan': continue
        ix=u['groups'][k]; [ (fs.append(E[i]), fn.append(n)) for i in ix[::max(1,len(ix)//40)][:40]]
    g['faces']=np.array(fs,np.float32); g['fname']=np.array(fn); g['names']=np.array(sorted(set(fn))); save(g); print(sorted(set(fn)))
def _enc():
    from resemblyzer import VoiceEncoder; return VoiceEncoder('cpu',verbose=False)
def utterances(said,gap=.6,minlen=1.2):
    U=[];cur=[]
    for w in said:
        if cur and w[0]-cur[-1][1]>gap: U.append(cur); cur=[]
        cur.append(w)
    if cur: U.append(cur)
    return [(u[0][0],u[-1][1],' '.join(w[2] for w in u)) for u in U if u[-1][1]-u[0][0]>=minlen]
def _dig_said(f):
    import dig
    r=dig.study(f,False); return r['said'] if r else []
def tag(f,enc=None,force=False):
    st=os.stat(f); c=os.path.join(CACHE,hashlib.md5(f'{os.path.basename(f)}|{st.st_size}|{os.path.getmtime(GAL) if os.path.exists(GAL) else 0}'.encode()).hexdigest()+'.json')
    if os.path.exists(c) and not force: return json.load(open(c))
    import faces as F, cv2
    from resemblyzer import preprocess_wav
    g=load(); d,r=F.models(); secs=[]
    for t,img in F.frames(f,1.0):
        H,W=img.shape[:2]; on=[]
        for fc in F.detect(d,img):
            if fc[2]<36: continue
            e=r.feature(r.alignCrop(img,fc)).flatten(); e/=np.linalg.norm(e); n,s=who_face(g,e)
            on.append({'who':n,'size':round(float(fc[2]*fc[3])/(W*H),4),'x':round(float(fc[0]+fc[2]/2)/W,3)})
        secs.append({'t':t,'on':on})
    said=_dig_said(f); lines=[]
    if said:
        enc=enc or _enc()
        y=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
        y=np.frombuffer(y,np.float32)
        for a,b,txt in utterances(said):
            seg=preprocess_wav(y[int(a*16000):int(b*16000)],16000)
            if len(seg)<16000*0.8: continue
            e=enc.embed_utterance(seg); n,s=who_voice(g,e); lines.append({'in':a,'out':b,'says':txt,'who':n,'sim':round(s,3),'emb':e.round(4).tolist()})
    out={'secs':secs,'lines':lines}; os.makedirs(CACHE,exist_ok=True); json.dump(out,open(c,'w')); return out
def voices(src):
    """A member's line counts as theirs when they're the only band face on screen and the biggest face (selfie/talking-to-camera)."""
    g=load(); enc=_enc(); vs=list(g['voices']); vn=list(g['vname']); got={}
    for f in sorted(glob.glob(src+'/*.mov')+glob.glob(src+'/*.mp4')):
        T=tag(f,enc,force=True)
        for L in T['lines']:
            ss=[s for s in T['secs'] if L['in']-.5<=s['t']<=L['out']+.5 and s['on']]
            if not ss: continue
            big=[max(s['on'],key=lambda o:o['size']) for s in ss]
            names=[b['who'] for b in big if b['size']>0.012]
            if len(names)>=max(1,len(ss)//2) and len(set(names))==1 and names[0]!='fan':
                vs.append(np.array(L['emb'],np.float32)); vn.append(names[0]); got[names[0]]=got.get(names[0],0)+1
    g['voices']=np.array(vs,np.float32).reshape(-1,256); g['vname']=np.array(vn); save(g); print('voice lines learned:',got)
if __name__=='__main__':
    a=sys.argv
    {'seed':lambda:seed(),'grow':lambda:grow(a[2:]),'name':lambda:name(a[2:]),'voices':lambda:voices(a[2]),'tag':lambda:print(json.dumps(tag(a[2]))[:2000])}[a[1]]()
