"""usage: python sheet.py SNAPDIR SCENEPREFIX OUTDIR  -> contact sheets 3x3 of 427x240 thumbs"""
import sys, os, glob
from PIL import Image, ImageDraw
d, pre, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(os.path.join(d, pre + "*.png")))
W, H, C = 640, 360, 3
for k in range(0, len(fs), 9):
    sh = Image.new("RGB", (W * C, H * 3), "black")
    dr = ImageDraw.Draw(sh)
    for j, f in enumerate(fs[k:k + 9]):
        im = Image.open(f).convert("RGB").resize((W, H))
        x, y = (j % C) * W, (j // C) * H
        sh.paste(im, (x, y))
        dr.rectangle([x, y, x + W - 1, y + H - 1], outline="gray")
        dr.text((x + 4, y + H - 14), os.path.basename(f), fill="white")
    p = os.path.join(out, f"{pre}_{k // 9:02d}.jpg")
    sh.save(p, quality=80)
    print(p)
