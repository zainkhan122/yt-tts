import sys
from pathlib import Path
sys.path.insert(0, '/home/user/flydrones')
from render_body import *
D = Path('/home/user/flydrones')
im = bg_img(); dr = ImageDraw.Draw(im, 'RGBA')
draw_network(dr, 540, 980, 430, 1.2, intensity=0.9)
text(dr, (70, 120), 'FlyDrones · LIVE BROWSER DEMO', MONO(30), TEAL)
yy = 350
for ln, acc in [('A *FRUIT* *FLY*', {'FRUIT': GREEN, 'FLY': GREEN}), ('BRAIN PILOTS', {}), ('A *DRONE*', {'DRONE': CYAN})]:
    x = 70
    for wd in ln.split(' '):
        clean = wd.replace('*', '')
        col = acc.get(clean.strip('?.!,'), WHITE)
        text(dr, (x, yy), clean, ANTON(100), col)
        x += dr.textlength(clean + ' ', font=ANTON(100))
    yy += 114
draw_fly(im, 500, 1010, 1.45, 0.8, glow=1.0)
dr = ImageDraw.Draw(im, 'RGBA')
# genuine demo frame card
img = Image.open(D / 'captures' / 'frames' / 'live' / '0060.jpg').convert('RGB')
paste_cover(im, img, (70, 1230, 1010, 1560))
dr = ImageDraw.Draw(im, 'RGBA')
pill_label(dr, 92, 1252, 'REAL RECORDING · VIRTUAL DRONE', GREEN)
text(dr, (70, 1620), 'SIMULATED BRAIN · MiniFly 850 NEURONS', MONO(30), GOLD)
text(dr, (70, 1670), 'WATCH IT RUN LIVE IN YOUR BROWSER', MONO(30), GREY)
im.save(D / 'cover.jpg', quality=92)
print('cover ok')
