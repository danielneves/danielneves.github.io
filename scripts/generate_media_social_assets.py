#!/usr/bin/env python3
"""Generate deterministic social preview and favicon PNGs for the media archive."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]

def load_font(paths, size):
    for path in paths:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()

def make_og_image():
    width, height = 1200, 630
    image = Image.new("RGB", (width, height), "#101110")
    pixels = image.load()
    top = (16, 17, 16)
    bottom = (24, 29, 25)
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(width):
            pixels[x, y] = color

    draw = ImageDraw.Draw(image, "RGBA")
    teal = (109, 210, 197, 255)
    ivory = (238, 237, 231, 255)
    muted = (153, 155, 145, 255)
    line = (238, 237, 231, 30)

    # Quiet editorial geometry, matching the site rather than a generic social card.
    draw.rounded_rectangle((44, 40, 1156, 590), radius=3, outline=line, width=1)
    draw.line((72, 116, 1128, 116), fill=line, width=1)
    draw.line((72, 522, 1128, 522), fill=line, width=1)
    draw.ellipse((865, 135, 1105, 375), outline=(109, 210, 197, 25), width=1)
    draw.ellipse((918, 188, 1052, 322), outline=(109, 210, 197, 28), width=1)
    draw.arc((885, 155, 1085, 355), start=215, end=320, fill=(109, 210, 197, 70), width=2)

    mono = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf"], 15)
    serif = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf"], 90)
    italic = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSerif-Italic.ttf"], 100)
    sans = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"], 17)

    draw.text((76, 72), "DANIEL NEVES", font=mono, fill=muted)
    draw.ellipse((226, 77, 233, 84), fill=teal)
    draw.text((76, 188), "design é", font=serif, fill=ivory)
    draw.text((72, 284), "referência", font=italic, fill=teal)
    draw.text((78, 437), "FILMES   ·   JOGOS   ·   LIVROS   ·   MÚSICA", font=mono, fill=muted)
    draw.text((78, 548), "DANIELNEVES.COM/MEDIA", font=mono, fill=(153, 155, 145, 210))
    draw.text((1040, 548), "01 / 01", font=mono, fill=(153, 155, 145, 150))
    image.save(ROOT / "media" / "og-media.png", format="PNG", optimize=True)

def make_icon(size, path):
    image = Image.new("RGBA", (size, size), "#101110")
    draw = ImageDraw.Draw(image)
    font = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf"], round(size * 0.62))
    text = "DN"
    bbox = draw.textbbox((0, 0), text, font=font)
    x = (size - (bbox[2] - bbox[0])) / 2 - bbox[0] - size * .04
    y = (size - (bbox[3] - bbox[1])) / 2 - bbox[1] - size * .03
    draw.text((x, y), text, font=font, fill="#eeede7")
    radius = max(2, round(size * .06))
    draw.ellipse((size - radius * 3.1, size - radius * 3.1, size - radius * 1.1, size - radius * 1.1), fill="#6dd2c5")
    image.save(path, format="PNG", optimize=True)

def main():
    (ROOT / "media").mkdir(parents=True, exist_ok=True)
    make_og_image()
    make_icon(32, ROOT / "media" / "favicon-32.png")
    make_icon(180, ROOT / "media" / "apple-touch-icon.png")
    print("Generated og-media.png, favicon-32.png and apple-touch-icon.png")

if __name__ == "__main__":
    main()
