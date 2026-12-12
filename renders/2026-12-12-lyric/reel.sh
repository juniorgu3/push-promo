#!/bin/bash
# reel.sh base.mp4 song.wav out.mp4   (cwd has reel-cover.png reel-frame.png reel-end.png mask.png reel.ass + /home/claude/tt/lyric/assfonts)
B="$1"; S="$2"; O="$3"; S0=35.3; DUR=58.5; PRE=0.5; TOT=59.0; FONTS=${FONTS:-/home/claude/tt/lyric/assfonts}
ffmpeg -v error -y -ss $S0 -t $DUR -i "$B" -loop 1 -i reel-cover.png -i reel-frame.png -loop 1 -i reel-end.png -i mask.png -ss $S0 -t $DUR -i "$S" -filter_complex "
[0:v]fps=30,split[a][b];
[a]scale=-2:1920,crop=1080:1920,boxblur=28:2,eq=brightness=-0.22:saturation=0.9[bg];
[b]scale=900:506:flags=lanczos,format=rgba[fg0];[4:v]format=gray,scale=900:506[m];[fg0][m]alphamerge[fg];
[bg][fg]overlay=70:605[v1];[v1][2:v]overlay=0:0[v2];
[v2]tpad=start_duration=$PRE:start_mode=clone,ass=reel.ass:fontsdir=$FONTS[v3];
[3:v]format=rgba,trim=duration=$TOT,fade=t=in:st=55.5:d=0.5:alpha=1,setpts=PTS-STARTPTS[e];
[v3][e]overlay=0:0:enable='gte(t,55.5)'[v4];
[1:v]format=rgba,trim=duration=$TOT,setpts=PTS-STARTPTS[c];
[v4][c]overlay=0:0:enable='lt(t,$PRE)',format=yuv420p[v];
[5:a]afade=t=in:d=0.08,afade=t=out:st=$(python3 -c "print($DUR-2.2)"):d=2.2,adelay=500|500,apad,atrim=0:$TOT[aout]" \
-map "[v]" -map "[aout]" -t $TOT -r 30 -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart "$O"
