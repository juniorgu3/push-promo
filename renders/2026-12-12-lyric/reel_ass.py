import json
d=json.load(open('/home/claude/tt/lyric/align_raw.json')); toks,st,en=d['toks'],d['st'],d['en']
n=len(toks); k=0
while k<n:
    if st[k] is None:
        j=k
        while j<n and st[j] is None: j+=1
        a=en[k-1] if k>0 else 0; b=st[j] if j<n else a+1; step=(b-a)/(j-k+1)
        for q in range(k,j): st[q]=a+step*(q-k+1)-step*0.5; en[q]=st[q]+step*0.8
        k=j
    else: k+=1
S0,S1,PRE=35.3,90.3,0.5
byline={}
for k,(li,w) in enumerate(toks): byline.setdefault(li,[]).append((w,st[k],en[k]))
def ts(t): t=max(0,t); return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,Big Shoulders Display Thin Black,76,&H004EC1F2,&H00DCF3FF,&H003D1B0E,&H96000000,0,0,0,0,100,100,2,0,1,5,3,8,90,130,1135,1
"""
ev=[]; L=sorted(byline)
for i,li in enumerate(L):
    ws=byline[li]; s0=ws[0][1]-0.35
    if not (S0<=s0+0.36<S1): continue
    nxt=byline[L[i+1]][0][1]-0.35 if i+1<len(L) else ws[-1][2]+1.5
    e0=min(nxt,ws[-1][2]+1.6,S1); 
    if nxt-e0<0.5: e0=min(nxt,S1)
    s0=max(s0,S0)
    parts=[f"{{\\k{int(round(max(0,ws[0][1]-s0)*100))}}}"]
    for j,(w,a,b) in enumerate(ws):
        dur=(ws[j+1][1]-a) if j+1<len(ws) else max(0.3,b-a)
        parts.append(f"{{\\kf{int(round(dur*100))}}}{w.upper()} ")
    ev.append(f"Dialogue: 0,{ts(s0-S0+PRE)},{ts(e0-S0+PRE)},Lyric,,0,0,0,,{{\\fad(120,160)}}{''.join(parts).rstrip()}")
open('reel.ass','w').write(hdr+"\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"+"\n".join(ev)+"\n"); print(len(ev),'lines')
