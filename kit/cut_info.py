"""Clip facts shared by cut.py and studio.py: length, frame rate, shape, HDR."""
import json, subprocess
sh = lambda *c: subprocess.run(c, capture_output=True, text=True)
def info(f):
    p = json.loads(sh('ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-show_format', '-of', 'json', f).stdout); v = p['streams'][0]
    n, d = map(int, v['avg_frame_rate'].split('/')); w, h = v['width'], v['height']
    if any(abs(int(s.get('rotation', 0))) % 180 == 90 for s in v.get('side_data_list', [])): w, h = h, w
    return dict(dur=float(v.get('duration') or p['format']['duration']), fps=n / d, w=w, h=h, hdr=v.get('color_transfer') in ('arib-std-b67', 'smpte2084'))
