"""Frame sheet with crop boxes: safe band (yellow), 4:5 feed crop (cyan), 1:1 grid crop (magenta).
Usage: python3 framesheet.py video.mp4 out.jpg t1 t2 ..."""
import sys, subprocess, io
from PIL import Image, ImageDraw
v, out, ts = sys.argv[1], sys.argv[2], [float(t) for t in sys.argv[3:]]
tiles = []
for t in ts:
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', v, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
    im = Image.open(io.BytesIO(b)).convert('RGB'); d = ImageDraw.Draw(im)
    d.rectangle((90, 430, 950, 1310), outline=(255, 230, 0), width=5)
    d.rectangle((0, 285, 1079, 1635), outline=(0, 230, 255), width=5)
    d.rectangle((0, 420, 1079, 1500), outline=(255, 0, 200), width=5)
    d.text((20, 20), f'{t:.2f}s', fill=(255, 255, 255))
    tiles.append(im.resize((432, 768)))
W = 432 * min(len(tiles), 6); rows = (len(tiles) + 5) // 6
sheet = Image.new('RGB', (W, 768 * rows), 'black')
for i, im in enumerate(tiles): sheet.paste(im, ((i % 6) * 432, (i // 6) * 768))
sheet.save(out, quality=85)
