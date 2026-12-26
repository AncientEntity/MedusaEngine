"""Development helper: pastes sprites on one enlarged sheet for checking. contact.py OUT.png SCALE FILES..."""
import sys

from PIL import Image

out, scale, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = [Image.open(f).convert("RGBA") for f in files]
width, x, y, row, places = 1500 // scale, 0, 0, 0, []
for im in ims:
    if x + im.width > width:
        x, y, row = 0, y + row + 3, 0
    places.append((x, y))
    x += im.width + 4
    row = max(row, im.height)
sheet = Image.new("RGBA", (width, y + row), (31, 122, 140, 255))
for im, p in zip(ims, places):
    sheet.paste(im, p, im)
sheet.resize((sheet.width * scale, sheet.height * scale), 0).save(out)
