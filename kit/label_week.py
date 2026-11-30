#!/usr/bin/env python3
"""Weekly label-run pieces (non-flyer).
Usage: python3 label_week.py spec.json outdir
Spec list items:
  kind "reel": same fields as reel_card.py (act, song, artist, clip, hook, sub, photo, tagline, out)
     plus optional lyrics: [[start_s, end_s, "line"], ...] (times in the song clip).
     The hook frame is the FIRST frame (no cover slot), the cover jpg is still made for the thumbnail.
  kind "feed": 1080x1350 still. act, hook (| breaks), sub, photo, foot (small line), out.
Every key element is checked against the act's safe band."""
import json, sys, os, subprocess
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import uri, ff
from heritage import frame_photo, GRAIN
import reel_card as rc

def feed_page(s):
    a = rc.ACTS[s['act']]
    faces = ''.join(f"@font-face{{font-family:'{n}';src:url({ff(f, w)})}}" for n, f, w in [
        ('bsd', 'big-shoulders-display', 900), ('bsd8', 'big-shoulders-display', 800), ('inter', 'inter', 600), ('interb', 'inter', 700)])
    bg_uri, _, (pw, ph) = frame_photo(s['photo'], s.get('photo_w', 820), s.get('photo_h', 560), s.get('frac', 1.0), 'torn')
    hook = '<br>'.join(s['hook'].split('|'))
    stars = ' '.join(['&#9733;'] * 11)
    return f"""<!doctype html><html><head><style>{faces}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;background:{a['bg']};position:relative;overflow:hidden;color:{a['ink']}}}
.g{{position:absolute;inset:0;background:url("{GRAIN}");mix-blend-mode:screen;opacity:.18}}
.band{{position:absolute;left:80px;width:920px;top:70px;height:1210px;display:flex;flex-direction:column;align-items:center;justify-content:space-between}}
.stars{{font:24px bsd8;letter-spacing:10px;padding-left:10px;color:{a['hot']}}}
</style></head><body><div class='g'></div><div class='band'>
  <div class='stars'>{stars}</div>
  <div style='text-align:center'>
    <div style='font:{s.get('hook_size', 112)}px/.92 bsd;letter-spacing:2px;color:{a['hot']};text-shadow:5px 5px 0 #070B12;white-space:nowrap'>{hook}</div>
    <div style='margin-top:18px;font:34px/1.25 inter;white-space:nowrap'>{'<br>'.join(s.get('sub', '').split('|'))}</div>
  </div>
  <img src='{bg_uri}' style='width:{int(pw)}px;height:{int(ph)}px'>
  <div style='text-align:center'>
    <img src='{uri(a['logo'])}' style='max-width:380px;max-height:120px'>
    <div style='margin-top:14px;font:30px interb;letter-spacing:1px;white-space:nowrap;color:{a['hot']}'>{s.get('foot', a['site'] + ' &#9733; ' + a['handle'])}</div>
  </div>
</div></body></html>"""

def check(pg, box):
    l, t, r, b = box
    return pg.evaluate("""(([l,t,r,b])=>{const bad=[];document.querySelectorAll('.band *').forEach(e=>{const q=e.getBoundingClientRect();if(!q.width)return;
      if(q.left<l||q.right>r||q.top<t||q.bottom>b||e.scrollWidth>e.clientWidth+1)bad.push(e.tagName+':'+(e.textContent||'img').slice(0,24))});return bad})""", [l, t, r, b])

def lyric_png(b, text, path, color):
    pg = b.new_page(viewport={'width': 1080, 'height': 200})
    faces = f"@font-face{{font-family:'bsd8';src:url({ff('big-shoulders-display', 800)})}}"
    pg.set_content(f"""<html><head><style>{faces}*{{margin:0}}body{{background:transparent;width:1080px;height:200px;display:flex;align-items:center;justify-content:center}}
      span{{font:64px/1.05 bsd8;letter-spacing:1px;color:{color};background:#070B12;padding:10px 26px;text-align:center;max-width:900px}}</style></head>
      <body><span>{text}</span></body></html>""")
    pg.wait_for_timeout(300); pg.screenshot(path=path, omit_background=True); pg.close()

def main():
    specs = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in specs:
            o = os.path.join(out, s['out'])
            if s['kind'] == 'feed':
                pg = b.new_page(viewport={'width': 1080, 'height': 1350}); pg.set_content(feed_page(s)); pg.wait_for_timeout(700)
                bad = check(pg, (60, 50, 1020, 1300)); pg.screenshot(path=o + '.jpg', type='jpeg', quality=94); pg.close()
                print(s['out'], 'BAD: ' + ', '.join(bad) if bad else 'ok'); continue
            bad = []
            for kind, path in (('cover', o + '-cover.jpg'), ('main', o + '-frame.jpg')):
                pg = b.new_page(viewport={'width': 1080, 'height': 1920}); pg.set_content(rc.page(s, kind)); pg.wait_for_timeout(600)
                bad += rc.check(pg); pg.screenshot(path=path, type='jpeg', quality=94); pg.close()
            clip = os.path.join(rc.SONGS, s['clip'])
            dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', clip]))
            n = int(dur * 30); z = rc.ZOOM
            inputs = ['-loop', '1', '-t', str(dur), '-i', o + '-frame.jpg', '-i', clip]
            vf = f"[0:v]scale=2160:3840,zoompan=z='1+{z - 1:.3f}*on/{n}':x='iw/2-(iw/zoom/2)':y='{870 * 2}-({870 * 2}/zoom)':d={n}:s=1080x1920:fps=30,setsar=1[v0];"
            last = 'v0'
            for i, (t0, t1, line) in enumerate(s.get('lyrics', [])):
                lp = f"{o}-lyr{i}.png"; lyric_png(b, line, lp, rc.ACTS[s['act']]['ink']); inputs += ['-i', lp]
                vf += f"[{last}][{i + 2}:v]overlay=0:1350:enable='between(t,{t0},{t1})'[v{i + 1}];"; last = f'v{i + 1}'
            vf += f"[{last}]format=yuv420p[v];[1:a]afade=t=out:st={dur - 0.6:.2f}:d=0.6[a]"
            subprocess.run(['ffmpeg', '-y', '-v', 'error', *inputs, '-filter_complex', vf, '-map', '[v]', '-map', '[a]', '-r', '30',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart',
                            '-t', str(dur), o + '.mp4'], check=True)
            for f in os.listdir(out):
                if f.startswith(s['out'] + '-lyr'): os.remove(os.path.join(out, f))
            print(s['out'], 'OUTSIDE SAFE BAND: ' + ', '.join(bad) if bad else 'ok')
        b.close()

if __name__ == '__main__':
    main()
