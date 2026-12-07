"""Push house film looks (ffmpeg -vf chains) for every act's video.

Junior picked these Dec 3 2026:
  kodachrome  70s Kodachrome  -> DEFAULT for all band video (and the house look for every act)
  western     Western Dust    -> show promo / hype clips
  polaroid    Polaroid        -> one-off soft/holiday posts
  bleach      Bleach Bypass   -> one-off big rock moments
Retired main look: 'push8' (darker 8mm, replaced Dec 3). Kept only for re-renders of old reels.

Use:   from look import vf;  "...,fps=30," + vf() + ",format=yuv420p"
Then run filmify.py on the finished file for the subtle cracks, dust and pops (every band video).
Override per job with env PUSHLOOK=western etc.
"""
import os

LOOKS = {
    'kodachrome': "eq=contrast=1.12:saturation=1.25:gamma=0.97,colorbalance=rs=.06:gs=.01:bs=-.08:rh=.05:bh=-.08,"
                  "curves=all='0/0.03 0.5/0.52 1/0.97',noise=alls=10:allf=t+u,vignette=PI/5",
    'western':    "eq=contrast=1.1:saturation=0.6,colorchannelmixer=rr=1.1:gg=1.0:bb=0.75,"
                  "curves=all='0/0.08 1/0.92',noise=alls=18:allf=t+u,vignette=PI/3.8",
    'polaroid':   "eq=contrast=0.92:saturation=0.85:brightness=0.04,colorbalance=rs=.02:gs=.04:bs=-.02:rh=.05:bh=-.03,"
                  "curves=r='0/0.08 1/0.98':g='0/0.1 1/0.97':b='0/0.12 1/0.9',gblur=sigma=0.6,noise=alls=10:allf=t+u,vignette=PI/6",
    'bleach':     "eq=contrast=1.3:saturation=0.45:gamma=0.95,colorbalance=rs=.02:bs=.02,"
                  "curves=all='0/0.02 1/0.97',noise=alls=12:allf=t+u,vignette=PI/5",
    'push8':      "eq=contrast=1.08:saturation=0.86,colorchannelmixer=rr=1.05:gg=0.99:bb=0.86,"
                  "curves=r='0/0.06 1/1':g='0/0.05 1/0.96':b='0/0.09 1/0.88',gblur=sigma=0.55,noise=alls=16:allf=t+u,vignette=PI/4.2",
}
DEFAULT = 'kodachrome'


def vf(name=None):
    """The ffmpeg filter chain for a look (default: env PUSHLOOK or kodachrome)."""
    return LOOKS[name or os.environ.get('PUSHLOOK', DEFAULT)]


LOOK = vf()
