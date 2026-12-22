"""Phone frame + an animated replica of an app screen.

The replica is built from a screenshot you supply: the static chrome is your own
pixels, and only the connect button, its status word and the progress bar are
animated. Nothing is drawn that does not exist in the screenshot, and the status
wording is a parameter, so it stays whatever your app actually says.

If a real screen recording is supplied instead, `screen_recording()` returns
frames from it and the replica is not used.
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter
from . import brand as B

APP_W, APP_H = 717, 1458      # the screenshot's app area
BAND_TOP, BAND_BOT = 800, 1300  # the strip that holds the connect button
CIRCLE_CY = 1050
CIRCLE_R = 168
APP_BLUE = (30, 123, 247)
APP_BLUE_D = (18, 86, 186)
STATUS_WORD = 'connected'   # replace with your app's own word

_base = None
def _base_layers(assets_dir):
    global _base
    if _base is not None:
        return _base
    path = f'{assets_dir}/app-full.png'
    if not os.path.exists(path):
        # no app screenshot supplied: neutral screen, no invented UI
        im = Image.new('RGB', (APP_W, APP_H), (12, 12, 20))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([APP_W * .1, APP_H * .42, APP_W * .9, APP_H * .46], radius=8, fill=(30, 28, 48))
        d.rounded_rectangle([APP_W * .1, APP_H * .52, APP_W * .7, APP_H * .55], radius=8, fill=(26, 24, 42))
        return (im.crop((0, 0, APP_W, BAND_TOP)),
                im.crop((0, BAND_TOP, APP_W, BAND_BOT)),
                im.crop((0, BAND_BOT, APP_W, APP_H)))
    src = Image.open(path).convert('RGB')
    top = src.crop((0, 0, APP_W, BAND_TOP))
    bot = src.crop((0, BAND_BOT, APP_W, APP_H))
    # wallpaper strip behind the button: sample the real wallpaper just above the
    # band, blur it, and darken it the way the app dims the background.
    wall = src.crop((0, BAND_TOP - 240, APP_W, BAND_TOP)).resize((APP_W, BAND_BOT - BAND_TOP),
                                                                 Image.LANCZOS)
    wall = wall.filter(ImageFilter.GaussianBlur(26))
    dark = Image.new('RGB', wall.size, (8, 12, 22))
    wall = Image.blend(wall, dark, 0.55)
    _base = (top, wall, bot)
    return _base

def app_screen(assets_dir, t, state):
    """One frame of the app at native screenshot resolution.

    state: 'idle' | 'connecting' | 'connected'
    t: seconds into the current state (drives spinner/check and the bar)
    """
    top, wall, bot = _base_layers(assets_dir)
    scr = Image.new('RGB', (APP_W, APP_H))
    scr.paste(top, (0, 0))
    scr.paste(wall, (0, BAND_TOP))
    d = ImageDraw.Draw(scr, 'RGBA')

    cx, cy, r = APP_W / 2, CIRCLE_CY, CIRCLE_R
    # soft halo, same family as the app's glow
    for k in range(9, 0, -1):
        rr = r + k * 9
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(30, 90, 220, 10))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=APP_BLUE)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(90, 170, 255, 120), width=3)

    if state == 'connected':
        # check mark
        d.line([(cx - 62, cy + 4), (cx - 16, cy + 50)], fill=(255, 255, 255), width=18)
        d.line([(cx - 16, cy + 50), (cx + 68, cy - 46)], fill=(255, 255, 255), width=18)
    else:
        # spinner: eight spokes, rotating
        a0 = (t * 3.4) % (2 * math.pi)
        for k in range(8):
            a = a0 + k * math.pi / 4
            alpha = 60 + int(195 * (k / 7))
            x1, y1 = cx + 44 * math.cos(a), cy + 44 * math.sin(a)
            x2, y2 = cx + 74 * math.cos(a), cy + 74 * math.sin(a)
            d.line([(x1, y1), (x2, y2)], fill=(255, 255, 255, alpha), width=11)

    # status word: your app's own wording, set by the spec
    lab = B.text_img(STATUS_WORD, B.F_ARB, 40, (235, 235, 245))
    scr.paste(lab, (int(cx - lab.width / 2), 1218), lab)

    # progress bar under the word
    bar_w, bar_h = 210, 12
    bx = cx - bar_w / 2
    by = 1272
    d.rounded_rectangle([bx, by, bx + bar_w, by + bar_h], radius=6, fill=(40, 60, 90, 160))
    frac = 1.0 if state == 'connected' else min(0.9, 0.15 + 0.5 * B.clamp01(t / 1.6))
    d.rounded_rectangle([bx, by, bx + bar_w * frac, by + bar_h], radius=6, fill=B.GREEN)

    scr.paste(bot, (0, BAND_BOT))
    return scr

def phone_frame(img, screen, cx, cy, w=430, h=880, radius=54):
    """Draw the screen inside a plain phone frame, centred at cx, cy."""
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    d = ImageDraw.Draw(img)
    B.glow_circle(img, cx, cy, int(w * 0.72), B.ACC, 0.45)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0 - 12, y0 - 12, x0 + w + 12, y0 + h + 12], radius=radius + 8, fill=(26, 23, 40))
    d.rounded_rectangle([x0 - 12, y0 - 12, x0 + w + 12, y0 + h + 12], radius=radius + 8,
                        outline=(92, 74, 160), width=2)
    scr = screen.resize((w, h), Image.LANCZOS)
    mask = Image.new('L', (w * 2, h * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=radius * 2, fill=255)
    img.paste(scr, (x0, y0), mask.resize((w, h), Image.LANCZOS))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - 46, y0 + 10, cx + 46, y0 + 28], radius=10, fill=(16, 14, 26))
    return img

def tap_ring(img, cx, cy, t, t0=0.35, dur=0.9, color=B.ACC_L):
    p = B.clamp01((t - t0) / dur)
    if 0 < p < 1:
        rr = 40 + 190 * p
        ImageDraw.Draw(img).ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                                    outline=color + (int(200 * (1 - p)),), width=5)
