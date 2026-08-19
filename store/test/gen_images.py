# -*- coding: utf-8 -*-
"""生成扩展上传图片：icon.png (128x128) + featured.png (1280x720)。

画法：Blender Edit Mode 线框风格，深灰背景 + 网格平面，
两条循环边之间填充高亮蓝色，示意「填充选择」效果。
用 4x 超采样抗锯齿。
"""
from PIL import Image, ImageDraw, ImageFont

SS = 4  # 超采样倍数

# Blender 风格配色
BG_TOP = (36, 36, 36)        # #242424
BG_BOTTOM = (54, 54, 54)     # #363636
GRID = (72, 72, 72)          # 网格线
GRID_DARK = (58, 58, 58)
FILL = (77, 126, 232, 130)   # 高亮蓝（半透明）
RING = (255, 168, 56)        # 环橙色（C4D/选中线风格）
RING_DARK = (200, 120, 20)
WHITE = (245, 245, 245)
GRAY = (160, 160, 160)


def font(path, size, bold=False):
    try:
        if bold:
            return ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", size)
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def draw_grid(dr, x0, y0, x1, y1, nx, ny):
    """在矩形区域内画网格线。"""
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        c = GRID if i % 2 == 0 else GRID_DARK
        dr.line([(x, y0), (x, y1)], fill=c, width=1)
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        c = GRID if j % 2 == 0 else GRID_DARK
        dr.line([(x0, y), (x1, y)], fill=c, width=1)


def make_featured():
    W, H = 1280, 720
    img = Image.new("RGB", (W * SS, H * SS))
    dr = ImageDraw.Draw(img)

    # 背景渐变
    for y in range(H * SS):
        t = y / (H * SS)
        c = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        dr.line([(0, y), (W * SS, y)], fill=c)

    # 中央网格区域（画两块：左"两条环"、右"单条闭合环"）
    # 左块：两条矩形环之间填充
    gx0, gy0, gx1, gy1 = 90 * SS, 190 * SS, 590 * SS, 590 * SS
    draw_grid(dr, gx0, gy0, gx1, gy1, 16, 12)
    # 内环区域（两环之间要填充 → 画外矩形环 + 内矩形环，中间填充）
    outer = (gx0 + 60 * SS, gy0 + 40 * SS, gx1 - 60 * SS, gy1 - 40 * SS)
    inner = (gx0 + 200 * SS, gy0 + 170 * SS, gx1 - 200 * SS, gy1 - 170 * SS)
    # 两环之间：填充区域 = 外环外边界与内环外边界之间的矩形环 → 用两个矩形相减，先填大再裁小
    dr.rectangle(outer, fill=FILL)
    dr.rectangle(inner, fill=(BG_BOTTOM + (255,)) if False else None)
    # 用 Image 蒙版方式切出环形填充：画大矩形填充 → 覆盖内矩形为背景色
    dr.rectangle(outer, fill=FILL)
    dr.rectangle(inner, fill=BG_BOTTOM)
    # 画环边线（外环、内环）
    dr.rectangle(outer, outline=RING, width=5 * SS)
    dr.rectangle(inner, outline=RING, width=5 * SS)
    # 标注
    f_lab = font(r"C:\Windows\Fonts\arial.ttf", 30 * SS)
    dr.text((gx0, gy0 - 45 * SS), "TWO EDGE LOOPS", font=f_lab, fill=GRAY)
    f_sub = font(r"C:\Windows\Fonts\arial.ttf", 26 * SS)
    dr.text((gx0 + 205 * SS, gy0 + 200 * SS), "faces between", font=f_sub, fill=(200, 210, 255))

    # 右块：单条闭合环 → 环内填充（圆环）
    rx0, ry0, rx1, ry1 = 700 * SS, 190 * SS, 1190 * SS, 590 * SS
    draw_grid(dr, rx0, ry0, rx1, ry1, 16, 12)
    cx, cy = (rx0 + rx1) / 2, (ry0 + ry1) / 2
    r_out, r_in = 130 * SS, 60 * SS
    # 画实心圆填充 → 覆盖内圆为背景色 → 得圆环填充
    dr.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=FILL)
    dr.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=BG_BOTTOM)
    dr.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], outline=RING, width=5 * SS)
    dr.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=RING, width=5 * SS)
    dr.text((rx0, ry0 - 45 * SS), "ONE CLOSED LOOP", font=f_lab, fill=GRAY)
    dr.text((cx - 100 * SS, cy - 20 * SS), "faces inside", font=f_sub, fill=(200, 210, 255))

    # 标题
    f_title = font(r"C:\Windows\Fonts\arialbd.ttf", 72 * SS)
    title = "Fill Select Between"
    dr.text((W * SS // 2, 70 * SS), title, font=f_title, fill=WHITE, anchor="mm")
    f_tag = font(r"C:\Windows\Fonts\arial.ttf", 34 * SS)
    dr.text((W * SS // 2, 140 * SS), "Select faces between two edge loops, or inside one closed loop",
            font=f_tag, fill=GRAY, anchor="mm")
    # 底部说明
    f_foot = font(r"C:\Windows\Fonts\arial.ttf", 26 * SS)
    dr.text((W * SS // 2, H * SS - 40 * SS),
            "Edit Mode \u2022 select the loops \u2022 press Shift+U \u2014 like C4D U+F",
            font=f_foot, fill=(120, 120, 120), anchor="mm")

    img = img.resize((W, H), Image.LANCZOS)
    return img


def make_icon():
    S = 128
    img = Image.new("RGB", (S * SS, S * SS))
    dr = ImageDraw.Draw(img)
    # 圆角深灰背景
    dr.rounded_rectangle([0, 0, S * SS - 1, S * SS - 1], radius=28 * SS, fill=BG_BOTTOM)
    # 两条环之间填充（简洁：两个同心方框）
    g = 14 * SS
    outer = (g, g, S * SS - g, S * SS - g)
    inner = (40 * SS, 40 * SS, S * SS - 40 * SS, S * SS - 40 * SS)
    dr.rectangle(outer, fill=FILL)
    dr.rectangle(inner, fill=BG_BOTTOM)
    dr.rectangle(outer, outline=RING, width=4 * SS)
    dr.rectangle(inner, outline=RING, width=4 * SS)
    img = img.resize((S, S), Image.LANCZOS)
    return img


def main():
    import os
    outdir = r"C:\Users\hasee\blender-fill-select\store\assets"
    os.makedirs(outdir, exist_ok=True)
    make_icon().save(os.path.join(outdir, "icon.png"))
    make_featured().save(os.path.join(outdir, "featured.png"))
    print("[gen] 已生成:")
    for f in ("icon.png", "featured.png"):
        p = os.path.join(outdir, f)
        im = Image.open(p)
        print(f"[gen]   {p}  {im.size}")


if __name__ == "__main__":
    main()
