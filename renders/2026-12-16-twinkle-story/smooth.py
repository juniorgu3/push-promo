"""Remove the repeated-frame stutter: per shot, drop duplicate frames, re-time the unique ones evenly, interpolate back to 30 fps. usage: smooth.py in.mp4 out.mp4"""
import sys,subprocess,numpy as np
V,O=sys.argv[1:3]; W,H=1920,934; A0,A1=9.6,34.4; CUTS=[9.6,16.1,22.5,29.0,34.4]
import os,tempfile
T=tempfile.mkdtemp(); raw=T+'/in.yuv'; ro=T+'/out.yuv'
subprocess.run(['ffmpeg','-v','error','-ss',str(A0),'-t',str(A1-A0),'-i',V,'-vf',f'fps=30,crop={W}:{H}:0:0','-f','rawvideo','-pix_fmt','yuv420p',raw],check=True)
fs=W*H*3//2; n=os.path.getsize(raw)//fs; F=np.memmap(raw,np.uint8,'r',shape=(n,fs)); fo=open(ro,'wb')
Y=np.stack([np.array(F[i,:W*H]).reshape(H,W)[::6,::6] for i in range(n)]).astype(np.int16); d=np.r_[99,[np.abs(Y[i]-Y[i-1]).mean() for i in range(1,n)]]
b=[0]
for c in CUTS[1:-1]:
    g=round((c-A0)*30); b.append(max(range(g-5,g+6),key=lambda i:d[i]))
b.append(n)
for a,z in zip(b,b[1:]):
    s=d[a+1:z]; th=max(.12,np.median(s)*.28); u=[a]+[i for i in range(a+1,z) if d[i]>th]; N=z-a; print('shot',a,z,'unique',len(u),'of',N,flush=True)
    if len(u)>.93*N: fo.write(F[a:z].tobytes()); continue
    rate=len(u)/N*30; seq=u+[u[-1]]*3
    p=subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H}','-r',f'{rate:.5f}','-i','-','-vf','minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none','-f','rawvideo','-pix_fmt','yuv420p','-'],input=F[seq].tobytes(),capture_output=True)
    q=np.frombuffer(p.stdout,np.uint8); k=len(q)//fs; q=q[:k*fs].reshape(k,fs); idx=np.minimum(np.arange(N),k-1); print('  made',k); [fo.write(q[i].tobytes()) for i in idx]
fo.close(); subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H}','-r','30','-i',ro,'-c:v','libx264','-crf','12','-preset','fast',O],check=True)
