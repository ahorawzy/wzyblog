"""生成桌面快捷方式图标：launcher.ico（火箭，启动台）与 newpost.ico（纸笔，新建文章）。"""
import os
from PIL import Image, ImageDraw

S = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
os.makedirs(OUT, exist_ok=True)


def gradient_bg(c1, c2):
    bg = Image.new("RGBA", (S, S))
    px = bg.load()
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2 * S)
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((40, 40, S - 40, S - 40), 210, fill=255)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(bg, mask=mask)
    return out


def rotate_layer(draw_fn, angle):
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.rotate(angle, resample=Image.BICUBIC, center=(S / 2, S / 2))


def rocket():
    img = gradient_bg((38, 70, 190), (120, 60, 220))
    d = ImageDraw.Draw(img)
    for x, y, r in [(220, 230, 9), (800, 300, 7), (160, 640, 6), (860, 760, 9), (330, 130, 6), (720, 150, 8)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 230))

    def body(d):
        # 火焰
        d.polygon([(420, 700), (604, 700), (512, 930)], fill=(255, 170, 40, 255))
        d.polygon([(460, 700), (564, 700), (512, 840)], fill=(255, 235, 120, 255))
        # 侧翼
        d.polygon([(380, 520), (250, 720), (400, 700)], fill=(235, 70, 80, 255))
        d.polygon([(644, 520), (774, 720), (624, 700)], fill=(235, 70, 80, 255))
        # 箭身
        d.ellipse((372, 130, 652, 760), fill=(250, 250, 255, 255))
        d.rectangle((372, 430, 652, 700), fill=(250, 250, 255, 255))
        d.rounded_rectangle((372, 640, 652, 730), 30, fill=(200, 205, 225, 255))
        # 头锥
        d.pieslice((372, 130, 652, 560), 180, 360, fill=(235, 70, 80, 255))
        d.rectangle((372, 345, 652, 360), fill=(235, 70, 80, 255))
        # 舷窗
        d.ellipse((442, 400, 582, 540), fill=(60, 80, 160, 255))
        d.ellipse((462, 420, 562, 520), fill=(130, 200, 255, 255))

    img.alpha_composite(rotate_layer(body, -35))
    return img


def newpost():
    img = gradient_bg((20, 150, 110), (60, 200, 150))
    d = ImageDraw.Draw(img)
    # 纸张阴影与纸
    d.rounded_rectangle((250, 190, 760, 840), 40, fill=(0, 0, 0, 50))
    d.rounded_rectangle((230, 170, 740, 820), 40, fill=(255, 255, 255, 255))
    d.polygon([(620, 170), (740, 290), (620, 290)], fill=(210, 225, 220, 255))
    for i, w in enumerate([420, 420, 340, 420, 260]):
        y = 340 + i * 85
        d.rounded_rectangle((290, y, 290 + w - 60, y + 28), 14, fill=(170, 195, 185, 255))
    # 加号
    d.ellipse((120, 600, 420, 900), fill=(255, 140, 40, 255), outline=(255, 255, 255, 255), width=18)
    d.rounded_rectangle((250, 650, 290, 850), 16, fill="white")
    d.rounded_rectangle((170, 730, 370, 770), 16, fill="white")

    def pencil(d):
        d.rectangle((560, 400, 640, 820), fill=(255, 205, 50, 255))
        d.rectangle((590, 400, 610, 820), fill=(240, 175, 30, 255))
        d.rectangle((560, 350, 640, 410), fill=(240, 120, 130, 255))
        d.rectangle((560, 325, 640, 355), fill=(190, 195, 205, 255))
        d.polygon([(560, 820), (640, 820), (600, 930)], fill=(245, 215, 175, 255))
        d.polygon([(584, 890), (616, 890), (600, 930)], fill=(60, 60, 70, 255))

    img.alpha_composite(rotate_layer(pencil, -38).transform((S, S), Image.AFFINE, (1, 0, -120, 0, 1, -40)))
    return img


for name, fn in [("launcher", rocket), ("newpost", newpost)]:
    im = fn()
    im.save(os.path.join(OUT, name + ".png"))
    im.save(os.path.join(OUT, name + ".ico"), sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("ok")
