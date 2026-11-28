from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = 1024
F = "/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf"

def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

# background: dark radial glow
bg = Image.new("RGB", (S, S), (8, 7, 12))
glow = Image.new("RGB", (S, S), (0, 0, 0))
gd = ImageDraw.Draw(glow)
for r in range(520, 0, -8):
    t = r / 520
    gd.ellipse([S/2 - r, S/2 - r, S/2 + r, S/2 + r], fill=lerp((46, 18, 64), (8, 7, 12), t))
bg = Image.blend(bg, glow.filter(ImageFilter.GaussianBlur(40)), 1.0)

# gradient-filled "CM"
font = ImageFont.truetype(F, 330)
mask = Image.new("L", (S, S), 0)
md = ImageDraw.Draw(mask)
text = "CM"
bb = md.textbbox((0, 0), text, font=font)
w, h = bb[2] - bb[0], bb[3] - bb[1]
x, y = (S - w) / 2 - bb[0], (S - h) / 2 - bb[1] - 40
md.text((x, y), text, font=font, fill=255)
grad = Image.new("RGB", (S, S))
gp = grad.load()
c1, c2 = (255, 46, 136), (255, 176, 0)
for j in range(S):
    for i in range(0, S, 4):
        col = lerp(c1, c2, max(0, min(1, (i + j - 500) / 900)))
        for k in range(4): gp[i + k, j] = col
# soft neon glow under the letters
shadow = Image.new("RGB", (S, S), (0, 0, 0))
shadow.paste(grad, (0, 0), mask.filter(ImageFilter.GaussianBlur(28)))
bg = Image.composite(Image.blend(bg, shadow, 0.55), bg, mask.filter(ImageFilter.GaussianBlur(28)).point(lambda v: min(255, v * 2)))
bg.paste(grad, (0, 0), mask)

d = ImageDraw.Draw(bg)
# frame corners (a clip / viewfinder)
L, T, R, B, arm, th = 190, 210, S - 190, S - 210, 110, 22
white = (245, 245, 250)
for (cx, cy, dx, dy) in [(L, T, 1, 1), (R, T, -1, 1), (L, B, 1, -1), (R, B, -1, -1)]:
    d.rounded_rectangle([min(cx, cx + dx * arm), min(cy, cy + dy * th), max(cx, cx + dx * arm), max(cy, cy + dy * th)], radius=th // 2, fill=white)
    d.rounded_rectangle([min(cx, cx + dx * th), min(cy, cy + dy * arm), max(cx, cx + dx * th), max(cy, cy + dy * arm)], radius=th // 2, fill=white)
# REC dot
d.ellipse([L + 52, T + 52, L + 92, T + 92], fill=(255, 40, 60))

# "GG" pill under the monogram
gfont = ImageFont.truetype(F, 78)
gb = d.textbbox((0, 0), "GG", font=gfont)
gw, gh = gb[2] - gb[0], gb[3] - gb[1]
py = 650
d.rounded_rectangle([S/2 - gw/2 - 34, py - 18, S/2 + gw/2 + 34, py + gh + 26], radius=40, fill=white)
d.text((S/2 - gw/2 - gb[0], py - gb[1] + 4), "GG", font=gfont, fill=(20, 12, 28))

bg.save("clipmob_logo.png", optimize=True)
# preview of how it looks in a circle crop
circ = Image.new("L", (S, S), 0); ImageDraw.Draw(circ).ellipse([0, 0, S, S], fill=255)
prev = Image.new("RGB", (S, S), (255, 255, 255)); prev.paste(bg, (0, 0), circ)
prev.resize((256, 256), Image.LANCZOS).save("preview_circle.png")
