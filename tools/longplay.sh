#!/bin/bash
# The longplay: the whole game, title to FIM, in one take (about 11 minutes), as an MP4 with the
# TK2000's screen on the monitor of the emulator's photo (the monitor alone, no keyboard).
#
#     tools/longplay.sh            -> build/lp/fazenda-do-saci-longplay.mp4
#
# tools/play.py --video plays the walkthrough at a watching pace (speeches up long enough to read,
# the cursor gliding), recording every 32 ms frame and the sound. Needs `make`, `make run`, ffmpeg.
set -e
cd "$(dirname "$0")/.."
d=build/lp
mkdir -p "$d"
.venv/bin/python3 tools/play.py --video -- -V "$d/video.rgb" -a "0:3000:$d/som.wav" | tail -2
# the monitor: the photo cropped, the computer under it painted black, the glass transparent
.venv/bin/python3 - <<'EOF'
from PIL import Image, ImageDraw
im = Image.open('../emulador-tk2000/res/tk2000-frame.png').convert('RGBA').crop((400, 20, 1270, 688))
m = Image.new('L', im.size, 0)
ImageDraw.Draw(m).polygon([(24, 0), (846, 0), (846, 540), (818, 572), (814, 610), (790, 620), (778, 624),
                           (778, 668), (92, 668), (92, 624), (80, 620), (56, 610), (52, 572), (24, 540)], fill=255)
Image.composite(im, Image.new('RGBA', im.size, (0, 0, 0, 255)), m).save('build/lp/monitor.png')
EOF
# where to cut: from the title (the first frame with much on screen) to 12 s after the FIM screen
read START END < <(.venv/bin/python3 - <<'EOF'
import os
f = 'build/lp/video.rgb'; fs = 280 * 192 * 3; top = 280 * 3 * 100
n = os.path.getsize(f) // fs; fh = open(f, 'rb')
def frame(i):
    fh.seek(i * fs); return fh.read(fs)
first = next(i for i in range(n) if fs - frame(i).count(0) > fs * 0.1)
last = frame(n - 1)[:top]
end = next(i for i in range(n - 1, 0, -1) if frame(i)[:top] != last) + 1
print('%.2f %.2f' % (first * 0.032, min(end * 0.032 + 12, n * 0.032)))
EOF
)
N=$(python3 -c "import wave; print(wave.open('$d/som.wav').getnframes())")
T=$(python3 -c "import os; print(os.path.getsize('$d/video.rgb') // (280 * 192 * 3) * 0.032)")
R=$(python3 -c "print(round($N / $T))")             # (the sound stretched to last as long as the video)
L=$(python3 -c "print(round($END - $START - 2, 2))")
# the glass (16,20,18) where the photo is transparent; the picture added to it, 515x389 at 146,132
ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 280x192 -r 31.25 -i "$d/video.rgb" -i "$d/som.wav" \
	-loop 1 -framerate 31.25 -i "$d/monitor.png" -filter_complex "\
color=c=black:s=870x668:r=31.25,drawbox=x=111:y=101:w=586:h=453:color=0x101412:t=fill[g];\
[0:v]scale=515:389:flags=bilinear,lutrgb=r='min(val+16,255)':g='min(val+20,255)':b='min(val+18,255)'[p];\
[g][p]overlay=146:132:shortest=1[a];[a][2:v]overlay=0:0:shortest=1,scale=1440:1106:flags=lanczos,fps=30,\
trim=start=$START:end=$END,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.5,fade=t=out:st=$L:d=2,format=yuv420p[v];\
[1:a]asetrate=$R,aresample=44100,atrim=start=$START:end=$END,asetpts=PTS-STARTPTS,afade=t=out:st=$L:d=2[s]" \
	-map "[v]" -map "[s]" -c:v libx264 -crf 18 -preset medium -c:a aac -b:a 160k -movflags +faststart \
	"$d/fazenda-do-saci-longplay.mp4"
rm -f "$d/video.rgb"
echo "$d/fazenda-do-saci-longplay.mp4"
