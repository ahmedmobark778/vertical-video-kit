"""Scene assembly and frame rendering for a spec."""
import json, math, os, subprocess
from PIL import Image, ImageDraw
from . import brand as B
from . import phone as P

FPS = 30

# ------------------------------------------------------------------ helpers
def _phone_scene(img, spec, sc, t, dur, assets_dir):
    """Phone frame with either the animated app replica or a screen recording."""
    state, tt = 'connecting', t
    if sc.get('states'):
        acc = 0.0
        for st_name, st_dur in sc['states']:
            if t < acc + st_dur or (st_name, st_dur) == sc['states'][-1]:
                state, tt = st_name, t - acc
                break
            acc += st_dur
    if sc.get('recording'):
        scr = _recording_frame(sc['recording'], t, dur, assets_dir)
    else:
        scr = P.app_screen(assets_dir, tt, state)
    P.phone_frame(img, scr, B.W / 2, sc.get('cy', 1180), sc.get('w', 430), sc.get('h', 880))
    if sc.get('tap'):
        P.tap_ring(img, B.W / 2, sc.get('cy', 1180), t, t0=sc.get('tap_at', 0.4))
    return img

_rec_cache = {}
def _recording_frame(path, t, dur, assets_dir):
    key = path
    if key not in _rec_cache:
        d = os.path.join(os.path.dirname(path), '_frames_' + os.path.basename(path))
        os.makedirs(d, exist_ok=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', path, '-vf', 'fps=30', f'{d}/%05d.png'],
                       check=True)
        _rec_cache[key] = sorted(os.listdir(d))
    frames = _rec_cache[key]
    i = min(len(frames) - 1, max(0, int(t * 30)))
    return Image.open(os.path.join(os.path.dirname(path), '_frames_' + os.path.basename(path),
                                   frames[i])).convert('RGB')

def _diagram(img, t):
    cy = 1120
    x_ph, x_sv, x_net = 190, 540, 890
    d = ImageDraw.Draw(img)
    for a, b in ((x_ph, x_sv), (x_sv, x_net)):
        d.line([(a + 56, cy), (b - 56, cy)], fill=(72, 58, 122), width=3)
    B.glow_circle(img, x_sv, cy, 120, B.ACC, 0.85)
    d = ImageDraw.Draw(img)
    d.ellipse([x_sv - 54, cy - 54, x_sv + 54, cy + 54], fill=B.CARD2, outline=B.ACC_L, width=3)
    B.paste_center(img, B.text_img('VPN', B.F_LAT, 30, B.ACC_L, rtl=False), x_sv, cy, 1)
    d.rounded_rectangle([x_ph - 34, cy - 62, x_ph + 34, cy + 62], radius=12,
                        outline=(150, 128, 220), width=3, fill=B.CARD2)
    d.ellipse([x_net - 56, cy - 56, x_net + 56, cy + 56], outline=(120, 100, 190), width=3, fill=B.CARD2)
    d.arc([x_net - 40, cy - 40, x_net + 40, cy + 40], 0, 360, fill=(96, 80, 150), width=2)
    d.arc([x_net - 40, cy - 22, x_net + 40, cy + 22], 200, 340, fill=(96, 80, 150), width=2)
    B.paste_center(img, B.text_img('نت', B.F_ARB, 30, B.MUT), x_net, cy - 84, 1)
    p = (t / 2.2) % 1.0
    seg = p * 2
    if seg < 1:
        px = x_ph + 56 + (x_sv - 56 - (x_ph + 56)) * seg
    else:
        px = x_sv + 56 + (x_net - 56 - (x_sv + 56)) * (seg - 1)
    B.glow_circle(img, px, cy, 26, (200, 180, 255), 1.0)
    d = ImageDraw.Draw(img)
    d.ellipse([px - 9, cy - 9, px + 9, cy + 9], fill=(235, 228, 255))
    return img

def _install(img, t, sc):
    cx, cy = B.W / 2, 1060
    B.glow_circle(img, cx, cy, 200, B.ACC, 0.7)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - 130, cy - 150, cx + 130, cy + 150], radius=26, fill=B.CARD2,
                        outline=(96, 76, 168), width=2)
    B.paste_center(img, B.text_img(sc.get('badge', 'APK'), B.F_LAT, 54, B.ACC_L, rtl=False), cx, cy - 44, 1)
    B.paste_center(img, B.text_img(sc.get('file', 'shadow.apk'), B.F_LATM, 24, B.MUT, rtl=False),
                   cx, cy + 34, 1)
    p = B.clamp01((t - 0.4) / 1.2)
    if p > 0:
        y = cy + 200 + 40 * math.sin(p * math.pi)
        d.line([(cx, y - 60), (cx, y)], fill=B.ACC_L, width=5)
        d.polygon([(cx - 14, y - 10), (cx + 14, y - 10), (cx, y + 10)], fill=B.ACC_L)
    for i, s in enumerate(sc.get('steps', [])):
        a = B.ease((t - 1.6 - i * 0.7) / 0.6)
        if a > 0:
            B.paste_center(img, B.text_img(s, B.F_ARS, 36, B.TXT), cx, cy + 330 + i * 70, a)
    return img


# ------------------------------------------------------------------ panels
def _panel_frame(img, y=560, h=560):
    x0, x1 = 90, B.W - 90
    B.glow_circle(img, B.W / 2, y + h / 2, 320, B.ACC, 0.45)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y, x1, y + h], radius=36, fill=(17, 14, 30), outline=(74, 58, 124), width=2)
    return x0, y, x1, y + h

def panel(img, sc, t):
    kind = sc.get('panel')
    x0, y0, x1, y1 = _panel_frame(img)
    d = ImageDraw.Draw(img)
    cx = B.W / 2
    if kind == 'bubble':
        bub = B.text_img(sc.get('bubble', 'لينك'), B.F_ARS, 40, B.TXT)
        bw, bh = min(760, bub.width + 90), 120
        d.rounded_rectangle([cx - bw / 2, y0 + 120, cx + bw / 2, y0 + 120 + bh], radius=28, fill=(28, 34, 30))
        d.rounded_rectangle([cx - bw / 2, y0 + 120, cx + bw / 2, y0 + 120 + bh], radius=28,
                            outline=(70, 150, 90), width=2)
        B.paste_center(img, bub, cx, y0 + 120 + bh / 2, 1)
        q = B.text_img('؟', B.F_BLACK, 150, B.ACC_L)
        a = B.ease((t - 0.8) / 0.8)
        B.paste_center(img, q, cx, y0 + 400, a)
    elif kind == 'urlbar':
        d.rounded_rectangle([x0 + 70, y0 + 170, x1 - 70, y0 + 250], radius=22, fill=(10, 9, 20),
                            outline=(80, 64, 130), width=2)
        B.paste_center(img, B.text_img(sc.get('url', 'http://...'), B.F_LATM, 26, B.ACC_L, rtl=False),
                       cx - 20, y0 + 210, 1)
        a = B.ease((t - 0.6) / 0.6)
        copy = B.text_img('copy', B.F_LAT, 30, B.TXT, rtl=False)
        B.paste_center(img, copy, cx, y0 + 380, a)
        d.rounded_rectangle([cx - 90, y0 + 340, cx + 90, y0 + 420], radius=18,
                            outline=B.ACC_L, width=2)
    elif kind == 'scan':
        B.glow_circle(img, cx, y0 + 250, 150, B.ACC, 0.7)
        d.ellipse([cx - 92, y0 + 158, cx + 92, y0 + 342], outline=B.ACC_L, width=4, fill=(22, 18, 38))
        a = (t * 1.2) % 1.0
        d.arc([cx - 92, y0 + 158, cx + 92, y0 + 342], -90, -90 + 300 * a, fill=B.GREEN, width=6)
        B.paste_center(img, B.text_img('scan', B.F_LAT, 30, B.MUT, rtl=False), cx, y0 + 250, 1)
        B.paste_center(img, B.text_img(sc.get('label', 'VirusTotal'), B.F_LAT, 34, B.TXT, rtl=False),
                       cx, y0 + 430, 1)
    elif kind == 'grid':
        n = 24
        for i in range(n):
            r, c = divmod(i, 6)
            px = x0 + 130 + c * 130
            py = y0 + 120 + r * 105
            on = t > 0.25 + i * 0.09
            bad = on and i in sc.get('bad', [3, 11, 18])
            col = (220, 70, 90) if bad else ((46, 200, 140) if on else (50, 44, 74))
            d.rounded_rectangle([px - 34, py - 26, px + 34, py + 26], radius=12, fill=col)
            if on:
                B.paste_center(img, B.text_img('90+', B.F_LAT, 40, B.ACC_L, rtl=False), cx, y0 + 520,
                               B.ease((t - 2.2) / 0.6))
    elif kind == 'verdict':
        for i, (lab, col) in enumerate([(sc.get('left', 'متفتحوش'), (220, 70, 90)),
                                        (sc.get('right', 'صفر'), (46, 200, 140))]):
            bx = cx - 210 + i * 420
            a = B.ease((t - 0.3 - i * 0.5) / 0.6)
            if a <= 0:
                continue
            d.rounded_rectangle([bx - 180, y0 + 150, bx + 180, y0 + 410], radius=30,
                                fill=(24, 20, 38), outline=col + (int(200 * a),), width=3)
            B.paste_center(img, B.text_img(lab, B.F_ARB, 46, col), bx, y0 + 280, a)
    elif kind == 'warn':
        for i, lab in enumerate(sc.get('cards', [])):
            bx = cx
            by = y0 + 120 + i * 190
            a = B.ease((t - 0.3 - i * 0.6) / 0.6)
            if a <= 0:
                continue
            d.rounded_rectangle([bx - 380, by, bx + 380, by + 150], radius=26, fill=(26, 20, 34),
                                outline=(190, 70, 90) + (int(200 * a),), width=3)
            B.paste_center(img, B.text_img(lab, B.F_ARS, 40, B.TXT), bx, by + 75, a)
    return img

# ------------------------------------------------------------------ frames
def frame_at(gt, spec, tl, assets_dir):
    acc = 0.0
    scenes = spec['scenes']
    for i, sc in enumerate(scenes):
        dur = tl['scenes'][i]
        if gt < acc + dur or i == len(scenes) - 1:
            t = gt - acc
            img = B.background().convert('RGBA')
            kind = sc['kind']
            dy = 55 if spec.get('series') else 0
            if kind == 'hook':
                B.header(img, assets_dir, sc.get('head', ''), sc.get('sub', ''), t,
                         y=sc.get('y', 900) + dy, brand=spec.get('brand'))
                av = B.avatar(assets_dir, sc.get('avatar', 230))
                B.glow_circle(img, B.W / 2, 1290, 190, B.ACC, 0.6)
                a = B.ease(t / 0.8)
                img.alpha_composite(av, (int(B.W / 2 - av.width / 2), int(1175 + 24 * (1 - a))))
            elif kind == 'diagram':
                B.header(img, assets_dir, sc.get('head', ''), sc.get('sub', ''), t, y=330 + dy, brand=spec.get('brand'))
                _diagram(img, t)
                av = B.avatar(assets_dir, 150)
                B.glow_circle(img, B.W / 2, 1420, 110, B.ACC, 0.5)
                img.alpha_composite(av, (int(B.W / 2 - 75), 1345))
            elif kind in ('phone', 'app', 'recording'):
                B.header(img, assets_dir, sc.get('head', ''), sc.get('sub', ''), t, y=300 + dy)
                _phone_scene(img, spec, sc, t, dur, assets_dir)
            elif kind == 'panel':
                B.header(img, assets_dir, sc.get('head', ''), sc.get('sub', ''), t, y=300 + dy, brand=spec.get('brand'))
                panel(img, sc, t)
                if sc.get('text'):
                    B.caption_block(img, sc['text'], t, dur, y=1330)
            elif kind == 'install':
                B.header(img, assets_dir, sc.get('head', ''), sc.get('sub', ''), t, y=300 + dy, brand=spec.get('brand'))
                _install(img, t, sc)
            elif kind == 'end':
                ec = spec.get('end_card', {})
                B.end_card(img, assets_dir, sc.get('head', ''), sc.get('sub', ''),
                           ec.get('pill', 'link in the first comment'),
                           ec.get('follow', 'follow for more'), t, brand=spec.get('brand'))
            if spec.get('series'):
                pill = B.series_pill(spec['series'])
                B.paste_center(img, pill, B.W / 2, 250, 1.0)
            if spec.get('dots', True):
                B.progress_dots(img, i, len(scenes))
            if spec.get('avatar', True) and kind not in ('end',):
                av = B.avatar(assets_dir, 120)
                B.glow_circle(img, 96, 1832, 74, B.ACC, 0.5)
                img.alpha_composite(av, (36, 1772))
            return img.convert('RGB')
        acc += dur
    return B.background()

def render(spec, tl, assets_dir, start, end, out_path, stills_dir=None):
    fps = spec.get('fps', FPS)
    W, H = spec.get('size', [B.W, B.H])
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out_path],
                          stdin=subprocess.PIPE)
    for f in range(start, end):
        ff.stdin.write(frame_at(f / fps, spec, tl, assets_dir).tobytes())
        if f % 150 == 0:
            print('frame', f, '/', end, flush=True)
    ff.stdin.close()
    ff.wait()
    if stills_dir:
        os.makedirs(stills_dir, exist_ok=True)
        acc = 0.0
        for i, sc in enumerate(spec['scenes']):
            gt = acc + tl['scenes'][i] * sc.get('still_at', 0.6)
            frame_at(gt, spec, tl, assets_dir).save(f'{stills_dir}/s{i}.png')
            acc += tl['scenes'][i]
    return out_path
