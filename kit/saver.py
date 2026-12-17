#!/usr/bin/env python3
"""Photo Saver list: fans.juniorandthepush.com/save

Run this the moment a video or photo is approved or scheduled, then commit and push to main.
The page reads renders/saver/saver.json straight from main, so no site deploy is needed.
"Going out next" and "Already posted" sort themselves from --at.

  python3 kit/saver.py add --title "Tequila Cowboy poster" --at "2026-12-21 11:00" --file renders/.../poster.jpg
  python3 kit/saver.py add --title "The Mic Run" --at "2026-12-17 18:00" --file renders/.../x.mp4 --cover renders/.../x-cover.jpg
  python3 kit/saver.py remove --file renders/.../x.mp4
  python3 kit/saver.py list | check

Times are Eastern. Leave --at out if it is approved but has no post date yet.
Adding the same file again updates it: its title, time and cover stay unless you give new ones.
Use --at none to clear a date.
"""
import argparse, json, os, re, subprocess, sys
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, 'renders/saver/saver.json')
ET = ZoneInfo('America/New_York')
BLOCK = re.compile(r'song[ -]*nobody[ -]*knew', re.I)   # Junior said no, Dec 17 2026

def load(): return json.load(open(LIST))
def save(d):
    d['updated'] = datetime.now(ET).strftime('%Y-%m-%d')
    with open(LIST, 'w') as f: json.dump(d, f, indent=0, ensure_ascii=False); f.write('\n')
def rel(p, must=True):
    a = os.path.abspath(p if os.path.isabs(p) or os.path.exists(p) else os.path.join(ROOT, p))
    r = os.path.relpath(a, ROOT)
    if must and (r.startswith('..') or not os.path.isfile(a)): sys.exit(f'FAIL: not a file in this repo: {p}')
    if must and not re.fullmatch(r'[\w./-]+', r, re.A): sys.exit(f'FAIL: rename it using only letters, numbers, - and _: {r}')
    return r
def problems(i):
    out = []
    for k in ('f', 'c'):
        if k in i and not os.path.isfile(os.path.join(ROOT, i[k])): out.append(f'missing {i[k]}')
    if not out and i['b'] != os.path.getsize(os.path.join(ROOT, i['f'])): out.append('size is out of date, add it again')
    if BLOCK.search(i['t'] + i['f']): out.append('Junior said no to this one')
    if re.search('junction', i['t'] + i['f'], re.I) and i['k'] == 'video': out.append('no Junction Tavern footage')
    if i['k'] == 'video' and 'c' not in i: out.append('needs a cover')
    if i['k'] == 'video' and i['b'] > 100e6: out.append('over 100 MB')
    if i.get('at'):
        try: assert datetime.fromisoformat(i['at']).tzinfo
        except Exception: out.append('bad time')
    return out

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument('cmd', choices=['add', 'remove', 'list', 'check'])
for o in ('title', 'at', 'file', 'cover'): a.add_argument('--' + o)
a = a.parse_args(); d = load(); items = d['items']
if a.cmd == 'add':
    if not a.file: sys.exit('FAIL: --file is needed')
    f = rel(a.file); video = f.lower().endswith(('.mp4', '.mov'))
    if not video and not f.lower().endswith(('.jpg', '.jpeg', '.png')): sys.exit('FAIL: use mp4, mov, jpg or png')
    was = next((x for x in items if x['f'] == f), {})
    if not (a.title or was): sys.exit('FAIL: --title is needed')
    i = dict(k='video' if video else 'photo', t=a.title or was['t'], f=f, b=os.path.getsize(os.path.join(ROOT, f)))
    if a.at and a.at != 'none': i['at'] = datetime.strptime(a.at, '%Y-%m-%d %H:%M').replace(tzinfo=ET).isoformat()
    elif not a.at and was.get('at'): i['at'] = was['at']
    if video:
        if a.cover: i['c'] = rel(a.cover)
        elif was.get('c'): i['c'] = was['c']
        else:
            i['c'] = 'renders/saver/' + re.sub(r'[^\w-]+', '-', os.path.splitext(f)[0].removeprefix('renders/')) + '-poster.jpg'
            for t in ('2', '0'):
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', os.path.join(ROOT, f), '-frames:v', '1', '-q:v', '3', os.path.join(ROOT, i['c'])])
                if os.path.exists(os.path.join(ROOT, i['c'])): break
    bad = problems(i)
    if bad: sys.exit('FAIL: ' + '; '.join(bad))
    items[:] = [x for x in items if x['f'] != f] + [i]
    save(d); print('updated' if was else 'added', '|', i['t'], '|', i.get('at', 'no date yet'), '\nNow commit renders/saver and the media, and push to main.')
elif a.cmd == 'remove':
    f = rel(a.file or '', False); n = len(items); items[:] = [x for x in items if x['f'] != f]
    if n == len(items): sys.exit(f'FAIL: not on the list: {f}. Run list to see the paths.')
    save(d); print('removed', f)
else:
    bad = 0
    tracked = set(subprocess.run(['git', '-C', ROOT, 'ls-files'], capture_output=True, text=True).stdout.splitlines())
    for i in sorted(items, key=lambda x: x.get('at', '9')):
        p = problems(i) + [f'not committed: {i[k]}' for k in ('f', 'c') if k in i and i[k] not in tracked]; bad += bool(p)
        if a.cmd == 'list' or p: print(i.get('at', 'no date')[:16], i['k'], i['t'], '|', i['f'], '|', '; '.join(p))
    dup = len(items) - len({i['f'] for i in items}); print(f'{len(items)} items, {bad + dup} problems'); sys.exit(bool(bad + dup))
