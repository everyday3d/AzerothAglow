"""Paints docs/splash.png: the logo on a dark glass card with rounded corners. Needs pillow. Run: py tools/make_splash.py"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, R = 380, 468, 30
KEY = (1, 0, 1)                       # the program makes this colour see-through, which rounds the corners
TEAL = (79, 209, 196)


def card():
    img = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(img)
    for y in range(H):                # a deep blue that darkens towards the bottom
        k = y / H
        draw.line([(0, y), (W, y)], fill=(int(24 - 14 * k), int(27 - 16 * k), int(48 - 28 * k), 255))

    glow = Image.new("RGBA", (W, H))
    ImageDraw.Draw(glow).rounded_rectangle([3, 3, W - 4, H - 4], R - 3, outline=TEAL + (255,), width=6)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(7)))
    draw.rounded_rectangle([2, 2, W - 3, H - 3], R - 2, outline=TEAL + (255,), width=2)

    logo = Image.open(os.path.join(ROOT, "docs", "logo.png")).convert("RGBA").resize((320, 320), Image.LANCZOS)
    img.alpha_composite(logo, ((W - 320) // 2, 28))

    bold = ImageFont.truetype("segoeuib.ttf", 24)
    plain = ImageFont.truetype("segoeui.ttf", 16)
    draw.text((W / 2, 384), "Running by the clock", font=bold, fill=(240, 246, 250), anchor="mm")
    draw.text((W / 2, 416), "Right-click the icon for settings", font=plain, fill=(165, 180, 200), anchor="mm")
    return img


def main():
    img = card().convert("RGB")
    mask = Image.new("1", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], R, fill=1)
    out = Image.new("RGB", (W, H), KEY)
    out.paste(img, (0, 0), mask)
    out.save(os.path.join(ROOT, "docs", "splash.png"))


if __name__ == "__main__":
    main()
