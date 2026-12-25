"""Pixel lettering and limited-palette animation for the profile masthead."""
from math import cos, pi, sin, tau
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

SIZE = (1200, 402)
CX, CY = 986, 201
GOLD = '#f59e0b'
CYAN = '#22d3ee'
# Nine scan rows per glyph. Column widths vary; no system fonts for the chrome face.
GLYPHS = {
    'Z': '1111111 1111111 0000111 0001110 0011100 0111000 1110000 1111111 1111111',
    'O': '0111110 1111111 1100011 1100011 1100011 1100011 1100011 1111111 0111110',
    'U': '1100011 1100011 1100011 1100011 1100011 1100011 1100011 1111111 0111110',
    'H': '1100011 1100011 1100011 1111111 1111111 1100011 1100011 1100011 1100011',
    'A': '0011100 0111110 1110111 1100011 1111111 1111111 1100011 1100011 1100011',
    'I': '1111 1111 0110 0110 0110 0110 0110 1111 1111',
    'R': '1111110 1111111 1100011 1100011 1111110 1111100 1101110 1100111 1100011',
    'S': '0111111 1111111 1100000 1111110 0111111 0000011 0000011 1111111 1111110',
    'K': '1100011 1100111 1101110 1111100 1111000 1111100 1101110 1100111 1100011',
    'N': '1100011 1110011 1110011 1111011 1101111 1100111 1100111 1100011 1100011',
    'E': '111111 111111 110000 111110 111110 110000 110000 111111 111111',
}


def wordmark(image):
    mask = Image.new('L', (746, 90))
    pen = ImageDraw.Draw(mask)
    x = 0
    for char in 'ZOUHAIR SAKANE':
        if char == ' ':
            x += 24
            continue
        rows = GLYPHS[char].split()
        for y, row in enumerate(rows):
            for col, pixel in enumerate(row):
                if pixel == '1':
                    left = x + col * 7
                    pen.rectangle((left, y * 10, left + 6, y * 10 + 9), fill=255)
        x += len(rows[0]) * 7 + 9
    origin = (49, 111)
    for depth, color in enumerate(('#0d627c', '#172d45', '#203a56', '#264864',
                                   '#203b57', '#2e4d6b', '#395878', '#486987', '#15283c')):
        dx, dy = (v + 9 - depth for v in origin)
        image.paste(color, (dx, dy, dx + mask.width, dy + mask.height), mask)
    # Two reflected bands with hard specular edges and a stepped pixel bevel.
    stops = [(0, (248, 255, 255)), (14, (197, 221, 239)), (36, (126, 156, 186)),
             (39, (220, 242, 255)), (40, (91, 119, 151)), (61, (180, 207, 230)),
             (78, (248, 254, 255)), (89, (155, 184, 208))]
    face = Image.new('RGB', mask.size)
    pen = ImageDraw.Draw(face)
    for (top, start), (bottom, end) in zip(stops, stops[1:]):
        for y in range(top, bottom + 1):
            rgb = tuple(round(a + (b - a) * (y - top) / (bottom - top)) for a, b in zip(start, end))
            pen.line((0, y, face.width, y), fill=rgb)
    for y in range(0, mask.height, 10):
        for x in range(mask.width):
            if not mask.getpixel((x, y)):
                continue
            if y == 0 or not mask.getpixel((x, y - 1)):
                pen.line((x, y, x, y + 2), fill='#ffffff')
            if x == 0 or not mask.getpixel((x - 1, y)):
                pen.rectangle((x, y, x + 1, y + 9), fill='#e5f9ff')
    image.paste(face, origin, mask)


def ring(r):
    return (CX - r, CY - r, CX + r, CY + r)


def polar(r, angle):
    return round(CX + r * cos(angle)), round(CY + r * sin(angle))


def dashboard():
    image = Image.new('RGB', SIZE, '#0b0f17')
    glow = Image.new('RGB', SIZE)
    pen = ImageDraw.Draw(glow)
    pen.ellipse(ring(168), fill='#281605')
    pen.rectangle((30, 130, 740, 210), fill='#062339')
    image = ImageChops.add(image, glow.filter(ImageFilter.GaussianBlur(58)))
    pen = ImageDraw.Draw(image)
    for x in range(18, SIZE[0], 32):
        pen.line((x, 0, x, 402), fill='#142231')
    for y in range(9, SIZE[1], 32):
        pen.line((0, y, 1200, y), fill='#142231')
    for x in range(18, SIZE[0], 64):
        for y in range(9, SIZE[1], 64):
            pen.point((x, y), fill='#385571')
    pen.rounded_rectangle((1, 1, 1198, 400), 22, outline='#29394c', width=2)
    for y in (58, 348):
        pen.line([(357 if y == 58 else 49, y), (742, y), (772, y + (28 if y == 58 else -28)),
                  (837, y + (28 if y == 58 else -28))], fill='#24526a', width=2)
    for i in range(7):
        x = 49 + 12 * i
        pen.polygon([(x, 340), (x + 6, 340), (x + 1, 356), (x - 5, 356)], fill=CYAN if i < 3 else '#23617a')
    for x in range(689, 735, 8):
        for y in range(262, 311, 8):
            pen.rectangle((x, y, x + 1, y + 1), fill='#305067')
    for x, h in enumerate((9, 18, 28, 20, 11)):
        pen.rounded_rectangle((49 + x * 7, 58 - h // 2, 52 + x * 7, 58 + h // 2), 1, fill=CYAN)
    def label(x, y, text, size, color, spacing=0):
        font = ImageFont.load_default(size=size)
        for char in text:
            pen.text((x, y), char, fill=color, font=font, anchor='ls')
            x += font.getlength(char) + spacing
    label(100, 66, 'LIVING IDENTITY', 21, CYAN, 4)
    wordmark(image)
    label(48, 268, '@zhustler', 29, '#ffbb47', 1)
    pen.line((212, 245, 212, 270), fill='#3b5468', width=2)
    label(236, 267, 'Computer Science & AI Engineering', 26, '#e0ebf6')
    pen.ellipse((51, 290, 67, 306), fill=CYAN)
    pen.polygon([(51, 301), (67, 301), (59, 312)], fill=CYAN)
    pen.ellipse((56, 295, 62, 301), fill='#0b0f17')
    label(81, 307, "Faculty Ben M'Sick   /   Casablanca, Morocco", 21, '#aabed2', 0.5)
    for r, color in ((184, '#48331c'), (167, '#935916'), (154, '#db881a'), (147, '#5b411d')):
        pen.ellipse(ring(r), outline=color)
    for i in range(120):
        a = i * tau / 120
        major = i % 10 == 0
        pen.line((polar(170, a), polar(181 if major else 174, a)), fill=GOLD if major else '#8b5a20', width=2 if major else 1)
    for i in range(4):
        angle = i * pi / 2
        pen.line((polar(142, angle), polar(194, angle)), fill='#b97a21')
        pen.arc(ring(157), i * 90 + 5, i * 90 + 28, fill='#fbb639', width=3)
    return image


def portrait_dots(path: Path):
    with Image.open(path) as photo:
        gray = ImageOps.fit(ImageOps.exif_transpose(photo).convert('L'), (96, 96), method=Image.Resampling.LANCZOS)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    colors = ['#5b340d', '#925511', '#bc7014', '#eb901b', '#ffae2e', '#ffc655', '#ffdb81', '#fff0aa']
    dots = []
    for row in range(96):
        for col in range(96):
            x, y = 3 * col - 143, 3 * row - 143
            if x * x + y * y > 142 ** 2:
                continue
            value = gray.getpixel((col, row))
            if value < 10:
                continue
            level = min(7, value // 29)
            side = 0 if level == 0 else 1
            dots.append(((CX + x, CY + y, CX + x + side, CY + y + side), colors[level]))
    return dots


def render_frame(base, dots, index, frames):
    image = base.copy()
    pen = ImageDraw.Draw(image)
    angle = index * 360 / frames - 54
    for offset, color in ((-42, '#6a4219'), (-28, '#aa6418'), (-14, GOLD)):
        pen.arc(ring(163), angle + offset, angle + offset + 14, fill=color, width=3)
    x, y = polar(163, angle * pi / 180)
    pen.ellipse((x - 4, y - 4, x + 4, y + 4), fill='#fff0aa')
    scan = CY - 145 + round(index * 290 / frames)
    for box, color in dots:
        pen.rectangle(box, fill='#ffce62' if 0 <= scan - box[1] < 3 else color)
    for x, y, shift in ((346, 348, 2), (773, 86, 3), (823, 320, 0), (1168, 71, 5)):
        for r, color in ((7, '#123344'), (4, '#0b718a'), (2, CYAN)):
            if r == 2 or (index + shift) % frames < frames // 3:
                pen.rectangle((x - r, y - r, x + r, y + r), fill=color)
    overlay = ImageDraw.Draw(image, 'RGBA')
    for y in range(4, 400, 4):
        overlay.line((32, y, 775, y), fill=(4, 13, 23, 15))
    overlay.line((32, scan, 775, scan), fill=(34, 211, 238, 18))
    return image


def write_hero(output: Path, portrait: Path, frames: int):
    base = dashboard()
    dots = portrait_dots(portrait)
    images = []
    for index in range(frames):
        rgb = render_frame(base, dots, index, frames)
        if not index:
            palette = rgb.quantize(colors=192)
            palette.save(output / 'hero-static.png', optimize=True)
        images.append(rgb.quantize(palette=palette, dither=Image.Dither.NONE))
    images[0].save(output / 'hero-living-identity.gif', save_all=True, append_images=images[1:],
                   duration=200, loop=0, disposal=1, optimize=True)
