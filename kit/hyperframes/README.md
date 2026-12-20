# HyperFrames cards (free, open source, Apache-2.0)

Animated logo/title cards made as HTML and rendered to MP4 by HyperFrames (HeyGen's free CLI).
Use them for end cards, title cards and lower thirds around real footage. They don't edit footage
(that's cut.py / studio.py / Resolve), and they never replace the static cover card the reel opens on.

Free CLI only. No HyperFrames Pro ($25/mo), no HyperFrames connector, no account.

## Render (cloud workspace or Mac, ~25 s for 6 s of video)
    cd kit/hyperframes && npm i hyperframes@0.10.55
    cd opener-band
    HYPERFRAMES_NO_TELEMETRY=1 npx hyperframes check        # must say "Check passed"
    HYPERFRAMES_NO_TELEMETRY=1 npx hyperframes snapshot --at 0,1.6,3   # look at the frames
    HYPERFRAMES_NO_TELEMETRY=1 npx hyperframes render -o out.mp4 --fps 30

`check` catches TikTok / Reels / Shorts button zones, a blank first frame, and animations that
stutter (never tween letter-spacing; move each letter's x instead). Fix every warning that isn't
mid-animation.

## opener-band (6 s, 1080x1920)
Silver band logo with a chrome sweep, red line, ALMOST LEGENDARY, slow push-in on band-field.jpg.
Brand: dark #0D0E10, silver #C9CDD2, red #C8102E, Big Shoulders Display 900. Logo and photo are
links to kit/assets, so they stay current. For Push Lite swap in ink-pushlite / gold #E9B53B;
for Junior Guthrie use jg-logo-1600.png / gold #D4A845.
GSAP is loaded from assets/ because the cloud workspace can't reach the jsdelivr CDN.
