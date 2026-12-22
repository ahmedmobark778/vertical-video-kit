"""Shadow Exploit video toolkit — brand primitives.

Dark violet brand frame, crescent mark, wordmark chip, character avatar,
progress dots. Everything is drawn at the final 1080x1920 canvas size.
"""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920

F_BLACK = '/usr/share/fonts/truetype/noto/NotoKufiArabic-Black.ttf'
F_KBOLD = '/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf'
F_ARB   = '/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf'
F_ARS   = '/usr/share/fonts/truetype/noto/NotoSansArabic-SemiBold.ttf'
F_LAT   = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F_LATM  = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'

BG     = (6, 5, 12)
CARD2  = (19, 16, 33)
ACC    = (124, 92, 246)
ACC_L  = (167, 139, 250)
TXT    = (247, 245, 255)
MUT    = (156, 147, 196)
WHITE  = (255, 255, 255)
GREEN  = (46, 210, 140)

_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

_tc = {}
def text_img(txt, path, size, fill, rtl=True, spacing=0):
    """Rendered text as RGBA, shaped for Arabic when rtl=True."""
    k = (txt, path, size, fill, rtl, spacing)
    if k in _tc:
        return _tc[k]
    f = font(path, size)
    tmp = Image.new('RGBA', (8, 8))
    d = ImageDraw.Draw(tmp)
    if rtl:
        box = d.textbbox((0, 0), txt, font=f, direction='rtl', language='ar')
    else:
        box = d.textbbox((0, 0), txt, font=f)
    pad = 6
    w = max(1, box[2] - box[0] + pad * 2 + spacing * max(0, len(txt) - 1))
    h = max(1, box[3] - box[1] + pad * 2)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    if spacing:
        if rtl:
            x = w - pad
            for ch in txt:
                cw = dd.textlength(ch, font=f, direction='rtl', language='ar')
                dd.text((x, pad - box[1]), ch, font=f, fill=fill, anchor='ra',
                        direction='rtl', language='ar')
                x -= cw + spacing
        else:
            x = pad
            for ch in txt:
                dd.text((x, pad - box[1]), ch, font=f, fill=fill)
                x += dd.textlength(ch, font=f) + spacing
    else:
        if rtl:
            dd.text((w - pad, pad - box[1]), txt, font=f, fill=fill, anchor='ra',
                    direction='rtl', language='ar')
        else:
            dd.text((pad - box[0], pad - box[1]), txt, font=f, fill=fill)
    _tc[k] = im
    return im

def fit_text(txt, path, size, fill, maxw, rtl=True, spacing=0, min_size=30):
    """Shrink until the rendered line fits maxw."""
    s = size
    while s > min_size:
        im = text_img(txt, path, s, fill, rtl, spacing)
        if im.width <= maxw:
            return im
        s -= 4
    return text_img(txt, path, min_size, fill, rtl, spacing)

def paste_center(img, src, cx, cy, alpha=1.0):
    if alpha <= 0:
        return
    if alpha < 1.0:
        src = src.copy()
        a = src.getchannel('A').point(lambda v: int(v * alpha))
        src.putalpha(a)
    img.alpha_composite(src, (int(cx - src.width / 2), int(cy - src.height / 2)))

def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3

def clamp01(t):
    return max(0.0, min(1.0, t))

_bg = None
def background():
    global _bg
    if _bg is not None:
        return _bg.copy()
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(6 + 10 * t), int(5 + 4 * t), int(12 + 26 * t)))
    glow = Image.new('RGB', (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([-W * 0.45, -H * 0.12, W * 1.45, H * 0.52], fill=(70, 32, 170))
    g.ellipse([W * 0.35, H * 0.55, W * 1.5, H * 1.15], fill=(28, 13, 84))
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    im = Image.blend(im, Image.composite(glow, im, glow.convert('L')), 0.60)
    grid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(-H, W + H, 90):
        gd.line([(x, 0), (x + H, H)], fill=(120, 100, 200, 13), width=1)
    for x in range(0, W + 2 * H, 90):
        gd.line([(x, 0), (x - H, H)], fill=(120, 100, 200, 10), width=1)
    im = Image.alpha_composite(im.convert('RGBA'), grid).convert('RGB')
    vig = Image.new('L', (W, H), 0)
    ImageDraw.Draw(vig).ellipse([-W * 0.25, -H * 0.15, W * 1.25, H * 1.15], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(200)).point(lambda v: 150 + int(v * 0.42))
    _bg = Image.composite(im, Image.new('RGB', (W, H), (0, 0, 0)), vig)
    return _bg.copy()

def crescent(size):
    S = size * 3
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = S * 0.34
    cx, cy = S * 0.46, S * 0.5
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
    d.ellipse([cx - r + r * 0.92, cy - r - r * 0.10, cx + r + r * 0.92, cy + r - r * 0.10],
              fill=(0, 0, 0, 0))
    return im.resize((size, size), Image.LANCZOS)

DEFAULT_BRAND = 'YOUR BRAND'

def brand_chip(scale=1.0, text=None):
    txt = text_img(text or DEFAULT_BRAND, F_LAT, int(30 * scale), TXT, rtl=False, spacing=6)
    cr = crescent(int(42 * scale))
    w = cr.width + 16 + txt.width
    img = Image.new('RGBA', (w + 8, max(cr.height, txt.height) + 8), (0, 0, 0, 0))
    img.alpha_composite(cr, (4, (img.height - cr.height) // 2))
    img.alpha_composite(txt, (4 + cr.width + 16, (img.height - txt.height) // 2))
    return img

def glow_circle(img, cx, cy, r, color=ACC, strength=1.0):
    S = int(r * 4)
    g = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([S * 0.5 - r, S * 0.5 - r, S * 0.5 + r, S * 0.5 + r],
                              fill=color + (int(150 * clamp01(strength)),))
    g = g.filter(ImageFilter.GaussianBlur(r * 0.55))
    img.alpha_composite(g, (int(cx - S / 2), int(cy - S / 2)))

_A = {}
def load(path):
    if path not in _A:
        _A[path] = Image.open(path).convert('RGB')
    return _A[path]

def _placeholder_portrait(size):
    """Neutral stand-in so the toolkit runs with no art of anyone in it."""
    im = Image.new('RGB', (size, size), (24, 20, 40))
    d = ImageDraw.Draw(im)
    d.ellipse([size * .3, size * .16, size * .7, size * .56], fill=(52, 44, 82))
    d.ellipse([size * .16, size * .6, size * .84, size * 1.15], fill=(44, 37, 70))
    return im

def avatar(assets_dir, size):
    k = ('av', assets_dir, size)
    if k in _A:
        return _A[k]
    import os
    head = f'{assets_dir}/character-head.png'
    if os.path.exists(head):
        src = load(head).resize((size, size), Image.LANCZOS)
    else:
        src = _placeholder_portrait(size)
    m = Image.new('L', (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, size * 4 - 1, size * 4 - 1], fill=255)
    src.putalpha(m.resize((size, size), Image.LANCZOS))
    _A[k] = src
    return src

def character_card(assets_dir, w, h, radius=64):
    k = ('cc', assets_dir, w, h)
    if k in _A:
        return _A[k]
    import os
    full = f'{assets_dir}/character-full.png'
    if os.path.exists(full):
        src = load(full).crop((120, 40, 952, 1072))
    else:
        src = _placeholder_portrait(900)
    sc = max(w / src.width, h / src.height)
    src = src.resize((int(src.width * sc) + 1, int(src.height * sc) + 1), Image.LANCZOS)
    left = (src.width - w) // 2
    src = src.crop((left, 0, left + w, h))
    m = Image.new('L', (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=radius * 2, fill=255)
    src.putalpha(m.resize((w, h), Image.LANCZOS))
    _A[k] = src
    return src

def progress_dots(img, i, n, y=1742):
    d = ImageDraw.Draw(img)
    for k in range(n):
        cx = W / 2 + (k - (n - 1) / 2) * 34
        d.rounded_rectangle([cx - 12, y, cx + 12, y + 8], radius=4,
                            fill=ACC_L if k == i else (54, 46, 84))

def header(img, assets_dir, head, sub, t_local, y=300, avatar_xy=None, brand=None):
    paste_center(img, brand_chip(0.95, brand), W / 2, 190, 1.0)
    a1 = ease(t_local / 0.6)
    paste_center(img, fit_text(head, F_BLACK, 84, TXT, 920), W / 2, y - 26 * (1 - a1), a1)
    if sub:
        a2 = ease((t_local - 0.25) / 0.6)
        paste_center(img, fit_text(sub, F_ARS, 40, MUT, 880), W / 2, y + 92, a2)
    if avatar_xy:
        av = avatar(assets_dir, 120)
        glow_circle(img, avatar_xy[0], avatar_xy[1], 74, ACC, 0.5)
        img.alpha_composite(av, (int(avatar_xy[0] - 60), int(avatar_xy[1] - 60)))

def end_card(img, assets_dir, head, sub, pill, follow, t_local, brand=None):
    header(img, assets_dir, head, sub, t_local, y=300, brand=brand)
    pc = character_card(assets_dir, 620, 780)
    a = ease(t_local / 0.7)
    img.alpha_composite(pc, (int(W / 2 - 310), int(520 + 26 * (1 - a))))
    lab = text_img(pill, F_ARB, 42, (18, 14, 30))
    pw = lab.width + 96
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([W / 2 - pw / 2, 1360, W / 2 + pw / 2, 1452], radius=46, fill=ACC_L)
    paste_center(img, lab, W / 2, 1406, ease((t_local - 0.5) / 0.6))
    paste_center(img, text_img(follow, F_ARS, 38, MUT), W / 2, 1530, ease((t_local - 0.8) / 0.6))

def series_pill(text, scale=1.0):
    """Small series chip drawn under the wordmark."""
    lab = text_img(text, F_ARB, int(30 * scale), ACC_L)
    w = lab.width + int(64 * scale)
    h = int(56 * scale)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(28, 22, 48),
                        outline=(96, 76, 168), width=2)
    im.alpha_composite(lab, ((w - lab.width) // 2, (h - lab.height) // 2))
    return im

def caption_block(img, text, t, dur, y=1420, size=46, maxw=940, color=TXT, accent=ACC_L):
    """Word-by-word caption: words appear in order, timed across the line.

    The layout is wrapped from the full line so nothing jumps; each line draws
    only the words spoken so far, in the line's own colour.
    """
    words = text.split()
    if not words:
        return
    f = font(F_ARS, size)
    probe = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    lines, cur, curw = [], [], 0
    for w in words:
        ww = probe.textlength(w, font=f, direction='rtl', language='ar')
        if cur and curw + ww + 18 > maxw:
            lines.append(cur)
            cur, curw = [], 0
        cur.append(w)
        curw += ww + 18
    if cur:
        lines.append(cur)
    total = sum(len(w) + 1 for w in words)
    spoken = total * clamp01(t / max(0.001, dur * 0.92))
    acc = 0.0
    cy = y
    for line in lines:
        shown = []
        for w in line:
            if acc < spoken:
                shown.append(w)
            acc += len(w) + 1
        if shown:
            txt = ' '.join(shown)
            im = text_img(txt, F_ARS, size, color)
            paste_center(img, im, W / 2, cy, 1.0)
        cy += int(size * 1.42)
